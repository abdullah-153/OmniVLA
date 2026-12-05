# OmniVLA End-to-End Method Call Flow

This document answers one practical question:

> When a user asks OmniVLA to do something, which application calls which API, which Python class and method runs next, which model is used, how a mouse/keyboard action happens, and how the result returns to the user?

The concrete example used throughout is:

> **Open Notepad, type `Hello from OmniVLA`, and save the file.**

This is a description of the current code, not only the intended architecture.

---

## 1. The shortest correct mental model

```text
Electron console or browser
  -> web/app.js
  -> Python HTTP server on :8000
  -> Qwen planner on :8090 (planning only)
  -> user approves the plan
  -> app.py starts one execution thread
  -> CogniAgent.run_task()
       -> VLMEngine.reason()
       -> Holo VLA on :8089 chooses one tool
       -> ActionRouter validates/routes it
       -> win32_input performs the Windows input
       -> ScreenVerifier checks the result
       -> status + memory are updated
       -> loop until terminate
  -> final summary is stored
  -> web UI and overlay read it from :8000
```

Qwen does not directly click Windows. Holo does not directly call Win32. `CogniAgent` connects perception, safety, execution, verification, memory, and UI callbacks.

---

## 2. Running processes and ports

| Process or surface | Owner | Port | Purpose |
|---|---|---:|---|
| Python application | `cogniagent/gui/app.py` | `8000` | Web assets, API, chats, plan approval, run state |
| Holo llama-server | `server_manager.start_llama_server()` | `8089` | Screenshot-to-next-action VLA inference |
| Qwen/Spark planner llama-server | `server_manager.start_planner_server()` | `8090` | Chat answer, plan generation, optional tool synthesis |
| Electron console | `console-app/main.js` | none | Desktop shell displaying `http://127.0.0.1:8000` |
| Electron overlay | `overlay-app/main.js` | none | Always-on-top execution status and HITL controls |

The old documentation sometimes associates port `8082` with overlay hide/show control. The current overlay does not run an HTTP server. It calls `BrowserWindow.setContentProtection(true)`, which excludes the overlay from Windows screen capture.

---

## 3. Complete example: user request to saved result

```mermaid
sequenceDiagram
    actor User
    participant UI as web/app.js
    participant HTTP as WebUIRequestHandler
    participant Plan as server_manager.py
    participant Qwen as Planner :8090
    participant App as gui/app.py
    participant Agent as CogniAgent
    participant VLM as VLMEngine
    participant Holo as Holo :8089
    participant Router as ActionRouter
    participant Win32 as win32_input.py
    participant Verify as ScreenVerifier
    participant DB as chats_db.json / memory

    User->>UI: Open Notepad, type text, save file
    UI->>HTTP: POST /api/chat
    HTTP->>HTTP: _create_plan()
    HTTP-->>UI: 202 Planner started
    HTTP->>HTTP: _plan_in_background() thread
    HTTP->>Plan: gui_app.run_planner_chat()
    Plan->>Qwen: POST /v1/chat/completions
    Qwen-->>Plan: desktop-plan response
    Plan-->>HTTP: formatted plan
    HTTP->>DB: save plan and plan_created state
    UI->>HTTP: GET /api/status (poll)
    HTTP-->>UI: active_plan
    User->>UI: Execute Plan
    UI->>HTTP: POST /api/confirm
    HTTP->>HTTP: _confirm_run() + risk checks
    HTTP->>App: start_agent_task()
    App->>App: execute_agent_task() thread
    App->>Agent: CogniAgent(); run_task()
    loop One desktop step
        Agent->>VLM: reason(task, messages)
        VLM->>VLM: capture_screen() + encode_screenshot()
        VLM->>Holo: chat.completions.create(..., tools=...)
        Holo-->>VLM: one native tool call
        VLM->>VLM: parse_native_tool_call() + Step validation
        VLM-->>Agent: parsed action + screenshot + dimensions
        Agent->>Agent: policy, repetition, completion, HITL checks
        Agent->>Router: execute_vlm_action()
        Router->>Win32: mouse/key/window function
        Win32-->>Router: native action completed
        Router-->>Agent: success/detail/is_done
        Agent->>VLM: capture_screen(for_vlm=False)
        Agent->>Verify: compute_screen_diff() + detect_failure()
        Verify-->>Agent: verified or failure reason
        Agent->>DB: EpisodicMemory.store()
        Agent-->>App: on_step_complete callback
        App->>DB: persist_chat_execution()
    end
    Agent-->>App: run result
    App->>App: synthesize_task_summary()
    App->>DB: final message, status, metrics, profile learning
    UI->>HTTP: GET /api/status
    HTTP-->>UI: completed chat and execution state
```

