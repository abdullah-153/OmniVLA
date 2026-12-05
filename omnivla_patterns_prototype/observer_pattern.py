"""Observer Pattern for OmniVLA.

Demonstrates an `Agent` (Subject) notifying multiple decoupled observers
(`UIObserver` and `LoggerObserver`) whenever automation events occur,
including attaching, notifying, and detaching observers at runtime.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List


class Observer(ABC):
    """Abstract Observer interface."""

    @abstractmethod
    def update(self, event_type: str, message: str) -> None:
        """React to an event emitted by the Agent."""


class UIObserver(Observer):
    """Concrete Observer representing OmniVLA's Operator UI / Overlay."""

    def __init__(self) -> None:
        self.displayed_events: List[str] = []

    def update(self, event_type: str, message: str) -> None:
        entry = f"[{event_type}] {message}"
        self.displayed_events.append(entry)
        print(f"  [UI Observer] Updated screen status -> {entry}")


class LoggerObserver(Observer):
    """Concrete Observer representing OmniVLA's Telemetry / Audit Logger."""

    def __init__(self) -> None:
        self.log_entries: List[str] = []

    def update(self, event_type: str, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] {event_type}: {message}"
        self.log_entries.append(entry)
        print(f"  [Logger Observer] Recorded log -> {entry}")


class Agent:
    """Subject in the Observer Pattern that emits OmniVLA runtime events."""

    def __init__(self) -> None:
        self._observers: List[Observer] = []

    def attach(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)
            print(f"[Agent] Attached observer: {observer.__class__.__name__}")

    def detach(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)
            print(f"[Agent] Detached observer: {observer.__class__.__name__}")

    def notify(self, event_type: str, message: str) -> None:
        for observer in list(self._observers):
            observer.update(event_type, message)

    def execute_step(self, step_description: str) -> None:
        """Simulate executing a UI step and notifying all subscribers."""
        print(f"\n[Agent] Performing: {step_description}")
        self.notify("ACTION_EXECUTED", step_description)
        self.notify("SCREEN_VERIFIED", f"Verified UI change after '{step_description}'")
