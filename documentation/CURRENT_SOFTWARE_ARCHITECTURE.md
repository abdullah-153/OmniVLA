# OmniVLA Current Software Architecture

This document describes the active implementation traced from `run_agent_gui.py` through the HTTP control plane, planner, reviewed execution path, visual agent loop, native Windows input, verification, persistence, and recovery. It intentionally groups implementation details into a small number of architectural components suitable for an FYP report and defense.

The matching PlantUML source is [`diagrams/1.4-software-architecture-diagram.puml`](diagrams/1.4-software-architecture-diagram.puml).

## 1. Architecture Summary

OmniVLA is a local, layered desktop-agent application. The user works through the web command center, normally hosted inside an Electron desktop shell. The interface sends the user's request to a Python HTTP backend. The backend validates the request, stores the chat state, and starts the CPU-based planner.

The planner receives recent conversation history and selected context from memory or bounded background tools. It can return either a direct informational answer or a structured desktop plan. A direct answer returns to the interface without starting desktop automation. A desktop plan is stored and shown to the user with its expected output, success criteria, risk information, and action budget. Procedural skill matching happens later when an approved desktop run starts.

After explicit approval, the backend commits the approval state and starts one execution worker. The worker constructs `CogniAgent`, which retrieves any relevant skill, personal context, and successful episodic guidance. During each execution step, the VLA captures the current desktop, reasons from the screenshot, and returns one schema-validated action. The agent applies stop, pause, repetition, risk, and human-intervention checks before sending that action to the router. The router validates the action again, converts normalized coordinates to screen pixels, and dispatches native Windows input.

After every action, the agent captures the desktop again and checks whether the screen changed as expected. The result is returned to the VLA as the next step's feedback. When the VLA proposes successful termination, a fresh visual completion check tests the expected output and success criteria. If visual evidence is inconclusive, the user is asked to confirm. Progress, results, checkpoints, and bounded metrics are persisted and displayed in the interface.

If a run fails or is stopped, OmniVLA saves a bounded checkpoint. A retry does not blindly replay the previous inputs: the backend asks the planner to create a fresh recovery plan that begins by inspecting the current state. The recovery plan must pass through the same user review and approval gate before execution.

## 2. Major Components

### 2.1 Operator Interface — Core

- **Purpose:** Accept tasks, display answers and plans, collect approvals or human input, and show live execution status.
- **Main files:** `cogniagent/gui/web/index.html`, `cogniagent/gui/web/app.js`, `console-app/main.js`, `overlay-app/renderer.js`.
- **Input:** User requests, approvals, denials, OTP/clarification responses, pause/stop commands, and settings changes.
- **Output:** Authenticated REST requests to the backend and a visual presentation of plans, screenshots, progress, receipts, and results.
- **Communicates with:** Backend & Control Plane; indirectly the Review & Safety Gate through backend endpoints.

### 2.2 Backend & Control Plane — Core

- **Purpose:** Provide the local HTTP API, authenticate local or paired clients, validate requests, coordinate chat/plan/run lifecycles, and expose status.
- **Main files:** `cogniagent/gui/server.py`, `cogniagent/gui/control_plane.py`, `cogniagent/gui/state_store.py`.
- **Input:** REST requests from the UI, planner responses, agent progress callbacks, execution results, and recovery requests.
- **Output:** Planner jobs, approved execution jobs, intervention messages, status payloads, and persisted state snapshots.
- **Communicates with:** Operator Interface, Planning & Orchestration, Review & Safety Gate, Agent Runtime, and Local Persistence.

### 2.3 Planning & Orchestration — Core

- **Purpose:** Start/manage the local model services, build bounded planner prompts, optionally coordinate background tools, and turn a request into either an answer or a candidate desktop plan.
- **Main files:** `cogniagent/gui/server_manager.py`, `cogniagent/runtime/planner_context.py`, `cogniagent/runtime/cancellation.py`, `cogniagent/tools/gateway.py`.
- **Input:** Validated user request, recent chat history, recalled context, recovery context, and tool results.
- **Output:** Direct answer or parsed desktop plan containing executable guidance, expected output, success criteria, and a prescribed step budget.
- **Communicates with:** Backend & Control Plane, Context & Guidance Services, and the CPU planner llama.cpp service on port 8090.

### 2.4 Context & Guidance Services — Supporting