---

## 4. Phase A — application startup

### Exact call chain

```text
python run_agent_gui.py
  -> cogniagent.gui.app.main()
       -> gui_telemetry.kill_port_owner(8000, 8082, 8089, 8090)
       -> sync_chats_on_startup()
       -> ThreadingHTTPServer((host, 8000), WebUIRequestHandler)
       -> start_telemetry_thread()
       -> background init_models_sequential()
            -> app.start_llama_server(max_gpu=True)
                 -> server_manager.start_llama_server(model_path, max_gpu=True)
                      -> ensure_cuda_runtime()
                      -> cuda_backend_available()
                      -> build_vla_server_command()
                      -> subprocess.Popen(llama-server on 8089)
       -> background launch_electron_delayed()
            -> Electron loads console-app/main.js
                 -> createWindow()
                 -> BrowserWindow.loadURL(http://127.0.0.1:8000)
       -> httpd.serve_forever()
```

### What each file does

- `run_agent_gui.py` is a compatibility entry point. Its only meaningful startup action is calling `main()`.
- `gui/app.py::main()` owns application lifecycle and the HTTP server.
- `gui/server.py::WebUIRequestHandler` serves both static UI files and JSON API routes.
- `gui/server_manager.py` owns both local `llama-server` child processes.
- `console-app/main.js::createWindow()` creates the desktop shell. It does not contain agent logic.

### Current planner behavior

Only the Holo VLA is warmed during startup. The planner starts when a planning request arrives. `run_planner_chat()` currently defaults to keeping the planner resident during normal execution; tests request cleanup.

---

## 5. Phase B — the user sends a request and gets a plan

### 5.1 Frontend call

The composer calls:

```text
cogniagent/gui/web/app.js::sendMessage()
  -> api("/api/chat", {
       method: "POST",
       body: { message, chat_id }
     })
```

`api()` is a small wrapper around browser `fetch()` that serializes JSON and converts non-2xx responses into JavaScript errors.

### 5.2 HTTP route dispatch

```text
WebUIRequestHandler.do_POST()
  -> _authorize(mutating=True)
  -> _read_json()
  -> because path == /api/chat:
       _create_plan(payload)
```

`_authorize()` enforces loopback/pairing rules. `_read_json()` bounds and parses the request body.

### 5.3 Plan request creation

```text
WebUIRequestHandler._create_plan(payload)
  -> validate_chat_message(payload["message"])
  -> reject if another run or planner job is active
  -> load_chats_db()
  -> update chat intent/history/status = planning
  -> save_chats_db()
  -> update gui_app.agent_status
  -> start thread(target=_plan_in_background)
  -> return HTTP 202
```

The HTTP request returns quickly. Planning continues in the `omnivla-planner` thread.

### 5.4 Background planning

```text
WebUIRequestHandler._plan_in_background(chat_id, message)
  -> optionally ChatsRAG.index_message()
  -> optionally ChatsRAG.search_context()
  -> get_user_profile()
  -> UserProfileMemory.learn_from_message()
  -> UserProfileMemory.get_planner_context()
  -> gui_app.run_planner_chat(...)
       -> server_manager.run_planner_chat(...)
```

Inside `server_manager.run_planner_chat()`:

```text
start_planner_server(use_gpu=False)
  -> build_planner_server_command(..., ngl=0)
  -> subprocess.Popen(llama-server on 8090)
  -> wait for /health

detect_file_search_intent() / detect_webpage_read_intent() /
detect_notification_intent()
  -> optionally run a background tool before the model call

build_planner_messages()
requests.post(http://127.0.0.1:8090/v1/chat/completions)
parse_model_tool_call()                 # if the model requests a headless tool
parse_agentic_plan(raw_reply)           # recognizes ```desktop-plan
return formatted plan or direct answer
```

Back in `_plan_in_background()`:

```text
parse_agentic_plan(response)
  -> if has_plan:
       chat.reviewed_plan = parsed steps
       chat.status = plan_created
     else:
       chat.reviewed_plan = None
       chat.status = idle
  -> append assistant response
  -> save_chats_db()
  -> _sync_active_chat()
