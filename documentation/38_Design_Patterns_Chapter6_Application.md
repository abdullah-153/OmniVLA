# 38. Applying Object-Oriented Design Patterns (Chapter 6 OOSE) to OmniVLA

This document maps every section and design pattern from **Chapter 6: Using Design Patterns** (*Object-Oriented Software Engineering: Practical Software Development using UML and Java*, Lethbridge & Laganière, 2005) directly to the **OmniVLA** codebase (`cogniagent/`).

The companion standalone PlantUML class diagram is located at [`diagrams/1.8-design-patterns-diagram.puml`](diagrams/1.8-design-patterns-diagram.puml).

---

## 6.1 Introduction to Patterns & Pattern Description Format (Slides 2–3)

In Lethbridge & Laganière (Chapter 6.1), a **design pattern** is defined as the outline of a reusable solution to a general problem encountered in a particular context. Every pattern in this document is analyzed for OmniVLA using the textbook's standard seven-part template:

1. **Context:** The general situation in OmniVLA's domain or software architecture in which the pattern applies.
2. **Problem:** The main design difficulty raised by that situation.
3. **Forces:** The competing constraints, safety requirements, hardware limits, or maintainability concerns that must be balanced.
4. **Solution:** How OmniVLA's classes, interfaces, and associations resolve the problem and balance the forces (with UML representation and code references).
5. **Antipatterns Avoided:** Inferior designs from the slides that would fail or degrade OmniVLA if used instead.
6. **Related Patterns:** Connected patterns within OmniVLA.
7. **Codebase References:** Exact Python modules and classes implementing the pattern.

### Summary Matrix: Chapter 6 Patterns in OmniVLA

| Slide Section | Design Pattern | Primary OmniVLA Classes / Modules | Architectural Role in OmniVLA |
| :--- | :--- | :--- | :--- |
| **6.2** | **Abstraction-Occurrence** *(+ Square Variant)* | `SkillDefinition` («AggregateAbstraction»), `SkillParameter` («PartAbstraction»), `Trajectory` / `ObservationDemonstration` («AggregateOccurrence»), `Episode` / `ObservedAction` («PartOccurrence») | Separates reusable skill blueprints and parameters from individual task execution trajectories and action episodes. |
| **6.3** | **General Hierarchy** | `VLMActionModel` («Node»), `SubAction` / primitive `*Args` («NonSuperiorNode»), `CompoundActionArgs` («SuperiorNode») | Models single primitive desktop actions vs. bounded multi-action sequences (`1..5` leaf `SubAction` items) without allowing infinite recursive nesting. |
| **6.4** | **Player-Role** | `OperatorSession` («Player») $\leftrightarrow$ `SupervisedRole` / `AutonomousRole` («Role»); `ManagedLlamaServer` («Player») $\leftrightarrow$ `VLAGroundingRole` (Port 8089) / `PlannerCriticRole` (Port 8090) | Allows sessions to switch safety/origin roles dynamically and `llama.cpp` server instances to play distinct cognitive roles without combinatorial subclasses. |
| **6.5** | **Singleton** | `OmniVLAConfig` (`config`), `PairingSession` (`PAIRING_SESSION`), `InterventionBroker` (`INTERVENTION_BROKER`) | Guarantees a single source of runtime configuration, one active LAN pairing token authority, and serialized access to the single physical Windows mouse/keyboard. |
| **6.6** | **Observer** | `CogniAgent` («ConcreteObservable») $\leftrightarrow$ `GUIExecutionWorker` / `StateStore` («ConcreteObserver»); `NativeObservationRecorder` $\leftrightarrow$ `ObservationLearner` | Decouples the core vision-action loop from the HTTP server, SQLite state persistence, and Electron UI via event callbacks (`on_status_change`, `on_step_complete`). |
| **6.7** | **Delegation** | `ActionRouter` («Delegator») $\rightarrow$ `win32_input` («Delegate»); `SkillSynthesizer` («Delegator») $\rightarrow$ `TeachingToSkillCompiler` («Delegate») | Reuses low-level Win32 OS input dispatch and deterministic demonstration compilation without inappropriate inheritance. |
| **6.8** | **Adapter** | `VLMEngine` («Adapter») $\rightarrow$ `LlamaCppOpenAIClient` / `AnthropicMessagesAPI` («Adaptee»); `browser_search` $\rightarrow$ `Exa` / `DDGS` | Provides a single polymorphic `reason(task, messages)` interface across local `llama.cpp` GGUF models, OpenAI Vision, and Anthropic Claude APIs. |
| **6.9** | **Façade** | `PersonalToolGateway` («Facade») wrapping `cogniagent/tools/*`; `CogniAgent` («Facade») wrapping perception, routing, verification, memory, and skills | Exposes a single validated `.run(name, arguments)` entry point for 6 planner tools, and a single `.run_task(task, max_steps)` entry point for the GUI worker. |
| **6.10** | **Immutable** | `ToolResult` (`@dataclass(frozen=True)`), SHA-256 content-addressed skill revisions in `.history/<sha256>.md` | Prevents post-creation mutation of cached tool outputs and historical skill snapshots, ensuring audit integrity and thread safety. |
| **6.11** | **Read-Only Interface** | `PairingSession.public_payload()` vs `rotate()`/`local_payload()`; `InterventionBroker.snapshot()` vs `open()`/`submit()`; `UserProfileMemory.get_planner_context()` | Allows unprivileged status endpoints, LAN viewers, and LLM prompts to inspect state safely while restricting state mutation to privileged local controllers. |
| **6.12** | **Proxy** | `PersonalToolGateway._cache` (Caching Proxy); `server_manager` on-demand CPU Planner startup on port 8090 (Virtual/Heavyweight Proxy); `EpisodicMemory` lazy ChromaDB init | Avoids loading heavyweight 4B GGUF models or repeating expensive web/filesystem I/O until strictly needed. |
| **6.13** | **Factory** | `TOOL_MODELS` / `native_tool_definitions()` schema factory; `SkillDefinition.from_markdown()` / `from_dict()`; `TeachingToSkillCompiler` | Delegates instantiation of concrete validated action schemas and `SkillDefinition` objects from untrusted JSON or Markdown files. |

---

## 6.2 The Abstraction-Occurrence Pattern & Square Variant (Slides 4–7)

### Pattern Description in OmniVLA

- **Context:**
  - In OmniVLA's procedural skill and episodic memory domain (`cogniagent/skills/` and `cogniagent/memory/`), the system stores reusable desktop procedures (e.g., *"Open Notepad and save note"*, *"Search in preferred browser"*) alongside many individual task executions and recorded demonstrations of those procedures.
  - Furthermore, each procedure is composed of parameterized steps, while each execution trajectory is composed of concrete timestamped actions (`Episode` / `ObservedAction`).
