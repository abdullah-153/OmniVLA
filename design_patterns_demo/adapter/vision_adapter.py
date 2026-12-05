"""Adapter Pattern - Unified UIElementProvider interface for multiple vision models.

Problem Solved in OmniVLA:
    Different vision models return detections in completely different formats:
      - HoloVisionAnalyzer.analyze()   -> {"detected_element": ..., "position": [x, y], ...}
      - QwenVisionAnalyzer.detect_ui() -> {"label": ..., "bbox": {"x1": ..., "y1": ..., "x2": ..., "y2": ...}, ...}

    OmniVLAFacade only depends on the single Target interface `UIElementProvider`:
        get_ui_element(target_hint) -> {"element": str, "coordinates": (int, int)}

    Each model has its own Adapter (`HoloVisionAdapter`, `QwenVisionAdapter`)
    that translates its incompatible format into the standardized output.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Tuple

from components.vision_analyzer import (
    AnthropicVisionAnalyzer,
    HoloVisionAnalyzer,
    OpenAIVisionAnalyzer,
    QwenVisionAnalyzer,
)


class UIElementProvider(ABC):
    """Target interface expected by OmniVLAFacade regardless of vision model."""

    model_name: str = "Unknown Vision Model"

    @abstractmethod
    def get_ui_element(self, target_hint: str) -> Dict[str, Any]:
        """Return standardized format: {"element": str, "coordinates": (int, int)}."""


class HoloVisionAdapter(UIElementProvider):
    """Adapter 1: wraps HoloVisionAnalyzer (`analyze` + list `position`)."""

    model_name = "Holo 3.1 4B"

    def __init__(self, vision_analyzer: HoloVisionAnalyzer) -> None:
        self._vision_analyzer = vision_analyzer
        self.last_raw_output: Dict[str, Any] = {}
        self.last_adapted_output: Dict[str, Any] = {}

    def get_ui_element(self, target_hint: str) -> Dict[str, Any]:
        raw_output = self._vision_analyzer.analyze(target_hint)
        self.last_raw_output = dict(raw_output)

        print(
            f"[ADAPTER:Holo] Converting raw Holo output {raw_output} "
            f"to orchestrator format"
        )
        pos = raw_output["position"]
        coordinates: Tuple[int, int] = (int(pos[0]), int(pos[1]))

        adapted_output: Dict[str, Any] = {
            "element": raw_output["detected_element"],
            "coordinates": coordinates,
        }
        self.last_adapted_output = dict(adapted_output)
        return adapted_output


class QwenVisionAdapter(UIElementProvider):
    """Adapter 2: wraps QwenVisionAnalyzer (`detect_ui` + `bbox` corners)."""

    model_name = "Qwen-VL (BBox)"

    def __init__(self, vision_analyzer: QwenVisionAnalyzer) -> None:
        self._vision_analyzer = vision_analyzer
        self.last_raw_output: Dict[str, Any] = {}
        self.last_adapted_output: Dict[str, Any] = {}

    def get_ui_element(self, target_hint: str) -> Dict[str, Any]:
        raw_output = self._vision_analyzer.detect_ui(target_hint)
        self.last_raw_output = dict(raw_output)

        print(
            f"[ADAPTER:Qwen] Converting raw Qwen bbox output {raw_output} "
            f"to center-point orchestrator format"
        )
        bbox = raw_output["bbox"]
        center_x = (int(bbox["x1"]) + int(bbox["x2"])) // 2
        center_y = (int(bbox["y1"]) + int(bbox["y2"])) // 2

        adapted_output: Dict[str, Any] = {
            "element": raw_output["label"],
            "coordinates": (center_x, center_y),
        }
        self.last_adapted_output = dict(adapted_output)
        return adapted_output


class OpenAIVisionAdapter(UIElementProvider):
    """Adapter 3: wraps OpenAIVisionAnalyzer (`create_chat_completion`)."""

    model_name = "GPT-4o (OpenAI)"

    def __init__(self, client: OpenAIVisionAnalyzer) -> None:
        self._client = client
        self.last_raw_output: Dict[str, Any] = {}
        self.last_adapted_output: Dict[str, Any] = {}

    def get_ui_element(self, target_hint: str) -> Dict[str, Any]:
        raw_output = self._client.create_chat_completion(
            model="gpt-4o-mock", prompt=target_hint
        )
        self.last_raw_output = dict(raw_output)
        print(
            f"[ADAPTER:OpenAI] Converting raw GPT-4o response {raw_output} "
            f"to orchestrator format"
        )
        parsed = raw_output["choices"][0]["message"]["parsed"]
        adapted_output: Dict[str, Any] = {
            "element": parsed["name"],
            "coordinates": (int(parsed["x"]), int(parsed["y"])),
        }
        self.last_adapted_output = dict(adapted_output)
        return adapted_output


class AnthropicVisionAdapter(UIElementProvider):
    """Adapter 4: wraps AnthropicVisionAnalyzer (`messages_create`)."""

    model_name = "Claude 3.5 (Anthropic)"

    def __init__(self, client: AnthropicVisionAnalyzer) -> None:
        self._client = client
        self.last_raw_output: Dict[str, Any] = {}
        self.last_adapted_output: Dict[str, Any] = {}

    def get_ui_element(self, target_hint: str) -> Dict[str, Any]:
        raw_output = self._client.messages_create(
            model_name="claude-3.5-mock", user_text=target_hint
        )
        self.last_raw_output = dict(raw_output)
        print(
            f"[ADAPTER:Anthropic] Converting raw Claude tool_use response {raw_output} "
            f"to orchestrator format"
        )
        tool_input = raw_output["content"][0]["input"]
        point = tool_input["point"]
        adapted_output: Dict[str, Any] = {
            "element": tool_input["target"],
            "coordinates": (int(point["col"]), int(point["row"])),
        }
        self.last_adapted_output = dict(adapted_output)
        return adapted_output


# Backwards-compatible alias
VisionAdapter = HoloVisionAdapter