```

This creates two valid branches:

1. **Desktop work:** Qwen emits a desktop plan, so the UI shows an Execute button.
2. **Direct answer/headless tool:** Qwen answers in chat; no Holo/Win32 execution starts.

### 5.5 How the plan reaches the screen

```text
app.js::fetchStatus()
  -> GET /api/status
  -> WebUIRequestHandler.do_GET()
  -> _status_payload()
       -> load_chats_db()
       -> gui_app.get_safe_status()
       -> _active_plan()
       -> combine selected-chat state and live execution state
  -> app.js::renderStatus(data)
       -> renderConversation(data)
       -> extractPlanCardData(message.content)
       -> renderAssistantMessageBody(...)
       -> renderExecution(data)
```

The browser polls faster while planning or execution is active.

---

## 6. Phase C — plan approval starts execution

### 6.1 Frontend approval

```text
app.js::runPlan()
  -> read state.status.active_plan
  -> require risk checkbox when needed
  -> POST /api/confirm with:
       task
       source_task
       approved=true
       risk_acknowledged
       chat_id
       max_steps
```

### 6.2 Server approval and safety boundary

```text
WebUIRequestHandler.do_POST()
  -> _confirm_run(payload)
       -> validate_task(task)
       -> validate_task(source_task)
       -> load the server-side saved plan
       -> verify submitted plan still matches saved plan
       -> assess_task_risk(source_task + plan)
       -> require plan approval if policy says so
       -> require explicit acknowledgement for high-impact intent
       -> build execution_prompt containing objective + reviewed plan
       -> _start_agent_task(execution_prompt, run_policy)
```

The browser cannot silently replace the plan at approval time because `_confirm_run()` compares it with the server-side stored copy.

### 6.3 Thread handoff

```text
server.py::_start_agent_task()
  -> gui_app.start_agent_task()
       -> acquire execution_lock
       -> reject an overlapping run
       -> Thread(target=execute_agent_task, name="omnivla-executor")
```

The API returns `202`; the long task runs outside the HTTP handler.

---

## 7. Phase D — construction of the agent

`gui/app.py::execute_agent_task()` first updates live status, optionally starts recording, ensures Holo is healthy, and launches the overlay.

It then constructs:

```python
agent = CogniAgent()
```

`CogniAgent.__init__()` constructs these collaborators:

| Field | Class | File | Job |
|---|---|---|---|
| `self.vlm` | `VLMEngine` | `perception/vlm_engine.py` | Screenshot capture, prompt, Holo call, action validation |
| `self.executor` | `ActionRouter` | `execution/router.py` | Safety checks, coordinate scaling, native action dispatch |
| `self.memory` | `EpisodicMemory` | `memory/episodic_memory.py` | Recall/store action episodes and trajectories |
| `self.verifier` | `ScreenVerifier` | `perception/verification.py` | Before/after image comparison and failure detection |
| `self.skills_registry` | `SkillRegistry` | `skills/skill_registry.py` | Match reusable skill instructions to the task |

`execute_agent_task()` also connects callbacks:

| Callback installed on `CogniAgent` | Local function in `execute_agent_task()` | Effect |
|---|---|---|
| `check_stop_callback` | lambda reading `stop_requested` | Cooperative stop |
| `check_pause_callback` | lambda reading `agent_status["paused"]` | Pause at safe boundaries |
| `on_status_change` | `on_status_update()` | Update phase/action/HITL status |
| `on_timing_sample` | `on_timing_update()` | Intended to record model/action/verification durations; see wiring note below |
| `on_critic_evaluation` | `on_critic_eval()` | Intended to store structural review result; see wiring note below |
| `on_step_complete` | `on_step_complete()` | Append step, screenshot, persist chat snapshot |
| `wait_for_hitl_response` | `wait_for_hitl()` | Block until `/api/hitl_submit` signals an event |

Finally:

```text
execute_agent_task()
  -> agent.run_task(task, max_steps)