- **Problem:**
  - What is the best way to represent reusable procedural skills, their parameters, and their repeated runtime executions/trajectories in a class diagram without duplicating shared procedural metadata?
- **Forces:**
  - We want to represent every execution run (`Trajectory`, `outcomes` table row) and individual step (`Episode`, `ObservedAction`) with its own runtime metrics (`timestamp`, `execution_time_ms`, `success`, `verification`, `action_args`), without duplicating the skill's `title`, `description`, `triggers`, `strategy`, `visual_landmarks`, and `failure_recovery` across every run.
  - A skill can be updated or versioned (`revision` SHA-256) while retaining historical run outcomes per revision.
- **Solution (Basic & Square Variant):**
  - **Basic Abstraction-Occurrence:** `SkillDefinition` acts as the **«Abstraction»**, holding invariant metadata (`name`, `title`, `domain`, `triggers`, `strategy`, `visual_landmarks`, `failure_recovery`). Individual run records in `.outcomes.sqlite3` (`run_id`, `revision`, `success`, `duration_ms`, `steps`, `verification`) and execution `Trajectory` instances act as **«Occurrence»** objects linked $1 \leftrightarrow *$.
  - **Square Variant (Slide 7):**
    - `SkillDefinition` (**«AggregateAbstraction»**) $1 \leftrightarrow *$ `Trajectory` / `ObservationDemonstration` (**«AggregateOccurrence»**)
    - `SkillParameter` (**«PartAbstraction»**) $1 \leftrightarrow *$ `Episode` / `ObservedAction` (**«PartOccurrence»**)

```mermaid
classDiagram
    class SkillDefinition {
        <<AggregateAbstraction>>
        +str name
        +str title
        +str domain
        +List~str~ triggers
        +str strategy
        +str visual_landmarks
        +str failure_recovery
        +render_strategy(params) str
    }
    class SkillParameter {
        <<PartAbstraction>>
        +str name
        +str type
        +Any default_value
        +bool required
    }
    class Trajectory {
        <<AggregateOccurrence>>
        +str task
        +int total_time_ms
        +bool success
        +List~str~ app_sequence
    }
    class Episode {
        <<PartOccurrence>>
        +str goal
        +str action_type
        +List~str~ action_args
        +bool success
        +float timestamp
        +int execution_time_ms
    }

    SkillDefinition "1" o-- "*" SkillParameter : contains >
    Trajectory "1" o-- "1..*" Episode : contains >
    SkillDefinition "1" -- "*" Trajectory : instantiated in >
    SkillParameter "1" -- "*" Episode : bound to >
```

- **Antipatterns Avoided (Slide 6):**
  1. *Single Monolithic Class Antipattern:* Putting `strategy`, `triggers`, and `visual_landmarks` directly inside `Episode` or `Trajectory` without a separate `SkillDefinition` class — this would duplicate kilobytes of Markdown instructions inside ChromaDB for every single mouse click.
  2. *Subclasses per Occurrence Antipattern:* Creating separate Python subclasses like `class OpenNotepadSkill(SkillDefinition)` or `class SpotifyPlaySkill(SkillDefinition)` (analogous to `GulliversTravels` and `MobyDick` inheriting from `LibraryItem` on Slide 6). Instead, skills are data-driven instances of `SkillDefinition` loaded dynamically from `SKILL.md`.
  3. *Inverted Inheritance Antipattern:* Making `Trajectory` inherit from `SkillDefinition` (analogous to `LibraryItem` inheriting from `Title` on Slide 6).
- **Codebase References:**
  - `cogniagent/skills/skill_schema.py` (`SkillDefinition`, `SkillParameter`)
  - `cogniagent/skills/skill_registry.py` (`record_outcome`, `outcome_summary`)
  - `cogniagent/memory/episodic_memory.py` (`Trajectory`, `Episode`)
  - `cogniagent/skills/observation_learner.py` (`ObservationDemonstration`, `ObservedAction`)

---

## 6.3 The General Hierarchy Pattern (Slides 8–11)

### Pattern Description in OmniVLA

- **Context:**
  - In OmniVLA's visual perception engine (`cogniagent/perception/vlm_engine.py`), the Vision-Language-Action model (Holo-3.1) emits structured desktop actions validated by Pydantic schemas.
  - Most actions are atomic leaf operations (`click`, `double_click`, `right_click`, `move`, `type`, `key_press`, `scroll`, `wait`), which cannot contain subordinate actions.
  - However, for predictable multi-step UI interactions (such as clicking a field, typing text, and pressing Enter), OmniVLA supports a composite `CompoundActionArgs` (`compound_action`) that groups up to 5 subordinate actions in a single step.
- **Problem:**
  - How do we represent a hierarchy of validated VLM actions in which composite actions contain subordinate actions, while strictly preventing leaf actions from having subordinates (and preventing infinite recursive nesting that breaks local LLM JSON-schema grammars)?
- **Forces:**
  - All action schemas share common validation and dispatch properties (`tool_name`, coordinate bounds `[0, 1000]`, JSON schema export via `native_tool_definitions()`).
  - Leaf actions (`SubAction`, `ClickArgs`, `TerminateArgs`, `HITLInterventionArgs`) must never contain nested child actions.
  - `llama.cpp` grammar-constrained tool calling requires a bounded, non-recursive JSON schema (`$defs` inlined cleanly in `native_tool_definitions()`).
- **Solution:**
  - Apply the **General Hierarchy Pattern** (Slide 9):
    - **«Node»:** `BaseModel` VLM Action (`tool_name: str`)
    - **«NonSuperiorNode»:** Primitive leaf action schemas (`SubAction`, `ClickArgs`, `TypeArgs`, `KeyPressArgs`, `ScrollArgs`, `WaitArgs`, `TerminateArgs`, `HITLInterventionArgs`), which cannot have subordinates.
    - **«SuperiorNode»:** `CompoundActionArgs` (`tool_name: Literal["compound_action"]`), which aggregates `1..5` subordinate `SubAction` instances (`actions: list[SubAction] = Field(min_length=1, max_length=5)`).

```mermaid
classDiagram
    class VLMActionNode {
        <<Node>>
        +str tool_name
        +model_json_schema() dict
    }
    class PrimitiveSubAction {
        <<NonSuperiorNode>>
        +Literal tool_name
        +int x
        +int y
        +str text
        +str key
    }
    class TerminateArgs {
        <<NonSuperiorNode>>
        +Literal tool_name = "terminate"
        +Literal status
        +str reason
    }
    class CompoundActionArgs {
        <<SuperiorNode>>
        +Literal tool_name = "compound_action"
        +List~PrimitiveSubAction~ actions
    }

    VLMActionNode <|-- PrimitiveSubAction
    VLMActionNode <|-- TerminateArgs
    VLMActionNode <|-- CompoundActionArgs
    CompoundActionArgs "0..1" --> "1..5" PrimitiveSubAction : «subordinates» actions
```

