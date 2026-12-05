"""Observer Pattern - Abstract Observer interface and concrete OmniVLA observers.

OmniVLA Mapping:
    - StateMonitor    -> mirrors OmniVLA's UI state / control-plane monitor
    - ExecutionLogger -> mirrors OmniVLA's telemetry & audit logger
    - TaskMonitor     -> mirrors OmniVLA's operator task progress tracker
"""

from abc import ABC, abstractmethod
from typing import List

from observer.events import AutomationEvent


class Observer(ABC):
    """Abstract Observer interface implemented by all event subscribers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable observer name."""

    @abstractmethod
    def update(self, event: AutomationEvent) -> None:
        """Receive and react to an AutomationEvent from EventPublisher."""


class StateMonitor(Observer):
    """Concrete Observer: tracks UI screen transitions and verification results."""

    def __init__(self) -> None:
        self.observed_transitions: List[str] = []

    @property
    def name(self) -> str:
        return "StateMonitor"

    def update(self, event: AutomationEvent) -> None:
        if event.event_type == "SCREEN_CHANGED":
            before = event.payload.get("before", "UNKNOWN")
            after = event.payload.get("after", "UNKNOWN")
            transition = f"{before} -> {after}"
            self.observed_transitions.append(transition)
            print(
                f"[OBSERVER] StateMonitor received event ({event.event_type}): "
                f"UI transitioned [{transition}]"
            )
        else:
            print(
                f"[OBSERVER] StateMonitor received event ({event.event_type}): "
                f"{event.message}"
            )


class ExecutionLogger(Observer):
    """Concrete Observer: records timestamped execution logs for auditing."""

    def __init__(self) -> None:
        self.logs: List[str] = []

    @property
    def name(self) -> str:
        return "ExecutionLogger"

    def update(self, event: AutomationEvent) -> None:
        log_entry = f"[{event.timestamp}] {event.event_type}: {event.message}"
        self.logs.append(log_entry)
        print(
            f"[OBSERVER] ExecutionLogger received event ({event.event_type}): "
            f"logged '{event.message}'"
        )


class TaskMonitor(Observer):
    """Concrete Observer: tracks high-level task lifecycle status for the user."""

    def __init__(self) -> None:
        self.completed_tasks: List[str] = []

    @property
    def name(self) -> str:
        return "TaskMonitor"

    def update(self, event: AutomationEvent) -> None:
        if event.event_type == "TASK_COMPLETED":
            task_name = event.payload.get("task", "unknown")
            self.completed_tasks.append(task_name)
            print(
                f"[OBSERVER] TaskMonitor received event ({event.event_type}): "
                f"marked task '{task_name}' as DONE"
            )
        else:
            print(
                f"[OBSERVER] TaskMonitor received event ({event.event_type}): "
                f"{event.message}"
            )
