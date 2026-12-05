# OmniVLA — A Localized Vision-Language-Action Framework for Universal UI Automation through Visual Demonstration and Skill-Based Retrieval

**Final Year Project Documentation (FYP-I / SRS & System Design)**  
**Session 2026–2027**  
**A project submitted in partial fulfillment of the requirements for the Degree of BSc. (Hons.) BS in Software Engineering**

**Department of Computer Science**  
COMSATS University Islamabad (CUI), Lahore Campus

**Project Group Members:**
- Muhammad Abdullah Khan (`FA23-BSE-091`) — Group Leader
- Muhammad Naveed Sajjad (`FA23-BSE-129`)
- Muhammad Huzaifa Akhtar (`FA23-BSE-121`)

**Supervisor:** Dr. Muhammad Hasanain Chaudary  
**Co-Supervisor:** Mr. Akhzar Nazir

---

## Abstract

Robotic Process Automation (RPA) is widely used to automate repetitive desktop tasks, with tools like UiPath and Automation Anywhere saving time by repeating human actions. However, these tools rely on fixed scripts and screen coordinates, so even small layout changes in a website or application cause them to fail and require manual fixing. Recent cloud-based Vision-Language-Action (VLA) models solve this by reading the screen visually, but they require sending private screenshots to external servers, creating serious privacy risks and high API costs for regular use. To address these issues, we propose OmniVLA, a locally running desktop automation system that keeps user data on the machine. OmniVLA splits the workload between the CPU and GPU: a lightweight CPU planner builds a step-by-step plan, a 4-bit quantized GPU vision model reads screenshots and chooses actions, native Windows APIs perform the inputs, and a verifier checks screen changes after every step. Users can also teach workflows by demonstration, which OmniVLA saves as reusable Markdown skills alongside local memory, while safety checks and a Human-in-the-Loop (HITL) feature let users approve plans and guide unclear steps. Designed to run on consumer hardware with 6 GB VRAM, OmniVLA targets at least 60 percent task completion, 80 percent action accuracy, 85 percent skill retrieval accuracy, and under 15 seconds per action, offering private and practical desktop automation.

---

## Chapter 1: Introduction

### 1.1 Background

Desktop automation tools have changed a lot over time. They began as simple programs that merely repeated mouse clicks and keyboard keys, and today they have grown into full RPA platforms used by large organizations. Applications such as UiPath, Automation Anywhere, and Blue Prism are used to automate dull and repetitive computer tasks by following fixed scripts [1]. These scripts find buttons and text fields using set rules, such as their exact position on the screen or their name in the user interface, and then run actions one after another. The problem is that this approach is very fragile. Even a small change in the software interface, such as a button moving, being renamed, or a layout update, can make the automation stop working. When that happens, a human has to step in and fix the script manually [2]. This issue is even bigger in legacy software. A lot of important business data still lives in older systems, such as Java desktop apps, SAP screens, mainframe terminals, and older web portals, which often do not have modern APIs or proper accessibility support [3].

A newer direction in AI automation is the use of Vision-Language Models (VLMs). Instead of depending on the Document Object Model (DOM) or fixed coordinates, these models look directly at the screen and read natural language instructions to find UI elements like buttons and input fields. Because they rely on vision, they handle layout changes much better [4]. Research systems like SeeAct [5], CogAgent [6], and WebVoyager [7] show that these models can work through complex interface tasks much like a human does, without needing DOM access. In addition, work such as NVIDIA Voyager shows that agents can store what they learn as reusable skills [8], which can later be retrieved and reused for new tasks.

Three main issues motivated the creation of OmniVLA. First, cloud-based VLA services like Claude Computer Use [9] and GPT-4V require sending screenshots and user data to third-party servers, which creates privacy and security risks for sensitive fields like banking and healthcare. Second, frequent cloud API calls are expensive, making it hard to use them for everyday desktop automation. Third, existing tools do not bring together local execution, visual screen understanding, human review, and reusable skills in one system. Most tools either run in the cloud at the cost of privacy, or run locally using brittle scripts that break easily.

OmniVLA addresses all three problems with a local-first desktop automation architecture for Windows. Instead of relying on fragile coordinate scripts, it combines visual grounding, a reviewable planning step, and reusable procedural skills. Users can give tasks in plain language through a local desktop interface, or teach a workflow by performing it once while the demonstration recorder captures the steps and hides typed secrets. Skills are saved locally as structured Markdown files that the system can match and reuse later. The framework works across desktop applications and web browsers on Windows 10 and 11, while keeping a human in the loop to approve plans, handle risky actions, and recover cleanly from errors.

### 1.2 Problem Statement