- **Antipattern Avoided (Slide 11):**
  - *Taxonomic Over-Classification Antipattern:* Creating deep inheritance trees based on target application domains (e.g., `DesktopAction -> BrowserAction -> ChromeClickAction`, `OfficeAction -> WordClickAction`, analogous to `Recording -> AudioRecording -> JazzRecording / RockRecording` on Slide 11) where subclasses add no structural behavior.
- **Codebase References:**
  - `cogniagent/perception/vlm_engine.py` (`SubAction`, `CompoundActionArgs`, `TOOL_MODELS`, `native_tool_definitions()`)
  - `cogniagent/perception/uia_grounding.py` (Windows UI Automation control tree: container windows/panes vs. leaf buttons/edits)

---

## 6.4 The Player-Role Pattern (Slides 12–16)

### Pattern Description in OmniVLA

- **Context:**
  - **Context A (Operator & Safety Roles):** An operator interacting with the OmniVLA Command Center (`cogniagent/gui/server.py`, `control_plane.py`) can connect along two independent dimensions:
    1. *Connection Origin Role:* Local Loopback Operator (`127.0.0.1`) vs. Paired LAN Companion (`PairingSession`).
    2. *Safety Policy Role:* `Supervised` mode (requires plan approval and high-risk action confirmation) vs. `Autonomous` mode (auto-executes within step budget while keeping hard safety ceilings).
  - **Context B (Local Model Server Roles):** A managed `llama-server` process (`cogniagent/gui/server_manager.py`) can play either the **VLA Grounding Role** (Port 8089, GPU-offloaded Holo-3.1 4B with multimodal projector) or the **Planner/Critic Role** (Port 8090, CPU/hybrid Qwen3.5 4B for runbook planning and action critique).
- **Problem:**
  - How do we model operator sessions and runtime execution policies so that a session or agent can switch roles dynamically (e.g., toggling `supervised` $\leftrightarrow$ `autonomous` or `remote_control_enabled` via `POST /api/safety`) without changing class or using multiple inheritance?
- **Forces:**
  - Encapsulating role-specific rules (such as whether plan approval is required or whether LAN mutating requests are permitted) keeps authorization deterministic.
  - A running `CogniAgent` or HTTP session cannot change its Python class at runtime when the user toggles a safety mode in the UI.
  - Combining `[Local | PairedLAN] × [Supervised | Autonomous]` via inheritance would require 4+ specialized subclasses.
- **Solution:**
  - Apply the **Player-Role Pattern** (Slides 13–15):
    - `CogniAgent` / `WebUIRequestHandler` acts as the **«Player»** and holds a dynamic association to its `action_policy` (**«AbstractRole»**: `SafetyPolicyRole` $\rightarrow$ `SupervisedRole` | `AutonomousRole`) and `OriginRole` (`LoopbackRole` | `PairedCompanionRole`).

```mermaid
classDiagram
    class OriginAuthorizationRole {
        <<AbstractRole>>
        +can_mutate_local_only() bool
        +can_trigger_run(policy) bool
    }
    class LoopbackOperatorRole {
        <<Role1>>
        +can_mutate_local_only() True
        +can_trigger_run(policy) True
    }
    class PairedLANCompanionRole {
        <<Role2>>
        +can_mutate_local_only() False
        +can_trigger_run(policy) policy.remote_control_enabled
    }
    class OperatorSession {
        <<Player>>
        +str client_ip
        +str chat_id
    }
    class SafetyPolicyRole {
        <<AbstractRole>>
        +bool require_plan_approval
        +bool remote_control_enabled
    }
    class SupervisedModeRole {
        <<Role1>>
        +str mode = "supervised"
    }
    class AutonomousModeRole {
        <<Role2>>
        +str mode = "autonomous"
    }

    OriginAuthorizationRole <|-- LoopbackOperatorRole
    OriginAuthorizationRole <|-- PairedLANCompanionRole
    SafetyPolicyRole <|-- SupervisedModeRole
    SafetyPolicyRole <|-- AutonomousModeRole
    OperatorSession "1" -- "1" OriginAuthorizationRole : origin >
    OperatorSession "1" -- "1" SafetyPolicyRole : safetyPolicy >
```

- **Antipatterns Avoided (Slide 16):**
  - Merging all conditional properties into hardcoded boolean flags scattered across dozens of methods without a normalized policy role object.
  - Creating subclasses of `CogniAgent` for each role combination (`SupervisedLocalCogniAgent`, `AutonomousRemoteCogniAgent`), which prevents switching safety mode at runtime.
- **Codebase References:**
  - `cogniagent/gui/control_plane.py` (`default_safety_policy()`, `normalize_safety_policy()`, `validate_safety_policy()`, `is_loopback_address()`, `PairingSession`)
  - `cogniagent/gui/server.py` (`_authorize(mutating, local_only)`)

---

## 6.5 The Singleton Pattern (Slides 17–18)

### Pattern Description in OmniVLA

- **Context:**
  - Certain components in OmniVLA represent unique system-wide resources:
    1. `OmniVLAConfig` (`config` in `cogniagent/config.py`): The central runtime configuration shared across perception, LLM endpoints, execution timings, memory, skills, and safety rules.
    2. `PAIRING_SESSION` (`PairingSession` in `cogniagent/gui/server.py`): The single authoritative bearer-token pairing manager for LAN access.
    3. `INTERVENTION_BROKER` (`InterventionBroker` in `cogniagent/gui/interventions.py`) & the single active desktop execution worker: Because a physical Windows desktop has only **one** mouse cursor and **one** active keyboard focus window, two desktop automation agents must never execute concurrently.
- **Problem:**
  - How do we ensure that only one instance of configuration, pairing authority, and active intervention broker exists and is globally accessible to all modules that require it?
- **Forces:**
  - Allowing arbitrary modules to instantiate separate `PairingSession` or `InterventionBroker` objects would cause token mismatches (e.g., UI approves an intervention on Instance A while `CogniAgent` waits on Instance B).
  - The shared instance must be accessible across HTTP request threads, the planner worker, and the agent execution thread with thread-safe synchronization (`threading.RLock` / `threading.Condition`).
- **Solution:**
  - Instantiate module-level singletons (`config = OmniVLAConfig()`, `PAIRING_SESSION = PairingSession()`, `INTERVENTION_BROKER = InterventionBroker()`) guarded by re-entrant locks (`_lock: threading.RLock`) and accessed via controlled module accessor functions.

```mermaid
classDiagram
    class OmniVLAConfig {
        <<Singleton>>
        +OmniVLAConfig config$
        +PerceptionConfig perception
        +LLMConfig llm
        +ExecutionConfig execution
        +SafetyConfig safety
        +getInstance()$ OmniVLAConfig
    }
    class PairingSession {
        <<Singleton>>
        +PairingSession PAIRING_SESSION$
        -str _token
        -float _expires_at
        -RLock _lock
        +rotate() dict
        +verify(candidate) bool
    }
```

