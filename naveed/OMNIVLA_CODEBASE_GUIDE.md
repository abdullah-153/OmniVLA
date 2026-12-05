# OmniVLA Codebase Guide for Naveed

This guide explains the project in simple words. Start with **Part 1**, then use the reading order in **Part 8**. You do not need to understand every file on the first day.

## Part 1: What this project does

OmniVLA is a **Windows desktop-control AI agent**.

You give it a job, for example:

> Open Notepad, type a message, and save it.

The system then does this:

1. A planner turns your request into a small plan.
2. You review and approve that plan.
3. The agent takes a screenshot of Windows.
4. A vision AI model looks at the screenshot.
5. The model chooses one action, such as click, type, scroll, or press a key.
6. Python sends that mouse or keyboard action to Windows.
7. The system takes another screenshot and checks whether the action worked.
8. It repeats these steps until the task finishes or needs your help.

The simplest system flow is:

```text
User request
    -> Planner makes a runbook
    -> User approves it
    -> Screenshot is taken
    -> Vision model chooses ONE action
    -> Safety checks inspect the action
    -> Windows receives mouse/keyboard input
    -> Screen change is checked
    -> Memory and the UI are updated
    -> Repeat or finish
```

There are two AI models in the default local setup:

- **Holo-3.1 4B** is the vision/action model. It sees the screen and chooses the next desktop action.
- **Qwen3.5 4B** is the planner and critic. It creates the plan, checks actions, and writes the final result for the user.

## Part 2: Repository tree — every tracked file

Words used below:

- **Entry file** means a file used to start the program.
- **Backend** means Python code doing the real work.
- **Frontend** means the screen the user sees.
- **Wrapper** means a small file that forwards work to another file.
- **Generated** means made automatically from another source file.
- Empty `__init__.py` files simply tell Python that a folder is a Python package.