```

Current wiring note: `CogniAgent._record_timing()` reads `self.on_timing_update`, but `execute_agent_task()` assigns `agent.on_timing_sample`. Similarly, `_notify_critic()` reads `self.on_critic_update`, but the app assigns `agent.on_critic_evaluation`. Therefore those two GUI callbacks are currently not invoked through these assignments. Step-level critic state is still computed inside `run_task()` and included in `step_info`; the mismatch mainly affects the separate live critic/timing fields. This is an implementation bug, not the intended call flow.

---

## 8. Phase E — what happens inside every agent step

### 8.1 Pre-loop context

Before the first screenshot, `CogniAgent.run_task()` enriches the task:

```text
SkillRegistry.match_skill(task)
  -> SkillRegistry.format_skill_prompt_for_holo(...)

get_user_profile()
  -> UserProfileMemory.get_vla_context()

EpisodicMemory.recall(task, app_context="desktop")
```

These are guidance only. Saved coordinates are never replayed blindly.

### 8.2 One iteration

```text
CogniAgent.run_task()
  1. _wait_while_paused() and _should_stop()
  2. _notify("thinking", "Reading the screen")
  3. VLMEngine.reason(active_task_prompt, messages)
  4. verify_action_with_critic(task, vlm_result)
  5. _display_action() and _notify("acting", ...)
  6. ActionRouter.action_signature(vlm_result)
  7. ActionRouter.assess_action_risk(parsed_action)
  8. apply HITL/repetition/completion safety gates
  9. ActionRouter.execute_vlm_action(vlm_result, orig_dims)
 10. VLMEngine.capture_screen(for_vlm=False)
 11. ScreenVerifier.compute_screen_diff(before, after)
 12. ScreenVerifier.detect_failure(...)
 13. append tool observation for the next Holo call
 14. EpisodicMemory.store(Episode(...))
 15. on_step_complete(step_info)
 16. stop on is_done, otherwise repeat
```

Despite its name, `verify_action_with_critic()` does not currently call Qwen. It performs a bounded deterministic structural check. Runtime safety is mainly enforced by Pydantic action validation, the router, risk/HITL gates, repeat blocking, and screen verification.

---

## 9. Phase F — screenshot to validated Holo action

### `VLMEngine.reason()` call chain

```text
VLMEngine.reason(task, messages)
  -> capture_screen()
       -> mss.mss().grab(monitor)
       -> fallback: PIL.ImageGrab.grab()
  -> encode_screenshot()
       -> bound resolution
       -> JPEG encode
       -> base64 encode
  -> recent_execution_feedback(messages)
  -> extract_working_memory(messages)
  -> trim_to_last_n_images(messages)
  -> compact_execution_history(messages)
  -> OpenAI-compatible client.chat.completions.create(
       model=Holo,
       messages=messages,
       tools=native_tools_for_task(task),
       tool_choice="required"
     )
  -> parse_native_tool_call(response.message)
       -> JSON-decode function arguments
       -> Step.model_validate(payload)
       -> concrete Pydantic action class validation
  -> return vlm_result
```

`vlm_result` contains:

```text
parsed_action   validated tool dictionary
action_desp     tool name
screenshot      before-action PIL image
orig_dims       captured monitor width/height
screen_origin   monitor left/top coordinate offset
note            task-relevant observation
tool_call_id    model tool call identity
```

If native tool calling is unavailable, `parse_vlm_output()` validates the legacy JSON format through the same `Step` schema. Invalid output causes a bounded retry; the code never invents a click.

---

## 10. Phase G — three concrete action examples

### Example step 1: open Notepad

Holo can return:

```json
{"tool_name":"open_app","app_name":"Notepad"}
```

Call chain:

```text
CogniAgent.run_task()
  -> ActionRouter.execute_vlm_action()
       -> win32_input.key_press("win")
       -> win32_input.type_text("Notepad")
       -> win32_input.key_press("enter")
```

### Example step 2: click editor and type

Holo can return:

```json
{
  "tool_name": "click_and_type",
  "element": "Notepad editing area",
  "x": 500,
  "y": 320,
  "text": "Hello from OmniVLA",
  "submit": false,
  "clear_existing": false
}
```

Call chain:

```text
ActionRouter.execute_vlm_action()
  -> resolve_click_coordinates(action, orig_dims, screen_origin)
       normalized 0..1000 coordinates -> physical monitor pixels
  -> win32_input.get_focus_context()
  -> win32_input.mouse_click(x, y)
  -> win32_input.paste_text_preserving_clipboard(text)
       fallback -> win32_input.type_text(text)
  -> win32_input.get_focus_context()
  -> return {success, detail, is_done, focus_changed}
