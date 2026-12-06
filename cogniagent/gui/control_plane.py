"""Input contracts and safety policy for the OmniVLA command center.

The command center deliberately keeps its policy layer deterministic. It does
not pretend to understand every possible harmful action; instead it makes
high-impact intent visible and requires an explicit, just-in-time approval.
"""

from __future__ import annotations

import ipaddress
import os
import re
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any


MAX_CHAT_CHARACTERS = 8_000
MAX_TASK_CHARACTERS = 12_000
MAX_HITL_CHARACTERS = 2_000
MAX_API_KEY_CHARACTERS = 1_024
MAX_MODEL_PATH_CHARACTERS = 512
MAX_BASE_URL_CHARACTERS = 512
MAX_AUDIT_EVENTS = 120
MAX_SKILL_MARKDOWN_CHARACTERS = 48_000

ALLOWED_MODEL_TYPES = {"local", "huggingface", "holo_cloud", "openai", "anthropic"}
ALLOWED_SAFETY_MODES = {"supervised", "autonomous"}

PROVIDER_SPECS: dict[str, dict[str, Any]] = {
    "local": {
        "label": "Local (GGUF)",
        "default_base_url": "http://127.0.0.1:8089/v1",
        "default_model": "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf",
        "preset_models": [],
        "env_vars": (),
        "supports_cloud_planner": False,
    },
    "holo_cloud": {
        "label": "Holo Native Cloud (H Company)",
        "default_base_url": "https://api.hcompany.ai/v1",
        "default_model": "holo4-35b-a3b",
        "default_planner_model": "holo4-35b-a3b",
        "preset_models": [
            "holo4-35b-a3b",
            "holo4-27b",
            "holo3-1-35b-a3b",
        ],
        "planner_preset_models": [
            "holo4-35b-a3b",
            "holo4-27b",
            "holo3-1-35b-a3b",
        ],
        "env_vars": ("HAI_API_KEY", "HOLO_API_KEY"),
        "supports_cloud_planner": True,
    },
    "huggingface": {
        "label": "Hugging Face Cloud",
        "default_base_url": "https://router.huggingface.co/v1",
        "default_model": "Qwen/Qwen2.5-VL-72B-Instruct",
        "default_planner_model": "Qwen/Qwen2.5-72B-Instruct",
        "preset_models": [
            "Qwen/Qwen2.5-VL-72B-Instruct",
            "Qwen/Qwen2.5-VL-7B-Instruct",
            "Hcompany/Holo1.5-7B",
            "meta-llama/Llama-3.2-11B-Vision-Instruct",
        ],
        "planner_preset_models": [
            "Qwen/Qwen2.5-72B-Instruct",
            "Qwen/Qwen2.5-VL-72B-Instruct",
            "meta-llama/Llama-3.3-70B-Instruct",
            "deepseek-ai/DeepSeek-V3",
        ],
        "env_vars": ("HF_TOKEN", "HUGGINGFACE_API_KEY"),
        "supports_cloud_planner": True,
    },
    "openai": {
        "label": "OpenAI Cloud",
        "default_base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o",
        "default_planner_model": "gpt-4o",
        "preset_models": ["gpt-4o", "gpt-4o-mini"],
        "planner_preset_models": ["gpt-4o", "gpt-4o-mini"],
        "env_vars": ("OPENAI_API_KEY",),
        "supports_cloud_planner": True,
    },
    "anthropic": {
        "label": "Anthropic Cloud",
        "default_base_url": "https://api.anthropic.com/v1/messages",
        "default_model": "claude-sonnet-4-20250514",
        "default_planner_model": "claude-sonnet-4-20250514",
        "preset_models": ["claude-sonnet-4-20250514", "claude-3-5-sonnet-latest"],
        "planner_preset_models": ["claude-sonnet-4-20250514", "claude-3-5-sonnet-latest"],
        "env_vars": ("ANTHROPIC_API_KEY",),
        "supports_cloud_planner": True,
    },
}


def resolve_provider_api_key(model_type: str, runtime_api_key: str = "") -> tuple[str, str]:
    """Return (api_key, source) where source is 'runtime', 'environment', or 'none'."""
    key = str(runtime_api_key or "").strip()
    if key:
        return key, "runtime"
    spec = PROVIDER_SPECS.get(str(model_type or "").lower(), {})
    for env_var in spec.get("env_vars", ()):
        env_val = os.environ.get(env_var, "").strip()
        if env_val:
            return env_val, "environment"
    return "", "none"