```text
OmniVLA/
|
|-- .gitignore
|   Files and folders Git must not upload, such as models, logs, memory,
|   recordings, node_modules, and private chat data.
|
|-- README.md
|   Short official setup, run, and test instructions.
|
|-- PROJECT.md
|   Old/high-level milestone and interface notes. Useful as a summary, but
|   the current code is more complete than some milestone statuses shown here.
|
|-- ORIGINAL_REQUEST.md
|   The original project requirements and acceptance criteria.
|
|-- DESIGN.md
|   Current product/UI rules: pages, layout, colors, motion, and behavior.
|
|-- DESIGNv2.md
|   Large visual style reference: color tokens, fonts, spacing, components,
|   CSS examples, and design inspiration.
|
|-- requirements.txt
|   Python packages that must be installed.
|
|-- run_agent_gui.py
|   MAIN START FILE. It imports the real GUI/backend app and calls main().
|
|-- gui_server.py
|   Compatibility wrapper. It re-exports web-server items from
|   cogniagent/gui/server.py for older code/tests.
|
|-- gui_telemetry.py
|   Reads free NVIDIA VRAM and can stop a process owning one of the app ports.
|
|-- run_e2e_tests.py
|   Finds and runs unittest-style tests inside tests/.
|
|-- test_native_input.py
|   Manual and dangerous-to-run-carelessly input test. It moves the real mouse,
|   clicks, types, presses keys, and checks the corner failsafe.
|
|-- start_holo3.1.ps1
|   Standalone PowerShell launcher for the Holo model server. It checks files,
|   starts llama-server, writes logs/PID, and checks health.
|
|-- stop_holo3.1.ps1
|   Stops the standalone llama-server and removes its PID file.
|
|-- cogniagent/                         MAIN PYTHON PACKAGE
|   |
|   |-- __init__.py
|   |   Marks cogniagent as a Python package.
|   |
|   |-- config.py
|   |   All default settings: model URL/path, GPU/context values, screenshot
|   |   options, action timing, memory, limits, and banned shortcuts.
|   |
|   |-- agent.py
|   |   THE CORE LOOP. It asks the vision model for an action, checks safety,
|   |   runs the action, verifies it, uses the critic, saves memory, and repeats.
|   |
|   |-- perception/                    HOW THE AGENT SEES AND CHECKS WINDOWS
|   |   |
|   |   |-- __init__.py
|   |   |   Marks perception as a Python package.
|   |   |
|   |   |-- vlm_engine.py
|   |   |   Takes screenshots, sends them to the vision model, defines the exact
|   |   |   JSON action format, validates model output, and limits old context.
|   |   |
|   |   |-- verification.py
|   |   |   Compares before/after screenshots and checks whether an action caused
|   |   |   a useful visible or accessible UI change.
|   |   |
|   |   |-- state.py
|   |   |   Small data shapes for a screen state and a UI element.
|   |   |
|   |   `-- uia_grounding.py
|   |       Uses Windows accessibility information through pywinauto. It can
|   |       describe controls and block an obvious wrong-label click.
|   |
|   |-- reasoning/                     SMALL ACTION DATA TYPES
|   |   |
|   |   |-- __init__.py
|   |   |   Marks reasoning as a Python package.
|   |   |
|   |   `-- action_reasoner.py
|   |       Defines AgentAction, a simple object used by verification code.
|   |
|   |-- execution/                     HOW DECISIONS BECOME REAL INPUT
|   |   |
|   |   |-- __init__.py
|   |   |   Marks execution as a Python package.
|   |   |
|   |   |-- router.py
|   |   |   Converts model actions into safe calls. It validates coordinates,
|   |   |   text, waits, shortcuts, app switching, scrolling, and termination.
|   |   |
|   |   `-- win32_input.py
|   |       Low-level Windows ctypes code. It moves/clicks the mouse, types text,
|   |       presses keys, lists/focuses windows, and provides the corner failsafe.
|   |
|   |-- memory/                        WHAT THE AGENT REMEMBERS
|   |   |
|   |   |-- __init__.py
|   |   |   Marks memory as a Python package.
|   |   |
|   |   |-- episodic_memory.py
|   |   |   Saves completed action experiences and task summaries in ChromaDB,
|   |   |   then retrieves similar successful experiences later.
|   |   |
|   |   `-- chats_rag.py
|   |       Indexes chat messages and searches old conversations for useful
|   |       context when making a new plan.
|   |
|   `-- gui/                           COMMAND CENTER BACKEND + WEB UI
|       |
|       |-- __init__.py
|       |   Marks gui as a Python package.
|       |
|       |-- app.py
|       |   Main runtime coordinator. Holds live status, starts models, runs the
|       |   agent in a thread, records video, updates the UI, and starts Electron.
|       |
|       |-- server_manager.py
|       |   Builds and runs both llama-server commands. Holo uses port 8089;
|       |   the CPU planner/critic uses port 8090.
|       |
|       |-- server.py
|       |   Local HTTP API and web server. It serves the frontend, stores chats,
|       |   creates/approves plans, starts/stops runs, and handles mobile pairing.
|       |
|       |-- control_plane.py
|       |   Validates API input and settings. It detects risky task words,
|       |   applies approval rules, and creates short-lived pairing tokens.
|       |
|       |-- web_assets.py
|       |   Safely reads frontend files and returns the correct content type.
|       |
|       |-- html_assets.py
|       |   Compatibility wrapper that loads index.html as HTML_CONTENT.
|       |
|       `-- web/                       MAIN FRONTEND (PWA)
|           |
|           |-- index.html
|           |   Page structure for Command, Live, History, Safety, and Runtime.
|           |
|           |-- app.css
|           |   All main Command Center styles, responsive layout, and animations.
|           |
|           |-- app.js
|           |   Browser behavior. Calls the Python API, shows plans/status/steps,
|           |   handles approval, settings, safety, pause, stop, and human input.
|           |
|           |-- sw.js
|           |   PWA service worker. Caches the app shell for faster/reliable load.
|           |
|           |-- manifest.webmanifest
|           |   PWA name, colors, icon, and install behavior for phone/desktop.
|           |
|           `-- icons/omnivla-mark.svg
|               Vector icon used by the web app/PWA.
|
|-- console-app/                       MAIN ELECTRON WINDOW
|   |
|   |-- package.json
|   |   Node project information and Electron dependency.
|   |
|   |-- main.js
|   |   Opens http://127.0.0.1:8000 in a safe, frameless desktop window and
|   |   controls minimize/maximize/close.
|   |
|   `-- preload.js
|       Exposes only a small safe window-control bridge to the web page.
|
|-- overlay-app/                       TRANSPARENT EXECUTION OVERLAY
|   |
|   |-- package.json
|   |   Node project information and Electron dependency.
|   |
|   |-- package-lock.json
|   |   Exact saved npm dependency versions for repeatable overlay installation.
|   |
|   |-- main.js
|   |   Creates an always-on-top transparent window. Port 8082 lets screenshots
|   |   temporarily hide the overlay so the model does not see its own UI.
|   |
|   |-- preload.js
|   |   Gives the overlay one safe ability: turn mouse click-through on/off.
|   |
|   |-- index.html
|   |   Overlay structure: phase, current action, recent actions, and controls.
|   |
|   |-- index.css
|   |   Overlay appearance, edge animation, phase colors, and control styles.
|   |
|   `-- renderer.js
|       Polls status from port 8000 and updates the overlay. Sends pause, stop,
|       and human-response requests back to Python.
|
|-- tests/                             AUTOMATED TESTS
|   |
|   |-- __init__.py
|   |   Marks tests as a Python package.
|   |
|   |-- conftest.py
|   |   Pytest setup. Installs safe fake Windows/screen/config objects so tests
|   |   do not control the real desktop.
|   |
|   |-- test_f1_hosting.py
|   |   Tests model-server commands, health checks, log parsing, VRAM behavior,
|   |   missing files, and port conflicts.
|   |
|   |-- test_f2_brain.py
|   |   Tests the vision model connection, JSON format, retries, and old-image
|   |   removal from prompt history.
|   |
|   |-- test_f3_input.py
|   |   Tests coordinate conversion and fake native mouse/keyboard input,
|   |   invalid coordinates, banned shortcuts, and the failsafe.
|   |
|   |-- test_f4_verify.py
|   |   Tests before/after screen comparison, semantic checks, failure finding,
|   |   and memory behavior.
|   |
|   |-- test_milestone2.py
|   |   Extra integration tests for VLM configuration, retries, prompt trimming,
|   |   and observation messages in the main loop.
|   |
|   |-- test_scenarios.py
|   |   Larger simulated tasks: login, settings changes, database sync, error
|   |   recovery, and repeated invalid form submission.
|   |
|   |-- test_cross_feature.py
|   |   Tests features working together: ports, failed actions, verification,
|   |   replanning, keyboard delay, and long visual history.
|   |
|   |-- test_control_plane.py
|   |   Tests request validation, secret handling, risky-task approval, pairing,
|   |   remote controls, review integrity, and safe retry behavior.
|   |
|   |-- test_command_center_layout.py
|   |   Checks that the frontend has the intended workspaces and real overlay
|   |   phase signals instead of fake progress.
|   |
|   |-- test_performance_profile.py
|   |   Checks the 6 GB GPU profile, short contexts, one server slot, bounded
|   |   output, and compact screenshot history.
|   |
|   |-- test_safety_grounding.py
|   |   Tests Windows accessibility target matching and safe fallback behavior.
|   |
|   `-- mocks/                         FAKE EXTERNAL SYSTEMS USED BY TESTS
|       |
|       |-- mock_chromadb.py
|       |   In-memory fake ChromaDB collections.
|       |
|       |-- mock_ctypes.py
|       |   Fake Windows ctypes/user32 calls that record input without using it.
|       |
|       |-- mock_llama_server.py
|       |   Small fake HTTP AI server with queued responses.
|       |
|       |-- mock_screen.py
|       |   Fake screenshot source with images chosen by a test.
|       |
|       `-- mock_states.py
|           Simple fake UIElement, SemanticState, and AgentAction classes.
|
`-- documentation/                     LONG DESIGN/RESEARCH DOCUMENTS
    |
    |-- 00_Master_Blueprint.md
    |   Big project idea, architecture, hardware limits, stack, and roadmap.
    |
    |-- 01_System_Architecture_Deep_Dive.md
    |   Detailed intended task flow, module interfaces, errors, and privacy.
    |
    |-- 02_Perception_Engine.md
    |   How screenshots and vision-model coordinate grounding are intended to work.
    |
    |-- 03_Task_Decomposition.md
    |   Research/design for breaking a large user task into smaller steps.
    |
    |-- 04_Action_Reasoning.md
    |   Research/design for choosing one VLM action and carrying action history.
    |
    |-- 05_Execution_Layer.md
    |   Research/design for shortcuts, UIA, coordinate clicking, safety, timing,
    |   and cross-application control.
    |
    |-- 06_Memory_And_Verification.md
    |   Research/design for episode storage, recall, screen checks, failure
    |   recovery, and memory cleanup.
    |
    |-- 07_Model_Selection_And_Optimization.md
    |   Model and quantization research for a computer with 6 GB VRAM.
    |
    |-- 08_Advanced_Strategies_Research.md
    |   Future ideas such as visual region focus, coordinate-free grounding,
    |   token pruning, multi-agent systems, benchmarks, and fine-tuning.
    |
    |-- 09_Command_Center_Research_and_Design.md
    |   Reasoning behind the current supervised Command Center and safeguards.
    |
    |-- 10_Local_Performance_Profile.md
    |   Current 6 GB configuration and a simple way to measure task speed.
    |
    |-- generate_documentation_pdfs.py
    |   Converts documentation Markdown into styled HTML/PDF output.
    |
    `-- html_output/
        |-- 00_Master_Blueprint.html
        |-- 01_System_Architecture_Deep_Dive.html
        |-- 02_Perception_Engine.html
        |-- 03_Task_Decomposition.html
        |-- 04_Action_Reasoning.html
        |-- 05_Execution_Layer.html
        |-- 06_Memory_And_Verification.html
        |-- 07_Model_Selection_And_Optimization.html
        `-- 08_Advanced_Strategies_Research.html
            Generated browser-ready copies of documents 00 to 08. Read the .md
            source files when changing documentation; regenerate these afterward.
```

