"""Mock UIActionExecutor subsystem.

Simulates OmniVLA's native Win32 input layer (`cogniagent/execution/win32_input.py`)
safely in the terminal without moving the real cursor or sending OS keystrokes.
"""

from typing import Tuple


class UIActionExecutor:
    """Executes simulated UI clicks on grounded screen coordinates."""

    def execute_click(self, element_name: str, coordinates: Tuple[int, int]) -> bool:
        x, y = coordinates
        print(
            f"[EXECUTOR] Executing click on '{element_name}' at ({x}, {y})"
        )
        return True
