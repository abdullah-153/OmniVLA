"""Observer Pattern - Subject (EventPublisher).

Maintains a list of registered Observer instances and notifies all of them
whenever an OmniVLA automation event occurs. The publisher has zero knowledge
of concrete observer classes, keeping event emission completely decoupled.
"""

from typing import List

from observer.events import AutomationEvent
from observer.observers import Observer


class EventPublisher:
    """Subject in the Observer Pattern that broadcasts AutomationEvents."""

    def __init__(self) -> None:
        self._observers: List[Observer] = []

    def register(self, observer: Observer) -> None:
        """Subscribe an observer to receive future automation events."""
        if observer not in self._observers:
            self._observers.append(observer)
            print(f"[OBSERVER] Registered observer: {observer.name}")

    def unregister(self, observer: Observer) -> None:
        """Unsubscribe an observer so it stops receiving future events."""
        if observer in self._observers:
            self._observers.remove(observer)
            print(f"[OBSERVER] Unregistered observer: {observer.name}")

    def notify(self, event: AutomationEvent) -> None:
        """Broadcast an event to all currently registered observers."""
        for observer in list(self._observers):
            observer.update(event)