### Folders created at runtime but not stored in Git

These may be missing in a fresh copy. That is normal.

```text
models/                 Large local .gguf AI files. You must get these separately.
llama-cpp/              llama-server.exe and llama.cpp runtime files.
node_modules/           Downloaded JavaScript packages after npm install.
logs/                   Runtime and llama-server logs/PID files.
recordings/             Optional MP4 screen recordings.
omnivla_memory_v2/      Local ChromaDB action/chat memory.
chats_db.json           Local chats, settings, safety policy, and audit events.
__pycache__/            Python's generated bytecode cache.
.pytest_cache/          Pytest's generated cache.
```

The code mentions `./omnivla_memory` in one default config value, but both current memory classes actually use `./omnivla_memory_v2`.

## Part 3: Main parts of the system

### 1. Command Center

Files:

```text
cogniagent/gui/server.py
cogniagent/gui/control_plane.py
cogniagent/gui/web/*
console-app/*
```

It lets the user write a request, view a plan, approve execution, see live actions, change safety/runtime settings, and inspect old runs.

### 2. Planner and critic

Files:

```text
cogniagent/gui/server_manager.py
cogniagent/gui/app.py
cogniagent/agent.py -> verify_action_with_critic()
```

The Qwen model on port `8090` has three jobs:

1. Turn a user request into a checklist/runbook.
2. Check whether Holo's proposed action is sensible.
3. Turn the execution log into a final user answer.

