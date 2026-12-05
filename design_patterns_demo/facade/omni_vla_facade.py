"""Facade Pattern - Unified interface coordinating OmniVLA subsystems.

OmniVLA Mapping:
    Maps to the high-level orchestration boundary (`cogniagent/agent.py` &
    `cogniagent/gui/control_plane.py`). Instead of forcing the UI or user to
    manually coordinate 5+ complex subsystems (TaskProcessor, SkillRetriever,
    VisionAnalyzer via VisionAdapter, UIActionExecutor, StateVerifier, and
    EventPublisher), `OmniVLAFacade` exposes one clean method:

        omni_vla.execute_task("Click the Login button")

Note on Adapter Integration:
    Notice that `OmniVLAFacade` ONLY interacts with `UIElementProvider`
    (`self._vision_provider.get_ui_element(...)`) and has zero knowledge of
    `VisionAnalyzer.analyze()` or its raw dictionary format.
"""

from typing import Optional

from adapter import UIElementProvider, VisionAdapter
from components import (
    SkillRetriever,
    StateVerifier,
    TaskProcessor,
    UIActionExecutor,
    VisionAnalyzer,
)
from observer import AutomationEvent, EventPublisher, Observer


class OmniVLAFacade:
    """Facade providing a single, simple API over OmniVLA's subsystems."""

    def __init__(
        self,
        initial_screen: str = "LOGIN_PAGE",
        vision_provider: Optional[UIElementProvider] = None,
    ) -> None:
        # Subsystems coordinated internally by the Facade
        self._task_processor = TaskProcessor()
        self._skill_retriever = SkillRetriever()
        self._action_executor = UIActionExecutor()
        self._state_verifier = StateVerifier(initial_screen=initial_screen)

        # Adapter Pattern: wrap raw VisionAnalyzer behind UIElementProvider
        if vision_provider is not None:
            self._vision_provider: UIElementProvider = vision_provider
        else:
            raw_vision = VisionAnalyzer()
            self._vision_provider = VisionAdapter(raw_vision)

        # Observer Pattern: subject that notifies registered monitors/loggers
        self._event_publisher = EventPublisher()

    @property
    def current_screen(self) -> str:
        """Read-only view of the mock desktop screen state."""
        return self._state_verifier.current_screen

    @property
    def vision_provider(self) -> UIElementProvider:
        """Read-only access to the adapted UIElementProvider."""
        return self._vision_provider

    def set_vision_provider(self, provider: UIElementProvider) -> None:
        """Swap the adapted vision model without changing Facade logic."""
        self._vision_provider = provider
        print(f"[FACADE] Switched vision provider to: {provider.model_name}")

    def reset_screen(self, screen_name: str = "LOGIN_PAGE") -> None:
        """Reset the simulated desktop screen back to an initial state."""
        self._state_verifier = StateVerifier(initial_screen=screen_name)

    def register_observer(self, observer: Observer) -> None:
        """Attach an observer to receive automation lifecycle events."""
        self._event_publisher.register(observer)

    def unregister_observer(self, observer: Observer) -> None:
        """Detach an observer from receiving future automation events."""
        self._event_publisher.unregister(observer)

    def execute_task(self, user_task: str) -> bool:
        """Run a full simulated OmniVLA UI automation workflow in one call."""
        print("\n[FACADE] Starting automation workflow")

        # 1. Task Processing
        parsed_task = self._task_processor.process(user_task)

        # 2. Skill Retrieval (mock demonstration-compiled skill)
        skill = self._skill_retriever.retrieve(parsed_task["intent"])

        # 3. Vision Analysis via Adapter (Facade only knows UIElementProvider)
        ui_element = self._vision_provider.get_ui_element(skill["expected_target"])
        element_name = ui_element["element"]
        coordinates = ui_element["coordinates"]
        print(f"[VISION] Detected '{element_name}' at {coordinates}")

        # 4. UI Action Execution (mock Win32 click)
        executed = self._action_executor.execute_click(element_name, coordinates)
        self._event_publisher.notify(
            AutomationEvent(
                event_type="ACTION_EXECUTED",
                message=f"Clicked '{element_name}' at {coordinates}",
                payload={"element": element_name, "coordinates": coordinates},
            )
        )

        # 5. State Verification
        verification = self._state_verifier.verify_screen_change(
            expected_next_screen=skill["expected_next_screen"]
        )
        if verification["changed"]:
            self._event_publisher.notify(
                AutomationEvent(
                    event_type="SCREEN_CHANGED",
                    message=(
                        f"Screen transitioned {verification['before']} "
                        f"-> {verification['after']}"
                    ),
                    payload=verification,
                )
            )

        # 6. Final completion notification
        success = bool(executed and verification["changed"])
        if success:
            self._event_publisher.notify(
                AutomationEvent(
                    event_type="TASK_COMPLETED",
                    message=f"Completed task: '{user_task}'",
                    payload={"task": user_task, "skill": skill["skill_id"]},
                )
            )
            print("[FACADE] Automation completed successfully")
        else:
            print("[FACADE] Automation failed during verification")

        return success