def validate_cloud_base_url(value: Any) -> str:
    """Validate an optional custom cloud API base URL."""
    url = _require_text(value, "cloud base URL", MAX_BASE_URL_CHARACTERS, allow_empty=True)
    if not url:
        return ""
    if any(ch in url for ch in ("\r", "\n", "\t", " ")):
        raise RequestValidationError("cloud base URL cannot contain whitespace.")
    lowered = url.lower()
    if lowered.startswith("https://"):
        host = lowered[len("https://"):].split("/", 1)[0].split(":", 1)[0]
        if not host:
            raise RequestValidationError("cloud base URL must include a hostname.")
        return url.rstrip("/")
    if lowered.startswith("http://127.0.0.1") or lowered.startswith("http://localhost"):
        return url.rstrip("/")
    raise RequestValidationError("cloud base URL must use https:// (or http://localhost for a local proxy).")


class RequestValidationError(ValueError):
    """Raised when a control-plane request does not meet its contract."""


def _require_text(value: Any, field_name: str, maximum: int, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise RequestValidationError(f"{field_name} must be text.")

    normalized = value.strip()
    if not normalized and not allow_empty:
        raise RequestValidationError(f"{field_name} cannot be empty.")
    if len(normalized) > maximum:
        raise RequestValidationError(f"{field_name} must be {maximum:,} characters or fewer.")
    if "\x00" in normalized:
        raise RequestValidationError(f"{field_name} contains an invalid character.")
    return normalized


def validate_chat_message(value: Any) -> str:
    return _require_text(value, "message", MAX_CHAT_CHARACTERS)


def validate_task(value: Any) -> str:
    return _require_text(value, "task", MAX_TASK_CHARACTERS)


def validate_hitl_response(value: Any) -> str:
    return _require_text(value, "response", MAX_HITL_CHARACTERS)


def validate_chat_id(value: Any) -> str:
    chat_id = _require_text(value, "chat id", 64)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", chat_id):
        raise RequestValidationError("chat id has an invalid format.")
    return chat_id


def validate_skill_name(value: Any) -> str:
    name = _require_text(value, "skill name", 64)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        raise RequestValidationError("skill name must be a letter/number slug using '-' or '_'.")
    return name


def validate_skill_markdown(value: Any) -> str:
    return _require_text(value, "skill markdown", MAX_SKILL_MARKDOWN_CHARACTERS)


def validate_observation_goal(value: Any) -> str:
    return _require_text(value, "demonstration goal", 500)


def validate_observed_action(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise RequestValidationError("observed action must be an object.")
    action_type = _require_text(payload.get("action_type"), "action type", 32).lower()
    allowed = {"click", "double_click", "right_click", "type", "key_press", "hotkey"}
    if action_type not in allowed:
        raise RequestValidationError("observed action type is not supported.")
    result: dict[str, Any] = {"action_type": action_type}
    if action_type in {"click", "double_click", "right_click"}:
        for coordinate in ("x", "y"):
            value = payload.get(coordinate)
            if isinstance(value, bool) or not isinstance(value, int) or not -100_000 <= value <= 100_000:
                raise RequestValidationError(f"{coordinate} must be a bounded whole-screen coordinate.")
            result[coordinate] = value
        result["button"] = "right" if action_type == "right_click" else ("double" if action_type == "double_click" else "left")
    elif action_type == "type":
        result["text"] = _require_text(payload.get("text"), "observed text", 2_000, allow_empty=True)
    else:
        result["key"] = _require_text(payload.get("key"), "observed key", 64)
    result["window_title"] = _require_text(payload.get("window_title", ""), "window title", 200, allow_empty=True)
    result["visual_cue"] = _require_text(payload.get("visual_cue", ""), "visual cue", 300, allow_empty=True)
    return result


def validate_settings(payload: dict[str, Any], current: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Return persisted settings and an optional runtime-only provider key."""
    if not isinstance(payload, dict):
        raise RequestValidationError("settings must be an object.")

    settings = {
        "model_path": current.get("model_path", "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf"),
        "planner_model_path": current.get("planner_model_path", "models/Spark-X2.5-4B-Q4_K_M.gguf" if os.path.exists("models/Spark-X2.5-4B-Q4_K_M.gguf") else "models/Qwen3.5-4B.Q4_K_M.gguf"),
        "temperature": current.get("temperature", 0.2),
        "enable_recording": current.get("enable_recording", False),
        "memory_enabled": current.get("memory_enabled", False),
        "model_type": current.get("model_type", "local"),
        "planner_model_type": current.get("planner_model_type", "local"),
        "cloud_base_url": current.get("cloud_base_url", ""),
        "planner_cloud_base_url": current.get("planner_cloud_base_url", ""),
        "use_cloud_planner": current.get("use_cloud_planner", False),
    }

    model_type = settings["model_type"]
    if "model_type" in payload:
        model_type = _require_text(payload["model_type"], "model type", 32).lower()
        if model_type not in ALLOWED_MODEL_TYPES:
            raise RequestValidationError("model type is not supported.")
        settings["model_type"] = model_type

    if "cloud_base_url" in payload:
        settings["cloud_base_url"] = validate_cloud_base_url(payload["cloud_base_url"])
    elif model_type == "local":
        settings["cloud_base_url"] = ""

    planner_model_type = str(settings.get("planner_model_type", "local") or "local").lower()
    if "planner_model_type" in payload:
        planner_model_type = _require_text(payload["planner_model_type"], "planner model type", 32).lower()
        if planner_model_type not in ALLOWED_MODEL_TYPES:
            raise RequestValidationError("planner model type is not supported.")
        settings["planner_model_type"] = planner_model_type

    if "planner_cloud_base_url" in payload:
        settings["planner_cloud_base_url"] = validate_cloud_base_url(payload["planner_cloud_base_url"])
    elif planner_model_type == "local":
        settings["planner_cloud_base_url"] = ""

    if "use_cloud_planner" in payload:
        use_cloud_planner = payload["use_cloud_planner"]
        if not isinstance(use_cloud_planner, bool):
            raise RequestValidationError("use cloud planner must be true or false.")
        settings["use_cloud_planner"] = use_cloud_planner
    elif "planner_model_type" in payload:
        settings["use_cloud_planner"] = planner_model_type != "local"
    if planner_model_type == "local" and not PROVIDER_SPECS.get(model_type, {}).get("supports_cloud_planner", False):
        settings["use_cloud_planner"] = False

    if "temperature" in payload:
        temperature = payload["temperature"]
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
            raise RequestValidationError("temperature must be a number.")
        if not 0 <= float(temperature) <= 2:
            raise RequestValidationError("temperature must be between 0 and 2.")
        settings["temperature"] = float(temperature)

    if "enable_recording" in payload:
        recording = payload["enable_recording"]
        if not isinstance(recording, bool):
            raise RequestValidationError("enable recording must be true or false.")
        settings["enable_recording"] = recording

    if "memory_enabled" in payload:
        memory_enabled = payload["memory_enabled"]
        if not isinstance(memory_enabled, bool):
            raise RequestValidationError("memory enabled must be true or false.")
        settings["memory_enabled"] = memory_enabled

    model_path = _require_text(
        payload.get("model_path", settings["model_path"]),
        "model path" if model_type == "local" else "model identifier",
        MAX_MODEL_PATH_CHARACTERS,
    )
    if model_type == "local" and not model_path.lower().endswith(".gguf"):
        raise RequestValidationError("model path must point to a .gguf file for local execution.")
    if model_type != "local" and model_path.lower().endswith(".gguf"):
        raise RequestValidationError("Cloud providers need a provider model identifier, not a .gguf file.")
    settings["model_path"] = model_path

    planner_model_path = _require_text(
        payload.get("planner_model_path", settings["planner_model_path"]),
        "planner model path" if planner_model_type == "local" else "planner model identifier",
        MAX_MODEL_PATH_CHARACTERS,
    )
    if planner_model_type == "local" and not planner_model_path.lower().endswith(".gguf"):
        raise RequestValidationError("planner model path must point to a .gguf file for local execution.")
    if planner_model_type != "local" and planner_model_path.lower().endswith(".gguf"):
        raise RequestValidationError("Cloud planner providers need a provider model identifier, not a .gguf file.")
    settings["planner_model_path"] = planner_model_path

    runtime_api_key = None
    if "api_key" in payload:
        runtime_api_key = _require_text(
            payload["api_key"], "API key", MAX_API_KEY_CHARACTERS, allow_empty=True
        )

    return settings, runtime_api_key


def validate_provider_settings(payload: dict[str, Any], current: dict[str, Any]) -> tuple[dict[str, Any], str | None, str | None]:
    """Validate settings plus optional runtime-only executor and planner API keys."""
    settings, runtime_api_key = validate_settings(payload, current)
    runtime_planner_api_key = None
    if "planner_api_key" in payload:
        runtime_planner_api_key = _require_text(
            payload["planner_api_key"], "planner API key", MAX_API_KEY_CHARACTERS, allow_empty=True
        )
    return settings, runtime_api_key, runtime_planner_api_key


def default_safety_policy() -> dict[str, Any]:
    return {
        "mode": "supervised",
        "require_plan_approval": True,
        "remote_control_enabled": False,
    }


def normalize_safety_policy(policy: Any) -> dict[str, Any]:
    normalized = default_safety_policy()
    if not isinstance(policy, dict):
        return normalized

    if policy.get("mode") in ALLOWED_SAFETY_MODES:
        normalized["mode"] = policy["mode"]
    for key in ("require_plan_approval", "remote_control_enabled"):
        if isinstance(policy.get(key), bool):
            normalized[key] = policy[key]
    return normalized


def validate_safety_policy(payload: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise RequestValidationError("safety policy must be an object.")

    policy = normalize_safety_policy(current)
    if "mode" in payload:
        mode = _require_text(payload["mode"], "safety mode", 32).lower()
        if mode not in ALLOWED_SAFETY_MODES:
            raise RequestValidationError("safety mode is not supported.")
        policy["mode"] = mode

    for key in ("require_plan_approval", "remote_control_enabled"):
        if key not in payload:
            continue
        value = payload[key]
        if not isinstance(value, bool):
            raise RequestValidationError(f"{key.replace('_', ' ')} must be true or false.")
        policy[key] = value

    return policy


RISK_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("deleting or overwriting data", re.compile(r"\b(delete|erase|remove|wipe|overwrite|format)\b", re.I)),
    ("sharing or sending data externally", re.compile(r"\b(send|post|publish|upload|share|email|message)\b", re.I)),
    ("financial or purchase activity", re.compile(r"\b(buy|purchase|pay|transfer|invoice|bank|checkout)\b", re.I)),
    ("credential or access changes", re.compile(r"\b(password|credential|api key|2fa|mfa|permission|access|login)\b", re.I)),
    ("software or system changes", re.compile(r"\b(install|uninstall|download|vpn|firewall|registry|system setting)\b", re.I)),
)


def assess_task_risk(task: str) -> dict[str, Any]:
    reasons = [label for label, rule in RISK_RULES if rule.search(task)]
    return {
        "requires_explicit_acknowledgement": bool(reasons),
        "reasons": reasons,
    }


def is_loopback_address(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


@dataclass
class PairingSession:
    """Short-lived bearer pairing for an opt-in LAN companion session."""

    ttl_seconds: int = 15 * 60
    _token: str = field(default_factory=lambda: secrets.token_urlsafe(18), init=False, repr=False)
    _expires_at: float = field(init=False, repr=False)
    _lock: threading.RLock = field(default_factory=threading.RLock, init=False, repr=False)

    def __post_init__(self) -> None:
        self._expires_at = time.time() + self.ttl_seconds

    def rotate(self) -> dict[str, Any]:
        with self._lock:
            self._token = secrets.token_urlsafe(18)
            self._expires_at = time.time() + self.ttl_seconds
            return self.local_payload()

    def verify(self, candidate: Any) -> bool:
        if not isinstance(candidate, str):
            return False
        with self._lock:
            if time.time() >= self._expires_at:
                return False
            return secrets.compare_digest(candidate, self._token)

    def public_payload(self) -> dict[str, Any]:
        with self._lock:
            return {
                "pairing_required": True,
                "expires_at": int(self._expires_at),
                "expires_in_seconds": max(0, int(self._expires_at - time.time())),
            }

    def local_payload(self) -> dict[str, Any]:
        return {**self.public_payload(), "token": self._token}