It is CPU-only by default so Holo can use the GPU.

### 3. Vision and action model

File:

```text
cogniagent/perception/vlm_engine.py
```

The Holo model on port `8089` sees a screenshot and returns exactly one JSON action. Valid actions are:

```text
click
type
key_press
scroll
wait
get_open_apps
switch_to_app
minimize_all_apps
hitl_intervention (ask the human)
terminate (finish with success/failure)
```

### 4. Core agent loop

File:

```text
cogniagent/agent.py
```

This is the system's central controller. It joins perception, reasoning, execution, verification, critic feedback, human help, memory, and GUI callbacks.

### 5. Native Windows execution

Files:

```text
cogniagent/execution/router.py
cogniagent/execution/win32_input.py
```

The router checks the model's action. `win32_input.py` then uses Windows `user32` functions through Python `ctypes` to create real input.

The top-left screen corner `(0, 0)` is a failsafe. Moving the cursor there should stop native input with an error.

### 6. Verification

Files:

```text
cogniagent/perception/verification.py
cogniagent/perception/uia_grounding.py
```

The system compares the screenshot before the action with the screenshot after it. Optional UI Automation data can also confirm that labels and controls changed. A failed action is sent back to the model so it can choose a different action.

### 7. Memory

Files:

```text
cogniagent/memory/episodic_memory.py
cogniagent/memory/chats_rag.py
```

ChromaDB stores successful experiences and searchable chat text locally. Memory failure does not stop the whole agent; the memory classes disable themselves and allow execution to continue.

### 8. Execution overlay

Files:

```text
overlay-app/*
```

This is the transparent always-on-top UI shown while the agent works. It normally ignores mouse input. It becomes clickable around its controls or when the agent asks for human help.

## Part 4: Exact runtime flow

