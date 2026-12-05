"""OmniVLA Executable Design Patterns Demo.

Demonstrates EXACTLY three GoF design patterns working together:
  1. Observer Pattern -> EventPublisher + StateMonitor, ExecutionLogger, TaskMonitor
  2. Adapter Pattern  -> VisionAdapter translating VisionAnalyzer to UIElementProvider
  3. Facade Pattern   -> OmniVLAFacade unifying 5 subsystems behind execute_task()

Runs 100% locally using only the Python standard library (zero GPU, zero ML models).

Run with:
    python main.py
"""

from adapter import HoloVisionAdapter, QwenVisionAdapter
from components import HoloVisionAnalyzer, QwenVisionAnalyzer
from facade import OmniVLAFacade
from observer import ExecutionLogger, StateMonitor, TaskMonitor


def main() -> None:
    print("=== OmniVLA Design Patterns Demo ===")

    # 1. Create the Facade using Vision Model 1 (Holo 3.1 4B via HoloVisionAdapter)
    omni_vla = OmniVLAFacade(
        initial_screen="LOGIN_PAGE",
        vision_provider=HoloVisionAdapter(HoloVisionAnalyzer()),
    )

    # 2. Create and register concrete Observers
    state_monitor = StateMonitor()
    execution_logger = ExecutionLogger()
    task_monitor = TaskMonitor()

    print("\n--- Registering Observers ---")
    omni_vla.register_observer(state_monitor)
    omni_vla.register_observer(execution_logger)
    omni_vla.register_observer(task_monitor)

    # 3. Execute Task 1 through the Facade (uses HoloVisionAdapter)
    task_1 = "Click the Login button"
    print(f"\nUser Task 1 (Vision Model: {omni_vla.vision_provider.model_name}): {task_1}")
    omni_vla.execute_task(task_1)

    # 4. Swap to a different vision model format (Qwen-VL bounding boxes) via Adapter
    #    AND unregister ExecutionLogger to demonstrate Observer unsubscription
    print("\n--- Switching Vision Model (Adapter) & Unregistering ExecutionLogger (Observer) ---")
    omni_vla.set_vision_provider(QwenVisionAdapter(QwenVisionAnalyzer()))
    omni_vla.unregister_observer(execution_logger)

    # 5. Execute Task 2: same Facade, different vision model format, 2 active observers
    task_2 = "Click the Export Report button"
    print(f"\nUser Task 2 (Vision Model: {omni_vla.vision_provider.model_name}): {task_2}")
    omni_vla.execute_task(task_2)

    # 6. Print Observer state summary to prove real execution
    print("\n=== Post-Run Observer Summary ===")
    print(f"StateMonitor recorded transitions : {state_monitor.observed_transitions}")
    print(f"TaskMonitor completed tasks       : {task_monitor.completed_tasks}")
    print(
        f"ExecutionLogger total log entries : {len(execution_logger.logs)} "
        "(only Task 1 events; unregistered before Task 2)"
    )


if __name__ == "__main__":
    main()