Current desktop automation faces several major problems. Traditional RPA tools depend on coordinate-based scripts or the Document Object Model (DOM), which break whenever the user interface changes, making them unreliable for legacy and modern dynamic software alike. Vision-Language-Action models can understand UI screenshots, but most available options run through cloud APIs like Claude Computer Use and GPT-4V, creating serious privacy risks and high recurring costs. Existing tools also make it difficult for users to teach a workflow once, protect sensitive inputs, and reuse that workflow safely across tasks. OmniVLA solves this by running locally on consumer hardware (6 GB VRAM). It combines local visual reasoning, a reusable skill library, local memory, and a human-in-the-loop review and safety process so that desktop automation stays private, flexible, reusable, and safe across applications.

### 1.3 Proposed Solution

To fix the problems mentioned above, we propose OmniVLA, a locally running automation system. Instead of relying on fixed screen coordinates, DOM selectors, or sending screenshots to external servers, OmniVLA runs its AI models locally on the user's computer to understand the current screen and interact with different applications, keeping data private and reducing the need for external API calls.

OmniVLA divides the workload between the CPU and GPU: the CPU runs a lightweight planner model, while the GPU runs a quantized vision-language model. The planner understands the user's request and generates a step-by-step execution plan, which is shown to the user for approval before execution. The vision model analyzes the screen to find elements and proposes appropriate actions that are executed using Windows native inputs. The system verifies screen changes after each action and requests human review for guidance if any risky or unclear situation occurs. Users can also teach tasks by performing them once, and OmniVLA stores them as reusable skills that are attached in new runs as guidance for the model. Overall, this approach provides a private, flexible, and easy-to-use automation system that runs on consumer hardware and targets at least 60% task completion with an average action time under 15 seconds.

### 1.4 Main Objectives

The main goal of OmniVLA is to build a private, local desktop automation system that can visually understand and operate Windows applications on consumer hardware with human supervision. The focused objectives of the project are:

1. To create a demonstration recording tool that records user workflows and saves them as reusable Markdown skills.
2. To implement a skill library and memory storage that saves skills and past run experiences to be used as guidance in new runs.
3. To test and run quantized local models on an NVIDIA RTX 4050 (6 GB VRAM), running the planner on the CPU and the vision model on the GPU.
4. To build an execution pipeline that creates an execution plan, analyzes the screen, proposes actions, performs them using the native Windows API, and verifies the screen after every action.
5. To add safety checks for risky actions and a Human-in-the-Loop (HITL) feature where the user can provide guidance in unclear situations.
6. To build a desktop interface where the user can give tasks, review execution plans, monitor progress, and manage settings.

### 1.5 Scope of the Project

**In Scope:**
- Local-first desktop automation on Windows 10 and Windows 11 (x64) targeting consumer hardware with 6 GB VRAM.
- Visual screen perception and native Windows mouse, keyboard, clipboard, and window control across desktop apps and web browsers.
- Chat-based task submission, direct informational answers, and reviewable desktop execution plans with step budgets and success criteria.
- Native demonstration recording with automatic redaction of typed credentials, plus a Markdown-based Skill Library with revision history and outcome tracking.
- Local persistence for chats, checkpoints, personal/project preferences, opt-in conversation recall, and opt-in episodic memory.
- Supervised safety controls: plan approval, risky-action confirmation, pause/stop controls, stagnation detection, and paired LAN viewing on trusted local networks.

**Out of Scope:**
- Mobile operating systems (Android and iOS app automation).
- macOS and Linux desktop execution.
- Public-internet hosting or unattended remote control over untrusted networks.
- Full enterprise multi-tenant user management or cloud-hosted SaaS deployment.

### 1.6 Success Criteria

The following measurable criteria are directly tied to the project objectives and will be used to evaluate whether the project is successful:

- **Functional Demonstration & Skill System:** The system can record user demonstrations, redact sensitive typed values, and generate valid reusable Markdown skills for at least 10 workflows across different applications.
- **Working Skill Retrieval:** The skill library can store, search, and match relevant skills with 85% accuracy or higher for natural language prompts.
- **Consumer-Hardware Model Deployment:** The local quantized vision-action model and CPU planner can run on the 6 GB VRAM RTX 4050 reference machine without out-of-memory failures, achieving 0.75 or higher grounding accuracy on 50 or more test screenshots.
- **End-to-End Task Execution:** The full pipeline (Plan -> Approve -> Perceive -> Act -> Verify) can complete at least 6 out of 10 varied cross-domain workflows with verified outcomes (>= 60% Task Completion Rate).
- **Recovery and Verification:** Visual verification catches failed or stagnant actions, blocks repeated ineffective inputs, and supports clean checkpoint-based recovery without blind replay.
- **Latency Target:** Average action latency (including local VLM inference) stays at or below 15 seconds per action on the fixed test pack.
- **Human-in-the-Loop Controls:** The operator interface reliably supports plan review, risky-action approval, pause/stop, OTP/clarification input, and completion confirmation.