### Program startup

```text
1. You run run_agent_gui.py.
2. It calls cogniagent.gui.app.main().
3. main() clears OmniVLA's fixed ports if another process owns them.
4. It loads chats and settings from chats_db.json, or creates that file.
5. It starts the HTTP Command Center on port 8000.
6. A background thread starts Holo on port 8089.
7. Then it starts Qwen on port 8090.
8. Electron opens console-app, which displays http://127.0.0.1:8000.
```

### Planning flow

```text
1. Browser app.js sends the user's message to POST /api/chat.
2. server.py validates the message.
3. server.py asks Qwen to make a plan.
4. The plan is saved in chats_db.json.
5. The frontend polls GET /api/status and displays the plan.
6. The user reviews it and clicks Approve.
7. POST /api/confirm checks that the approved text exactly matches the saved plan.
8. A risky plan needs an extra acknowledgement.
```

### One execution step

```text
1. app.py creates CogniAgent and calls run_task().
2. agent.py tells the UI that it is thinking.
3. vlm_engine.py hides the overlay through port 8082.
4. vlm_engine.py captures the configured monitor with mss.
5. The overlay is shown again.
6. Screenshot + task + recent history go to Holo on port 8089.
7. Pydantic checks Holo's JSON action.
8. agent.py starts a background Qwen critic check.
9. Safety code blocks bad coordinates, banned shortcuts, repeated failed actions,
   unverified success, or an optional UIA label mismatch.
10. router.py sends a valid action to win32_input.py.
11. The agent waits briefly, then captures an after-screenshot.
12. verification.py checks visible change and optional accessibility change.
13. Success/failure becomes the next model observation.
14. The episode is saved to memory and the UI receives the step.
15. The loop repeats until terminate, stop, failure, or the step limit.
```

### Completion flow

```text
1. Holo returns terminate(success/failure).
2. Success is allowed only after verified progress and no unresolved failure.
3. The run status is saved.
4. Qwen reads the step log and writes a final conversational result.
5. The final answer and chat history are saved to chats_db.json.
```

## Part 5: Technologies used and why

| Technology | Where | Why it is used |
|---|---|---|
| Python 3.10+ | Most backend files | Easy AI, screenshot, HTTP, data, testing, and Windows integration. |
| dataclasses | Config/state/memory | Simple typed objects without much code. |
| Pydantic | `vlm_engine.py` | Strictly checks model JSON before any action runs. |
| llama.cpp / llama-server | Local AI runtime | Runs quantized GGUF models locally with GPU/CPU control. |
| GGUF + Q4 quantization | Local model files | Makes 4B models small enough for consumer hardware. |
| OpenAI Python client | VLM connection | Talks to llama-server's OpenAI-compatible API and OpenAI cloud models. |
| Requests | Python HTTP calls | Health checks and model/API calls. |
| Anthropic Messages API | Optional cloud mode | Lets the same agent use an Anthropic vision model when configured. |
| MSS | Screenshots | Fast Windows screen capture. |
| Pillow | Screenshot encoding | Converts and compresses screenshots to JPEG. |
| NumPy | Verification | Efficient pixel arrays and screen difference math. |
| OpenCV | Optional recording | Converts frames and writes MP4 recordings. |
| ctypes + Win32 `user32` | Native input | Sends mouse/keyboard input without PyAutoGUI. |
| pywinauto / UI Automation | Optional safety grounding | Reads accessible Windows controls and labels. |
| ChromaDB | Local memory | Saves and searches action/chat memories. |
| sentence-transformers | Embeddings dependency | Turns text into vectors for semantic memory search. |
| HTML/CSS/JavaScript | Command Center and overlay | Builds the visible user interfaces. |
| Electron | `console-app`, `overlay-app` | Wraps web UI as Windows desktop windows, including transparency/always-on-top. |
| PWA service worker + manifest | `gui/web` | Lets the Command Center behave like an installable mobile/desktop web app. |
| Python `http.server` | `gui/server.py` | Small local web/API server without a large web framework. |
| Threading | App, agent, server | Keeps HTTP, AI startup, critic, telemetry, and execution responsive together. |
| PowerShell | Start/stop scripts | Windows-native model process and health management. |
| Pytest + unittest | `tests/` | Runs small and integration-style tests with safe mocks. |
| markdown2 | Documentation generator | Converts Markdown documentation to HTML. |
| EasyOCR, Ultralytics/YOLO | Listed dependencies | Vision/OCR fallback or future work; they are not central in the current main loop. |
| keyboard, pyperclip | Listed dependencies | Possible fallback utilities; current main input path uses Win32 ctypes. |

