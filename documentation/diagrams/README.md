# OmniVLA UML Diagrams (Current Implementation)

These diagrams were derived from the executable Python and JavaScript paths, not from the product name or design narrative. The traced entry point is `run_agent_gui.py -> cogniagent.gui.app.main()`: it starts the local HTTP command center on port 8000, launches the default VLA service on port 8089, and opens the Electron console. The planner service on port 8090 is started on demand.

## Identified architecture style

OmniVLA is a **hybrid local client-server system with layered control/orchestration and an agent-based perception-action-verification loop**. The Electron/PWA clients use a local REST control plane; the control plane coordinates local inference processes, a stateful desktop agent, native Windows I/O, optional cloud VLA providers, direct tools, and several local persistence technologies. It is not implemented as a business microservice system.

## 1.1 Use Case Diagram

[Complete standalone PlantUML source](1.1-use-case-diagram.puml)

This diagram shows the local operator and optional paired LAN operator using chat, plan approval, supervised execution, chat/history, settings, memory, and skill facilities. Planner/VLA services, Windows applications, direct lookup services, and Windows notifications are modeled as supporting external actors.

## 1.2 Activity Diagram

[Complete standalone PlantUML source (detailed)](1.2-activity-diagram.puml) · [Report-sized PlantUML source (4 swimlanes)](1.2-activity-diagram-report.puml)

This diagram follows a request from validation and planning (including cancellation and bounded planner tools) through the direct-answer versus desktop-plan decision. The desktop branch includes approval/risk gates, model retries, pre-dispatch freshness checks, action blocking, HITL approvals/clarifications, after-action and final visual completion verification, planner step-budget enforcement, SQLite snapshot persistence, skill-outcome and recovery-checkpoint recording, summary generation, and notification.

## 1.3 Sequence Diagram

[Complete standalone PlantUML source](1.3-sequence-diagram.puml)

This diagram traces the main reviewed desktop-task use case across the command center, HTTP handler, planner, execution worker, agent, VLM engine, action router, Windows desktop, verifier, and stores. Its loop reflects the actual screenshot -> validated tool call -> Win32 action -> after-screen verification cycle.

## 1.4 Software Architecture Diagram

[Complete standalone PlantUML source](1.4-software-architecture-diagram.puml)

This component view presents the implemented hybrid architecture and its process boundaries. It distinguishes presentation clients, the local control plane, orchestration, the agent runtime, model services, Windows/external integrations, and polyglot local storage.

## 1.5 Class Diagram

[Complete standalone PlantUML source](1.5-class-diagram.puml)

This diagram includes the architecturally important runtime, memory, control-plane, and skills classes that are instantiated or reached by current APIs. Module-level workers and Win32 functions are shown as dependencies rather than converted into invented classes.

## 1.6 Database / Data-Storage Diagram

[Complete standalone PlantUML source](1.6-database-diagram.puml)

The application does not use one relational database. Chats/settings/audit data use atomic JSON, conversation recall uses SQLite FTS5, episodic recall uses ChromaDB, profile data uses JSON, and skills use Markdown files with YAML frontmatter; optional videos and rotating logs are separate files.

## 1.7 Collaboration / Communication Diagram

[Complete standalone PlantUML source](1.7-collaboration-diagram.puml)

This object-level communication diagram numbers the calls in the primary desktop workflow. The 4.x messages repeat for each execution step, including operator intervention, native action dispatch, visual verification, persistence, and recovery feedback.

## 1.8 Design Patterns Class Diagram (OOSE Chapter 6)

[Complete standalone PlantUML source](1.8-design-patterns-diagram.puml)

This diagram maps the twelve object-oriented design patterns from Lethbridge & Laganière Chapter 6 (*Abstraction-Occurrence* and its *Square Variant*, *General Hierarchy*, *Player-Role*, *Singleton*, *Observer*, *Delegation*, *Adapter*, *Façade*, *Immutable*, *Read-Only Interface*, *Proxy*, and *Factory*) to the concrete classes, stereotypes, and associations implemented in OmniVLA. See [`../38_Design_Patterns_Chapter6_Application.md`](../38_Design_Patterns_Chapter6_Application.md) for the full pattern-by-pattern analysis (Context, Problem, Forces, Solution, and Antipatterns avoided).

## Confirmed implementation boundaries

- `UIAutomationGrounder` is present in `cogniagent/perception/uia_grounding.py`, but the active `CogniAgent`/`ActionRouter` path never instantiates it; it is therefore not shown as an active execution component.
- `TeachingRecorder` exists for compatibility, while the HTTP demonstration endpoints actually use `NativeObservationRecorder` plus `ObservationLearner`.
- `gui_server.py` and `cogniagent/gui/html_assets.py` are compatibility shims, not separate servers or UI architectures.
- `start_holo3.1.ps1` is a standalone llama-server launcher (default port 8080); the main application path uses the managed services on ports 8089 and 8090.
- `/api/reexecute` appears in the POST allowlist but has no dispatch branch and currently returns the final 410 response; no re-execute use case was invented for it.
- Optional packages such as Exa/DDGS, Trafilatura, Winotify, and pywinauto are guarded at runtime. The diagrams show only the integrations actually called by active paths and label optional alternatives accordingly.