---

## Chapter 2: Literature Review

### 2.1 Literature Review

Intelligent user interface (UI) automation has moved from rigid, rule-based scripts toward vision-enabled software agents that read screens and operate applications much like human users. Existing work relevant to OmniVLA can be organized into four areas: traditional Robotic Process Automation (RPA), commercial computer-use and desktop OS agents, academic visual GUI grounding and web agents, and workflow memory architectures.

#### Traditional RPA Platforms
In industry, repetitive desktop tasks are commonly automated using traditional RPA platforms such as UiPath and Automation Anywhere. Leshob et al. [1] studied how organizations adopt RPA and proposed a structured process-analysis framework combining Business Process Model and Notation (BPMN), weighted evaluation criteria, and classification quadrants (validated in the banking sector) to identify which business processes are suitable for software robots. Their study showed that conventional RPA fits structured, rule-based, high-volume routines best [1]. In a systematic literature review published in *Computers in Industry*, Syed et al. [2] synthesized key RPA research themes and technical challenges, reporting that conventional RPA bots depend on explicit rules, unambiguous logic, and stable interface layouts, making them fragile and costly to maintain when underlying interfaces change [2].

#### Commercial Computer-Use and Desktop OS Agents
Recent efforts have shifted toward controlling real desktop environments through visual perception rather than fixed scripts. In a commercial product announcement (company blog post, not a peer-reviewed paper), Anthropic introduced "computer use" in Claude 3.5 Sonnet [3], enabling a cloud-hosted model to inspect desktop screenshots, estimate pixel coordinates, and issue mouse and keyboard actions. Anthropic reported an OSWorld score of 14.9% in the screenshot-only setting (and 22.0% when given more steps), while noting beta limitations such as difficulty with scrolling, dragging, and zooming, as well as missed rapid UI changes between discrete screenshots [3]. Because it runs as a cloud service, screenshots leave the user's machine and every step incurs ongoing API cost.

On the academic desktop side, Xie et al. [4] introduced **OSWorld**, a benchmark of 369 open-ended computer tasks running across real operating systems (Ubuntu, Windows, and macOS). They reported a human task-completion rate of 72.36%, compared to roughly 12.24% for the best multimodal AI agents evaluated at the time, highlighting persistent challenges in GUI grounding and long-horizon planning [4]. Specifically targeting Windows, Zhang et al. [5] (Microsoft Research, published at NAACL-HLT 2025) proposed **UFO**, a hierarchical dual-agent Windows OS framework made up of a high-level *HostAgent* for cross-application planning and a specialized *AppAgent* for in-app execution. UFO combines Windows UI Automation (UIA) control metadata with vision models such as GPT-4V and GPT-4o to operate Windows applications, while noting challenges with non-standard GUIs lacking accessibility trees, unexpected pop-ups, and multimodal LLM latency and cost [5].

#### Academic Visual Grounding and Web Agents
Several peer-reviewed studies have focused on visual element grounding and browser navigation:
- **SeeClick** (Cheng et al. [6]) addressed the reliance of GUI agents on HTML or accessibility trees. Built on Qwen-VL through continual pre-training on roughly 1 million samples, SeeClick predicts normalized UI click coordinates directly from screenshots as text, and introduced the **ScreenSpot** cross-platform grounding benchmark covering mobile, desktop, and web interfaces [6].
- **SeeAct** (Zheng et al. [7]) evaluated GPT-4V as a generalist web agent on live websites by separating execution into *Action Generation* and *Action Grounding*. With manual (oracle) grounding, GPT-4V completed over 50% of live website tasks, outperforming text-only models, but automatic visual grounding (such as Set-of-Mark prompting) struggled on complex webpages and even hybrid HTML-plus-vision grounding left a substantial gap compared to oracle grounding [7].
- **CogAgent** (Hong et al. [8]) introduced an 18-billion-parameter visual language model (11B visual and 7B language parameters) with dual low- and high-resolution encoders supporting 1120 × 1120 input resolution to read tiny GUI icons and text [8]. Because of its 18B scale, running it locally requires far more GPU memory than a standard 6 GB consumer laptop provides.
- **WebVoyager** (He et al. [9]) built an end-to-end multimodal web agent tested on 643 open-ended tasks across 15 real-world websites, achieving a 59.1% task success rate compared to 40.1% for a text-only setup and 30.8% for GPT-4 with all tools [9].

#### Workflow Memory Architectures
A common limitation of stateless visual agents is that they treat every recurring task independently and re-plan primitive actions from scratch. Bringing reusable workflow memory directly into UI navigation, Wang et al. [10] proposed **Agent Workflow Memory (AWM)**, which induces commonly reused task routines (workflows) from prior demonstrations (offline) or past runs (online) and selectively supplies them to guide future actions. Evaluated across Mind2Web and WebArena (spanning over 1,000 tasks across 200+ domains), AWM achieved a 24.6% relative improvement in success rate on Mind2Web and a 51.1% relative improvement on WebArena while reducing the average number of steps needed per task [10].

