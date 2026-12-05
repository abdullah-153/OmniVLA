"""Mock StateVerifier subsystem.

Simulates OmniVLA's visual pixel verifier (`cogniagent/perception/verification.py`),
comparing the screen state before and after an action to confirm UI progress.
"""

from typing import Dict


class StateVerifier:
    """Tracks mock desktop screen state and verifies visual transitions."""

    def __init__(self, initial_screen: str = "LOGIN_PAGE") -> None:
        self._current_screen = initial_screen

    @property
    def current_screen(self) -> str:
        return self._current_screen

    def verify_screen_change(self, expected_next_screen: str) -> Dict[str, object]:
        before = self._current_screen
        after = expected_next_screen
        self._current_screen = after
        changed = before != after

        if changed:
            print(
                f"[VERIFIER] Screen changed successfully: {before} -> {after}"
            )
        else:
            print(f"[VERIFIER] Stagnation detected: screen remained on {after}")

        return {
            "before": before,
            "after": after,
            "changed": changed,
        }
