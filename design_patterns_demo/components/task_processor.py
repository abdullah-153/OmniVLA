"""Mock TaskProcessor subsystem.

Simulates OmniVLA's high-level intent parsing (`cogniagent/reasoning/action_reasoner.py`),
converting a natural-language user task into structured intent metadata without any LLM.
"""

from typing import Dict


class TaskProcessor:
    """Parses raw user instructions into a structured task intent."""

    def process(self, user_task: str) -> Dict[str, str]:
        print(f"[TASK PROCESSOR] Processing user task: '{user_task}'")
        lowered = user_task.lower()

        if "login" in lowered or "sign in" in lowered:
            return {
                "raw_task": user_task,
                "intent": "login",
                "target_hint": "Login Button",
                "action_verb": "click",
            }
        if "export" in lowered or "report" in lowered:
            return {
                "raw_task": user_task,
                "intent": "export_report",
                "target_hint": "Export Report Button",
                "action_verb": "click",
            }
        if any(k in lowered for k in ("notepad", "note", "type", "write", "text")):
            return {
                "raw_task": user_task,
                "intent": "notepad_type",
                "target_hint": "Notepad Editor Canvas",
                "action_verb": "type",
            }
        if "browser" in lowered or "search" in lowered or "chrome" in lowered:
            return {
                "raw_task": user_task,
                "intent": "browser_search",
                "target_hint": "Browser Address Bar",
                "action_verb": "click",
            }
        return {
            "raw_task": user_task,
            "intent": "generic_click",
            "target_hint": "Submit Button",
            "action_verb": "click",
        }
