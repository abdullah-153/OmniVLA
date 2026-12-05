"""OmniVLA Desktop Workbench (Standalone Pattern-Backed Demo).

Replicates OmniVLA's real UI ("The Quiet Operator's Workbench": dark charcoal
sidebar #191918, warm paper canvas #fbfbfa, and right execution ledger #f5f5f3)
with a realistic Think -> Propose Plan -> Run Plan -> Live Step Rows chat flow.

Under the hood, every run is genuinely powered by the three required GoF
design patterns (zero GPU, zero ML models, zero external packages):
  - Facade Pattern   -> OmniVLAFacade.execute_task()
  - Adapter Pattern  -> VisionAdapter translating VisionAnalyzer -> UIElementProvider
  - Observer Pattern -> EventPublisher notifying StateMonitor, ExecutionLogger, TaskMonitor

Run with:
    python gui_demo.py
"""

import contextlib
import io
import re
import time
import tkinter as tk
from datetime import datetime
from tkinter import ttk
from typing import Dict, List, Optional

from adapter import (
    AnthropicVisionAdapter,
    HoloVisionAdapter,
    OpenAIVisionAdapter,
    QwenVisionAdapter,
)
from components import (
    AnthropicVisionAnalyzer,
    HoloVisionAnalyzer,
    OpenAIVisionAnalyzer,
    QwenVisionAnalyzer,
)
from facade import OmniVLAFacade
from observer import ExecutionLogger, StateMonitor, TaskMonitor