#### Synthesis and Research Gap
Taken together, prior work shows clear progress in isolated directions, but no existing system solves all requirements of practical, private desktop automation on consumer hardware. Traditional RPA [1], [2] stays local but breaks when interfaces change. Commercial computer-use tools [3] and Windows frameworks like UFO [5] handle complex interfaces but depend on cloud VLMs (creating privacy risks and ongoing API costs) or Windows UIA trees. Academic visual agents [6]–[9] demonstrate strong grounding and web navigation, yet rely on web-only environments, cloud APIs, or 18B server-grade models that exceed 6 GB VRAM laptops. Meanwhile, OSWorld [4] confirms a wide reliability gap on real operating systems, and AWM [10] shows that reusable workflow memory significantly improves multi-step accuracy and efficiency. **OmniVLA** directly bridges these gaps by combining local 4-bit quantized CPU/GPU execution on 6 GB VRAM Windows hardware, screenshot-based native Windows interaction, user-taught reusable Markdown skills with sensitive-input redaction, and pre-execution human-in-the-loop review.

#### Summary of Related Work

| Ref. | Paper / Source Title | Research Problem | Methodology | Shortcomings |
| :--- | :--- | :--- | :--- | :--- |
| [1] | *Towards a Process Analysis Approach to Adopt Robotic Process Automation* (Leshob et al., 2018) | Deciding which business tasks are suitable for RPA | Process modeling (BPMN) with weighted evaluation criteria tested in banking | Only fits frequent tasks with fixed rules; cannot adapt to changing screens or dynamic tasks |
| [2] | *Robotic Process Automation: Contemporary Themes and Challenges* (Syed et al., 2020) | Reviewing key themes and problems in RPA adoption | Systematic review of published RPA studies | Shows RPA bots rely on predefined rules and stable interfaces, breaking easily and costing a lot to maintain when apps change |
| [3] | *Introducing Computer Use, a New Claude 3.5 Sonnet, and a New Claude 3.5 Haiku* (Anthropic, 2024 — *Company Blog*) | Controlling a computer desktop visually using screenshots | Cloud-based Claude 3.5 Sonnet reading screenshots to click and type | Runs in the cloud (privacy risk and ongoing API costs); struggles with scrolling, dragging, and fast UI changes; no local skill library |
| [4] | *UFO: A UI-Focused Agent for Windows OS Interaction* (Zhang et al., 2025) | Automating multi-step tasks across Windows desktop apps | Dual-agent Windows framework (HostAgent + AppAgent) using Windows UIA and cloud VLMs (GPT-4V) | Struggles with apps lacking proper UIA information and unexpected pop-ups; depends on cloud LLM APIs instead of running locally on 6 GB VRAM |
| [5] | *SeeClick: Harnessing GUI Grounding for Advanced Visual GUI Agents* (Cheng et al., 2024) | Finding click positions directly from screenshots without HTML or accessibility trees | Continual pre-training of Qwen-VL to predict click coordinates; ScreenSpot benchmark | Focuses mainly on single-step click grounding rather than full local Windows planning, safety approval, or skill reuse |
| [6] | *GPT-4V(ision) is a Generalist Web Agent, if Grounded* — SeeAct (Zheng et al., 2024) | Testing GPT-4V as a web agent on live websites | Separates web tasks into action planning and element grounding | Performed well only when clicks were manually grounded; struggled with automatic visual grounding; web-only and cloud-dependent |
| [7] | *CogAgent: A Visual Language Model for GUI Agents* (Hong et al., 2024) | Reading tiny UI buttons and text on high-resolution screens | 18-billion-parameter vision-language model supporting 1120 × 1120 screenshots | Needs a large amount of GPU memory; too heavy to run on a normal 6 GB VRAM consumer laptop |
| [8] | *WebVoyager: Building an End-to-End Web Agent with Large Multimodal Models* (He et al., 2024) | Completing multi-step tasks across live websites | End-to-end multimodal web agent tested on 643 tasks across 15 real websites | Built for web browsers using cloud models; does not control Windows desktop apps or save reusable local skills |
| [9] | *Agent Workflow Memory* (Wang et al., 2025) | Reusing past task workflows instead of planning every task from scratch | Extracts reusable workflows from demonstrations or past runs and stores them as guidance (tested on Mind2Web & WebArena) | Tested on web tasks with cloud models rather than local Windows desktop automation with human-in-the-loop safety |

---

## Chapter 3: Software Requirements Specification (SRS)