Why two local models instead of one?

- Holo is good at seeing the desktop and grounding actions.
- Qwen handles text planning and checking.
- Holo owns GPU layers; Qwen stays on CPU. This avoids both models fighting for 6 GB VRAM.

## Part 6: Ports and local services

| Port | Service | Used by |
|---|---|---|
| `8000` | Command Center web page and API | Python server, Electron windows, browser/PWA |
| `8082` | Hide/show overlay control | Overlay Electron app and screenshot code |
| `8089` | Holo vision/action llama-server | Main agent |
| `8090` | Qwen planner/critic llama-server | Planning, criticism, final summary |
| `8080` | Standalone Holo PowerShell script default | `start_holo3.1.ps1` only |

Important: the standalone PowerShell script defaults to port `8080`, while the full GUI app uses Holo on `8089`. Use `run_agent_gui.py` for the normal complete application. If you use the standalone script for the full app, pass port `8089` and ensure the other startup code does not try to launch another server.

## Part 7: Fresh setup on Windows

### A. Files that must come from your partner

They are ignored by Git, so a code copy normally does not contain them:

```text
models/Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf
models/Holo-3.1-4B.mmproj-f16.gguf
models/Qwen3.5-4B.Q4_K_M.gguf
llama-cpp/llama-server.exe
llama-cpp/other DLL/runtime files required by that build
```

Ask your partner for the exact working model files and the complete working `llama-cpp` folder. These files are large and are deliberately not in Git.

### B. Hardware/software

Recommended:

- Windows 10 or 11.
- NVIDIA GPU, ideally 6 GB VRAM or more.
- Current NVIDIA drivers.
- Python 3.10 to 3.12. The README says the project was tested with 3.12.
- Node.js with npm.
- Enough storage for three GGUF files, Python packages, and Electron.

### C. Create a Python environment

From the project root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pytest
```

If PowerShell blocks the activation script, either allow signed/local scripts according to your institution's policy, or use Command Prompt:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pytest
```

If `python` is not found, try the Windows launcher command `py`. If neither works, install Python and enable the launcher/PATH option.

### D. Install both Electron apps

PowerShell can sometimes block `npm.ps1`. Calling `npm.cmd` avoids that wrapper.

```powershell
npm.cmd --prefix overlay-app ci
npm.cmd --prefix console-app install
```

Why different commands?

- `overlay-app` has `package-lock.json`, so `npm ci` installs its saved exact versions.
- `console-app` does not currently have a lockfile, so use `npm install`. This will create one; the team should review and commit it for repeatable installs.

### E. Check the expected layout

```text
OmniVLA/
|-- .venv/
|-- models/
|   |-- Holo-3.1-4B-abliterated-rdo.Q4_K_M.gguf
|   |-- Holo-3.1-4B.mmproj-f16.gguf
|   `-- Qwen3.5-4B.Q4_K_M.gguf
|-- llama-cpp/
|   `-- llama-server.exe
|-- overlay-app/node_modules/
|-- console-app/node_modules/
`-- run_agent_gui.py
```

### F. Run safe automated tests first

```powershell
python -m pytest tests -v
```

or:

```powershell
python run_e2e_tests.py
```

Do **not** start with `test_native_input.py`. That file controls the real mouse and keyboard. Run it only when you understand it, have closed important apps, and expect input to move.

### G. Start the full program

```powershell
python run_agent_gui.py
```

Expected behavior:

1. The local web server prints the Command Center address.
2. Holo starts on port 8089; model loading may take time.
3. Qwen starts on port 8090 on CPU.
4. The Electron Command Center opens.
5. You type a task, review the plan, and approve it.

The browser version is also available at:

```text
http://127.0.0.1:8000
```

### H. Optional phone/LAN mode

```powershell
$env:OMNIVLA_HOST = "0.0.0.0"
python run_agent_gui.py
```

Then use the LAN address and pairing token shown by the desktop Safety page. Remote mutation is still blocked until desktop policy enables remote control. Use LAN mode only on a trusted network.

## Part 8: Best order to understand the code

### Day 1: Understand the product, not details

Read in this order:

```text
1. This guide
2. README.md
3. ORIGINAL_REQUEST.md
4. cogniagent/config.py
5. documentation/00_Master_Blueprint.md
```

Goal: be able to say what the system does, its hardware needs, and its main parts.

### Day 2: Follow one agent step

Read:

```text
1. cogniagent/perception/vlm_engine.py
2. cogniagent/execution/router.py
3. cogniagent/perception/verification.py
4. cogniagent/agent.py
```

Use this question while reading:

> Where does the screenshot enter, where does JSON come out, where does the click happen, and where is success checked?

Do not begin with `win32_input.py`; it is low-level and easier after the router makes sense.

### Day 3: Understand startup and model servers

Read:

```text
1. run_agent_gui.py
2. cogniagent/gui/app.py -> first read main() and execute_agent_task()
3. cogniagent/gui/server_manager.py
4. gui_telemetry.py
5. start_holo3.1.ps1
6. stop_holo3.1.ps1
```

Draw four boxes labeled `8000`, `8082`, `8089`, and `8090`. Write which process owns each box.

### Day 4: Understand the Command Center

Read:

```text
1. cogniagent/gui/web/index.html
2. cogniagent/gui/web/app.js
3. cogniagent/gui/server.py
4. cogniagent/gui/control_plane.py
5. console-app/main.js
```

Follow one request:

```text
submitDraft() in app.js
    -> POST /api/chat
    -> do_POST() in server.py
    -> _create_plan()
    -> run_planner_chat()
    -> saved plan
    -> GET /api/status
    -> renderPlan() in app.js
