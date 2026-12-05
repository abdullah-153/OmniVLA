"""Facade Pattern for OmniVLA.

Demonstrates `KnowledgeFacade` coordinating three separate OmniVLA memory and
knowledge subsystems (`UserProfile`, `SkillRegistry`, and `EpisodicMemory`)
through a single simplified method: `prepare_task_prompt()`.
"""

from typing import Dict, List


# ── Independent Subsystems ───────────────────────────────────────────────

class UserProfile:
    """Stores user preferences and environment settings."""

    def get_preferences(self) -> Dict[str, str]:
        print("  [UserProfile] Loaded user preferences")
        return {
            "preferred_browser": "Microsoft Edge",
            "safety_mode": "Review before high-risk clicks",
        }


class SkillRegistry:
    """Retrieves demonstration-compiled procedural skills for a task."""

    def find_skill(self, task: str) -> str:
        print(f"  [SkillRegistry] Searching procedural skills for: '{task}'")
        if "login" in task.lower():
            return "Portal Login Skill (Focus Address Bar -> Enter URL -> Click Login)"
        return "Generic Desktop Click Skill (Capture -> Ground -> Click -> Verify)"


class EpisodicMemory:
    """Recalls relevant past verified task episodes."""

    def recall_recent(self, task: str) -> List[str]:
        print(f"  [EpisodicMemory] Recalling past episodes related to: '{task}'")
        return [
            "Previous run succeeded: LOGIN_PAGE -> USER_DASHBOARD (0 errors)",
        ]


# ── Facade ───────────────────────────────────────────────────────────────

class KnowledgeFacade:
    """Unified interface hiding UserProfile, SkillRegistry, and EpisodicMemory."""

    def __init__(self) -> None:
        self._user_profile = UserProfile()
        self._skill_registry = SkillRegistry()
        self._episodic_memory = EpisodicMemory()

    def prepare_task_prompt(self, user_task: str) -> str:
        """Coordinate all three subsystems and return one enriched task prompt."""
        print(f"[KnowledgeFacade] Preparing prompt for task: '{user_task}'")

        prefs = self._user_profile.get_preferences()
        skill = self._skill_registry.find_skill(user_task)
        episodes = self._episodic_memory.recall_recent(user_task)

        prompt = (
            f"Task: {user_task}\n"
            f"User Preferences: browser={prefs['preferred_browser']}, "
            f"safety='{prefs['safety_mode']}'\n"
            f"Matched Skill: {skill}\n"
            f"Relevant History: {'; '.join(episodes)}"
        )
        return prompt