### 3.1 User Classes

1. **Local Desktop Operator:** The primary user sitting at the Windows machine. They type requests, review and approve plans, monitor execution, respond to confirmation or OTP prompts, pause/stop runs, record demonstrations, and manage skills, memory, and settings.
2. **Paired LAN Operator (Optional):** A user accessing the read/supervise companion view from another device on the same trusted local network using a short-lived pairing credential. They cannot change desktop-only security settings or bypass desktop policies.

### 3.2 Functional Requirements

- **FR-01 (Conversational Request & Routing):** The system shall accept natural language prompts in a chat-based interface and decide whether to return a direct informational answer or generate a structured desktop execution plan.
- **FR-02 (Plan Review & Approval):** Before running desktop automation, the system shall present the generated plan—including its steps, expected output, success criteria, risk assessment, and step budget—and require explicit operator approval when supervised mode is active.
- **FR-03 (Visual Perception & Structured Action Selection):** During an approved run, the system shall capture the current Windows desktop screenshot and use the local vision-language model to produce a single schema-validated action (such as click, double-click, right-click, drag, type, hotkey, scroll, or wait).
- **FR-04 (Native Windows Action Execution):** The system shall convert normalized coordinates to the captured monitor's pixel coordinates, validate action boundaries and banned shortcuts, and dispatch native Windows mouse, keyboard, clipboard, and window operations.
- **FR-05 (After-Action & Final Visual Verification):** After each action, the system shall capture a new screenshot to check whether the screen changed, block repeated ineffective actions, and run a final visual completion check against the plan's expected output and success criteria before reporting success.
- **FR-06 (Human-in-the-Loop Intervention):** When the system detects a high-impact action (such as deleting files, sending messages, or financial actions), needs clarification or an OTP, or sees inconclusive completion evidence, it shall pause execution and ask the operator for input or confirmation.
- **FR-07 (Live Execution Controls):** The operator shall be able to pause, resume, or stop an active run at any time from the desktop command center or execution overlay.
- **FR-08 (Checkpoint & Recovery Planning):** When a run fails or is stopped, the system shall save a bounded checkpoint. If the operator requests recovery, the planner shall create a fresh recovery plan starting from the current screen state and submit it for review rather than blindly replaying past actions.
- **FR-09 (Demonstration Recording & Skill Synthesis):** The system shall let the operator record a live Windows workflow, automatically redact typed text into parameterized placeholders to protect secrets, and compile the recording into a reusable Markdown skill.
- **FR-10 (Skill Library Management):** The system shall let users search, view, edit, import, export, version, and restore Markdown skills, and automatically match relevant skills during task execution while tracking per-version outcomes.
- **FR-11 (Local Memory & Context Assembly):** The system shall support personal and project-scoped preferences, opt-in conversation recall, and opt-in episodic memory, assembling only relevant context within the planner's token budget and showing receipts of what context or background tools were used.
- **FR-12 (Local Control & Optional LAN Pairing):** The system shall authenticate local sessions, enforce a single-active-run lock, persist chat and run state safely on disk, and allow optional paired LAN access using short-lived credentials with remote control disabled by default.

### 3.3 Non-Functional Requirements

#### Performance
- **NFR-01:** On a fixed evaluation pack of at least ten cross-domain workflows, mean action latency shall be no more than 15 seconds. Median and 95th-percentile latency shall also be reported.

#### Reliability
- **NFR-02:** On the agreed evaluation pack, at least 60% of runs shall complete the task with a verified outcome. An action shall not count as successful solely because input was sent.
- **NFR-03:** Invalid model output, screen-capture failure, unavailable verification, or inference-memory failure shall not be reported as successful completion. The system shall withhold unvalidated input and show a clear failure or unavailable state.

#### Security and Safety
- **NFR-04:** Desktop actions shall pass input and policy validation. Actions identified as consequential shall require operator approval before execution. Remote control shall be disabled by default, and paired remote clients shall not access desktop-only mutations.

#### Privacy
- **NFR-05:** In local mode, model inference and persisted memory shall remain on the host machine. Recall shall be opt-in, and typed demonstration values and recognized common secrets shall be redacted before persistence. Any use of an optional external model provider or web search tool shall be clearly disclosed.

#### Usability
- **NFR-06:** The desktop interface shall clearly show whether a task is awaiting review, running, paused, stopped, completed, or failed; display action and verification feedback; and let the operator pause or stop execution quickly.

#### Resource Efficiency
- **NFR-07:** On the 6 GB VRAM reference hardware (NVIDIA RTX 4050), the configured local models shall start and complete representative runs without out-of-memory failures, with peak VRAM and planner RAM recorded.

#### Maintainability
- **NFR-08:** The control plane, planning/orchestration, agent runtime, visual perception, native input, and storage layers shall remain separate, testable modules with automated regression tests covering their contracts and safety boundaries.