```

### Day 5: Understand safety and native input

Read:

```text
1. cogniagent/gui/control_plane.py
2. cogniagent/execution/router.py
3. cogniagent/perception/uia_grounding.py
4. cogniagent/execution/win32_input.py
5. tests/test_control_plane.py
6. tests/test_f3_input.py
7. tests/test_safety_grounding.py
```

Goal: list every place where a bad or risky action can be stopped.

### Day 6: Understand memory and recovery

Read:

```text
1. cogniagent/memory/episodic_memory.py
2. cogniagent/memory/chats_rag.py
3. cogniagent/perception/state.py
4. cogniagent/reasoning/action_reasoner.py
5. documentation/06_Memory_And_Verification.md
```

### Day 7: Learn through tests

Read tests in feature order:

```text
1. tests/test_f1_hosting.py
2. tests/test_f2_brain.py
3. tests/test_f3_input.py
4. tests/test_f4_verify.py
5. tests/test_scenarios.py
6. tests/test_cross_feature.py
7. tests/test_performance_profile.py
```

Tests are useful because each test shows an input, expected behavior, and expected output.

### After the first week

Read the longer `documentation/01` to `documentation/10` files. Treat them as design/research, not always as exact current behavior. Verify any important statement against the Python/JavaScript code and tests.

## Part 9: Important settings to know

From `cogniagent/config.py`:

```text
config.perception.capture_monitor
    Which monitor MSS captures. Default is monitor 1.

config.perception.visual_context_images
    Number of recent screenshots kept in the VLM prompt. Default is 1.

config.perception.visual_verification_enabled
    Whether the system captures an after-screen and compares it. Default true.

config.llm.base_url
    Holo's OpenAI-compatible URL. Default http://127.0.0.1:8089/v1.

config.llm.context_size
    Holo context size. Bounded to 2048-4096 in local startup.

config.llm.max_tokens
    Maximum action-response length. Also bounded by code to 96-512.

config.safety.max_steps_per_task
    A config safety value, although normal GUI execution passes its own UI
    max_steps setting (default 15) into run_task().

config.safety.banned_shortcuts
    Keyboard shortcuts that model actions may not use.

config.safety.enable_uia_safety_grounding
    Enables optional accessibility-state checks. Default false for speed.