```

### Example step 3: save

Holo can return:

```json
{"tool_name":"key_press","key":"ctrl+s"}
```

Call chain:

```text
ActionRouter.execute_vlm_action()
  -> normalize and check shortcut against config.safety.banned_shortcuts
  -> win32_input.resolve_vk("ctrl") and resolve_vk("s")
  -> win32_input.hotkey("ctrl", "s")
       -> key_down("ctrl")
       -> key_down("s")
       -> key_up("s")
       -> key_up("ctrl")
```

If a Save As dialog appears, the next screenshot lets Holo choose the filename field and continue. The reviewed plan is not a hard-coded macro; the agent replans from every screen.

---

## 11. ActionRouter dispatch map

All executable Holo actions enter through `ActionRouter.execute_vlm_action()`.

| Tool name | Router calls | Result |
|---|---|---|
| `click` | `resolve_click_coordinates()` -> `win32_input.mouse_click()` | Left click |
| `double_click` | coordinate resolver -> `mouse_double_click()` | Double click |
| `right_click` | coordinate resolver -> `mouse_click(button="right")` | Context click |
| `move` | coordinate resolver -> `smooth_move_to()` | Move pointer |
| `drag` | resolve start/end -> `mouse_drag()` | Drag between points |
| `click_and_type` | click -> optional Ctrl+A/Backspace -> paste/type -> optional Enter | Combined form action |
| `type` | `paste_text_preserving_clipboard()` or `type_text()` | Text at current focus |
| `key_press` | `resolve_vk()` -> `key_press()` or `hotkey()` | Key/shortcut |
| `scroll` | optional pointer move -> `mouse_scroll()` | Wheel up/down |
| `wait` | bounded `time.sleep()` | Wait for UI |
| `get_open_apps` | `get_open_windows()` | Return window titles |
| `switch_to_app` | `focus_window()` | Focus matching window |
| `open_app` | Win key -> type app name -> Enter | Start via Windows search |
| `minimize_all_apps` | `minimize_all_windows()` | Show desktop |
| `compound_action` | recursively call `execute_vlm_action()` for up to five sub-actions | Batch small actions |
| `terminate` | no native input | End run with success/failure |

`hitl_intervention` is handled in `CogniAgent.run_task()` before normal router dispatch because it needs the UI event bridge.

---

## 12. Verification and feedback loop

After each action:

```text
before image = vlm_result["screenshot"]
after image  = VLMEngine.capture_screen(for_vlm=False)

ScreenVerifier.compute_screen_diff(before, after)
  -> normalize image sizes/channels
  -> sample pixels if needed
  -> threshold changed pixels
  -> return changed, diff_ratio, description

ScreenVerifier.detect_failure(diff_result, action, execution_result)
  -> return None when acceptable
  -> return a failure reason when action failed or produced no required change
```

Then `CogniAgent` adds a tool observation to `messages`. The next `VLMEngine.reason()` receives the new screenshot plus recent outcomes, so Holo can continue or recover.

The agent also tracks:

- recent action signatures;
- actions that already failed verification;
- consecutive failures;
- whether any verified progress happened;
- action types required by the original task;
- whether a previous failure is unresolved.

This prevents loops and blocks a false `terminate(success)`.

---

## 13. Status flow back to both UIs

### Core callbacks

```text
CogniAgent._notify(...)
  -> execute_agent_task.on_status_update()
  -> gui_app.agent_status updated

CogniAgent.on_step_complete(step_info)
  -> execute_agent_task.on_step_complete()
  -> agent_status.steps.append(step_info)
  -> persist_chat_execution(chat_id, safe_status)
  -> chats_db.json updated
```

### Command Center

```text
app.js::fetchStatus()
  -> GET /api/status
  -> _status_payload()
  -> renderStatus()

app.js::fetchScreen()
  -> GET /api/screen
  -> _screen_payload()
  -> renderScreenEvidence()
```

### Overlay

```text
overlay-app/renderer.js::pollStatus()
  -> GET http://127.0.0.1:8000/api/status
  -> renderStatus(payload.execution_live || payload)
  -> renderTrace()