#### Compatibility and Remote Access
- **NFR-09:** The supported desktop operating system shall be Windows 10 or Windows 11 (x64). Optional paired LAN access shall require a short-lived pairing token and be limited to trusted local networks; public-internet exposure is unsupported.

### 3.4 Hardware and Software Constraints

- **Target OS:** Windows 10 / Windows 11 (64-bit).
- **Reference Hardware:** NVIDIA GeForce RTX 4050 Laptop GPU (6 GB VRAM), multi-core CPU, 16 GB+ system RAM.
- **Runtime Environment:** Python 3.10+, local `llama.cpp` inference server with CUDA support, and Node.js/Electron for the desktop shell.

---

## Chapter 4: System Design and Architecture

### 4.1 System Overview

OmniVLA uses a **hybrid local client-server architecture with a layered control plane and an agent-based perception-action-verification loop**. Instead of relying on a single heavy cloud model or external orchestration framework, the system runs locally on the user's Windows PC and separates concerns cleanly across ten architectural components:

1. **Operator Interface:** The chat-first web command center (hosted inside an Electron desktop shell), a transparent execution overlay, and an optional paired LAN mobile viewer.
2. **Backend & Control Plane:** A local Python HTTP server on port 8000 that authenticates requests, enforces a single-active-run lock, manages chat/plan/run lifecycles, and saves state snapshots.
3. **Planning & Orchestration:** Manages local model processes, assembles bounded planner prompts, coordinates optional bounded background tools (such as local file search or web lookup), and parses either a direct answer or a reviewable desktop plan.
4. **Context & Guidance Services:** Provides relevant personal/project preferences, opt-in chat recall, opt-in episodic memory, and deterministic Markdown skill matching.
5. **Review & Safety Gate:** Evaluates task and action risk, blocks execution until the operator approves the plan, and handles just-in-time confirmations, OTP prompts, and banned-shortcut checks.
6. **Agent Runtime:** Runs an approved desktop task as a bounded step-by-step loop of perceive, check, act, and verify, tracking progress, stagnation, and recovery checkpoints.
7. **Visual Perception & Verification:** Captures multi-monitor Windows screenshots, calls the local VLA model for one schema-validated action, measures before-and-after screen changes, and runs an independent visual completion check at the end of a run.
8. **Action Routing & Native Input:** Validates proposed actions, maps normalized coordinates to exact monitor pixels, and sends native Windows mouse, keyboard, clipboard, and window commands.
9. **Windows Desktop & Applications:** The live desktop environment and target applications being automated.
10. **Local Persistence:** Stores chats, checkpoints, preferences, conversation recall, episodic memory, and versioned skills locally on disk.

### 4.2 Asymmetric Local Inference & VRAM Management

A key design challenge in OmniVLA is fitting both planning and visual screen understanding onto a consumer laptop with only **6 GB of VRAM**. If both models shared the GPU, they would quickly cause out-of-memory crashes or slow model swapping.

OmniVLA solves this with an **asymmetric hardware topology**:
- **GPU Path (Port 8089):** The quantized Vision-Language-Action model runs fully on the 6 GB CUDA GPU using 4-bit quantization (`Q4_K_M` GGUF) with a bounded context window (4096 tokens) and only the latest screenshot kept in visual context (`visual_context_images = 1`).
- **CPU Path (Port 8090):** The text-based Planner model runs on the multi-core CPU and system RAM (`-ngl 0`), starting on demand so it never competes with the visual model for GPU VRAM.
- **Lightweight Verification:** Before-and-after pixel-difference checks downsample large frames on the CPU rather than calling the VLM twice per step, keeping latency low and avoiding unnecessary GPU load.

### 4.3 Skill Teaching, Storage, and Memory Architecture

OmniVLA uses polyglot local storage so each type of data is stored in the simplest, safest format:

- **Procedural Skills (Markdown + YAML Frontmatter):** User-taught and hand-authored workflows live in `skills/` as readable `.md` files with parameters, preconditions, step strategies, and revision history. When a user records a demonstration, native Windows hooks capture clicks, shortcuts, and window switches while automatically replacing typed text with `{{typed_value}}` placeholders so passwords and personal details are never saved.
- **Episodic Memory (ChromaDB):** Opt-in vector storage (`omnivla_memory_v2`) using local embeddings (`all-MiniLM-L6-v2`) stores redacted summaries of past successful runs so the agent can draw on prior experience.
- **Conversation Recall (SQLite FTS5):** Opt-in full-text search lets the planner recall relevant details from earlier chats without stuffing entire chat histories into the prompt.
- **State, Checkpoints, and Preferences (SQLite / Atomic JSON):** Active chats, plans, recovery checkpoints, audit logs, and personal/project profiles are persisted locally with atomic writes and backup recovery.

