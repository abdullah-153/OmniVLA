"""Executable Prototype Demonstrating Observer, Adapter, and Facade in OmniVLA.

Run with:
    python main.py
"""

from adapter_pattern import (
    AnthropicAdapter,
    MockAnthropicClient,
    MockOpenAIClient,
    OpenAIAdapter,
    VLMEngine,
)
from facade_pattern import KnowledgeFacade
from observer_pattern import Agent, LoggerObserver, UIObserver


def demo_facade() -> str:
    print("=" * 60)
    print("1. FACADE PATTERN — KnowledgeFacade.prepare_task_prompt()")
    print("=" * 60)

    facade = KnowledgeFacade()
    enriched_prompt = facade.prepare_task_prompt("Open browser and login to portal")

    print("\n[Result] Enriched Prompt Built by KnowledgeFacade:")
    print("-" * 60)
    print(enriched_prompt)
    print("-" * 60)
    return enriched_prompt


def demo_adapter(prompt: str) -> None:
    print("\n" + "=" * 60)
    print("2. ADAPTER PATTERN — OpenAIAdapter & AnthropicAdapter -> VLMEngine")
    print("=" * 60)

    # First run VLMEngine with OpenAIAdapter
    openai_adapter = OpenAIAdapter(MockOpenAIClient())
    vlm_engine = VLMEngine(provider=openai_adapter)
    action_1 = vlm_engine.ground_task("Click Login button")
    print(f"[VLMEngine] Output (OpenAIAdapter): {action_1}")

    # Swap to AnthropicAdapter without changing VLMEngine
    anthropic_adapter = AnthropicAdapter(MockAnthropicClient())
    vlm_engine.set_provider(anthropic_adapter)
    action_2 = vlm_engine.ground_task("Click Login button")
    print(f"[VLMEngine] Output (AnthropicAdapter): {action_2}")


def demo_observer() -> None:
    print("\n" + "=" * 60)
    print("3. OBSERVER PATTERN — Agent notifying UIObserver & LoggerObserver")
    print("=" * 60)

    agent = Agent()
    ui_observer = UIObserver()
    logger_observer = LoggerObserver()

    agent.attach(ui_observer)
    agent.attach(logger_observer)

    # Event 1: both UI and Logger receive notifications
    agent.execute_step("CLICK(500, 300) on Login button")

    # Detach LoggerObserver dynamically
    print()
    agent.detach(logger_observer)

    # Event 2: only UIObserver receives notifications
    agent.execute_step("VERIFY transition LOGIN_PAGE -> USER_DASHBOARD")

    print("\n[Summary]")
    print(f"  UIObserver received     : {len(ui_observer.displayed_events)} events")
    print(f"  LoggerObserver recorded : {len(logger_observer.log_entries)} events (detached before step 2)")


def main() -> None:
    print("=== OmniVLA Design Patterns Prototype ===\n")
    prompt = demo_facade()
    demo_adapter(prompt)
    demo_observer()
    print("\n=== All 3 Patterns Executed Successfully ===")


if __name__ == "__main__":
    main()