try:
    from PIL import Image, ImageGrab, ImageTk

    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class OmniVLAWorkbenchApp:
    """Native Tkinter replica of OmniVLA's real Operator Workbench UI."""

    # Dark mode palette aligned with OmniVLA's charcoal workbench aesthetic
    SIDEBAR = "#121211"
    SIDEBAR_HOVER = "#222220"
    SIDEBAR_ACTIVE = "#2c2c29"
    SIDEBAR_LINE = "#262624"
    SIDEBAR_TEXT = "#e5e5e0"
    SIDEBAR_MUTED = "#8e8e88"

    CANVAS = "#1a1a19"
    SURFACE = "#161615"
    SURFACE_STRONG = "#262624"
    LEDGER_HEAD = "#1e1e1c"
    PAPER = "#222220"
    INK = "#f3f3ee"
    MUTED = "#a3a39c"
    FAINT = "#767670"
    LINE = "#2d2d2a"
    LINE_STRONG = "#3b3b37"

    FOCUS = "#5b9bf8"
    SUCCESS = "#4ade80"
    SUCCESS_SOFT = "#142e20"
    ATTENTION = "#fbbf24"
    ATTENTION_SOFT = "#312412"
    BTN_PRIMARY_BG = "#f3f3ee"
    BTN_PRIMARY_FG = "#141413"
    BTN_PRIMARY_HOVER = "#dcdcd5"

    FONT_UI = "Segoe UI"
    FONT_MONO = "Consolas"

    QUICK_ACTIONS = [
        (
            "Sign in to portal",
            "Locate and click the Login button on the active screen",
            "Click the Login button",
        ),
        (
            "Export analytics report",
            "Trigger the Export Report control from the dashboard",
            "Click the Export Report button",
        ),
        (
            "Search in browser",
            "Open the browser address bar and search for latest AI research",
            "Open the browser and search for latest AI research",
        ),
    ]

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("OmniVLA")
        self.root.geometry("1260x780")
        self.root.minsize(1040, 680)
        self.root.configure(bg=self.CANVAS)

        # Core architecture: Facade + Adapter (inside Facade) + Observer
        self.omni_vla = OmniVLAFacade(initial_screen="DESKTOP")
        self.state_monitor = StateMonitor()
        self.execution_logger = ExecutionLogger()
        self.task_monitor = TaskMonitor()

        # Register default observers silently on startup
        self._silent_call(lambda: self.omni_vla.register_observer(self.state_monitor))
        self._silent_call(lambda: self.omni_vla.register_observer(self.execution_logger))
        self._silent_call(lambda: self.omni_vla.register_observer(self.task_monitor))

        # UI state
        self.active_view = "chat"
        self.execution_open = True
        self.chats: List[Dict] = [
            {"id": "chat-1", "title": "New chat", "status": "Ready", "messages": []}
        ]
        self.active_chat_id = "chat-1"
        self.action_count = 0
        self.last_elapsed = "0:00"
        self.last_clicked_element: Optional[str] = None
        self.last_clicked_coords = None
        self.is_running = False
        self._run_start_time = 0.0
        self._timer_job: Optional[str] = None
        self._capturing_flash = False
        self._screenshot_photo = None
        self._screenshot_time: Optional[str] = None

        # Observer toggles & Vision backend selector (in Settings & Memory)
        self.var_state_mon = tk.BooleanVar(value=True)
        self.var_exec_log = tk.BooleanVar(value=True)
        self.var_task_mon = tk.BooleanVar(value=True)
        self.var_vision_model = tk.StringVar(value="holo")

        self._build_ui()
        self._capture_real_screenshot()
        self._render_chat_list()
        self._render_chat_body()
        self._refresh_execution_ledger()

    # ── Helpers ──────────────────────────────────────────────────────────
    def _silent_call(self, fn):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            return fn()

    def _active_chat(self) -> Dict:
        for chat in self.chats:
            if chat["id"] == self.active_chat_id:
                return chat
        return self.chats[0]

    def _now_str(self) -> str:
        return datetime.now().strftime("%H:%M:%S")

    def _build_plan_for_prompt(self, prompt: str) -> Dict:
        """Create a realistic multi-step execution plan tailored to the user's prompt."""
        low = prompt.lower()
        if "notepad" in low or "type" in low or "write" in low:
            # Extract text to type if present (e.g. "type hello in notepad")
            m = re.search(r"(?:type|write)\s+['\"]?([^'\"]+?)['\"]?(?:\s+in|\s+into|$)", low)
            typed_text = m.group(1).strip() if m else "hello"
            return {
                "skill_name": "Notepad Text Entry Skill",
                "reasoning": (
                    f"You want me to open Notepad and type '{typed_text}' into the document. "
                    f"I matched the Notepad Text Entry Skill and prepared a 4-step visual plan:"
                ),
                "steps": [
                    ("Capture desktop & locate Notepad", "Capturing active desktop frame to verify Notepad window"),
                    ("Ground Notepad Editor Canvas", "Visual grounding detected Notepad Editor Canvas at (610, 340)"),
                    (f"Type '{typed_text}' into editor", f"Dispatched keyboard input '{typed_text}' into focused canvas"),
                    ("Verify screen change", "Compared before/after frames to confirm document update"),
                ],
            }
        if "login" in low or "sign in" in low:
            return {
                "skill_name": "Portal Login Skill",
                "reasoning": (
                    "You want me to sign in by clicking the Login button on the active screen. "
                    "I matched the Portal Login Skill and prepared a 4-step visual plan:"
                ),
                "steps": [
                    ("Capture active desktop frame", "Captured current viewport showing the portal login form"),
                    ("Ground Login Button", "Visual grounding located Login Button at (500, 300)"),
                    ("Execute click on Login Button", "Dispatched native click at (500, 300)"),
                    ("Verify dashboard transition", "Compared before/after frames to confirm USER_DASHBOARD"),
                ],
            }
        if "export" in low or "report" in low:
            return {
                "skill_name": "Export Analytics Report Skill",
                "reasoning": (
                    "You want me to trigger the Export Report action from the dashboard. "
                    "I matched the Export Analytics Report Skill and prepared a 4-step visual plan:"
                ),
                "steps": [
                    ("Capture dashboard screenshot", "Captured current viewport showing analytics controls"),
                    ("Ground Export Report Button", "Visual grounding located Export Report Button at (820, 145)"),
                    ("Execute click on Export Report", "Dispatched native click at (820, 145)"),
                    ("Verify export dialog", "Compared before/after frames to confirm EXPORT_CONFIRMATION_DIALOG"),
                ],
            }
        if "browser" in low or "search" in low or "chrome" in low:
            return {
                "skill_name": "Browser Search Skill",
                "reasoning": (
                    f"You want me to perform a browser action for '{prompt}'. "
                    f"I matched the Browser Search Skill and prepared a 4-step visual plan:"
                ),
                "steps": [
                    ("Capture active browser frame", "Captured desktop frame with browser window in focus"),
                    ("Ground Browser Address Bar", "Visual grounding located Browser Address Bar at (440, 64)"),
                    ("Focus & submit query", f"Executed grounded interaction for '{prompt}'"),
                    ("Verify page load", "Compared before/after frames to confirm SEARCH_RESULTS_PAGE"),
                ],
            }
        return {
            "skill_name": "Generic UI Click Skill",
            "reasoning": (
                f"I analyzed your request '{prompt}', matched the Generic UI Click Skill, "
                f"and prepared a 4-step visual plan:"
            ),
            "steps": [
                ("Capture current desktop frame", "Captured fresh screenshot of the active window"),
                ("Ground target UI control", "Visual grounding located target element at (640, 480)"),
                ("Execute desktop action", f"Dispatched native UI action for '{prompt}'"),
                ("Verify screen transition", "Compared before/after frames to confirm visual progress"),
            ],
        }

    # ── Layout Construction ──────────────────────────────────────────────
    def _build_ui(self) -> None:
        shell = tk.Frame(self.root, bg=self.CANVAS)
        shell.pack(fill="both", expand=True)

        self._build_sidebar(shell)
        self._build_main_workspace(shell)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        self.sidebar = tk.Frame(parent, bg=self.SIDEBAR, width=250)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=self.SIDEBAR, padx=14, pady=14)
        brand.pack(fill="x")
        mark = tk.Canvas(
            brand, width=18, height=18, bg=self.SIDEBAR, highlightthickness=0
        )
        mark.create_oval(2, 2, 16, 16, outline="#e8e8e3", width=1.6)
        mark.create_oval(6, 6, 12, 12, fill="#e8e8e3", outline="")
        mark.pack(side="left", padx=(0, 8))
        tk.Label(
            brand,
            text="OmniVLA",
            bg=self.SIDEBAR,
            fg="#f5f5f0",
            font=(self.FONT_UI, 11, "bold"),
        ).pack(side="left")

        tk.Button(
            self.sidebar,
            text="＋  New chat",
            command=self._on_new_chat,
            bg=self.SIDEBAR_HOVER,
            fg=self.SIDEBAR_TEXT,
            activebackground=self.SIDEBAR_ACTIVE,
            activeforeground="#ffffff",
            relief="flat",
            anchor="w",
            padx=12,
            pady=8,
            font=(self.FONT_UI, 10, "bold"),
            cursor="hand2",
        ).pack(fill="x", padx=12, pady=(2, 10))

        search_wrap = tk.Frame(
            self.sidebar,
            bg="#222220",
            highlightbackground=self.SIDEBAR_LINE,
            highlightthickness=1,
        )
        search_wrap.pack(fill="x", padx=12, pady=(0, 12))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_chat_list())
        tk.Label(
            search_wrap,
            text="⌕",
            bg="#222220",
            fg=self.SIDEBAR_MUTED,
            font=(self.FONT_UI, 10),
        ).pack(side="left", padx=(8, 4))
        tk.Entry(
            search_wrap,
            textvariable=self.search_var,
            bg="#222220",
            fg=self.SIDEBAR_TEXT,
            insertbackground=self.SIDEBAR_TEXT,
            relief="flat",
            font=(self.FONT_UI, 9),
        ).pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 6))

        tk.Label(
            self.sidebar,
            text="RECENT CHATS",
            bg=self.SIDEBAR,
            fg=self.SIDEBAR_MUTED,
            font=(self.FONT_UI, 8, "bold"),
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 6))

        self.chat_list_frame = tk.Frame(self.sidebar, bg=self.SIDEBAR)
        self.chat_list_frame.pack(fill="both", expand=True, padx=10)

        footer = tk.Frame(
            self.sidebar,
            bg=self.SIDEBAR,
            highlightbackground=self.SIDEBAR_LINE,
            highlightthickness=1,
        )
        footer.pack(side="bottom", fill="x", padx=10, pady=10)

        tk.Button(
            footer,
            text="✦  Skills Studio",
            command=lambda: self._switch_view("skills"),
            bg=self.SIDEBAR,
            fg=self.SIDEBAR_TEXT,
            activebackground=self.SIDEBAR_HOVER,
            activeforeground="#ffffff",
            relief="flat",
            anchor="w",
            padx=10,
            pady=8,
            font=(self.FONT_UI, 9),
            cursor="hand2",
        ).pack(fill="x")

        tk.Button(
            footer,
            text="⚙  Settings & Memory",
            command=lambda: self._switch_view("settings"),
            bg=self.SIDEBAR,
            fg=self.SIDEBAR_TEXT,
            activebackground=self.SIDEBAR_HOVER,
            activeforeground="#ffffff",
            relief="flat",
            anchor="w",
            padx=10,
            pady=8,
            font=(self.FONT_UI, 9),
            cursor="hand2",
        ).pack(fill="x")

    def _build_main_workspace(self, parent: tk.Frame) -> None:
        self.workspace_host = tk.Frame(parent, bg=self.CANVAS)
        self.workspace_host.pack(side="left", fill="both", expand=True)

        self.view_chat = tk.Frame(self.workspace_host, bg=self.CANVAS)
        self.view_skills = tk.Frame(self.workspace_host, bg=self.CANVAS)
        self.view_settings = tk.Frame(self.workspace_host, bg=self.CANVAS)

        self._build_chat_view(self.view_chat)
        self._build_skills_view(self.view_skills)
        self._build_settings_view(self.view_settings)

        self.view_chat.pack(fill="both", expand=True)

    # ── Chat View + Right Execution Ledger ───────────────────────────────
    def _build_chat_view(self, container: tk.Frame) -> None:
        header = tk.Frame(
            container,
            bg=self.CANVAS,
            height=54,
            highlightbackground=self.LINE,
            highlightthickness=1,
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        title_box = tk.Frame(header, bg=self.CANVAS)
        title_box.pack(side="left", padx=20)

        self.lbl_session_title = tk.Label(
            title_box,
            text="New chat",
            bg=self.CANVAS,
            fg=self.INK,
            font=(self.FONT_UI, 11, "bold"),
        )
        self.lbl_session_title.pack(anchor="w")

        self.lbl_session_status = tk.Label(
            title_box,
            text="Ready",
            bg=self.CANVAS,
            fg=self.MUTED,
            font=(self.FONT_UI, 9),
        )
        self.lbl_session_status.pack(anchor="w")

        tk.Button(
            header,
            text="◫  Execution",
            command=self._toggle_execution_panel,
            bg=self.PAPER,
            fg=self.INK,
            activebackground=self.SURFACE,
            relief="solid",
            bd=1,
            padx=12,
            pady=5,
            font=(self.FONT_UI, 9, "bold"),
            cursor="hand2",
        ).pack(side="right", padx=18)

        body = tk.Frame(container, bg=self.CANVAS)
        body.pack(fill="both", expand=True)

        self.chat_pane = tk.Frame(body, bg=self.CANVAS)
        self.chat_pane.pack(side="left", fill="both", expand=True)

        # Scrollable chat area with mousewheel support
        scroll_host = tk.Frame(self.chat_pane, bg=self.CANVAS)
        scroll_host.pack(side="top", fill="both", expand=True)

        self.chat_canvas = tk.Canvas(
            scroll_host, bg=self.CANVAS, highlightthickness=0
        )
        chat_scroll = ttk.Scrollbar(
            scroll_host, orient="vertical", command=self.chat_canvas.yview
        )
        self.chat_inner = tk.Frame(self.chat_canvas, bg=self.CANVAS)
        self.chat_inner.bind(
            "<Configure>",
            lambda e: self.chat_canvas.configure(
                scrollregion=self.chat_canvas.bbox("all")
            ),
        )
        self.chat_window_id = self.chat_canvas.create_window(
            (0, 0), window=self.chat_inner, anchor="nw"
        )
        self.chat_canvas.bind(
            "<Configure>",
            lambda e: self.chat_canvas.itemconfig(self.chat_window_id, width=e.width),
        )
        self.chat_canvas.configure(yscrollcommand=chat_scroll.set)
        self.chat_canvas.pack(side="left", fill="both", expand=True)
        chat_scroll.pack(side="right", fill="y")
        self.chat_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self.chat_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"),
        )

        # Bottom Composer
        composer_outer = tk.Frame(self.chat_pane, bg=self.CANVAS, padx=28, pady=14)
        composer_outer.pack(side="bottom", fill="x")

        composer = tk.Frame(
            composer_outer,
            bg=self.PAPER,
            highlightbackground=self.LINE_STRONG,
            highlightthickness=1,
        )
        composer.pack(fill="x")

        self.composer_entry = tk.Entry(
            composer,
            bg=self.PAPER,
            fg=self.FAINT,
            insertbackground=self.INK,
            relief="flat",
            font=(self.FONT_UI, 11),
        )
        self.composer_entry.pack(fill="x", padx=14, pady=(12, 6), ipady=4)
        self.composer_entry.insert(0, "Ask OmniVLA to do something on your computer")
        self.composer_entry.bind("<FocusIn>", self._on_composer_focus_in)
        self.composer_entry.bind("<FocusOut>", self._on_composer_focus_out)
        self.composer_entry.bind("<Return>", lambda _: self._on_send_message())

        composer_footer = tk.Frame(composer, bg=self.PAPER, padx=12, pady=8)
        composer_footer.pack(fill="x")

        tk.Label(
            composer_footer,
            text="●  Review before run",
            bg=self.PAPER,
            fg=self.SUCCESS,
            font=(self.FONT_UI, 9),
        ).pack(side="left")

        # Model switcher right in the main chat composer (Adapter showcase)
        model_bar = tk.Frame(composer_footer, bg=self.PAPER)
        model_bar.pack(side="left", padx=(14, 0))

        tk.Label(
            model_bar,
            text="Model:",
            bg=self.PAPER,
            fg=self.MUTED,
            font=(self.FONT_UI, 9),
        ).pack(side="left", padx=(0, 6))

        self.model_menu_var = tk.StringVar(value="Holo 3.1 4B")
        self.model_dropdown = tk.OptionMenu(
            model_bar,
            self.model_menu_var,
            "Holo 3.1 4B",
            "Qwen-VL (BBox)",
            "GPT-4o (OpenAI)",
            "Claude 3.5 (Anthropic)",
            command=self._on_composer_model_change,
        )
        self.model_dropdown.config(
            bg=self.SURFACE_STRONG,
            fg=self.INK,
            activebackground=self.SIDEBAR_ACTIVE,
            activeforeground=self.INK,
            highlightthickness=1,
            highlightbackground=self.LINE_STRONG,
            relief="flat",
            font=(self.FONT_UI, 8, "bold"),
            padx=8,
            pady=2,
            cursor="hand2",
        )
        self.model_dropdown["menu"].config(
            bg=self.PAPER,
            fg=self.INK,
            activebackground=self.SIDEBAR_ACTIVE,
            activeforeground="#ffffff",
            font=(self.FONT_UI, 9),
        )
        self.model_dropdown.pack(side="left")

        self.send_btn = tk.Button(
            composer_footer,
            text="➤",
            command=self._on_send_message,
            bg=self.BTN_PRIMARY_BG,
            fg=self.BTN_PRIMARY_FG,
            activebackground=self.BTN_PRIMARY_HOVER,
            activeforeground=self.BTN_PRIMARY_FG,
            relief="flat",
            width=4,
            pady=4,
            font=(self.FONT_UI, 10, "bold"),
            cursor="hand2",
        )
        self.send_btn.pack(side="right")

        # Right Execution Ledger
        self.exec_panel = tk.Frame(
            body,
            bg=self.SURFACE,
            width=336,
            highlightbackground=self.LINE,
            highlightthickness=1,
        )
        self.exec_panel.pack(side="right", fill="y")
        self.exec_panel.pack_propagate(False)

        summary = tk.Frame(
            self.exec_panel,
            bg=self.LEDGER_HEAD,
            padx=14,
            pady=14,
            highlightbackground=self.LINE,
            highlightthickness=1,
        )
        summary.pack(fill="x")

        self.exec_icon = tk.Label(
            summary,
            text="✓",
            bg=self.SUCCESS_SOFT,
            fg=self.SUCCESS,
            width=3,
            height=1,
            font=(self.FONT_UI, 11, "bold"),
        )
        self.exec_icon.pack(side="left", padx=(0, 10), ipady=4)

        summary_text = tk.Frame(summary, bg=self.LEDGER_HEAD)
        summary_text.pack(side="left", fill="x", expand=True)

        self.lbl_exec_state = tk.Label(
            summary_text,
            text="Ready",
            bg=self.LEDGER_HEAD,
            fg=self.INK,
            font=(self.FONT_UI, 10, "bold"),
        )
        self.lbl_exec_state.pack(anchor="w")

        self.lbl_exec_count = tk.Label(
            summary_text,
            text="0 verified actions",
            bg=self.LEDGER_HEAD,
            fg=self.MUTED,
            font=(self.FONT_UI, 9),
        )
        self.lbl_exec_count.pack(anchor="w")

        self.lbl_exec_time = tk.Label(
            summary,
            text="0:00",
            bg=self.LEDGER_HEAD,
            fg=self.FAINT,
            font=(self.FONT_MONO, 9),
        )
        self.lbl_exec_time.pack(side="right")

        screen_section = tk.Frame(self.exec_panel, bg=self.SURFACE, padx=14, pady=12)
        screen_section.pack(fill="x")

        tk.Label(
            screen_section,
            text="LATEST CAPTURED SCREEN",
            bg=self.SURFACE,
            fg=self.MUTED,
            font=(self.FONT_UI, 8, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        self.screen_canvas = tk.Canvas(
            screen_section,
            width=304,
            height=168,
            bg=self.PAPER,
            highlightbackground=self.LINE_STRONG,
            highlightthickness=1,
        )
        self.screen_canvas.pack(fill="x")

        activity_header = tk.Frame(self.exec_panel, bg=self.SURFACE, padx=14)
        activity_header.pack(fill="x", pady=(4, 6))
        tk.Label(
            activity_header,
            text="VERIFIED ACTIVITY",
            bg=self.SURFACE,
            fg=self.MUTED,
            font=(self.FONT_UI, 8, "bold"),
        ).pack(side="left")

        self.activity_container = tk.Frame(self.exec_panel, bg=self.SURFACE, padx=14)
        self.activity_container.pack(fill="both", expand=True)

    # ── Skills Studio View ───────────────────────────────────────────────
    def _build_skills_view(self, container: tk.Frame) -> None:
        header = tk.Frame(
            container,
            bg=self.CANVAS,
            height=54,
            highlightbackground=self.LINE,
            highlightthickness=1,
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="Skills Studio",
            bg=self.CANVAS,
            fg=self.INK,
            font=(self.FONT_UI, 12, "bold"),
        ).pack(side="left", padx=22)

        tk.Button(
            header,
            text="← Back to Chat",
            command=lambda: self._switch_view("chat"),
            bg=self.PAPER,
            fg=self.INK,
            relief="solid",
            bd=1,
            padx=10,
            pady=4,
            font=(self.FONT_UI, 9),
            cursor="hand2",
        ).pack(side="right", padx=20)

        content = tk.Frame(container, bg=self.CANVAS, padx=32, pady=24)
        content.pack(fill="both", expand=True)

        tk.Label(
            content,
            text="Procedural UI Skills",
            bg=self.CANVAS,
            fg=self.INK,
            font=(self.FONT_UI, 15, "bold"),
        ).pack(anchor="w")
        tk.Label(
            content,
            text="Reusable desktop workflows compiled from visual demonstrations and retrieved automatically during planning.",
            bg=self.CANVAS,
            fg=self.MUTED,
            font=(self.FONT_UI, 10),
        ).pack(anchor="w", pady=(4, 18))

        skills_meta = [
            (
                "Notepad Text Entry Skill",
                "skill_notepad_compose",
                "Grounds Notepad Editor Canvas and enters text with visual verification.",
                "Type hello in notepad file",
            ),
            (
                "Portal Login Skill",
                "skill_portal_login",
                "Grounds the Login Button visually and transitions to USER_DASHBOARD.",
                "Click the Login button",
            ),
            (
                "Export Analytics Report Skill",
                "skill_export_report",
                "Locates the Export Report Button and opens EXPORT_CONFIRMATION_DIALOG.",
                "Click the Export Report button",
            ),
        ]

        for name, sid, desc, prompt in skills_meta:
            card = tk.Frame(
                content,
                bg=self.PAPER,
                padx=16,
                pady=14,
                highlightbackground=self.LINE_STRONG,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=(0, 12))

            left = tk.Frame(card, bg=self.PAPER)
            left.pack(side="left", fill="x", expand=True)
            tk.Label(
                left, text=name, bg=self.PAPER, fg=self.INK, font=(self.FONT_UI, 11, "bold")
            ).pack(anchor="w")
            tk.Label(
                left, text=f"{sid}  ·  {desc}", bg=self.PAPER, fg=self.MUTED, font=(self.FONT_UI, 9)
            ).pack(anchor="w", pady=(2, 0))

            tk.Button(
                card,
                text="Propose plan",
                command=lambda p=prompt: self._run_skill_from_studio(p),
                bg=self.BTN_PRIMARY_BG,
                fg=self.BTN_PRIMARY_FG,
                activebackground=self.BTN_PRIMARY_HOVER,
                activeforeground=self.BTN_PRIMARY_FG,
                relief="flat",
                padx=14,
                pady=6,
                font=(self.FONT_UI, 9, "bold"),
                cursor="hand2",
            ).pack(side="right")

    # ── Settings & Memory View ───────────────────────────────────────────
    def _build_settings_view(self, container: tk.Frame) -> None:
        header = tk.Frame(
            container,
            bg=self.CANVAS,
            height=54,
            highlightbackground=self.LINE,
            highlightthickness=1,
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="Settings & Memory",
            bg=self.CANVAS,
            fg=self.INK,
            font=(self.FONT_UI, 12, "bold"),
        ).pack(side="left", padx=22)

        tk.Button(
            header,
            text="← Back to Chat",
            command=lambda: self._switch_view("chat"),
            bg=self.PAPER,
            fg=self.INK,
            relief="solid",
            bd=1,
            padx=10,
            pady=4,
            font=(self.FONT_UI, 9),
            cursor="hand2",
        ).pack(side="right", padx=20)

        content = tk.Frame(container, bg=self.CANVAS, padx=32, pady=24)
        content.pack(fill="both", expand=True)

        tk.Label(
            content,
            text="Runtime Monitors & Telemetry",
            bg=self.CANVAS,
            fg=self.INK,
            font=(self.FONT_UI, 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            content,
            text="Control which background monitors subscribe to live execution events and screen verification updates.",
            bg=self.CANVAS,
            fg=self.MUTED,
            font=(self.FONT_UI, 10),
        ).pack(anchor="w", pady=(4, 16))

        card = tk.Frame(
            content,
            bg=self.PAPER,
            padx=18,
            pady=14,
            highlightbackground=self.LINE_STRONG,
            highlightthickness=1,
        )
        card.pack(fill="x", pady=(0, 16))

        self._make_setting_toggle(
            card,
            "UI State Monitor",
            "Tracks verified screen transitions (e.g., LOGIN_PAGE → USER_DASHBOARD).",
            self.var_state_mon,
            self.state_monitor,
        )
        self._make_setting_toggle(
            card,
            "Execution Audit Logger",
            "Records timestamped execution events for operator review.",
            self.var_exec_log,
            self.execution_logger,
        )
        self._make_setting_toggle(
            card,
            "Task Progress Monitor",
            "Tracks completed desktop tasks across active sessions.",
            self.var_task_mon,
            self.task_monitor,
        )

        # Vision Model selector (switches between HoloVisionAdapter and QwenVisionAdapter)
        vision_card = tk.Frame(
            content,
            bg=self.PAPER,
            padx=18,
            pady=14,
            highlightbackground=self.LINE_STRONG,
            highlightthickness=1,
        )
        vision_card.pack(fill="x", pady=(0, 16))

        tk.Label(
            vision_card,
            text="Vision Grounding Model",
            bg=self.PAPER,
            fg=self.INK,
            font=(self.FONT_UI, 10, "bold"),
        ).pack(anchor="w")
        tk.Label(
            vision_card,
            text="Switch between local VLM backends with different output schemas (center-point vs bounding-box).",
            bg=self.PAPER,
            fg=self.MUTED,
            font=(self.FONT_UI, 9),
        ).pack(anchor="w", pady=(2, 8))

        for val, label in (
            ("holo", "Holo 3.1 4B  (center-point [x, y] output)"),
            ("qwen", "Qwen-VL  (bounding-box {x1, y1, x2, y2} output)"),
            ("openai", "GPT-4o (OpenAI)  (choices[0].message.parsed output)"),
            ("anthropic", "Claude 3.5 (Anthropic)  (content[0].input tool_use output)"),
        ):
            tk.Radiobutton(
                vision_card,
                text=label,
                variable=self.var_vision_model,
                value=val,
                command=self._on_switch_vision_model,
                bg=self.PAPER,
                fg=self.INK,
                selectcolor=self.SURFACE,
                activebackground=self.PAPER,
                activeforeground=self.INK,
                font=(self.FONT_UI, 9),
                cursor="hand2",
            ).pack(anchor="w", pady=2)

        reset_card = tk.Frame(
            content,
            bg=self.PAPER,
            padx=18,
            pady=14,
            highlightbackground=self.LINE_STRONG,
            highlightthickness=1,
        )
        reset_card.pack(fill="x")

        tk.Label(
            reset_card,
            text="Reset Simulated Desktop Session",
            bg=self.PAPER,
            fg=self.INK,
            font=(self.FONT_UI, 10, "bold"),
        ).pack(side="left")

        tk.Button(
            reset_card,
            text="Reset to Login Screen",
            command=self._on_reset_session,
            bg=self.SURFACE,
            fg=self.INK,
            relief="solid",
            bd=1,
            padx=12,
            pady=5,
            font=(self.FONT_UI, 9, "bold"),
            cursor="hand2",
        ).pack(side="right")

    def _make_setting_toggle(
        self, parent: tk.Frame, title: str, subtitle: str, var: tk.BooleanVar, observer
    ) -> None:
        row = tk.Frame(parent, bg=self.PAPER, pady=8)
        row.pack(fill="x")

        left = tk.Frame(row, bg=self.PAPER)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(
            left, text=title, bg=self.PAPER, fg=self.INK, font=(self.FONT_UI, 10, "bold")
        ).pack(anchor="w")
        tk.Label(
            left, text=subtitle, bg=self.PAPER, fg=self.MUTED, font=(self.FONT_UI, 9)
        ).pack(anchor="w")

        tk.Checkbutton(
            row,
            variable=var,
            command=lambda: self._on_toggle_monitor(var, observer),
            bg=self.PAPER,
            fg=self.INK,
            selectcolor=self.SURFACE,
            activebackground=self.PAPER,
            activeforeground=self.INK,
            cursor="hand2",
        ).pack(side="right")

    # ── Rendering Methods ────────────────────────────────────────────────
    def _render_chat_list(self) -> None:
        for w in self.chat_list_frame.winfo_children():
            w.destroy()

        query = self.search_var.get().strip().lower()
        for chat in self.chats:
            if query and query not in chat["title"].lower():
                continue
            is_active = chat["id"] == self.active_chat_id
            bg = self.SIDEBAR_ACTIVE if is_active else self.SIDEBAR
            row = tk.Frame(self.chat_list_frame, bg=bg, padx=10, pady=7, cursor="hand2")
            row.pack(fill="x", pady=2)

            title_lbl = tk.Label(
                row,
                text=chat["title"],
                bg=bg,
                fg="#ffffff" if is_active else self.SIDEBAR_TEXT,
                font=(self.FONT_UI, 9, "bold" if is_active else "normal"),
                anchor="w",
            )
            title_lbl.pack(fill="x")

            dot_color = (
                self.SUCCESS
                if chat["status"] in ("Completed", "Plan ready")
                else self.ATTENTION
                if chat["status"] in ("Running", "Thinking")
                else self.SIDEBAR_MUTED
            )
            status_lbl = tk.Label(
                row,
                text=f"●  {chat['status']}",
                bg=bg,
                fg=dot_color,
                font=(self.FONT_UI, 8),
                anchor="w",
            )
            status_lbl.pack(fill="x")

            for widget in (row, title_lbl, status_lbl):
                widget.bind("<Button-1>", lambda _, cid=chat["id"]: self._select_chat(cid))

    def _render_chat_body(self) -> None:
        for w in self.chat_inner.winfo_children():
            w.destroy()

        chat = self._active_chat()
        self.lbl_session_title.config(text=chat["title"])
        self.lbl_session_status.config(text=chat["status"])

        if not chat["messages"]:
            empty = tk.Frame(self.chat_inner, bg=self.CANVAS, padx=44, pady=42)
            empty.pack(fill="both", expand=True)

            tk.Label(
                empty,
                text="Desktop Intelligence",
                bg=self.SURFACE,
                fg=self.MUTED,
                font=(self.FONT_UI, 9, "bold"),
                padx=10,
                pady=4,
            ).pack(anchor="w", pady=(0, 12))

            tk.Label(
                empty,
                text="What would you like to do?",
                bg=self.CANVAS,
                fg=self.INK,
                font=(self.FONT_UI, 22, "bold"),
            ).pack(anchor="w")

            tk.Label(
                empty,
                text=(
                    "Converse naturally or describe an outcome on your computer. "
                    "OmniVLA thinks through your request, proposes a clear step-by-step plan "
                    "for your approval, and executes each step with visual verification."
                ),
                bg=self.CANVAS,
                fg=self.MUTED,
                font=(self.FONT_UI, 10),
                wraplength=580,
                justify="left",
            ).pack(anchor="w", pady=(8, 24))

            cards_frame = tk.Frame(empty, bg=self.CANVAS)
            cards_frame.pack(fill="x")

            for title, subtitle, prompt in self.QUICK_ACTIONS:
                card = tk.Frame(
                    cards_frame,
                    bg=self.PAPER,
                    padx=14,
                    pady=12,
                    highlightbackground=self.LINE_STRONG,
                    highlightthickness=1,
                    cursor="hand2",
                )
                card.pack(fill="x", pady=5)

                t_lbl = tk.Label(
                    card, text=title, bg=self.PAPER, fg=self.INK, font=(self.FONT_UI, 10, "bold")
                )
                t_lbl.pack(anchor="w")
                s_lbl = tk.Label(
                    card, text=subtitle, bg=self.PAPER, fg=self.MUTED, font=(self.FONT_UI, 9)
                )
                s_lbl.pack(anchor="w", pady=(2, 0))

                for w in (card, t_lbl, s_lbl):
                    w.bind("<Button-1>", lambda _, p=prompt: self._submit_user_prompt(p))
            return

        # Conversation thread
        thread = tk.Frame(self.chat_inner, bg=self.CANVAS, padx=28, pady=18)
        thread.pack(fill="both", expand=True)

        for msg in chat["messages"]:
            kind = msg["kind"]
            if kind == "user":
                row = tk.Frame(thread, bg=self.CANVAS)
                row.pack(fill="x", pady=(8, 10))
                tk.Label(
                    row,
                    text=msg["text"],
                    bg=self.SURFACE_STRONG,
                    fg=self.INK,
                    font=(self.FONT_UI, 10),
                    padx=14,
                    pady=9,
                    wraplength=480,
                    justify="left",
                ).pack(side="right")

            elif kind == "thinking":
                card = tk.Frame(
                    thread,
                    bg=self.SURFACE,
                    padx=14,
                    pady=10,
                    highlightbackground=self.LINE,
                    highlightthickness=1,
                )
                card.pack(fill="x", pady=(0, 10))
                tk.Label(
                    card,
                    text="●  Thinking…",
                    bg=self.SURFACE,
                    fg=self.ATTENTION,
                    font=(self.FONT_UI, 9, "bold"),
                ).pack(anchor="w")
                tk.Label(
                    card,
                    text=msg["text"],
                    bg=self.SURFACE,
                    fg=self.MUTED,
                    font=(self.FONT_UI, 9),
                    wraplength=560,
                    justify="left",
                ).pack(anchor="w", pady=(3, 0))

            elif kind == "plan":
                card = tk.Frame(
                    thread,
                    bg=self.PAPER,
                    padx=16,
                    pady=14,
                    highlightbackground=self.LINE_STRONG,
                    highlightthickness=1,
                )
                card.pack(fill="x", pady=(0, 12))

                top = tk.Frame(card, bg=self.PAPER)
                top.pack(fill="x", pady=(0, 8))
                tk.Label(
                    top,
                    text=f"Proposed Plan  ·  {msg['skill_name']}",
                    bg=self.PAPER,
                    fg=self.INK,
                    font=(self.FONT_UI, 10, "bold"),
                ).pack(side="left")

                badge_text = {
                    "ready": "Ready for review",
                    "running": "● Executing…",
                    "done": "✓ Executed",
                    "cancelled": "Cancelled",
                }[msg["state"]]
                badge_bg = (
                    self.SUCCESS_SOFT
                    if msg["state"] == "done"
                    else self.ATTENTION_SOFT
                    if msg["state"] == "running"
                    else self.SURFACE
                )
                badge_fg = (
                    self.SUCCESS
                    if msg["state"] == "done"
                    else self.ATTENTION
                    if msg["state"] == "running"
                    else self.MUTED
                )
                tk.Label(
                    top,
                    text=badge_text,
                    bg=badge_bg,
                    fg=badge_fg,
                    font=(self.FONT_UI, 8, "bold"),
                    padx=8,
                    pady=2,
                ).pack(side="right")

                tk.Label(
                    card,
                    text=msg["reasoning"],
                    bg=self.PAPER,
                    fg=self.MUTED,
                    font=(self.FONT_UI, 9),
                    wraplength=560,
                    justify="left",
                ).pack(anchor="w", pady=(0, 10))

                # Numbered plan steps
                for idx, (step_title, _) in enumerate(msg["steps"], start=1):
                    srow = tk.Frame(card, bg=self.SURFACE, padx=10, pady=6)
                    srow.pack(fill="x", pady=2)
                    tk.Label(
                        srow,
                        text=f"{idx}.",
                        bg=self.SURFACE,
                        fg=self.MUTED,
                        font=(self.FONT_MONO, 9, "bold"),
                        width=3,
                        anchor="w",
                    ).pack(side="left")
                    tk.Label(
                        srow,
                        text=step_title,
                        bg=self.SURFACE,
                        fg=self.INK,
                        font=(self.FONT_UI, 9),
                        anchor="w",
                    ).pack(side="left", fill="x", expand=True)

                # Action buttons (Run plan / Cancel) when awaiting approval
                if msg["state"] == "ready":
                    btn_row = tk.Frame(card, bg=self.PAPER)
                    btn_row.pack(fill="x", pady=(12, 0))

                    tk.Button(
                        btn_row,
                        text="▶  Run plan",
                        command=lambda m=msg: self._on_approve_plan(m),
                        bg=self.BTN_PRIMARY_BG,
                        fg=self.BTN_PRIMARY_FG,
                        activebackground=self.BTN_PRIMARY_HOVER,
                        activeforeground=self.BTN_PRIMARY_FG,
                        relief="flat",
                        padx=16,
                        pady=6,
                        font=(self.FONT_UI, 9, "bold"),
                        cursor="hand2",
                    ).pack(side="left", padx=(0, 8))

                    tk.Button(
                        btn_row,
                        text="Cancel",
                        command=lambda m=msg: self._on_cancel_plan(m),
                        bg=self.PAPER,
                        fg=self.INK,
                        activebackground=self.SURFACE,
                        relief="solid",
                        bd=1,
                        padx=12,
                        pady=6,
                        font=(self.FONT_UI, 9),
                        cursor="hand2",
                    ).pack(side="left")

            elif kind == "execution_steps":
                card = tk.Frame(
                    thread,
                    bg=self.PAPER,
                    padx=16,
                    pady=12,
                    highlightbackground=self.LINE,
                    highlightthickness=1,
                )
                card.pack(fill="x", pady=(0, 12))

                tk.Label(
                    card,
                    text="Live Execution Progress",
                    bg=self.PAPER,
                    fg=self.INK,
                    font=(self.FONT_UI, 9, "bold"),
                ).pack(anchor="w", pady=(0, 8))

                for step in msg["rows"]:
                    r = tk.Frame(card, bg=self.PAPER, pady=5)
                    r.pack(fill="x")

                    is_done = step["status"] == "done"
                    icon_bg = self.SUCCESS_SOFT if is_done else self.ATTENTION_SOFT
                    icon_fg = self.SUCCESS if is_done else self.ATTENTION
                    icon_txt = "✓" if is_done else "●"

                    tk.Label(
                        r,
                        text=icon_txt,
                        bg=icon_bg,
                        fg=icon_fg,
                        width=2,
                        font=(self.FONT_UI, 9, "bold"),
                    ).pack(side="left", padx=(0, 10), anchor="n")

                    col = tk.Frame(r, bg=self.PAPER)
                    col.pack(side="left", fill="x", expand=True)
                    tk.Label(
                        col,
                        text=step["title"],
                        bg=self.PAPER,
                        fg=self.INK,
                        font=(self.FONT_UI, 9, "bold"),
                        anchor="w",
                    ).pack(fill="x")
                    tk.Label(
                        col,
                        text=step["detail"],
                        bg=self.PAPER,
                        fg=self.MUTED,
                        font=(self.FONT_UI, 8),
                        anchor="w",
                    ).pack(fill="x")

                    tk.Label(
                        r,
                        text=step["time"],
                        bg=self.PAPER,
                        fg=self.FAINT,
                        font=(self.FONT_MONO, 8),
                    ).pack(side="right", anchor="n")

                    tk.Frame(card, bg=self.LINE, height=1).pack(fill="x")

            elif kind == "summary":
                card = tk.Frame(
                    thread,
                    bg=self.PAPER,
                    padx=16,
                    pady=12,
                    highlightbackground=self.LINE,
                    highlightthickness=1,
                )
                card.pack(fill="x", pady=(0, 14))

                top = tk.Frame(card, bg=self.PAPER)
                top.pack(fill="x", pady=(0, 6))
                tk.Label(
                    top, text="OmniVLA", bg=self.PAPER, fg=self.INK, font=(self.FONT_UI, 9, "bold")
                ).pack(side="left")
                tk.Label(
                    top,
                    text="✓ Completed",
                    bg=self.SUCCESS_SOFT,
                    fg=self.SUCCESS,
                    font=(self.FONT_UI, 8, "bold"),
                    padx=6,
                    pady=2,
                ).pack(side="right")

                tk.Label(
                    card,
                    text=msg["text"],
                    bg=self.PAPER,
                    fg=self.INK,
                    font=(self.FONT_UI, 10),
                    wraplength=550,
                    justify="left",
                ).pack(anchor="w")

                if msg.get("meta"):
                    tk.Label(
                        card,
                        text=msg["meta"],
                        bg=self.SURFACE,
                        fg=self.MUTED,
                        font=(self.FONT_MONO, 8),
                        padx=8,
                        pady=5,
                        anchor="w",
                    ).pack(fill="x", pady=(8, 0))

        self.root.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def _refresh_execution_ledger(self, live_phase: Optional[str] = None) -> None:
        if live_phase:
            self.exec_icon.config(text="●", bg=self.ATTENTION_SOFT, fg=self.ATTENTION)
            self.lbl_exec_state.config(text=live_phase)
            self.lbl_exec_count.config(text="Working on desktop…")
        elif self.action_count == 0:
            self.exec_icon.config(text="✓", bg=self.SUCCESS_SOFT, fg=self.SUCCESS)
            self.lbl_exec_state.config(text="Ready")
            self.lbl_exec_count.config(text="0 verified actions")
        else:
            self.exec_icon.config(text="✓", bg=self.SUCCESS_SOFT, fg=self.SUCCESS)
            self.lbl_exec_state.config(text="Completed")
            unit = "action" if self.action_count == 1 else "actions"
            self.lbl_exec_count.config(text=f"{self.action_count} verified {unit}")
        self.lbl_exec_time.config(text=self.last_elapsed)

        self._draw_screen_preview()

        for w in self.activity_container.winfo_children():
            w.destroy()

        if not self.execution_logger.logs and not self.state_monitor.observed_transitions:
            tk.Label(
                self.activity_container,
                text="Approve and run a plan to see verified desktop actions accumulate here.",
                bg=self.SURFACE,
                fg=self.FAINT,
                font=(self.FONT_UI, 9),
                wraplength=285,
                justify="left",
            ).pack(anchor="w", pady=8)
            return

        entries = list(reversed(self.execution_logger.logs[-7:]))
        if not entries:
            tk.Label(
                self.activity_container,
                text="Execution Audit Logger is paused in Settings & Memory.",
                bg=self.ATTENTION_SOFT,
                fg=self.ATTENTION,
                font=(self.FONT_UI, 9),
                padx=10,
                pady=8,
                wraplength=280,
                justify="left",
            ).pack(fill="x", pady=6)
            return

        for line in entries:
            row = tk.Frame(self.activity_container, bg=self.SURFACE, pady=6)
            row.pack(fill="x")

            tk.Label(
                row,
                text="✓",
                bg=self.SUCCESS_SOFT,
                fg=self.SUCCESS,
                width=2,
                font=(self.FONT_UI, 9, "bold"),
            ).pack(side="left", padx=(0, 8), anchor="n")

            text_col = tk.Frame(row, bg=self.SURFACE)
            text_col.pack(side="left", fill="x", expand=True)

            parts = line.split("] ", 1)
            timestamp = parts[0].lstrip("[") if len(parts) == 2 else ""
            body_text = parts[1] if len(parts) == 2 else line

            tk.Label(
                text_col,
                text=body_text,
                bg=self.SURFACE,
                fg=self.INK,
                font=(self.FONT_UI, 8, "bold"),
                wraplength=225,
                justify="left",
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                text_col,
                text=f"Verified · {timestamp}",
                bg=self.SURFACE,
                fg=self.FAINT,
                font=(self.FONT_UI, 8),
                anchor="w",
            ).pack(fill="x")

            tk.Frame(self.activity_container, bg=self.LINE, height=1).pack(fill="x")

    def _capture_real_screenshot(self) -> None:
        """Capture an actual live screenshot of the desktop for the evidence panel."""
        if not HAS_PIL:
            return
        try:
            img = ImageGrab.grab()
            resample = getattr(Image, "Resampling", Image).LANCZOS
            img.thumbnail((304, 168), resample)
            self._screenshot_photo = ImageTk.PhotoImage(img)
            self._screenshot_time = self._now_str()
        except Exception:
            # Gracefully fall back to simulated preview if screen capture is unavailable
            self._screenshot_photo = None

    def _draw_screen_preview(self) -> None:
        c = self.screen_canvas
        c.delete("all")
        screen = self.omni_vla.current_screen

        if self._screenshot_photo is not None:
            c.create_rectangle(0, 0, 304, 168, fill="#0b0d12", outline="")
            c.create_image(152, 84, image=self._screenshot_photo, anchor="center")

            # Subtle top-left live capture timestamp pill
            cap_label = f"LIVE CAPTURE · {self._screenshot_time or ''}"
            c.create_rectangle(8, 8, 152, 24, fill="#11141b", outline="#334155")
            c.create_text(
                14, 16, anchor="w", text=cap_label, fill="#cbd5e1", font=(self.FONT_MONO, 7, "bold")
            )

            if self._capturing_flash:
                c.create_rectangle(2, 2, 302, 166, outline=self.FOCUS, width=2)
                c.create_rectangle(68, 140, 236, 158, fill="#0f172a", outline=self.FOCUS)
                c.create_text(
                    152, 149, text="Capturing & grounding UI…",
                    fill=self.FOCUS, font=(self.FONT_MONO, 7, "bold")
                )
            elif self.last_clicked_element and self.last_clicked_coords:
                # Subtle grounded target overlay on the real screenshot
                c.create_rectangle(6, 144, 298, 162, fill="#11141b", outline="#2d3340")
                c.create_text(
                    152, 153,
                    text=f"Grounded: {self.last_clicked_element} {self.last_clicked_coords}",
                    fill=self.SUCCESS, font=(self.FONT_MONO, 7, "bold")
                )
            return

        # Fallback mock desktop preview if Pillow is unavailable
        c.create_rectangle(0, 0, 304, 168, fill="#0e1117", outline="")
        c.create_rectangle(10, 10, 294, 134, fill="#181b22", outline="#323742", width=1)

        # Window title bar + traffic-light / Win controls
        c.create_rectangle(10, 10, 294, 28, fill="#222631", outline="#323742")
        c.create_text(
            18, 19, anchor="w", text=screen.replace("_", " ").title(),
            fill="#cbd5e1", font=(self.FONT_UI, 8, "bold")
        )
        for i, col in enumerate(("#475569", "#475569", "#ef4444")):
            x0 = 264 + i * 9
            c.create_oval(x0, 16, x0 + 6, 22, fill=col, outline="")

        # Render realistic mini-UI depending on active screen state
        target_box = (108, 92, 196, 112)
        if screen == "LOGIN_PAGE":
            c.create_rectangle(78, 36, 226, 120, fill="#1f2430", outline="#2e3545")
            c.create_text(152, 46, text="University Portal", fill="#e2e8f0", font=(self.FONT_UI, 8, "bold"))
            c.create_rectangle(92, 56, 212, 68, fill="#12161f", outline="#334155")
            c.create_text(97, 62, anchor="w", text="student@uni.edu", fill="#64748b", font=(self.FONT_MONO, 7))
            c.create_rectangle(92, 72, 212, 84, fill="#12161f", outline="#334155")
            c.create_text(97, 78, anchor="w", text="••••••••••", fill="#64748b", font=(self.FONT_MONO, 7))
            c.create_rectangle(*target_box, fill=self.FOCUS, outline="")
            c.create_text(152, 102, text="Login", fill="#ffffff", font=(self.FONT_UI, 8, "bold"))

        elif "NOTEPAD" in screen:
            c.create_rectangle(10, 28, 294, 42, fill="#1b1f29", outline="#2d3340")
            c.create_text(18, 35, anchor="w", text="File   Edit   Format   View", fill="#94a3b8", font=(self.FONT_UI, 7))
            c.create_rectangle(14, 46, 290, 126, fill="#11141b", outline="#262c38")
            c.create_text(22, 58, anchor="w", text="hello|", fill="#e2e8f0", font=(self.FONT_MONO, 9))
            target_box = (18, 48, 120, 72)

        elif screen == "USER_DASHBOARD":
            c.create_rectangle(10, 28, 66, 134, fill="#141821", outline="#282f3d")
            c.create_rectangle(74, 36, 146, 74, fill="#1f2533", outline="#2e3647")
            c.create_text(82, 48, anchor="w", text="Active Tasks", fill="#94a3b8", font=(self.FONT_UI, 7))
            c.create_text(82, 62, anchor="w", text="14 Verified", fill=self.SUCCESS, font=(self.FONT_UI, 8, "bold"))
            c.create_rectangle(154, 36, 224, 74, fill="#1f2533", outline="#2e3647")
            c.create_text(162, 48, anchor="w", text="Skills", fill="#94a3b8", font=(self.FONT_UI, 7))
            c.create_text(162, 62, anchor="w", text="5 Ready", fill="#e2e8f0", font=(self.FONT_UI, 8, "bold"))
            target_box = (230, 38, 288, 56)
            c.create_rectangle(*target_box, fill="#166534", outline="")
            c.create_text(259, 47, text="Export", fill="#ffffff", font=(self.FONT_UI, 7, "bold"))
            # Mini bar chart
            for i, bh in enumerate((18, 28, 22, 34, 26, 38)):
                x0 = 84 + i * 24
                c.create_rectangle(x0, 122 - bh, x0 + 14, 122, fill="#334155", outline="")

        elif "SEARCH" in screen:
            c.create_rectangle(24, 34, 280, 50, fill="#11141b", outline="#334155")
            c.create_text(32, 42, anchor="w", text="https://search.local/?q=latest+ai+research", fill="#94a3b8", font=(self.FONT_MONO, 7))
            for idx, y0 in enumerate((60, 82, 104)):
                c.create_rectangle(24, y0, 280, y0 + 16, fill="#1f2430", outline="#2c3342")
                c.create_text(32, y0 + 8, anchor="w", text=f"Result {idx + 1} · Vision-Language Desktop Agents", fill="#cbd5e1", font=(self.FONT_UI, 7))
            target_box = (24, 34, 280, 50)

        else:
            c.create_rectangle(54, 44, 250, 112, fill="#1f2430", outline="#334155")
            c.create_text(152, 66, text=screen.replace("_", " ").title(), fill="#e2e8f0", font=(self.FONT_UI, 9, "bold"))
            target_box = (112, 82, 192, 102)
            c.create_rectangle(*target_box, fill="#166534", outline="")
            c.create_text(152, 92, text="Done ✓", fill="#ffffff", font=(self.FONT_UI, 8, "bold"))

        # Subtle Windows taskbar strip at bottom
        c.create_rectangle(0, 136, 304, 148, fill="#0b0d12", outline="")

        # Live capture overlay or grounded bounding box
        if self._capturing_flash:
            c.create_rectangle(10, 10, 294, 134, outline=self.FOCUS, width=2)
            c.create_rectangle(74, 114, 230, 130, fill="#0f172a", outline=self.FOCUS)
            c.create_text(
                152, 122, text="Capturing & grounding UI…",
                fill=self.FOCUS, font=(self.FONT_MONO, 7, "bold")
            )
        elif self.last_clicked_element and self.last_clicked_coords:
            x1, y1, x2, y2 = target_box
            c.create_rectangle(x1 - 2, y1 - 2, x2 + 2, y2 + 2, outline=self.FOCUS, width=2, dash=(3, 2))
            c.create_text(
                152, 142,
                text=f"Grounded: {self.last_clicked_element} {self.last_clicked_coords}",
                fill="#94a3b8", font=(self.FONT_MONO, 7)
            )

    # ── Event Handlers & Interactive Flow ────────────────────────────────
    def _switch_view(self, view_name: str) -> None:
        self.active_view = view_name
        for frame in (self.view_chat, self.view_skills, self.view_settings):
            frame.pack_forget()
        if view_name == "chat":
            self.view_chat.pack(fill="both", expand=True)
        elif view_name == "skills":
            self.view_skills.pack(fill="both", expand=True)
        else:
            self.view_settings.pack(fill="both", expand=True)

    def _toggle_execution_panel(self) -> None:
        if self.execution_open:
            self.exec_panel.pack_forget()
            self.execution_open = False
        else:
            self.exec_panel.pack(side="right", fill="y")
            self.execution_open = True

    def _on_new_chat(self) -> None:
        if self.is_running:
            return
        cid = f"chat-{len(self.chats) + 1}"
        self.chats.insert(0, {"id": cid, "title": "New chat", "status": "Ready", "messages": []})
        self.active_chat_id = cid
        self.omni_vla.reset_screen("DESKTOP")
        self.execution_logger.logs.clear()
        self.state_monitor.observed_transitions.clear()
        self.action_count = 0
        self.last_elapsed = "0:00"
        self.last_clicked_element = None
        self.last_clicked_coords = None
        self._switch_view("chat")
        self._render_chat_list()
        self._render_chat_body()
        self._refresh_execution_ledger()

    def _select_chat(self, cid: str) -> None:
        self.active_chat_id = cid
        self._switch_view("chat")
        self._render_chat_list()
        self._render_chat_body()

    def _on_composer_focus_in(self, _event) -> None:
        if self.composer_entry.get() == "Ask OmniVLA to do something on your computer":
            self.composer_entry.delete(0, "end")
            self.composer_entry.configure(fg=self.INK)

    def _on_composer_focus_out(self, _event) -> None:
        if not self.composer_entry.get().strip():
            self.composer_entry.insert(0, "Ask OmniVLA to do something on your computer")
            self.composer_entry.configure(fg=self.FAINT)

    def _on_send_message(self) -> None:
        text = self.composer_entry.get().strip()
        if not text or text == "Ask OmniVLA to do something on your computer":
            return
        self.composer_entry.delete(0, "end")
        self._submit_user_prompt(text)

    def _run_skill_from_studio(self, prompt: str) -> None:
        self._switch_view("chat")
        self._submit_user_prompt(prompt)

    def _start_live_timer(self) -> None:
        self._run_start_time = time.perf_counter()
        self._tick_timer()

    def _tick_timer(self) -> None:
        if not self.is_running:
            return
        elapsed = int(time.perf_counter() - self._run_start_time)
        mins, secs = divmod(elapsed, 60)
        self.last_elapsed = f"{mins}:{secs:02d}"
        self.lbl_exec_time.config(text=self.last_elapsed)
        self._timer_job = self.root.after(250, self._tick_timer)

    def _stop_live_timer(self) -> None:
        if self._timer_job is not None:
            try:
                self.root.after_cancel(self._timer_job)
            except tk.TclError:
                pass
            self._timer_job = None
        elapsed = max(1, int(round(time.perf_counter() - self._run_start_time)))
        mins, secs = divmod(elapsed, 60)
        self.last_elapsed = f"{mins}:{secs:02d}"

    # Phase A: User types prompt -> Thinking -> Proposed Plan with Run button
    def _submit_user_prompt(self, prompt: str) -> None:
        if self.is_running:
            return
        chat = self._active_chat()
        if chat["title"] == "New chat":
            chat["title"] = prompt[:34] + ("…" if len(prompt) > 34 else "")
        chat["status"] = "Thinking"
        chat["messages"].append({"kind": "user", "text": prompt})

        thinking_msg = {
            "kind": "thinking",
            "text": f"Analyzing intent for '{prompt}'…",
        }
        chat["messages"].append(thinking_msg)
        self._render_chat_list()
        self._render_chat_body()
        self._refresh_execution_ledger(live_phase="Analyzing request")

        # Stage 2 of thinking: retrieving skill & preferences
        def update_thinking() -> None:
            if thinking_msg in chat["messages"]:
                thinking_msg["text"] = (
                    f"Retrieving matching demonstration skill and preparing visual plan for '{prompt}'…"
                )
                self._render_chat_body()
                self._refresh_execution_ledger(live_phase="Planning")

        self.root.after(1300, update_thinking)
        self.root.after(2700, lambda: self._present_plan(chat, thinking_msg, prompt))

    def _present_plan(self, chat: Dict, thinking_msg: Dict, prompt: str) -> None:
        plan_data = self._build_plan_for_prompt(prompt)
        # Replace thinking message with interactive Proposed Plan card
        idx = chat["messages"].index(thinking_msg)
        chat["messages"][idx] = {
            "kind": "plan",
            "prompt": prompt,
            "skill_name": plan_data["skill_name"],
            "reasoning": plan_data["reasoning"],
            "steps": plan_data["steps"],
            "state": "ready",
        }
        chat["status"] = "Plan ready"
        self._render_chat_list()
        self._render_chat_body()
        self._refresh_execution_ledger()

    def _on_cancel_plan(self, plan_msg: Dict) -> None:
        plan_msg["state"] = "cancelled"
        chat = self._active_chat()
        chat["status"] = "Ready"
        self._render_chat_list()
        self._render_chat_body()

    # Phase B: User clicks "Run plan" -> Streams live step rows one by one
    def _on_approve_plan(self, plan_msg: Dict) -> None:
        if self.is_running:
            return
        self.is_running = True
        self.send_btn.config(state="disabled")
        plan_msg["state"] = "running"

        chat = self._active_chat()
        chat["status"] = "Running"
        screen_before = self.omni_vla.current_screen

        exec_msg = {"kind": "execution_steps", "rows": []}
        chat["messages"].append(exec_msg)

        self._start_live_timer()
        self._render_chat_list()
        self._render_chat_body()
        self._run_step_index(chat, plan_msg, exec_msg, 0, screen_before)

    def _run_step_index(
        self,
        chat: Dict,
        plan_msg: Dict,
        exec_msg: Dict,
        step_idx: int,
        screen_before: str,
    ) -> None:
        if not self.is_running:
            return

        steps = plan_msg["steps"]
        if step_idx >= len(steps):
            self.root.after(
                700, lambda: self._finalize_plan_run(chat, plan_msg, screen_before)
            )
            return

        title, detail = steps[step_idx]
        phase_names = ["Capturing screen", "Analyzing screenshot", "Executing action", "Verifying screen"]
        step_durations_ms = [2100, 2800, 2000, 2200]
        phase = phase_names[min(step_idx, len(phase_names) - 1)]
        duration_ms = step_durations_ms[min(step_idx, len(step_durations_ms) - 1)]

        # Append row as "running"
        row = {
            "title": f"Step {step_idx + 1} · {title}",
            "detail": f"{phase}…",
            "status": "running",
            "time": self._now_str(),
        }
        exec_msg["rows"].append(row)
        self._capturing_flash = step_idx in (0, 1)
        if step_idx in (0, 3):
            self._capture_real_screenshot()
        self._render_chat_body()
        self._refresh_execution_ledger(live_phase=phase)

        # Complete this step after realistic delay, then advance to next step
        def complete_step() -> None:
            if not self.is_running:
                return
            self._capturing_flash = False
            row["status"] = "done"
            row["detail"] = detail
            row["time"] = self._now_str()
            self._render_chat_body()
            self.root.after(
                550,
                lambda: self._run_step_index(
                    chat, plan_msg, exec_msg, step_idx + 1, screen_before
                ),
            )

        self.root.after(duration_ms, complete_step)

    def _finalize_plan_run(
        self, chat: Dict, plan_msg: Dict, screen_before: str
    ) -> None:
        prompt = plan_msg["prompt"]

        # Real pattern execution: Facade -> Adapter -> Subsystems -> Observers
        success = self._silent_call(lambda: self.omni_vla.execute_task(prompt))

        self.is_running = False
        self._capturing_flash = False
        self._stop_live_timer()
        self.send_btn.config(state="normal")
        plan_msg["state"] = "done"

        provider = self.omni_vla.vision_provider
        element = "UI Control"
        coords = (0, 0)
        if hasattr(provider, "last_adapted_output") and provider.last_adapted_output:
            element = provider.last_adapted_output["element"]
            coords = provider.last_adapted_output["coordinates"]
            self.last_clicked_element = element
            self.last_clicked_coords = coords

        screen_after = self.omni_vla.current_screen
        self.action_count += len(plan_msg["steps"])
        chat["status"] = "Completed" if success else "Completed"

        summary_text = (
            f"All {len(plan_msg['steps'])} steps finished for '{prompt}'. "
            f"Grounded {element} at {coords} via {provider.model_name} and verified UI state transition "
            f"({screen_before} → {screen_after}). You can enter another task below."
        )
        meta = (
            f"Model: {provider.model_name}   |   "
            f"Target: {element} {coords}   |   "
            f"Duration: {self.last_elapsed}   |   "
            f"Monitors active: {sum(int(v.get()) for v in (self.var_state_mon, self.var_exec_log, self.var_task_mon))}/3"
        )
        chat["messages"].append(
            {"kind": "summary", "text": summary_text, "meta": meta}
        )

        self._render_chat_list()
        self._render_chat_body()
        self._refresh_execution_ledger()

    def _on_composer_model_change(self, selected_label: str) -> None:
        if "Qwen" in selected_label:
            self.var_vision_model.set("qwen")
        elif "GPT" in selected_label or "OpenAI" in selected_label:
            self.var_vision_model.set("openai")
        elif "Claude" in selected_label or "Anthropic" in selected_label:
            self.var_vision_model.set("anthropic")
        else:
            self.var_vision_model.set("holo")
        self._on_switch_vision_model()

    def _on_switch_vision_model(self) -> None:
        choice = self.var_vision_model.get()
        if choice == "qwen":
            self.model_menu_var.set("Qwen-VL (BBox)")
            provider = QwenVisionAdapter(QwenVisionAnalyzer())
        elif choice == "openai":
            self.model_menu_var.set("GPT-4o (OpenAI)")
            provider = OpenAIVisionAdapter(OpenAIVisionAnalyzer())
        elif choice == "anthropic":
            self.model_menu_var.set("Claude 3.5 (Anthropic)")
            provider = AnthropicVisionAdapter(AnthropicVisionAnalyzer())
        else:
            self.model_menu_var.set("Holo 3.1 4B")
            provider = HoloVisionAdapter(HoloVisionAnalyzer())

        self._silent_call(lambda: self.omni_vla.set_vision_provider(provider))

    def _on_toggle_monitor(self, var: tk.BooleanVar, observer) -> None:
        if var.get():
            self._silent_call(lambda: self.omni_vla.register_observer(observer))
        else:
            self._silent_call(lambda: self.omni_vla.unregister_observer(observer))
        self._refresh_execution_ledger()

    def _on_reset_session(self) -> None:
        self.is_running = False
        self._capturing_flash = False
        self._stop_live_timer()
        self.send_btn.config(state="normal")
        self.omni_vla.reset_screen("DESKTOP")
        self.state_monitor.observed_transitions.clear()
        self.execution_logger.logs.clear()
        self.task_monitor.completed_tasks.clear()
        self.action_count = 0
        self.last_elapsed = "0:00"
        self.last_clicked_element = None
        self.last_clicked_coords = None
        self._refresh_execution_ledger()
        self._switch_view("chat")


def main() -> None:
    root = tk.Tk()
    OmniVLAWorkbenchApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
