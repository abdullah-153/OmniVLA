import os
import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

if "mss" not in sys.modules:
    try:
        import mss  # noqa: F401
    except ImportError:
        import tests.mocks.mock_screen as mock_screen
        fake_mss = types.ModuleType("mss")
        fake_mss.mss = mock_screen.mock_mss_factory
        sys.modules["mss"] = fake_mss
        sys.modules["mss.tools"] = types.ModuleType("mss.tools")

if "openai" not in sys.modules:
    try:
        import openai  # noqa: F401
    except ImportError:
        import tests.mocks.mock_openai as mock_openai
        if not hasattr(mock_openai, "APIConnectionError"):
            mock_openai.APIConnectionError = type("APIConnectionError", (Exception,), {})
        if not hasattr(mock_openai, "APITimeoutError"):
            mock_openai.APITimeoutError = type("APITimeoutError", (Exception,), {})
        sys.modules["openai"] = mock_openai

from cogniagent.config import config
from cogniagent.gui.control_plane import (
    PROVIDER_SPECS,
    RequestValidationError,
    resolve_provider_api_key,
    validate_cloud_base_url,
    validate_provider_settings,
    validate_settings,
)
from cogniagent.perception.vlm_engine import LEGACY_JSON_CONTRACT, VLMEngine


class TestCloudProviders(unittest.TestCase):
    def setUp(self):
        self._orig_llm = (
            config.llm.model_type,
            config.llm.model,
            config.llm.api_key,
            config.llm.cloud_base_url,
            config.llm.use_cloud_planner,
            config.llm.planner_model_type,
            config.llm.planner_model,
            config.llm.planner_api_key,
            config.llm.planner_cloud_base_url,
        )

    def tearDown(self):
        (
            config.llm.model_type,
            config.llm.model,
            config.llm.api_key,
            config.llm.cloud_base_url,
            config.llm.use_cloud_planner,
            config.llm.planner_model_type,
            config.llm.planner_model,
            config.llm.planner_api_key,
            config.llm.planner_cloud_base_url,
        ) = self._orig_llm

    def test_validate_settings_accepts_huggingface_and_holo_cloud(self):
        current = {
            "model_path": "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf",
            "temperature": 0.2,
            "enable_recording": False,
            "memory_enabled": False,
            "model_type": "local",
        }

        hf_settings, hf_key = validate_settings(
            {
                "model_type": "huggingface",
                "model_path": "Qwen/Qwen2.5-VL-72B-Instruct:auto",
                "cloud_base_url": "https://router.huggingface.co/v1",
                "use_cloud_planner": True,
                "api_key": "hf_test_token",
            },
            current,
        )
        self.assertEqual(hf_settings["model_type"], "huggingface")
        self.assertEqual(hf_settings["model_path"], "Qwen/Qwen2.5-VL-72B-Instruct:auto")
        self.assertEqual(hf_settings["cloud_base_url"], "https://router.huggingface.co/v1")
        self.assertTrue(hf_settings["use_cloud_planner"])
        self.assertNotIn("api_key", hf_settings)
        self.assertEqual(hf_key, "hf_test_token")

        holo_settings, holo_key = validate_settings(
            {
                "model_type": "holo_cloud",
                "model_path": "holo4-35b-a3b",
                "use_cloud_planner": True,
                "api_key": "hai_test_key",
            },
            current,
        )
        self.assertEqual(holo_settings["model_type"], "holo_cloud")
        self.assertEqual(holo_settings["model_path"], "holo4-35b-a3b")
        self.assertTrue(holo_settings["use_cloud_planner"])
        self.assertNotIn("api_key", holo_settings)
        self.assertEqual(holo_key, "hai_test_key")

    def test_cloud_providers_reject_gguf_and_unsafe_base_urls(self):
        current = {"model_type": "local", "model_path": "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf"}
        with self.assertRaises(RequestValidationError):
            validate_settings({"model_type": "huggingface", "model_path": "models/local.gguf"}, current)
        with self.assertRaises(RequestValidationError):
            validate_settings({"model_type": "holo_cloud", "model_path": "models/local.gguf"}, current)
        with self.assertRaises(RequestValidationError):
            validate_cloud_base_url("http://insecure.example.com/v1")
        with self.assertRaises(RequestValidationError):
            validate_cloud_base_url("https://router.huggingface.co/v1 bad")
        self.assertEqual(validate_cloud_base_url("https://my-endpoint.endpoints.huggingface.cloud/v1/"),
                         "https://my-endpoint.endpoints.huggingface.cloud/v1")
        self.assertEqual(validate_cloud_base_url("http://localhost:8000/v1"), "http://localhost:8000/v1")

    def test_resolve_provider_api_key_runtime_and_env(self):
        with patch.dict(os.environ, {"HF_TOKEN": "hf_env_val", "HAI_API_KEY": "hai_env_val"}, clear=False):
            self.assertEqual(resolve_provider_api_key("huggingface", "hf_runtime"), ("hf_runtime", "runtime"))
            self.assertEqual(resolve_provider_api_key("huggingface", ""), ("hf_env_val", "environment"))
            self.assertEqual(resolve_provider_api_key("holo_cloud", ""), ("hai_env_val", "environment"))
            self.assertEqual(resolve_provider_api_key("local", ""), ("", "none"))

    def test_vlm_engine_initializes_huggingface_and_holo_cloud_clients(self):
        with patch("cogniagent.perception.vlm_engine.OpenAI") as mock_openai, patch(
            "cogniagent.perception.vlm_engine.mss.mss"
        ) as mock_mss:
            mock_mss.return_value.monitors = [
                {"left": 0, "top": 0, "width": 1920, "height": 1080},
                {"left": 0, "top": 0, "width": 1920, "height": 1080},
            ]

            config.llm.model_type = "huggingface"
            config.llm.model = "Qwen/Qwen2.5-VL-72B-Instruct"
            config.llm.api_key = "hf_secret"
            config.llm.cloud_base_url = ""
            engine_hf = VLMEngine()
            self.assertEqual(engine_hf.endpoint, "https://router.huggingface.co/v1")
            self.assertEqual(engine_hf.model_name, "Qwen/Qwen2.5-VL-72B-Instruct")
            mock_openai.assert_called_with(
                base_url="https://router.huggingface.co/v1",
                api_key="hf_secret",
                timeout=60.0,
                max_retries=0,
            )

            config.llm.model_type = "holo_cloud"
            config.llm.model = "holo4-27b"
            config.llm.api_key = "hai_secret"
            config.llm.cloud_base_url = ""
            engine_holo = VLMEngine()
            self.assertEqual(engine_holo.endpoint, "https://api.hcompany.ai/v1")
            self.assertEqual(engine_holo.model_name, "holo4-27b")
            mock_openai.assert_called_with(
                base_url="https://api.hcompany.ai/v1",
                api_key="hai_secret",
                timeout=60.0,
                max_retries=0,
            )

            # Custom dedicated HF endpoint
            config.llm.model_type = "huggingface"
            config.llm.cloud_base_url = "https://abc123.endpoints.huggingface.cloud"
            engine_custom = VLMEngine()
            self.assertEqual(engine_custom.endpoint, "https://abc123.endpoints.huggingface.cloud/v1")

    def test_vlm_engine_falls_back_to_json_contract_when_tools_rejected(self):
        from PIL import Image

        class ToolUnsupportedError(Exception):
            status_code = 400

        with patch("cogniagent.perception.vlm_engine.OpenAI") as mock_openai, patch(
            "cogniagent.perception.vlm_engine.mss.mss"
        ) as mock_mss, patch("cogniagent.execution.win32_input.get_focus_context", return_value=(0, "")):
            mock_mss.return_value.monitors = [
                {"left": 0, "top": 0, "width": 1280, "height": 720},
                {"left": 0, "top": 0, "width": 1280, "height": 720},
            ]
            config.llm.model_type = "huggingface"
            config.llm.model = "Qwen/Qwen2.5-VL-7B-Instruct"
            config.llm.api_key = "hf_secret"
            config.llm.cloud_base_url = ""

            client = mock_openai.return_value
            fallback_msg = SimpleNamespace(
                content='{"tool_call": {"tool_name": "click", "element": "Search", "x": 500, "y": 200}, "note": "Clicked search"}',
                tool_calls=None,
            )
            fallback_resp = SimpleNamespace(choices=[SimpleNamespace(message=fallback_msg, finish_reason="stop")])

            def side_effect(*args, **kwargs):
                if "tools" in kwargs:
                    raise ToolUnsupportedError("tool_choice required is not supported by this provider")
                self.assertIn(LEGACY_JSON_CONTRACT, kwargs["messages"][0]["content"])
                return fallback_resp

            client.chat.completions.create.side_effect = side_effect
            engine = VLMEngine()
            engine.capture_screen = MagicMock(return_value=(Image.new("RGB", (64, 64), color="white"), (64, 64)))

            result = engine.reason("Click search", [])
            self.assertIsNotNone(result)
            self.assertEqual(result["parsed_action"]["tool_name"], "click")
            self.assertEqual(result["parsed_action"]["x"], 500)
            self.assertEqual(client.chat.completions.create.call_count, 2)

    def test_cloud_planner_config_and_routing(self):
        from cogniagent.gui import server_manager

        config.llm.model_type = "holo_cloud"
        config.llm.model = "holo4-35b-a3b"
        config.llm.api_key = "hai_test"
        config.llm.cloud_base_url = ""
        config.llm.use_cloud_planner = True

        cfg = server_manager._cloud_planner_config()
        self.assertIsNotNone(cfg)
        url, headers, model = cfg
        self.assertEqual(url, "https://api.hcompany.ai/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer hai_test")
        self.assertEqual(model, "holo4-35b-a3b")

        config.llm.use_cloud_planner = False
        self.assertIsNone(server_manager._cloud_planner_config())

    def test_separate_executor_and_planner_providers(self):
        from cogniagent.gui import server_manager

        current = {
            "model_path": "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf",
            "planner_model_path": "models/Spark-X2.5-4B-Q4_K_M.gguf",
            "model_type": "local",
            "planner_model_type": "local",
        }
        # Local executor + Anthropic planner
        settings, exec_key, planner_key = validate_provider_settings(
            {
                "model_type": "local",
                "model_path": "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf",
                "planner_model_type": "anthropic",
                "planner_model_path": "claude-sonnet-4-20250514",
                "planner_api_key": "sk-ant-planner",
            },
            current,
        )
        self.assertEqual(settings["model_type"], "local")
        self.assertEqual(settings["planner_model_type"], "anthropic")
        self.assertEqual(settings["planner_model_path"], "claude-sonnet-4-20250514")
        self.assertIsNone(exec_key)
        self.assertEqual(planner_key, "sk-ant-planner")

        with self.assertRaises(RequestValidationError):
            validate_provider_settings(
                {"planner_model_type": "openai", "planner_model_path": "models/local.gguf"},
                current,
            )

        # Verify runtime routing picks independent planner config even when executor is local
        config.llm.model_type = "local"
        config.llm.model = "models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf"
        config.llm.api_key = ""
        config.llm.planner_model_type = "huggingface"
        config.llm.planner_model = "Qwen/Qwen2.5-72B-Instruct"
        config.llm.planner_api_key = "hf_planner_key"
        config.llm.planner_cloud_base_url = ""
        config.llm.use_cloud_planner = False

        cfg = server_manager._cloud_planner_config()
        self.assertIsNotNone(cfg)
        url, headers, model = cfg
        self.assertEqual(url, "https://router.huggingface.co/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer hf_planner_key")
        self.assertEqual(model, "Qwen/Qwen2.5-72B-Instruct")

        # Anthropic planner config uses /v1/messages and x-api-key header
        config.llm.planner_model_type = "anthropic"
        config.llm.planner_model = "claude-sonnet-4-20250514"
        config.llm.planner_api_key = "sk-ant-key"
        ant_cfg = server_manager._cloud_planner_config()
        self.assertEqual(ant_cfg[0], "https://api.anthropic.com/v1/messages")
        self.assertEqual(ant_cfg[1]["x-api-key"], "sk-ant-key")
        self.assertEqual(ant_cfg[2], "claude-sonnet-4-20250514")

    def test_persisted_dual_provider_settings_survive_database_reload(self):
        from cogniagent.gui import server

        settings, _, _ = validate_provider_settings(
            {
                "model_type": "holo_cloud",
                "model_path": "holo4-35b-a3b",
                "cloud_base_url": "https://api.hcompany.ai/v1",
                "planner_model_type": "huggingface",
                "planner_model_path": "Qwen/Qwen2.5-72B-Instruct",
                "planner_cloud_base_url": "https://router.huggingface.co/v1",
                "api_key": "hai_runtime_only",
                "planner_api_key": "hf_runtime_only",
            },
            server.DEFAULT_SETTINGS,
        )
        raw_db = {
            "active_chat_id": "chat-1",
            "chats": [{"id": "chat-1", "title": "New chat", "chat_history": []}],
            "settings": {**settings, "api_key": "stale", "planner_api_key": "stale"},
        }
        reloaded = server._normalize_database(raw_db)
        reloaded_settings = reloaded["settings"]
        self.assertEqual(reloaded_settings["model_type"], "holo_cloud")
        self.assertEqual(reloaded_settings["model_path"], "holo4-35b-a3b")
        self.assertEqual(reloaded_settings["planner_model_type"], "huggingface")
        self.assertEqual(reloaded_settings["planner_model_path"], "Qwen/Qwen2.5-72B-Instruct")
        self.assertNotIn("api_key", reloaded_settings)
        self.assertNotIn("planner_api_key", reloaded_settings)

    def test_format_planner_http_error_surfaces_402_and_auth_hints(self):
        from cogniagent.gui import server_manager

        resp_402 = MagicMock()
        resp_402.status_code = 402
        resp_402.json.return_value = {"error": {"message": "Monthly included credits exceeded"}}
        msg_402 = server_manager._format_planner_http_error(resp_402, is_cloud=True)
        self.assertIn("HTTP 402", msg_402)
        self.assertIn("credits or paid tier required", msg_402)

        resp_401 = MagicMock()
        resp_401.status_code = 401
        resp_401.json.return_value = {}
        msg_401 = server_manager._format_planner_http_error(resp_401, is_cloud=True)
        self.assertIn("authentication failed", msg_401)

    def test_secret_store_roundtrip_and_startup_sync(self):
        import tempfile
        from cogniagent.gui import secret_store

        with tempfile.TemporaryDirectory() as tmpdir:
            vault = os.path.join(tmpdir, "keys.dat")
            with patch.dict(os.environ, {"OMNIVLA_SECRET_STORE": vault}, clear=False):
                secret_store.set_provider_key("executor", "holo_cloud", "hai_saved_secret")
                secret_store.set_provider_key("planner", "openai", "gsk_saved_secret")
                self.assertEqual(secret_store.get_provider_key("executor", "holo_cloud"), "hai_saved_secret")
                self.assertEqual(secret_store.get_provider_key("planner", "openai"), "gsk_saved_secret")
                raw_vault = open(vault, "r", encoding="utf-8").read()
                if sys.platform == "win32":
                    self.assertNotIn("hai_saved_secret", raw_vault)
                    self.assertNotIn("gsk_saved_secret", raw_vault)
                secret_store.set_provider_key("executor", "holo_cloud", "")
                self.assertEqual(secret_store.get_provider_key("executor", "holo_cloud"), "")

    def test_provider_specs_include_holo_and_huggingface(self):
        self.assertIn("huggingface", PROVIDER_SPECS)
        self.assertIn("holo_cloud", PROVIDER_SPECS)
        self.assertEqual(PROVIDER_SPECS["huggingface"]["default_base_url"], "https://router.huggingface.co/v1")
        self.assertEqual(PROVIDER_SPECS["holo_cloud"]["default_base_url"], "https://api.hcompany.ai/v1")

    def test_parse_native_tool_call_normalizes_holo_cloud_string_coordinates(self):
        from cogniagent.perception.vlm_engine import parse_native_tool_call

        msg_trailing_comma = SimpleNamespace(
            tool_calls=[
                SimpleNamespace(
                    id="call_1",
                    function=SimpleNamespace(
                        name="click",
                        arguments='{"element": "Start button", "x": "527,", "y": 975}',
                    ),
                )
            ]
        )
        parsed = parse_native_tool_call(msg_trailing_comma)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["tool_call"]["x"], 527)
        self.assertEqual(parsed["tool_call"]["y"], 975)

        msg_paired_coords = SimpleNamespace(
            tool_calls=[
                SimpleNamespace(
                    id="call_2",
                    function=SimpleNamespace(
                        name="click",
                        arguments='{"element": "Search", "x": "878, 795"}',
                    ),
                )
            ]
        )
        parsed_pair = parse_native_tool_call(msg_paired_coords)
        self.assertIsNotNone(parsed_pair)
        self.assertEqual(parsed_pair["tool_call"]["x"], 878)
        self.assertEqual(parsed_pair["tool_call"]["y"], 795)

    def test_vlm_429_rate_limit_retries_with_backoff(self):
        from PIL import Image

        class RateLimitErr(Exception):
            status_code = 429

        with patch("cogniagent.perception.vlm_engine.OpenAI") as mock_openai, patch(
            "cogniagent.perception.vlm_engine.mss.mss"
        ) as mock_mss, patch("cogniagent.execution.win32_input.get_focus_context", return_value=(0, "")):
            mock_mss.return_value.monitors = [
                {"left": 0, "top": 0, "width": 1280, "height": 720},
                {"left": 0, "top": 0, "width": 1280, "height": 720},
            ]
            config.llm.model_type = "holo_cloud"
            config.llm.model = "holo3-1-35b-a3b"
            config.llm.api_key = "hai_test"
            config.llm.cloud_base_url = ""

            client = mock_openai.return_value
            ok_msg = SimpleNamespace(
                content="",
                tool_calls=[
                    SimpleNamespace(
                        id="call_ok",
                        function=SimpleNamespace(
                            name="click",
                            arguments='{"element": "Compose", "x": 120, "y": 240}',
                        ),
                    )
                ],
            )
            ok_resp = SimpleNamespace(choices=[SimpleNamespace(message=ok_msg, finish_reason="stop")])
            client.chat.completions.create.side_effect = [RateLimitErr("429 Too Many Requests"), ok_resp]

            engine = VLMEngine()
            engine.capture_screen = MagicMock(return_value=(Image.new("RGB", (64, 64), color="white"), (64, 64)))
            sleeps = []
            engine._sleep_cancellable = lambda s: (sleeps.append(s), True)[1]

            result = engine.reason("Open Compose", [])
            self.assertIsNotNone(result)
            self.assertEqual(result["parsed_action"]["tool_name"], "click")
            self.assertEqual(client.chat.completions.create.call_count, 2)
            self.assertGreaterEqual(len(sleeps), 1)
            self.assertGreaterEqual(engine._min_cloud_interval_s, 6.0)


if __name__ == "__main__":
    unittest.main()