```

The overlay uses `preload.js` to call Electron IPC and temporarily enable mouse interaction around its controls. Agent code is never exposed to the renderer.

---

## 14. Human intervention, pause, and stop

### HITL

```text
Holo returns hitl_intervention OR ActionRouter.assess_action_risk() flags an action
  -> CogniAgent._notify("hitl", question)
  -> execute_agent_task.on_status_update()
  -> UI sees phase=hitl
  -> user submits response
  -> POST /api/hitl_submit
  -> WebUIRequestHandler._submit_hitl()
  -> gui_app.hitl_response is populated
  -> gui_app.hitl_event.set()
  -> execute_agent_task.wait_for_hitl() returns response
  -> CogniAgent continues or blocks action
```

For an OTP, the user response can replace the text of a pending `type` or `click_and_type` action. The model is not allowed to guess a verification code.

### Pause

```text
POST /api/pause
  -> _pause_run(True)
  -> agent_status["paused"] = True
  -> CogniAgent._wait_while_paused() waits at action boundaries
```

`/api/resume` performs the reverse.

### Stop

```text
POST /api/stop
  -> _stop_run()
  -> gui_app.stop_agent()
  -> stop_requested = True
  -> active_agent.stop()
  -> CogniAgent checks _should_stop() at safe boundaries
```

Stop is cooperative; it does not forcibly interrupt every native API call in the middle of execution.

---

## 15. Completion flow

Holo ends a task with:

```json
{"tool_name":"terminate","status":"success","reason":"The text is visible in Notepad and the file has been saved."}
```

Before accepting success, `CogniAgent.run_task()` checks that required actions were executed, verified progress exists, and no failure remains unresolved.

Then:

```text
ActionRouter.execute_vlm_action()
  -> returns is_done=True

CogniAgent.run_task()
  -> store successful Trajectory when memory is available
  -> return status, steps, terminal_reason, timing

gui_app.execute_agent_task()
  -> synthesize_task_summary(...)
       -> try planner/Holo completion endpoint
       -> fall back to deterministic summary
  -> append assistant run_result to chat_history
  -> UserProfileMemory.learn_from_task()
  -> send_notification()
  -> set phase done/failed
  -> persist run metrics and final execution snapshot
```

The frontend learns about completion on its next `/api/status` poll.

---

## 16. Memory flow

There are three different memory systems; they should not be confused.

| Memory | Class | Written by | Read by |
|---|---|---|---|
| Chat history/RAG | `ChatsRAG` | `_plan_in_background()` | Future planning requests |
| Action episodes/trajectories | `EpisodicMemory` | `CogniAgent.run_task()` | Beginning of future desktop tasks |
| User preferences/habits | `UserProfileMemory` | messages, settings, completed tasks | Planner and VLA prompts |

Typed text is redacted from episodic action serialization by `CogniAgent._memory_action()`; it stores character counts instead of the content.

---

## 17. Skill execution flow

At runtime:

```text
CogniAgent.run_task(task)
  -> SkillRegistry.match_skill(task)
       -> explicit @skill match, triggers, wildcard/token matching
  -> SkillRegistry.format_skill_prompt_for_holo(skill, params)
  -> append procedural guidance to active_task_prompt
  -> normal VLM screenshot/action loop continues
```

A skill supplies strategy and visual landmarks; it does not bypass the live screenshot, router, or safety checks.

### Skill creation by observation

```text
POST /api/observe/start
  -> _start_observation_session()
  -> ObservationLearner.start_observation()
  -> NativeObservationRecorder.start()

Windows user input
  -> NativeObservationRecorder._poll_loop()
  -> _enqueue()
  -> _consume()
  -> ObservationLearner.record_click()/record_typing()/record_key()

POST /api/observe/stop
  -> _stop_observation_session()
  -> NativeObservationRecorder.stop()
  -> ObservationLearner.stop_observation()

POST /api/skills/synthesize
  -> _synthesize_skill_from_observation()
  -> start_planner_server()
  -> SkillSynthesizer.synthesize_skill()
       -> analyze_visual_context_with_holo()
       -> TeachingToSkillCompiler.compile_observation()
  -> SkillRegistry.save_skill()