### 4.4 Core Runtime Flow and Recovery Path

**Normal Desktop Task Flow:**
1. The user submits a request in the Operator Interface (`POST /api/chat`).
2. The Backend validates and saves the message, then starts the CPU Planner in the background.
3. The Planner gathers relevant memory/context and returns either a direct answer (shown immediately) or a structured desktop plan with expected output, success criteria, risk level, and a step budget.
4. The Operator Interface displays the plan. Once the user clicks Approve (`POST /api/confirm`), the Backend verifies the policy and starts a single execution worker.
5. The Agent Runtime loads any matched Markdown skill, relevant preferences, and optional episodic guidance.
6. In each step:
   - Visual Perception captures the current screenshot and asks the local VLA model for one schema-validated action.
   - The Agent checks stop/pause state, repeated failed actions, action risk, and whether human input is needed.
   - The Action Router validates the action, scales coordinates, and dispatches native Windows input.
   - The Screen Verifier captures an after-action screenshot, measures visual change, and feeds the result into the next step.
7. When the model proposes finishing, Visual Perception performs a fresh completion check against every success criterion. If the visual evidence is unclear, the operator is asked to confirm.
8. Final status, receipts, and bounded metrics are saved and displayed in the UI.

**Checkpoint Recovery Flow:**
If a run fails or is stopped midway, OmniVLA saves a bounded checkpoint summarizing what was attempted. When the user clicks Retry/Recover, OmniVLA never blindly replays old clicks. Instead, the Planner reads the checkpoint as historical context, inspects the current desktop state, and builds a fresh recovery plan that goes through the same user review and approval gate.

### 4.5 System Diagrams Reference

The following UML and design diagrams have been generated directly from the implemented codebase and are maintained in `documentation/diagrams/`:

- **Use Case Diagram:** `documentation/diagrams/1.1-use-case-diagram.puml` — Shows local and paired LAN operators interacting with chat, plan approval, supervised execution, memory, settings, and skill management.
- **Activity Diagram:** `documentation/diagrams/1.2-activity-diagram.puml` — Traces request validation, direct-answer vs. desktop-plan branching, approval/risk gates, retries, HITL, visual verification, and recovery.
- **Sequence Diagram:** `documentation/diagrams/1.3-sequence-diagram.puml` — Details message exchanges across the command center, HTTP server, planner, agent runtime, VLM engine, action router, Windows desktop, and verifier.
- **Software Architecture Diagram:** `documentation/diagrams/1.4-software-architecture-diagram.puml` — Shows the ten architectural components, process boundaries, and local storage layers.
- **Class Diagram:** `documentation/diagrams/1.5-class-diagram.puml` — Maps the core runtime, control-plane, memory, and skills classes.
- **Database / Data-Storage Diagram:** `documentation/diagrams/1.6-database-diagram.puml` — Shows the polyglot local persistence layout (SQLite FTS5, ChromaDB, Markdown skills, and atomic JSON/SQLite snapshots).
- **Collaboration Diagram:** `documentation/diagrams/1.7-collaboration-diagram.puml` — Numbers the object-level interactions during the main desktop execution loop.
- **Design Patterns Diagram:** `documentation/diagrams/1.8-design-patterns-diagram.puml` — Maps object-oriented design patterns (such as Façade, Adapter, Proxy, Observer, Factory, Singleton, and Immutable/Read-Only patterns) to the implemented classes.

---

## Chapter 5: Tools, Technologies, and Team Roles

### 5.1 Tools and Technologies Used in the Current Implementation

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Core Vision-Action Model** | Holo 3.1 4B (`Q4_K_M.gguf` + `mmproj-f16.gguf`) | Local visual screen grounding and structured action selection on 6 GB GPU |
| **Planner Model** | Qwen3.5 4B (`Q4_K_M.gguf`) | CPU-based task planning, direct answers, and recovery planning |
| **Local Inference Engine** | `llama.cpp` (`llama-server.exe`, CUDA) | Running 4-bit GGUF models locally via OpenAI-compatible HTTP endpoints |
| **Core Language & Validation** | Python 3.10+, Pydantic v2, Requests, OpenAI SDK | Agent runtime, strict action schema validation, and local model client |
| **Backend Control Plane** | Python `http.server` (REST API) | Local API on port 8000, session auth, run locking, and lifecycle control |
| **Desktop Interface & Overlay** | Electron + HTML / CSS / JavaScript | Command Center desktop shell, transparent execution overlay, and paired LAN PWA |
| **Native Windows Automation** | Windows `ctypes` Win32 `SendInput` & Hooks | Mouse, keyboard, clipboard, window control, and demonstration recording |
| **Screen Capture & Verification** | `mss`, Pillow, NumPy, OpenCV | Fast multi-monitor screenshots, pixel-difference verification, optional recording |
| **Skill Storage & Format** | Markdown + YAML Frontmatter (`PyYAML`) | Human-readable, parameterized procedural skills with revision history |
| **Local Memory & Search** | ChromaDB (`all-MiniLM-L6-v2`), SQLite FTS5, Atomic JSON | Opt-in episodic memory, conversation recall, chat snapshots, and profiles |
| **Testing & Quality** | `pytest` | Automated unit, safety, contract, and end-to-end regression tests |
| **Version Control** | Git & GitHub | Source control, branching, and team collaboration |
| **Hardware & OS** | NVIDIA RTX 4050 (6 GB VRAM), Windows 10/11 x64 | Consumer-grade local inference and target desktop environment |

