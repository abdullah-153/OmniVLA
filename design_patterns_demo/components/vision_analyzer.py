"""Mock Vision Backends (Adaptees for the Adapter Pattern).

Demonstrates two distinct vision models with genuinely incompatible methods
and output formats:
  1. HoloVisionAnalyzer (alias: VisionAnalyzer)
     - Method: `analyze(target_hint)`
     - Format: `{"detected_element": ..., "position": [x, y], "confidence": ...}`

  2. QwenVisionAnalyzer
     - Method: `detect_ui(query)`
     - Format: `{"label": ..., "bbox": {"x1": ..., "y1": ..., "x2": ..., "y2": ...}, "score": ...}`

Neither matches OmniVLAFacade's expected `UIElementProvider.get_ui_element()`
format, which is why each model gets its own Adapter.
"""

from typing import Any, Dict


class HoloVisionAnalyzer:
    """Adaptee 1: Local Holo 3.1 4B VLM returning center-point [x, y] lists."""

    _MOCK_DETECTIONS: Dict[str, Dict[str, Any]] = {
        "Login Button": {
            "detected_element": "Login Button",
            "position": [500, 300],
            "confidence": 0.96,
        },
        "Export Report Button": {
            "detected_element": "Export Report Button",
            "position": [820, 145],
            "confidence": 0.94,
        },
        "Notepad Editor Canvas": {
            "detected_element": "Notepad Editor Canvas",
            "position": [610, 340],
            "confidence": 0.98,
        },
        "Browser Address Bar": {
            "detected_element": "Browser Address Bar",
            "position": [440, 64],
            "confidence": 0.97,
        },
        "Submit Button": {
            "detected_element": "Submit Button",
            "position": [640, 480],
            "confidence": 0.92,
        },
    }

    def analyze(self, target_hint: str) -> Dict[str, Any]:
        detection = self._MOCK_DETECTIONS.get(
            target_hint,
            {
                "detected_element": target_hint,
                "position": [320, 240],
                "confidence": 0.90,
            },
        )
        return dict(detection)


class QwenVisionAnalyzer:
    """Adaptee 2: Alternative VLM returning bounding boxes {x1, y1, x2, y2}."""

    _MOCK_BOXES: Dict[str, Dict[str, Any]] = {
        "Login Button": {
            "label": "Login Button",
            "bbox": {"x1": 450, "y1": 280, "x2": 550, "y2": 320},
            "score": 0.95,
        },
        "Export Report Button": {
            "label": "Export Report Button",
            "bbox": {"x1": 770, "y1": 130, "x2": 870, "y2": 160},
            "score": 0.93,
        },
        "Notepad Editor Canvas": {
            "label": "Notepad Editor Canvas",
            "bbox": {"x1": 420, "y1": 220, "x2": 800, "y2": 460},
            "score": 0.97,
        },
        "Browser Address Bar": {
            "label": "Browser Address Bar",
            "bbox": {"x1": 240, "y1": 50, "x2": 640, "y2": 78},
            "score": 0.96,
        },
        "Submit Button": {
            "label": "Submit Button",
            "bbox": {"x1": 590, "y1": 460, "x2": 690, "y2": 500},
            "score": 0.91,
        },
    }

    def detect_ui(self, query: str) -> Dict[str, Any]:
        detection = self._MOCK_BOXES.get(
            query,
            {
                "label": query,
                "bbox": {"x1": 280, "y1": 220, "x2": 360, "y2": 260},
                "score": 0.89,
            },
        )
        return {
            "label": detection["label"],
            "bbox": dict(detection["bbox"]),
            "score": detection["score"],
        }


class OpenAIVisionAnalyzer:
    """Adaptee 3: Mock OpenAI GPT-4o client returning nested `choices[0].message.parsed`."""

    _MOCK_TARGETS: Dict[str, Dict[str, Any]] = {
        "Login Button": {"name": "Login Button", "x": 500, "y": 300},
        "Export Report Button": {"name": "Export Report Button", "x": 820, "y": 145},
        "Notepad Editor Canvas": {"name": "Notepad Editor Canvas", "x": 610, "y": 340},
        "Browser Address Bar": {"name": "Browser Address Bar", "x": 440, "y": 64},
        "Submit Button": {"name": "Submit Button", "x": 640, "y": 480},
    }

    def create_chat_completion(self, model: str, prompt: str) -> Dict[str, Any]:
        parsed = self._MOCK_TARGETS.get(prompt, {"name": prompt, "x": 320, "y": 240})
        return {
            "id": "mock-openai-vision",
            "model": model,
            "choices": [{"message": {"role": "assistant", "parsed": dict(parsed)}}],
        }


class AnthropicVisionAnalyzer:
    """Adaptee 4: Mock Anthropic Claude client returning `content[0].input`."""

    _MOCK_TARGETS: Dict[str, Dict[str, Any]] = {
        "Login Button": {"target": "Login Button", "point": {"col": 500, "row": 300}},
        "Export Report Button": {"target": "Export Report Button", "point": {"col": 820, "row": 145}},
        "Notepad Editor Canvas": {"target": "Notepad Editor Canvas", "point": {"col": 610, "row": 340}},
        "Browser Address Bar": {"target": "Browser Address Bar", "point": {"col": 440, "row": 64}},
        "Submit Button": {"target": "Submit Button", "point": {"col": 640, "row": 480}},
    }

    def messages_create(self, model_name: str, user_text: str) -> Dict[str, Any]:
        payload = self._MOCK_TARGETS.get(
            user_text, {"target": user_text, "point": {"col": 320, "row": 240}}
        )
        return {
            "id": "mock-anthropic-vision",
            "model": model_name,
            "content": [{"type": "tool_use", "input": dict(payload)}],
        }


# Backwards-compatible alias
VisionAnalyzer = HoloVisionAnalyzer