```

Demonstrated typing is stored as `{{typed_value}}`, not as the original secret text.

---

## 18. Important classes and their methods

### `WebUIRequestHandler` — `cogniagent/gui/server.py`

| Method | Called by | Calls / responsibility |
|---|---|---|
| `do_GET()` | browser/overlay | Static assets, status, screen, skills, profile, pairing |
| `do_POST()` | browser/overlay | Dispatch all mutation routes |
| `_authorize()` | GET/POST dispatch | Local/remote/pairing access checks |
| `_read_json()` | `do_POST()` | Bounded JSON body parsing |
| `_create_plan()` | `/api/chat` | Save planning state and spawn planner thread |
| `_plan_in_background()` | planner thread | RAG/profile context, model call, save reply/plan |
| `_confirm_run()` | `/api/confirm` | Plan integrity, risk, approval, execution start |
| `_status_payload()` | `/api/status` | Combine selected chat with live execution |
| `_screen_payload()` | `/api/screen` | Return compressed current execution screenshot |
| `_submit_hitl()` | `/api/hitl_submit` | Deliver operator response to waiting agent |
| `_pause_run()` / `_stop_run()` | execution controls | Cooperative run control |

### `CogniAgent` — `cogniagent/agent.py`

| Method | Purpose |
|---|---|
| `__init__()` | Construct VLM, router, verifier, memory, skills |
| `run_task()` | Main perceive-act-verify loop |
| `resolve_step_budget()` | Bound initial step budget |
| `_wait_while_paused()` / `_should_stop()` | Cooperative controls |
| `_display_action()` | Privacy-safe UI description |
| `_memory_action()` | Redacted serialized action for memory |
| `_required_action_evidence()` | Infer actions that must occur before success |
| `_tool_observation()` | Feed execution result back to Holo |
| `verify_action_with_critic()` | Deterministic structural action review |
| `_notify()` / `_record_timing()` | Call GUI callbacks |

### `VLMEngine` — `cogniagent/perception/vlm_engine.py`

| Method | Purpose |
|---|---|
| `__init__()` | Choose local/OpenAI/Anthropic client and capture monitor |
| `capture_screen()` | Capture selected monitor with fallback |
| `encode_screenshot()` | Bound and JPEG/base64 encode frame |
| `reason()` | Build visual context, call model, validate one tool |
| `_anthropic_completion()` | Translate messages for Anthropic provider |

Important module functions: `native_tool_definitions()`, `parse_native_tool_call()`, `parse_vlm_output()`, `trim_to_last_n_images()`, and `compact_execution_history()`.

### `ActionRouter` — `cogniagent/execution/router.py`

| Method | Purpose |
|---|---|
| `resolve_click_coordinates()` | Convert normalized model coordinates to real monitor pixels |
| `action_signature()` | Stable identity for repeat/cycle blocking |
| `is_dummy_verification_code()` | Reject guessed/test OTP-like input |
| `assess_action_risk()` | Flag delete, payment, auth, security, or similar targets |
| `execute_vlm_action()` | Validate fields and dispatch native operation |

### `ScreenVerifier` — `cogniagent/perception/verification.py`

| Method | Purpose |
|---|---|
| `compute_screen_diff()` | Quantify visible before/after change |
| `detect_failure()` | Decide whether outcome is acceptable for that action |

### Optional `UIAutomationGrounder` — `cogniagent/perception/uia_grounding.py`

| Method | Purpose |
|---|---|
| `capture_state()` | Read visible Windows accessibility controls |
| `validate_click_target()` | Compare click point/control name with expected description |

This helper exists for semantic grounding, but it is not called in the default central loop unless UIA safety integration is enabled/wired by the relevant path.

---

## 19. API-to-method map

| HTTP route | Frontend caller | Python handler |
|---|---|---|
| `POST /api/chat` | `sendMessage()` | `_create_plan()` |
| `GET /api/status` | `fetchStatus()`, overlay `pollStatus()` | `_status_payload()` |
| `GET /api/screen` | `fetchScreen()` | `_screen_payload()` |
| `POST /api/plans/select` | `selectPlan()` | `_select_plan()` |
| `POST /api/confirm` | `runPlan()` | `_confirm_run()` |
| `POST /api/pause` | `togglePause()` | `_pause_run(True)` |
| `POST /api/resume` | `togglePause()` | `_pause_run(False)` |
| `POST /api/stop` | `stopRun()` | `_stop_run()` |
| `POST /api/hitl_submit` | `sendMessage()` or overlay `submitHitl()` | `_submit_hitl()` |
| `GET /api/skills` | `loadSkills()` | `_list_skills()` |
| `POST /api/skills` | skill editor | `_save_skill_definition()` |
| `POST /api/observe/start` | skill teaching UI | `_start_observation_session()` |
| `POST /api/observe/stop` | skill teaching UI | `_stop_observation_session()` |
| `POST /api/skills/synthesize` | skill teaching UI | `_synthesize_skill_from_observation()` |
| `POST /api/settings` | settings UI | `_save_settings()` |
| `POST /api/safety` | settings UI | `_save_safety()` |
| `POST /api/shutdown` | console/overlay | runtime shutdown thread |

---

## 20. Where to debug a failure

| Symptom | Start here | Follow next |
|---|---|---|
| Message button does nothing | `web/app.js::sendMessage()` | `server.py::do_POST()` -> `_create_plan()` |
| Plan never appears | `_plan_in_background()` | `app.run_planner_chat()` -> `server_manager.run_planner_chat()` |
| Execute button returns 409/428 | `server.py::_confirm_run()` | plan matching, approval, risk, API key checks |
| Holo is not reachable | `app.start_llama_server()` | `server_manager.start_llama_server()` and port `8089` health |
| Model returns invalid action | `VLMEngine.reason()` | `parse_native_tool_call()` / `Step.model_validate()` |
| Click lands in wrong place | `ActionRouter.resolve_click_coordinates()` | `orig_dims`, `screen_origin`, monitor config |
| Key/click does not occur | `ActionRouter.execute_vlm_action()` | matching `win32_input` method and corner failsafe |
| Action happens but agent says failure | `ScreenVerifier.compute_screen_diff()` | `detect_failure()` thresholds/action semantics |
| UI does not show latest step | `execute_agent_task.on_step_complete()` | `persist_chat_execution()` -> `_status_payload()` |
| Agent repeats itself | `ActionRouter.action_signature()` | `recent_action_signatures`, `failed_action_signatures` in `run_task()` |
| HITL response is stuck | `_submit_hitl()` | `hitl_response`, `hitl_event`, `wait_for_hitl()` |

---

## 21. The whole example in one call stack

```text
User: "Open Notepad, type Hello from OmniVLA, and save the file"