### 5.2 Team Roles and Responsibilities

| Team Member | Role | Key Responsibilities |
| :--- | :--- | :--- |
| **Muhammad Abdullah Khan** (`FA23-BSE-091`) | AI & Vision Engineer (Group Leader) | Local VLM and planner model benchmarking on RTX 4050 (6 GB VRAM), 4-bit GGUF deployment with `llama.cpp`, visual perception and structured action schema prompting, pixel-difference verification, completion verification, and evaluation benchmarking. |
| **Muhammad Naveed Sajjad** (`FA23-BSE-129`) | Orchestration & State Engineer | Control-plane lifecycle, planning and context assembly, Markdown skill schema and registry (revisions, matching, outcomes), ChromaDB episodic memory and SQLite FTS5 chat recall, recovery checkpoints, safety/risk gates, and regression testing. |
| **Muhammad Huzaifa Akhtar** (`FA23-BSE-121`) | System & Full-Stack Engineer | Native Windows `ctypes` Win32 input and DPI/multi-monitor coordinate scaling, native demonstration recorder with credential redaction, Electron Command Center and execution overlay UI, paired LAN viewer, local authentication, and system integration. |

**Shared Tasks (All Members):** GitHub repository management, Python and CUDA environment setup, cross-domain workflow testing, UML/architecture documentation, FYP report writing, and defense preparation.

---

## References

- [1] A. Leshob, A. Bourgouin, and L. Renard, "Towards a Process Analysis Approach to Adopt Robotic Process Automation," in *Proc. IEEE 15th Int. Conf. e-Business Engineering (ICEBE)*, 2018, pp. 46–53.
- [2] R. Syed et al., "Robotic Process Automation: Contemporary themes and challenges," *Computers in Industry*, vol. 115, Art. no. 103162, Feb. 2020.
- [3] Anthropic, "Introducing computer use, a new Claude 3.5 Sonnet, and a new Claude 3.5 Haiku," Oct. 2024. [Online]. Available: https://www.anthropic.com/news/3-5-models-and-computer-use. [Accessed: Mar. 1, 2026].
- [4] C. Zhang et al., "UFO: A UI-Focused Agent for Windows OS Interaction," in *Proc. 2025 Conf. Nations of the Americas Chapter of the Assoc. Comput. Linguistics: Human Language Technologies (NAACL-HLT)*, vol. 1 (Long Papers), Albuquerque, NM, USA, Apr. 2025, pp. 597–622, doi: 10.18653/v1/2025.naacl-long.26.
- [5] K. Cheng et al., "SeeClick: Harnessing GUI Grounding for Advanced Visual GUI Agents," in *Proc. 62nd Annu. Meeting Assoc. Comput. Linguistics (ACL)*, 2024, pp. 9313–9332.
- [6] B. Zheng, B. Gou, J. Kil, H. Sun, and Y. Su, "GPT-4V(ision) is a Generalist Web Agent, if Grounded," in *Proc. 41st Int. Conf. Machine Learning (ICML)*, PMLR, vol. 235, 2024, pp. 61349–61385.
- [7] W. Hong et al., "CogAgent: A Visual Language Model for GUI Agents," in *Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR)*, 2024, pp. 14281–14290.
- [8] H. He et al., "WebVoyager: Building an End-to-End Web Agent with Large Multimodal Models," in *Proc. 62nd Annu. Meeting Assoc. Comput. Linguistics (ACL)*, 2024, pp. 6864–6890.
- [9] Z. Z. Wang, J. Mao, D. Fried, and G. Neubig, "Agent Workflow Memory," in *Proc. 42nd Int. Conf. Machine Learning (ICML)*, PMLR, vol. 267, 2025, pp. 63897–63911.
- [10] C. Zhang et al., "AppAgent: Multimodal Agents as Smartphone Users," in *Proc. 2025 CHI Conf. Human Factors in Computing Systems (CHI '25)*, 2025, Art. no. 70, pp. 1–20, doi: 10.1145/3706598.3713600.
