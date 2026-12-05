"""Event data structure published by OmniVLA's EventPublisher."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict


@dataclass
class AutomationEvent:
    """Represents an observable runtime event in the OmniVLA workflow."""

    event_type: str  # e.g., TASK_STARTED, ACTION_EXECUTED, SCREEN_CHANGED, TASK_COMPLETED
    message: str
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(
        default_factory=lambda: datetime.now().strftime("%H:%M:%S")
    )