- **Codebase References:**
  - `cogniagent/config.py` (`config = OmniVLAConfig()`)
  - `cogniagent/gui/control_plane.py` (`PairingSession`)
  - `cogniagent/gui/interventions.py` (`InterventionBroker`)

---

## 6.6 The Observer Pattern (Slides 19–21)

### Pattern Description in OmniVLA

- **Context:**
  - `CogniAgent` (`cogniagent/agent.py`) runs the core vision-action loop in a background execution thread. Whenever a step completes, a status changes (`thinking`, `executing`, `verifying`, `paused`, `hitl`), or timing metrics update, multiple consumers need to react:
    - The HTTP state store (`StateStore`) needs to persist a transactional snapshot.
    - The Web Command Center UI and Electron Floating Overlay need live step cards and telemetry.
  - Similarly, `NativeObservationRecorder` (`cogniagent/skills/teaching_recorder.py`) captures low-level OS mouse/keyboard events and notifies `ObservationLearner` (`cogniagent/skills/observation_learner.py`).
- **Problem:**
  - How do we reduce the interconnection (coupling) between `CogniAgent` (Core Agent subsystem) and the GUI/HTTP/Electron subsystems so `CogniAgent` can be reused in CLI benchmarks, unit tests (`tests/`), or headless scripts without importing `server.py` or Electron?
- **Forces:**
  - If `CogniAgent` directly imported `WebUIRequestHandler` or `StateStore`, the core agent could not run standalone in `evaluate_runs.py` or unit tests without starting the full HTTP server.
  - Multiple observers (UI status poller, SQLite state persistence, Electron overlay, console logger) must be notified in real time as each step executes.
- **Solution:**
  - Apply the **Observer Pattern** (Slide 20):
    - `CogniAgent` acts as the **«ConcreteObservable»**, maintaining callback hooks (`on_status_change`, `on_step_complete`, `on_timing_update`, `on_critic_update`, `request_intervention`) and calling `_notify(status, message)` when state transitions occur.
    - `execute_agent_task()` in `cogniagent/gui/app.py` registers observer callbacks (**«ConcreteObserver»**) on `CogniAgent` that translate agent notifications into `StateStore` updates and UI telemetry events.

```mermaid
classDiagram
    class ObservableAgent {
        <<Observable>>
        +Callable on_status_change
        +Callable on_step_complete
        +Callable on_timing_update
        +register_observers(...)
        #_notify(status, message)
    }
    class CogniAgent {
        <<ConcreteObservable>>
        +run_task(task, max_steps) dict
    }
    class AgentEventObserver {
        <<interface>>
        <<Observer>>
        +update_status(status, message)
        +update_step(step_info)
    }
    class GUIExecutionObserver {
        <<ConcreteObserver>>
        +update_status(status, message)
        +update_step(step_info)
    }
    class HeadlessBenchmarkObserver {
        <<ConcreteObserver>>
        +update_status(status, message)
        +update_step(step_info)
    }

    ObservableAgent <|-- CogniAgent
    AgentEventObserver <|.. GUIExecutionObserver
    AgentEventObserver <|.. HeadlessBenchmarkObserver
    ObservableAgent "*" --> "*" AgentEventObserver : notifies >
```

- **Antipatterns Avoided (Slide 21):**
  - *Bidirectional Coupling Antipattern:* Connecting `CogniAgent` directly to `WebUIRequestHandler` so both hold direct references to each other.
  - *Subclassing Observable Antipattern:* Making `WebUIRequestHandler` a subclass of `CogniAgent` (or vice versa) just to intercept step updates.
- **Codebase References:**
  - `cogniagent/agent.py` (lines 38–55: `on_status_change`, `on_step_complete`, `on_timing_update`, `_notify()`)
  - `cogniagent/gui/app.py` (`execute_agent_task` observer registration)
  - `cogniagent/skills/teaching_recorder.py` (`NativeObservationRecorder` $\rightarrow$ `ObservationLearner`)

---

## 6.7 The Delegation Pattern (Slides 22–25)

### Pattern Description in OmniVLA

- **Context:**
  - `ActionRouter` (`cogniagent/execution/router.py`) is responsible for validating VLM actions, checking banned shortcuts, assessing destructive risk, and converting `[0, 1000]` normalized model coordinates into physical monitor coordinates `(pixel_x, pixel_y)`.
  - Once validated, it needs to perform actual Windows OS cursor movement, mouse button synthesis, Unicode clipboard/keystroke injection, and window focus switching — services that already exist in `win32_input.py` (`cogniagent/execution/win32_input.py`).
  - Similarly, `SkillSynthesizer` (`cogniagent/skills/skill_synthesizer.py`) needs deterministic compilation of recorded demonstrations into `SkillDefinition` objects, which is already implemented in `TeachingToSkillCompiler` (`cogniagent/skills/skill_compiler.py`).
- **Problem:**
  - How can `ActionRouter` and `SkillSynthesizer` make effective use of existing low-level methods in `win32_input` and `TeachingToSkillCompiler` where inheritance is inappropriate (the *is-a* rule does not apply)?
- **Forces:**
  - `ActionRouter` is a policy and coordinate-routing controller, **not** a low-level Win32 C-struct input driver (*is-a* does not hold).
  - We want to minimize development cost, keep OS-specific ctypes/Win32 code isolated in `win32_input.py`, and respect the Law of Demeter (avoid reaching through non-neighboring classes).
- **Solution:**
  - Apply the **Delegation Pattern** (Slides 23–24):
    - `ActionRouter` (**«Delegator»**) validates and transforms the high-level action, then delegates the physical execution to `win32_input` (**«Delegate»**): e.g., `win32_input.click_at(x, y)`, `win32_input.type_text(text)`, `win32_input.press_key(key)`.
    - `SkillSynthesizer` (**«Delegator»**) holds `self.compiler = TeachingToSkillCompiler()` (**«Delegate»**) and delegates deterministic baseline compilation via `self.compiler.compile_observation(demo, skill_name)` before optionally enriching with LLM landmarks.

```mermaid
classDiagram
    class CogniAgent {
        +run_task(task, max_steps) dict
    }
    class ActionRouter {
        <<Delegator>>
        +execute_vlm_action(result, original_dims) dict
        +resolve_click_coordinates(action, dims, origin) tuple
        +assess_action_risk(action) dict
    }
    class Win32Input {
        <<Delegate>>
        +click_at(x, y, button) bool
        +double_click_at(x, y) bool
        +type_text(text, interval) bool
        +press_key(key) bool
        +switch_to_window(title) bool
    }

    CogniAgent "1" --> "1" ActionRouter : dispatches validated action >
    ActionRouter "1" --> "1" Win32Input : delegates OS I/O >
```