```

The UI stores normal settings in `chats_db.json`. Cloud API keys are kept only in process memory and deliberately removed before saving.

## Part 10: Safety rules already in the project

- The user reviews a plan before execution.
- High-impact words trigger an extra acknowledgement.
- Remote access requires a short-lived pairing token.
- Remote mutation is off by default.
- Cloud API keys are not saved in the chat database.
- Model output must match a strict Pydantic JSON action type.
- Click coordinates must be finite and between 0 and 1000.
- Text length, app-title length, and wait time are limited.
- Dangerous shortcuts are blocked.
- The `(0, 0)` mouse corner is a native-input failsafe.
- The same failed action can be blocked from repeating.
- The model cannot claim success without verified progress.
- Optional Windows accessibility grounding can catch a wrong labeled click.
- The overlay hides during vision screenshots.
- Tests replace real screen/input systems with mocks.

Important boundary: this is still software that controls a real desktop. Begin with harmless tasks in a clean test account or virtual machine. Keep important documents closed until you trust the setup.

## Part 11: Current code notes and possible confusion

1. **README path is old.** It says `C:\Programming\FYP`, but commands should be run from your actual repository root.
2. **Model version notes differ.** Old documents/request text mention Holo 9B; current defaults use Holo 4B for a 6 GB machine.
3. **Standalone port differs.** `start_holo3.1.ps1` defaults to `8080`; the full app uses `8089`.
4. **`PROJECT.md` statuses look old.** Tests and code show that several listed planned milestones are already implemented.
5. **Some documentation is aspirational.** The long docs include research and sample designs that are not all active code.
6. **Some dependencies are future/fallback tools.** EasyOCR and YOLO are installed but are not in the current central screenshot-to-action loop.
7. **`DesktopOverlay` in Python is a stub.** The real current overlay is the Electron app in `overlay-app/`.
8. **`gui_server.py` and `html_assets.py` are compatibility files.** Real logic lives in `cogniagent/gui/server.py` and static files in `cogniagent/gui/web/`.
9. **Two memory paths appear.** Config says `omnivla_memory`, while current memory code uses `omnivla_memory_v2`.
10. **Console lockfile is missing.** `console-app/package.json` exists, but no tracked `console-app/package-lock.json` exists.
11. **Stop is cooperative.** A stop request is checked at safe status/HITL boundaries; it does not instantly kill Python in the middle of every native API call.
12. **The main app clears fixed ports at startup.** It may terminate a process already using ports 8000, 8082, 8089, or 8090. Do not put unrelated services on those ports while launching OmniVLA.
13. **Pytest is not listed in `requirements.txt`.** Install it separately with `python -m pip install pytest` before using the README's pytest command.

## Part 12: Good first experiments

Use harmless experiments:

### Experiment 1: Config only

Open `cogniagent/config.py` and identify:

- model endpoint;
- maximum action output;
- screenshot count;
- banned shortcuts;
- maximum wait.

### Experiment 2: Trace a fake click

Follow this path without running it:

```text
ClickArgs in vlm_engine.py
    -> parsed_action in VLMEngine.reason()
    -> CogniAgent.run_task()
    -> ActionRouter.execute_vlm_action()
    -> win32_input.mouse_click()
    -> ScreenVerifier.compute_screen_diff()
```

### Experiment 3: Run one focused safe test

```powershell
python -m pytest tests/test_f3_input.py -v
```

This test uses mocks and should not move the real mouse. Still read `tests/conftest.py` first so you understand how the mock is installed.

### Experiment 4: Test the web shell without models

The code supports a test-mode environment variable that avoids starting the models and Electron:

```powershell
$env:OMNIVLA_TEST_MODE = "1"
python run_agent_gui.py
```

Then open `http://127.0.0.1:8000`. Planning/execution will not work without models, but you can inspect the served frontend and API shell. Stop it with `Ctrl+C`.

### Experiment 5: First real task

After tests and model setup, use a throwaway Notepad task. Avoid login, email, deletion, payment, installation, private data, or system-setting tasks at first.

## Part 13: One-page revision summary

```text
START
  run_agent_gui.py
      -> cogniagent/gui/app.py

PLAN
  web/app.js -> gui/server.py -> gui/server_manager.py -> Qwen :8090

EXECUTE
  gui/app.py -> CogniAgent in agent.py
      -> VLMEngine in perception/vlm_engine.py -> Holo :8089
      -> ActionRouter in execution/router.py
      -> native Windows calls in execution/win32_input.py

VERIFY
  perception/verification.py
      + optional perception/uia_grounding.py

REMEMBER
  memory/episodic_memory.py
  memory/chats_rag.py

SHOW STATUS
  gui/server.py -> gui/web/* -> console-app/*
  gui/server.py -> overlay-app/*

LOCAL DATA
  chats_db.json
  omnivla_memory_v2/
  logs/
  recordings/

MODELS
  Holo vision/action model -> port 8089, GPU
  Qwen planner/critic -> port 8090, CPU by default
```

If you can explain that final block in your own words, you understand the main structure of the system.
