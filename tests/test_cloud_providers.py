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
        )

    def tearDown(self):
        (
            config.llm.model_type,
            config.llm.model,
            config.llm.api_key,
            config.llm.cloud_base_url,
            config.llm.use_cloud_planner,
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


if __name__ == "__main__":
    unittest.main()