app.js.sendMessage
 -> POST /api/chat
 -> WebUIRequestHandler.do_POST
 -> WebUIRequestHandler._create_plan
 -> Thread: WebUIRequestHandler._plan_in_background
 -> gui_app.run_planner_chat
 -> server_manager.run_planner_chat
 -> Qwen :8090
 -> server_manager.parse_agentic_plan
 -> chats_db.json

app.js.fetchStatus -> GET /api/status -> _status_payload -> renderStatus
User clicks Execute
app.js.runPlan
 -> POST /api/confirm
 -> WebUIRequestHandler._confirm_run
 -> control_plane.assess_task_risk
 -> server._start_agent_task
 -> gui_app.start_agent_task
 -> Thread: gui_app.execute_agent_task
 -> CogniAgent.__init__
 -> CogniAgent.run_task

Step: open Notepad
 -> VLMEngine.reason
 -> VLMEngine.capture_screen
 -> Holo :8089
 -> parse_native_tool_call -> Step.model_validate
 -> ActionRouter.execute_vlm_action(open_app)
 -> win32_input.key_press/type_text/key_press
 -> ScreenVerifier.compute_screen_diff/detect_failure
 -> EpisodicMemory.store
 -> on_step_complete -> persist_chat_execution

Step: enter text
 -> same screenshot/reason loop
 -> ActionRouter.execute_vlm_action(click_and_type)
 -> resolve_click_coordinates
 -> mouse_click
 -> paste_text_preserving_clipboard or type_text
 -> verify/store/publish

Step: save
 -> same screenshot/reason loop
 -> ActionRouter.execute_vlm_action(key_press ctrl+s)
 -> win32_input.hotkey
 -> next screenshots handle Save As if needed
 -> verify/store/publish

Step: finish
 -> Holo terminate(success)
 -> completion evidence checks
 -> CogniAgent.run_task returns
 -> gui_app.synthesize_task_summary
 -> save final run_result + metrics + profile learning
 -> app.js.fetchStatus/renderStatus displays completion
```

That is the current end-to-end workflow from UI input to native Windows action and back to the final chat response.