- **Antipatterns Avoided (Slide 25):**
  - *Overusing Generalization:* Having `ActionRouter` inherit from a Win32 driver class, which would expose raw unsafe Win32 primitives directly to callers bypassing safety validation.
  - *Accessing Non-Neighboring Classes (Law of Demeter violation):* `CogniAgent` never calls `self.executor.win32.SendInput(...)` directly; it calls its immediate neighbor `self.executor.execute_vlm_action(result, orig_dims)`.
- **Codebase References:**
  - `cogniagent/execution/router.py` (`ActionRouter.execute_vlm_action`)
  - `cogniagent/execution/win32_input.py` (`click_at`, `type_text`, `press_key`, `drag_mouse`)
  - `cogniagent/skills/skill_synthesizer.py` $\rightarrow$ `cogniagent/skills/skill_compiler.py` (`TeachingToSkillCompiler`)

---

## 6.8 The Adapter Pattern (Slides 26–28)

### Pattern Description in OmniVLA

- **Context:**
  - OmniVLA supports three distinct Vision-Language Model backends for desktop grounding (`cogniagent/perception/vlm_engine.py`):
    1. **Local `llama.cpp` Server** (Holo-3.1 4B GGUF on port 8089 via OpenAI-compatible SDK with custom grammar/schema constraints).
    2. **OpenAI Cloud Vision API** (`gpt-4o` via `OpenAI.chat.completions.create`).
    3. **Anthropic Claude API** (`claude-3-5-sonnet` / `claude-3-7-sonnet` via REST `POST https://api.anthropic.com/v1/messages`, which uses a completely different message format, `base64` image source block structure, and tool-use schema than OpenAI).
  - Similarly, `cogniagent/tools/browser_search.py` integrates both the **Exa** neural search API and **DDGS** (DuckDuckGo Search), which have incompatible request/response signatures.
- **Problem:**
  - How do we obtain the power of polymorphism in `CogniAgent` when reusing external VLM and search provider APIs that perform the same conceptual function (visual action reasoning or web search) but have incompatible method signatures and payload schemas?
- **Forces:**
  - We cannot modify the third-party `openai`, `anthropic`, `exa_py`, or `ddgs` libraries.
  - `CogniAgent` must remain completely agnostic to whether the active model is local `Holo-3.1-4B` or cloud `Anthropic`/`OpenAI`.
- **Solution:**
  - Apply the **Adapter Pattern** (Slides 27–28):
    - `VLMEngine` acts as the uniform polymorphic target/adapter interface exposing `reason(task, messages) -> dict` and `verify_completion(...) -> dict`.
    - Internally, `VLMEngine` adapts the incompatible **«Adaptee»** interfaces (`OpenAI.chat.completions.create` vs. Anthropic `/v1/messages` REST payload conversion and tool-call normalization) into OmniVLA's canonical action dictionary (`{"action_type": ..., "args": ..., "thought": ...}`).

```mermaid
classDiagram
    class VLMReasonerInterface {
        <<Superclass / Interface>>
        +reason(task, messages) dict
        +verify_completion(task, expected, criteria) dict
    }
    class VLMEngine {
        <<Adapter>>
        +str model_type
        +str endpoint
        +reason(task, messages) dict
        -_reason_anthropic(messages, tools) dict
        -_reason_openai_compatible(messages, tools) dict
    }
    class OpenAIClientAdaptee {
        <<Adaptee>>
        +chat_completions_create(model, messages, tools, tool_choice)
    }
    class AnthropicMessagesAdaptee {
        <<Adaptee>>
        +post_messages(url, headers, system, anthropic_messages)
    }

    VLMReasonerInterface <|-- VLMEngine
    VLMEngine "1" --> "0..1" OpenAIClientAdaptee : adapts >
    VLMEngine "1" --> "0..1" AnthropicMessagesAdaptee : adapts >
```

- **Codebase References:**
  - `cogniagent/perception/vlm_engine.py` (`VLMEngine.reason`, Anthropic message conversion vs. OpenAI client call)
  - `cogniagent/tools/browser_search.py` (Exa vs. DDGS search adapter)

---

## 6.9 The Façade Pattern (Slides 29–30)

### Pattern Description in OmniVLA

- **Context:**
  - OmniVLA contains complex multi-class subsystems:
    1. **The Planner Tool Package (`cogniagent/tools/`):** Contains `browser_search.py`, `file_search.py`, `local_file_reader.py`, `local_text_search.py`, `web_reader.py`, and `notifications.py`, each with its own argument length limits, path-resolution rules, SHA-256 receipt generation, and output formatting.
    2. **The Core Agent Package (`cogniagent/`):** Contains `VLMEngine`, `ActionRouter`, `ScreenVerifier`, `EpisodicMemory`, `SkillRegistry`, and `UserProfileMemory`.
- **Problem:**
  - How do we simplify the view that the Planner (`server_manager.py`) has of the `cogniagent/tools/` subsystem, and that the GUI worker (`app.py`) has of the `cogniagent/` execution subsystem?
- **Forces:**
  - It is error-prone and tightly coupled for the planner loop to manipulate 6 separate tool modules, validate null-bytes/lengths, enforce that `READ_LOCAL_FILE` only reads paths previously discovered by `FIND_FILES`/`SEARCH_LOCAL_TEXT`, and format XML receipts.
  - Any internal modification to a tool module should not require reviewing and changing the planner orchestration code.
- **Solution:**
  - Apply the **Façade Pattern** (Slide 30):
    - **`PersonalToolGateway` (`cogniagent/tools/gateway.py`)** acts as a **«Facade»** over the entire `cogniagent/tools/` package. The planner calls a single method: `gateway.run(name, arguments) -> ToolResult`.
    - **`CogniAgent` (`cogniagent/agent.py`)** acts as a **«Facade»** over `VLMEngine`, `ActionRouter`, `ScreenVerifier`, `EpisodicMemory`, and `SkillRegistry`, exposing `run_task(task, max_steps)` to the GUI execution worker.

```mermaid
classDiagram
    class PersonalToolGateway {
        <<Facade>>
        +run(name, arguments) ToolResult
    }
    class BrowserSearch {
        <<PackageClass1>>
        +search_web(query, max_results)
    }
    class FileSearch {
        <<PackageClass2>>
        +find_local_files(pattern, search_roots)
        +format_file_search_results(matches)
    }
    class LocalTextSearch {
        <<PackageClass3>>
        +search_local_text(query, roots)
    }
    class LocalFileReader {
        <<PackageClass4>>
        +read_bounded_local_file(path)
    }
    class WebReader {
        <<PackageClass5>>
        +read_webpage(url)
    }
    class WindowsNotifier {
        <<PackageClass6>>
        +send_notification(title, message)
    }

    PersonalToolGateway "1" --> "1" BrowserSearch
    PersonalToolGateway "1" --> "1" FileSearch
    PersonalToolGateway "1" --> "1" LocalTextSearch
    PersonalToolGateway "1" --> "1" LocalFileReader
    PersonalToolGateway "1" --> "1" WebReader
    PersonalToolGateway "1" --> "1" WindowsNotifier
```