- **Purpose:** Supply only relevant personal/project context, conversation recall, episodic experience, procedural skills, and bounded background information.
- **Main files:** `cogniagent/memory/user_profile.py`, `cogniagent/memory/chats_rag.py`, `cogniagent/memory/episodic_memory.py`, `cogniagent/skills/skill_registry.py`, and `cogniagent/tools/`.
- **Input:** Current request or execution objective, stored memory/skills, tool queries, and completed run outcomes.
- **Output:** Planner/VLA context, matched skill guidance, recalled experience, background lookup results, and receipts.
- **Communicates with:** Planning & Orchestration, Agent Runtime, Local Persistence, local files, search/web sources, and Windows notifications.

### 2.5 Review & Safety Gate — Core

- **Purpose:** Ensure that plans and high-impact actions do not execute without the required validation and operator decision.
- **Main files:** `cogniagent/gui/control_plane.py`, `cogniagent/gui/server.py`, `cogniagent/gui/interventions.py`, and safety checks in `cogniagent/agent.py` and `cogniagent/execution/router.py`.
- **Input:** Candidate plan, current policy, task-level risk, proposed action, exact intervention identity, and the user's response.
- **Output:** Approved execution policy, continue/block decision, or a human-supplied clarification/verification value.
- **Communicates with:** Operator Interface through the backend, Backend & Control Plane, Agent Runtime, and Action Routing.

### 2.6 Agent Runtime — Core

- **Purpose:** Run one approved desktop task as a bounded sequence of perceive, decide, check, act, and verify steps.
- **Main files:** `cogniagent/gui/app.py`, `cogniagent/agent.py`.
- **Input:** Approved objective and reviewed plan, step budget, expected output, success criteria, context/skill guidance, VLA actions, and action results.
- **Output:** Action requests, intervention requests, step progress, final status, completion evidence, memory episodes, and a bounded recovery checkpoint.
- **Communicates with:** Backend & Control Plane, Context & Guidance Services, Review & Safety Gate, Visual Perception & Verification, and Action Routing & Native Input.

### 2.7 Visual Perception & Verification — Core

- **Purpose:** Observe the current desktop, let the VLA select one structured action, measure after-action screen change, and independently check final success criteria.
- **Main files:** `cogniagent/perception/vlm_engine.py`, `cogniagent/perception/verification.py`.
- **Input:** Desktop screenshots, approved task and guidance, recent execution feedback, expected output, and success criteria.
- **Output:** Schema-validated VLA action, screenshot/focus metadata, screen-difference result, and final visual completion evidence.
- **Communicates with:** Agent Runtime, Windows Desktop & Applications, and the local Holo VLA service on port 8089 or an optional configured cloud VLA.

### 2.8 Action Routing & Native Input — Core

- **Purpose:** Validate a proposed action, map model coordinates to the captured monitor, apply input safety checks, and dispatch native Windows operations.
- **Main files:** `cogniagent/execution/router.py`, `cogniagent/execution/win32_input.py`.
- **Input:** Structured action, original screenshot dimensions/origin, focus metadata, and cancellation/pause state.
- **Output:** Native mouse, keyboard, clipboard, or window-control operations plus a dispatch result returned to the agent.
- **Communicates with:** Agent Runtime, Review & Safety Gate, and Windows Desktop & Applications.

### 2.9 Windows Desktop & Applications — External Environment

- **Purpose:** Provide the real visible application state on which OmniVLA operates.
- **Main implementation:** External Windows applications and the Windows desktop session.
- **Input:** Native input events from OmniVLA.
- **Output:** Updated screen pixels, focus/window state, dialogs, and visible task results.
- **Communicates with:** Action Routing & Native Input and Visual Perception & Verification.

### 2.10 Local Persistence — Supporting

- **Purpose:** Keep recoverable application state, memory, skills, and bounded outcome records on the local machine.
- **Main files:** `cogniagent/gui/state_store.py`, `cogniagent/memory/episodic_memory.py`, `cogniagent/memory/chats_rag.py`, `cogniagent/memory/user_profile.py`, `cogniagent/skills/skill_registry.py`.
- **Input:** Chat/plan/run snapshots, recovery checkpoints, preferences, recalled conversations, episodes, skills, revisions, and outcomes.
- **Output:** Latest valid state and relevant records for planning or execution.
- **Communicates with:** Backend & Control Plane and Context & Guidance Services.

