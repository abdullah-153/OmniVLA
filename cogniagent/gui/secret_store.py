"""Local DPAPI-protected storage for external provider API keys across restarts.

Keys are stored outside the repository and outside chats_db.sqlite3 so
exports, git commits, and schema snapshots never contain raw credentials.
"""
from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import json
import logging
import os
from pathlib import Path
import sys
import threading

logger = logging.getLogger(__name__)
_STORE_LOCK = threading.RLock()


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


def _default_store_path() -> Path | None:
    override = os.environ.get("OMNIVLA_SECRET_STORE", "").strip()
    if override:
        return Path(override)
    if "pytest" in sys.modules or "unittest" in sys.modules:
        return None
    return Path.home() / ".omnivla" / "provider_keys.dat"


def _configure_dpapi():
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    blob_ptr = ctypes.POINTER(_DATA_BLOB)
    if not getattr(crypt32.CryptProtectData, "_omnivla_configured", False):
        crypt32.CryptProtectData.argtypes = [
            blob_ptr,
            wintypes.LPCWSTR,
            blob_ptr,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            blob_ptr,
        ]
        crypt32.CryptProtectData.restype = wintypes.BOOL
        crypt32.CryptProtectData._omnivla_configured = True
    if not getattr(crypt32.CryptUnprotectData, "_omnivla_configured", False):
        crypt32.CryptUnprotectData.argtypes = [
            blob_ptr,
            ctypes.POINTER(wintypes.LPWSTR),
            blob_ptr,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            blob_ptr,
        ]
        crypt32.CryptUnprotectData.restype = wintypes.BOOL
        crypt32.CryptUnprotectData._omnivla_configured = True
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    return crypt32, kernel32


def _protect_bytes(raw: bytes) -> bytes:
    if sys.platform != "win32":
        return raw
    crypt32, kernel32 = _configure_dpapi()
    in_buf = (ctypes.c_byte * len(raw)).from_buffer_copy(raw) if raw else (ctypes.c_byte * 1)()
    in_blob = _DATA_BLOB(len(raw), in_buf)
    out_blob = _DATA_BLOB()
    # CRYPTPROTECT_UI_FORBIDDEN = 0x1
    if not crypt32.CryptProtectData(ctypes.pointer(in_blob), "OmniVLA Provider Keys", None, None, None, 0x1, ctypes.pointer(out_blob)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def _unprotect_bytes(cipher: bytes) -> bytes:
    if sys.platform != "win32":
        return cipher
    crypt32, kernel32 = _configure_dpapi()
    in_buf = (ctypes.c_byte * len(cipher)).from_buffer_copy(cipher)
    in_blob = _DATA_BLOB(len(cipher), in_buf)
    out_blob = _DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.pointer(in_blob), None, None, None, None, 0x1, ctypes.pointer(out_blob)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def _load_all(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    raw_text = path.read_text(encoding="utf-8").strip()
    if not raw_text:
        return {}
    blob = json.loads(raw_text)
    if blob.get("encoding") == "dpapi-b64":
        decrypted = _unprotect_bytes(base64.b64decode(blob["payload"]))
        data = json.loads(decrypted.decode("utf-8"))
    else:
        data = blob.get("keys", {})
    return {str(k): str(v) for k, v in data.items() if isinstance(k, str) and isinstance(v, str) and v.strip()}


def _save_all(path: Path, mapping: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload_bytes = json.dumps(mapping, ensure_ascii=False).encode("utf-8")
    if sys.platform == "win32":
        encrypted = base64.b64encode(_protect_bytes(payload_bytes)).decode("ascii")
        envelope = {"encoding": "dpapi-b64", "payload": encrypted}
    else:
        envelope = {"encoding": "plain", "keys": mapping}
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    if sys.platform != "win32":
        os.chmod(tmp_path, 0o600)
    os.replace(tmp_path, path)


def _slot_key(role: str, provider_type: str) -> str:
    return f"{str(role or 'executor').strip().lower()}:{str(provider_type or 'local').strip().lower()}"


def get_provider_key(role: str, provider_type: str) -> str:
    """Load one persisted provider API key for ('executor'|'planner', provider_type)."""
    ptype = str(provider_type or "local").strip().lower()
    if not ptype or ptype == "local":
        return ""
    path = _default_store_path()
    if path is None:
        return ""
    with _STORE_LOCK:
        try:
            data = _load_all(path)
            return str(data.get(_slot_key(role, ptype), "") or "")
        except Exception as err:
            logger.warning("Unable to read persisted provider key: %s", err)
            return ""


def set_provider_key(role: str, provider_type: str, api_key: str) -> None:
    """Persist (or remove when blank) one provider API key outside chats_db."""
    ptype = str(provider_type or "local").strip().lower()
    if not ptype or ptype == "local":
        return
    path = _default_store_path()
    if path is None:
        return
    with _STORE_LOCK:
        try:
            data = _load_all(path)
        except Exception:
            data = {}
        key_id = _slot_key(role, ptype)
        cleaned = str(api_key or "").strip()
        if cleaned:
            data[key_id] = cleaned
        else:
            data.pop(key_id, None)
        try:
            _save_all(path, data)
        except Exception as err:
            logger.warning("Unable to persist provider key: %s", err)