- **Codebase References:**
  - `cogniagent/tools/gateway.py` (`PersonalToolGateway.run`)
  - `cogniagent/agent.py` (`CogniAgent.run_task`)

---

## 6.10 The Immutable Pattern (Slide 31)

### Pattern Description in OmniVLA

- **Context:**
  - When `PersonalToolGateway.run()` executes a background tool (such as searching local files or reading a webpage), it produces a `ToolResult` containing the tool name, success status, formatted content, elapsed time, and `artifact_sha256` receipt digest. These results are cached in `self._cache` and passed across multiple planner turns and UI receipt renderers.
  - Similarly, when a user edits a skill in `SkillRegistry.save_skill()`, the previous version is archived in `.history/<sha256>.md`.
- **Problem:**
  - How do we guarantee that a `ToolResult` or archived skill revision snapshot never changes state after creation, preventing cache corruption or receipt tampering?
- **Forces:**
  - There must be no loopholes that allow accidental or malicious in-place modification of a cached `ToolResult` or historical skill revision.
  - If a modified version of a skill or result is needed, a new instance/snapshot must be created.
- **Solution:**
  - Apply the **Immutable Pattern** (Slide 31):
    - Declare `ToolResult` with `@dataclass(frozen=True)` in `cogniagent/tools/gateway.py` (lines 15–21). Only the constructor sets `name`, `ok`, `content`, `elapsed_ms`, and `artifact_sha256`; any attempt to assign to an attribute raises `FrozenInstanceError`.
    - In `SkillRegistry`, historical skill revisions are stored as content-addressed files named by their SHA-256 digest (`<sha256>.md`) and verified on read (`hashlib.sha256(raw).hexdigest() != revision`).

```python
# cogniagent/tools/gateway.py (Lines 15-21)
@dataclass(frozen=True)
class ToolResult:
    name: str
    ok: bool
    content: str
    elapsed_ms: int
    artifact_sha256: str = ""
```

- **Codebase References:**
  - `cogniagent/tools/gateway.py` (`ToolResult`)
  - `cogniagent/skills/skill_registry.py` (`save_skill`, `get_revision`)

---

## 6.11 The Read-Only Interface Pattern (Slides 32–35)

### Pattern Description in OmniVLA

- **Context:**
  - Several stateful objects in OmniVLA must be modified only by privileged local components (**«Mutator»**), while unprivileged components, remote LAN viewers, or LLM prompt builders (**«UnprivilegedClass»**) must only be able to read a safe projection of their state:
    1. `PairingSession` (`cogniagent/gui/control_plane.py`): Only a local loopback operator can rotate the secret bearer token (`rotate()`) or view the raw token (`local_payload()`), whereas public/remote status callers only receive `public_payload()` (expiration metadata without `_token`).
    2. `InterventionBroker` (`cogniagent/gui/interventions.py`): Status polling endpoints read a defensive copy via `snapshot()`, whereas only the agent and validated `/api/hitl` endpoint can call `open()`, `submit()`, or `cancel()`.
    3. `UserProfileMemory` (`cogniagent/memory/user_profile.py`): The planner and VLA consume read-only context views (`get_planner_context()`, `get_vla_context()`) without mutator access to underlying preference storage.
- **Problem:**
  - How do we create a design where unprivileged callers see a read-only view of state while privileged controllers can perform mutations?
- **Forces:**
  - Simple `public`/`private` attribute visibility is not selective enough when different classes or endpoints require different levels of access to the same state object.
  - Returning internal mutable dictionaries directly would allow callers to mutate state through a backdoor reference.
- **Solution:**
  - Apply the **Read-Only Interface Pattern** (Slides 33–34):
    - Keep internal state attributes private (`_token`, `_expires_at`, `_data`, `pending`) and expose read-only projection/getter interfaces (`public_payload()`, `snapshot()`, `get_planner_context()`) that return newly constructed or copied read-only views to unprivileged classes, while reserving mutator methods (`rotate()`, `submit()`, `update_preference()`) for authorized mutators.

```mermaid
classDiagram
    class PublicPairingView {
        <<interface>>
        <<ReadOnlyInterface>>
        +public_payload() dict
        +verify(candidate) bool
    }
    class PairingSession {
        <<Mutable>>
        -str _token
        -float _expires_at
        +public_payload() dict
        +verify(candidate) bool
        +rotate() dict
        +local_payload() dict
    }
    class RemoteLANStatusCaller {
        <<UnprivilegedClass>>
    }
    class LocalLoopbackAdmin {
        <<Mutator>>
    }

    PublicPairingView <|.. PairingSession
    RemoteLANStatusCaller "*" --> "*" PublicPairingView : reads safe status >
    LocalLoopbackAdmin "*" --> "*" PairingSession : rotates & reads token >
```

- **Antipatterns Avoided (Slide 35):**
  - Making a `ReadOnlyPairingSession` subclass of `PairingSession` that overrides `rotate()` to raise `NotImplementedError` — which violates polymorphism and the Liskov Substitution Principle.
- **Codebase References:**
  - `cogniagent/gui/control_plane.py` (`PairingSession.public_payload` vs. `rotate` / `local_payload`)
  - `cogniagent/gui/interventions.py` (`InterventionBroker.snapshot` vs. `open` / `submit`)
  - `cogniagent/memory/user_profile.py` (`get_planner_context`, `get_vla_context`)

---

## 6.12 The Proxy Pattern (Slides 36–38)

### Pattern Description in OmniVLA

- **Context:**
  - OmniVLA operates on consumer Windows hardware (e.g., 6 GB–8 GB VRAM GPUs and bounded system RAM) where several resources are **heavyweight objects**:
    1. **Local LLM/VLM Processes (`cogniagent/gui/server_manager.py`):** Spawning `llama-server.exe` and loading a 4B GGUF model (`Qwen3.5-4B` or `Holo-3.1-4B`) takes gigabytes of memory and several seconds of initialization time.
    2. **External Web & Filesystem Tools (`cogniagent/tools/gateway.py`):** Running web searches, scraping URLs with Trafilatura, or scanning directory trees (`FIND_FILES`, `SEARCH_LOCAL_TEXT`) incurs significant I/O and network latency.
    3. **Vector Database (`cogniagent/memory/episodic_memory.py`):** Loading ChromaDB and `all-MiniLM-L6-v2` embeddings is heavyweight and unnecessary when memory is disabled or when an exact metadata match (`exact_recall`) suffices.