## 3. Core Runtime Flow

### Normal desktop task

`User → Operator Interface → Backend/API → Planner → Context Retrieval → Planner → Backend/API → Plan Review → User Approval → Safety Gate → Agent Runtime → VLA Perception → Action Router → Windows Desktop → Screenshot Verification → Agent Runtime → Backend/API → Operator Interface`

Step-by-step:

1. `cogniagent.gui.app.main()` starts the HTTP server on port 8000, pre-starts the default VLA service on port 8089, and opens the Electron command center. The CPU planner starts only when needed.
2. The UI sends the user's message to `POST /api/chat`.
3. `WebUIRequestHandler` validates and persists the request, then starts a background planning thread.
4. `run_planner_chat()` starts the CPU planner on port 8090, gathers relevant context, optionally uses bounded planner tools, and produces a response.
5. `parse_agentic_plan()` decides whether the response is a normal answer or a desktop plan.
6. A normal answer is displayed immediately. A desktop plan is stored with its expected output, success criteria, and step budget.
7. The UI shows the plan and risk information. The user approves it through `POST /api/confirm`.
8. The backend confirms that the approved plan and policy have not changed, persists the approval, and starts the execution worker.
9. `execute_agent_task()` constructs `CogniAgent`, attaches callbacks, and starts `run_task()`.
10. `CogniAgent` retrieves relevant skill, personal-profile, and optional episodic guidance.
11. `VLMEngine.reason()` captures the current screen and asks the VLA for exactly one validated action.
12. The agent checks stop/pause state, repeated actions, action risk, and any need for human intervention.
13. `ActionRouter` validates the action and uses `win32_input.py` to dispatch it to Windows.
14. The agent captures the screen again. `ScreenVerifier` compares before/after frames and returns the outcome to the next VLA step.
15. Steps 11–14 repeat until the task terminates, fails, is stopped, or reaches its reviewed budget.
16. Before successful completion, `VLMEngine.verify_completion()` uses a fresh screenshot to check the expected output and every success criterion. Inconclusive evidence requires operator confirmation.
17. The backend persists the final result and checkpoint data, updates the UI, and records optional episodic/skill outcomes.

### Recovery path

`Failed/Stopped Run → Saved Checkpoint → Backend Recovery Request → Planner Creates Fresh Plan → User Reviews Again → Normal Execution Flow`

The previous action list is treated as uncertain historical evidence. It is never directly replayed as proof that an external effect occurred.

## 4. Supporting and Extended Features

### Under Context & Guidance Services

- Personal and project memory with scoped preferences and linked entities.
- Opt-in chat recall through SQLite FTS5.
- Opt-in episodic memory through ChromaDB.
- Deterministic skill matching and prompt guidance.
- Background browser search, webpage reading, file discovery, local text reading/search, and Windows notifications.
- Skill teaching, synthesis, revision history, restoration, and per-version outcomes.

### Under Planning & Orchestration

- Planner token measurement and context fitting.
- Up to three model-directed planner tool calls.
- Cooperative planner cancellation.
- Tool and personal-context receipts.
- On-demand CPU planner startup and model process management.

### Under Backend, Safety, and Persistence

- Transactional SQLite chat snapshots with bounded history and backup recovery.
- Local session authentication, optional paired LAN access, and remote-control policy.
- Audit events and bounded execution metrics.
- Recovery-plan construction from failed/stopped checkpoints.
- Pause, stop, OTP entry, action approval, and completion confirmation.

### Under the Operator Interface

- Electron execution overlay.
- Safe clickable HTTP/HTTPS citations.
- Skill editor/history UI, memory management, receipts, and execution evidence.
- Optional paired LAN/PWA viewer.

### Optional execution extensions

- OpenAI or Anthropic can replace the local VLA when explicitly configured.
- Screen recording is optional and does not define the core agent loop.
- `UIAutomationGrounder` exists in the repository but is not instantiated in the active `CogniAgent` execution path, so it is not part of the main architecture diagram.

## 5. PlantUML Architecture Diagram

The report-ready diagram is maintained in [`diagrams/1.4-software-architecture-diagram.puml`](diagrams/1.4-software-architecture-diagram.puml). It contains ten architectural boxes: eight core/external runtime components and two supporting components. Recently added capabilities are grouped inside their architectural parent instead of being drawn as separate systems.

