"""Mock SkillRetriever subsystem.

Simulates OmniVLA's skill-based retrieval (`cogniagent/skills/skill_registry.py`),
fetching a demonstration-compiled procedural skill matching the parsed intent.
"""

from typing import Dict


class SkillRetriever:
    """Retrieves mock demonstration-based UI skills from an in-memory catalog."""

    _SKILLS: Dict[str, Dict[str, str]] = {
        "login": {
            "skill_id": "skill_portal_login",
            "skill_name": "Portal Login Skill",
            "expected_target": "Login Button",
            "expected_next_screen": "USER_DASHBOARD",
        },
        "export_report": {
            "skill_id": "skill_export_report",
            "skill_name": "Export Analytics Report Skill",
            "expected_target": "Export Report Button",
            "expected_next_screen": "EXPORT_CONFIRMATION_DIALOG",
        },
        "notepad_type": {
            "skill_id": "skill_notepad_compose",
            "skill_name": "Notepad Text Entry Skill",
            "expected_target": "Notepad Editor Canvas",
            "expected_next_screen": "NOTEPAD_DOCUMENT_UPDATED",
        },
        "browser_search": {
            "skill_id": "skill_browser_search",
            "skill_name": "Browser Search Skill",
            "expected_target": "Browser Address Bar",
            "expected_next_screen": "SEARCH_RESULTS_PAGE",
        },
        "generic_click": {
            "skill_id": "skill_generic_ui_click",
            "skill_name": "Generic UI Click Skill",
            "expected_target": "Submit Button",
            "expected_next_screen": "NEXT_SCREEN",
        },
    }

    def retrieve(self, intent: str) -> Dict[str, str]:
        skill = self._SKILLS.get(intent, self._SKILLS["generic_click"])
        print(
            f"[SKILL RETRIEVER] Retrieved '{skill['skill_name']}' "
            f"(id={skill['skill_id']})"
        )
        return skill