- **Problem:**
  - How do we reduce the memory footprint and latency cost of creating or invoking heavyweight model processes, vector stores, and external I/O tools until they are strictly needed?
- **Forces:**
  - We want the planner and tools to appear continuously available to the rest of the application.
  - Pre-loading both the GPU VLA model and the CPU Planner model unconditionally at startup or repeating identical tool queries during a multi-turn planning loop wastes RAM, CPU, and time.
- **Solution:**
  - Apply the **Proxy Pattern** (Slides 37–38):
    1. **Virtual / On-Demand Process Proxy (`server_manager.py`):** The Command Center starts only the HTTP server and default VLA at launch; the CPU planner service on port 8090 is wrapped behind `ensure_planner_server_running()`, which lazily launches `llama-server` only when a chat/planning request arrives.
    2. **Caching Proxy (`PersonalToolGateway` in `gateway.py`):** Before invoking the heavyweight tool functions (`browser_search`, `find_files`, `read_page`, `search_text`), `PersonalToolGateway.run()` checks `self._cache[cache_key]` and `self._file_match_cache[cache_key]`, returning the cached `ToolResult` in `0 ms` if already fetched during the request.

```mermaid
classDiagram
    class ToolExecutorIF {
        <<interface>>
        <<ClassIF>>
        +run(name, arguments) ToolResult
    }
    class PlannerOrchestrator {
        <<Client>>
    }
    class PersonalToolGatewayProxy {
        <<Proxy>>
        -Dict _cache
        -Dict _file_match_cache
        +run(name, arguments) ToolResult
    }
    class HeavyweightToolProviders {
        <<HeavyWeight>>
        +browser_search(query)
        +find_files(pattern, roots)
        +read_page(url)
    }

    ToolExecutorIF <|.. PersonalToolGatewayProxy
    ToolExecutorIF <|.. HeavyweightToolProviders
    PlannerOrchestrator "*" --> "*" PersonalToolGatewayProxy : calls >
    PersonalToolGatewayProxy "0..1" --> "0..1" HeavyweightToolProviders : delegates on cache miss >
```

- **Codebase References:**
  - `cogniagent/tools/gateway.py` (lines 59–91: `_cache`, `_file_match_cache`, `_delivered`)
  - `cogniagent/gui/server_manager.py` (lazy on-demand startup of the port 8090 planner server)
  - `cogniagent/memory/episodic_memory.py` (`EpisodicMemory._available` and `exact_recall`)

---

## 6.13 The Factory Pattern (Slides 39–41)

### Pattern Description in OmniVLA

- **Context:**
  - Across OmniVLA, reusable frameworks must instantiate concrete objects whose exact class or representation depends on external data at runtime:
    1. **VLM Action Schema Factory (`cogniagent/perception/vlm_engine.py`):** When the VLM returns a JSON tool call (`{"name": "click", "arguments": {...}}` or `{"name": "compound_action", ...}`), the engine must instantiate and validate the corresponding concrete Pydantic model (`ClickArgs`, `DoubleClickArgs`, `TypeArgs`, `CompoundActionArgs`, etc.) from `TOOL_MODELS`.
    2. **Skill Creation & Compilation Factory (`cogniagent/skills/`):** `SkillRegistry.load_all_skills()` loads skill files that may be stored in either Markdown (`SKILL.md` with YAML frontmatter) or legacy JSON (`.json`), while the teaching subsystem creates skills from recorded human demonstrations (`TeachingToSkillCompiler`, `SkillSynthesizer`).
- **Problem:**
  - How do we enable the perception and skill frameworks to instantiate validated, application-specific action models and `SkillDefinition` objects cleanly without hardcoding sprawling constructor logic inside every caller?
- **Forces:**
  - Adding a new VLM tool (e.g., `OpenAppArgs` or `ClickAndTypeArgs`) should only require registering the class in `TOOL_MODELS`, and the schema generator (`native_tool_definitions()`) and parser should automatically support it.
  - Callers like `CogniAgent` want a validated `SkillDefinition` regardless of whether it came from Markdown, JSON, or a recorded demonstration.
- **Solution:**
  - Apply the **Factory Pattern** (Slides 40–41):
    - `TOOL_MODELS` + `native_tool_definitions()` act as a schema & action factory in `vlm_engine.py`.
    - `SkillDefinition.from_markdown(content)`, `SkillDefinition.from_dict(data)`, `TeachingToSkillCompiler`, and `SkillSynthesizer` act as specialized factories producing `SkillDefinition` instances for `SkillRegistry`.

```mermaid
classDiagram
    class SkillRegistry {
        <<CreationRequester>>
        +load_all_skills() Dict~str, SkillDefinition~
    }
    class SkillFactoryInterface {
        <<interface>>
        <<Factory>>
        +create_skill(source) SkillDefinition
    }
    class MarkdownSkillFactory {
        <<ApplSpecificFactory>>
        +from_markdown(content) SkillDefinition
    }
    class DemonstrationSkillCompiler {
        <<ApplSpecificFactory>>
        +compile_observation(demo, name) SkillDefinition
    }
    class SkillDefinition {
        <<GenericClass>>
        +str name
        +str strategy
    }

    SkillRegistry --> SkillFactoryInterface : delegates creation >
    SkillFactoryInterface <|.. MarkdownSkillFactory
    SkillFactoryInterface <|.. DemonstrationSkillCompiler
    MarkdownSkillFactory ..> SkillDefinition : «create»
    DemonstrationSkillCompiler ..> SkillDefinition : «create»
```

- **Codebase References:**
  - `cogniagent/perception/vlm_engine.py` (`TOOL_MODELS`, `native_tool_definitions()`)
  - `cogniagent/skills/skill_schema.py` (`SkillDefinition.from_markdown`, `SkillDefinition.from_dict`, `SkillParameter.from_dict`)
  - `cogniagent/skills/skill_compiler.py` (`TeachingToSkillCompiler`)
  - `cogniagent/skills/skill_synthesizer.py` (`SkillSynthesizer`)

---

## 6.14 Detailed Architectural Synthesis: OmniVLA's Observable Execution Layer (Slides 42–44)

In Section 6.14 of the slides, Lethbridge & Laganière demonstrate how multiple patterns (**Adapter + Observer + Factory**) combine inside the **OCSF (Object Client-Server Framework)** so that `ObservableClient` and `ObservableServer` decouple network communication from application logic (`MessageHandler.update(Observable obs, Object message)`).

OmniVLA applies this exact architectural synthesis in its **Control Plane & Agent Runtime Layer**:

1. **`CogniAgent` («Observable» + «Facade»):** Like `ObservableServer` in OCSF, `CogniAgent` encapsulates the complex perception-verification-routing loop and notifies registered observers whenever step state changes.
2. **`execute_agent_task` in `cogniagent/gui/app.py` («Observer» / `MessageHandler` equivalent):** Just like Slide 44's `MessageHandler` registers with `Observable` and implements `update()`, `execute_agent_task()` registers `on_status_change`, `on_step_complete`, and `on_timing_update` callbacks on `CogniAgent` and updates `StateStore` and the UI.
3. **`VLMEngine` («Adapter» + «Factory»):** Adapts local `llama.cpp` and cloud OpenAI/Anthropic APIs behind `reason()` while using `TOOL_MODELS` as a factory to validate concrete action objects.
4. **`ActionRouter` («Delegator»):** Validates coordinates and safety risk before delegating OS-level input to `win32_input`.

```mermaid
classDiagram
    class WebUIRequestHandler {
        +do_GET()
        +do_POST()
        -_confirm_run(payload)
    }
    class GUIExecutionWorker {
        <<Observer>>
        +execute_agent_task(task, ...)
        +on_status_change(status, msg)
        +on_step_complete(step_data)
    }
    class CogniAgent {
        <<Observable / Facade>>
        +Callable on_status_change
        +Callable on_step_complete
        +run_task(task, max_steps) dict
        -_notify(status, message)
    }
    class VLMEngine {
        <<Adapter / Factory>>
        +reason(task, messages) dict
        +verify_completion(...) dict
    }
    class ActionRouter {
        <<Delegator>>
        +execute_vlm_action(result, dims) dict
    }
    class Win32Input {
        <<Delegate>>
        +click_at(x, y)
        +type_text(text)
    }

    WebUIRequestHandler ..> GUIExecutionWorker : spawns on plan approval >
    GUIExecutionWorker "1" --> "1" CogniAgent : registers callbacks & starts >
    CogniAgent "1" --> "1" GUIExecutionWorker : notifies via _notify() >
    CogniAgent "1" *-- "1" VLMEngine
    CogniAgent "1" *-- "1" ActionRouter
    ActionRouter "1" --> "1" Win32Input : delegates >
```

---

## 6.15 Difficulties and Risks When Creating Class Diagrams (Slides 45–46)

Slides 45–46 emphasize a critical software engineering lesson:
> **"Patterns are not a panacea: Whenever you see an indication that a pattern should be applied, you might be tempted to blindly apply the pattern. This can lead to unwise design decisions. Always understand in depth the forces that need to be balanced, and justify each design decision carefully."**

### How OmniVLA Balances Forces and Avoids Over-Engineering

In our FYP, we deliberately chose **not** to force design patterns where simpler structures better balanced the forces:

1. **Why `win32_input.py` Uses Module-Level Functions Instead of an Abstract OS Factory Hierarchy:**
   - *Temptation:* Create an `AbstractOSInputFactory` with `WindowsInputDriver`, `MacOSInputDriver`, and `LinuxX11InputDriver` subclasses.
   - *Force Balance:* OmniVLA is specifically engineered around Windows Win32 `SendInput`, DPI awareness, and Windows UI Automation. Introducing an abstract cross-platform factory hierarchy would add dead abstraction layers without runtime benefit. Simple **Delegation** from `ActionRouter` to `win32_input` is cleaner and easier to audit for safety.
2. **Why Skill Routing (`SkillRegistry.match_skill`) Uses Deterministic Token & Trigger Matching Instead of an LLM Strategy/Chain-of-Responsibility Pattern:**
   - *Temptation:* Use a multi-agent Chain-of-Responsibility or LLM-based Strategy router on every skill match.
   - *Force Balance:* Skill routing sits on the first-action hot path. Calling a 4B LLM just to route a skill previously added up to 15 seconds of latency and non-deterministic fallbacks. A deterministic, zero-model token/wildcard matcher inside `SkillRegistry` executes in `< 1 ms` and abstains cleanly when ambiguous.
3. **Why `UIAutomationGrounder` Is Not Forced into the Active Execution Loop:**
   - *Temptation:* Force a Composite/Bridge pattern combining UIA accessibility trees and VLM screenshots on every step.
   - *Force Balance:* Pure-VLM grounding with Holo-3.1 at 720p/1080p combined with `ScreenVerifier` pixel-diff checks proved more consistent across arbitrary canvas/Electron/web apps than brittle COM accessibility trees.

---

## Defense / Viva Quick-Reference Q&A (Chapter 6 Focus)

- **Q1: Which GoF / Lethbridge-Laganière pattern decouples your AI agent loop from the web UI and Electron overlay?**
  - **Answer:** The **Observer Pattern (Section 6.6)**. `CogniAgent` is the *Observable* subject exposing callback hooks (`on_status_change`, `on_step_complete`, `on_timing_update`), and `cogniagent/gui/app.py` registers *Observer* handlers that persist state to `StateStore` and update the UI. This allows `CogniAgent` to run headlessly in evaluation scripts (`evaluate_runs.py`) without any web server dependency.
- **Q2: How does your system support both local `llama.cpp` models and cloud APIs (OpenAI, Anthropic) without changing the agent code?**
  - **Answer:** Through the **Adapter Pattern (Section 6.8)** inside `VLMEngine`. `CogniAgent` only calls `self.vlm.reason(task, messages)`. `VLMEngine` adapts the incompatible OpenAI chat-completions SDK and Anthropic `/v1/messages` REST API into a single canonical action dictionary.
- **Q3: Where do you use the Abstraction-Occurrence pattern in OmniVLA?**
  - **Answer:** In the Skills and Episodic Memory subsystem (**Section 6.2, Square Variant**). `SkillDefinition` is the *AggregateAbstraction* (storing reusable strategy, triggers, and landmarks once in `SKILL.md`), while `Trajectory` and `.outcomes.sqlite3` records are the *AggregateOccurrences* (storing per-run timestamps, step counts, and success verification). At the step level, `SkillParameter` is the *PartAbstraction* and `Episode` / `ObservedAction` is the *PartOccurrence*.
- **Q4: How do you prevent the VLM from generating infinitely nested compound actions?**
  - **Answer:** Using the **General Hierarchy Pattern (Section 6.3)** in `vlm_engine.py`. While `CompoundActionArgs` is a *SuperiorNode* that can contain 1 to 5 subordinate actions, its children are strictly typed as `SubAction` (*NonSuperiorNode*), which only permits atomic leaf actions (`click`, `type`, `key_press`, `scroll`, `wait`) and cannot nest another `CompoundActionArgs`.
- **Q5: How does the Planner interact with the 6 background tools safely?**
  - **Answer:** Through `PersonalToolGateway` (`cogniagent/tools/gateway.py`), which combines three Chapter 6 patterns: **Façade (6.9)** (unifying 6 tool modules behind `.run(name, arguments)`), **Proxy (6.12)** (caching tool results in `_cache` and enforcing path-discovery access control before `READ_LOCAL_FILE`), and **Immutable (6.10)** (returning `@dataclass(frozen=True)` `ToolResult` objects with SHA-256 receipts).