## 6. Defense Study Version

### One-sentence explanation for each box

1. **Operator Interface:** It lets the user submit a task, review the plan, control execution, and see the result.
2. **Backend & Control Plane:** It validates requests and coordinates chats, planning, approval, execution, status, and recovery.
3. **Planning & Orchestration:** It uses the CPU planner and relevant context to produce either an answer or a reviewable desktop plan.
4. **Context & Guidance Services:** It supplies useful memory, skill guidance, and bounded background information to the planner or agent.
5. **Review & Safety Gate:** It blocks execution until required approvals and risk checks have passed.
6. **Agent Runtime:** It controls the complete step-by-step desktop task loop after the plan has been approved.
7. **Visual Perception & Verification:** It reads screenshots, selects structured actions, and checks whether actions and final outcomes are visibly successful.
8. **Action Routing & Native Input:** It converts an approved structured action into safe Windows mouse, keyboard, clipboard, or window operations.
9. **Windows Desktop & Applications:** It is the real environment that changes when OmniVLA performs actions.
10. **Local Persistence:** It stores chats, plans, checkpoints, memories, skills, and bounded outcomes for later use and recovery.

### What each important arrow passes

- **User → Interface:** The task, plan decision, or requested human input.
- **Interface → Backend:** Authenticated API requests such as chat, approve, pause, stop, or intervention response.
- **Backend → Planner:** A validated request with recent conversation or a recovery checkpoint.
- **Planner ↔ Context Services:** Relevant memory/skill guidance goes in; bounded tool results come back.
- **Planner → Backend:** Either a conversational answer or a candidate desktop plan.
- **Backend → Interface:** The answer, review card, execution status, evidence, or result.
- **Backend → Safety Gate:** The reviewed plan, active safety policy, risk result, and user's approval.
- **Safety Gate → Agent:** The approved objective, plan, step budget, expected output, and success criteria.
- **Agent ↔ Context Services:** The agent receives skill/profile/experience guidance and later records outcomes.
- **Agent → Visual Perception:** The objective and recent execution feedback for the next screenshot-based decision.
- **Desktop → Visual Perception:** The current or after-action screenshot and focus state.
- **Visual Perception → Agent:** One validated action or visual completion evidence.
- **Agent ↔ Safety Gate:** A high-impact action or clarification request goes out; approval, denial, or user input comes back.
- **Agent → Action Router:** The approved structured action plus screenshot dimensions and origin.
- **Action Router → Desktop:** Native mouse, keyboard, clipboard, or window-control input.
- **Action Router → Agent:** Whether dispatch succeeded and what happened at the input boundary.
- **Agent → Backend:** Live progress, final status, completion evidence, and a bounded recovery checkpoint.
- **Backend ↔ Local Persistence:** Transactional state snapshots are written and the newest valid state is read.

## 7. Important Files to Study

### MUST understand properly

1. `cogniagent/gui/server.py` — API routes and the complete request → plan → approval → run → recovery lifecycle.
2. `cogniagent/gui/server_manager.py` — planner/model process management, prompt construction, background tools, and plan parsing.
3. `cogniagent/gui/app.py` — application startup, model/Electron lifecycle, execution worker, callbacks, and final result persistence.
4. `cogniagent/agent.py` — the central VLA execution loop and its safety/verification decisions.
5. `cogniagent/perception/vlm_engine.py` — screenshot capture, VLA request, structured action schema, and final completion verification.
6. `cogniagent/execution/router.py` — action validation, coordinate conversion, action-level risk checks, and dispatch selection.
7. `cogniagent/perception/verification.py` — after-action screen-difference verification and stagnation detection.
8. `cogniagent/gui/control_plane.py` — deterministic request validation, safety policy, task risk, and pairing rules.

### Know the purpose only

9. `cogniagent/gui/web/app.js` — browser-side API calls, plan review, monitoring, controls, and supporting UI features.
10. `cogniagent/execution/win32_input.py` — low-level native Windows mouse, keyboard, focus, and clipboard operations.
11. `cogniagent/memory/user_profile.py` — personal/project context selection and learning.
12. `cogniagent/skills/skill_registry.py` — deterministic skill discovery, matching, revisions, and outcome tracking.
