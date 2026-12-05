# OmniVLA — Non-Functional Requirements Audit and Revision

**Basis:** Proposal `OmniVLA_Proposal(2).docx` and the current repository. No standalone FRS was present in the supplied workspace, and no test or benchmark run was performed for this audit. Source-level evidence below demonstrates mechanisms only; it does not establish measured quality.

## 1. NFR Coverage Audit

The proposal sets a local, privacy-preserving desktop automation goal for consumer hardware and human-supervised recovery. Its stated evaluation targets include at least 60% task completion, 80% action accuracy, 85% skill-retrieval accuracy, 75% visual-grounding IoU, and 15-second average action latency over at least ten cross-domain workflows. These remain proposal targets; the current repository does not provide results establishing that they are met. The proposal also mentions 6 GB VRAM and authentication/security controls.

The current implementation is Windows-focused and uses local inference by default, bounded model contexts, CPU planner/GPU visual-model separation, reviewed plans, action validation, confirmation gates, local-by-default controls, optional paired LAN access, and privacy controls for selected persisted data. However, settings permit cloud model providers and browser search integrations can access external services, so “no information ever leaves the machine” is not a valid system-wide guarantee. LAN pairing is intended for a trusted network, not public exposure. Visual/pixel verification does not prove semantic task success; consumer hardware and local model behavior vary. No FRS was available to reconcile functional scope, and no executed test/benchmark results were supplied.

## 2. Proposed Non-Functional Requirements

| ID | Category | Requirement statement | Rationale | Verification method |
|---|---|---|---|---|
| NFR-01 | Performance | On the proposal’s fixed pack of at least ten cross-domain workflows, mean action latency shall be at most 15 seconds. Report median and p95 as additional diagnostics. | Preserves the proposal’s stated responsiveness target while exposing slow-tail behavior. | Repeat each workflow under a recorded hardware/model profile; compute latency from run telemetry. |
| NFR-02 | Reliability | On the same agreed workflow pack, verified end-to-end task completion shall be at least 60%; an action shall count as successful only when its outcome is verified. | Carries forward the proposal’s target without claiming current success. | Repeat runs from controlled starting states; manually adjudicate outcomes and compute completion rate. |
| NFR-03 | Reliability | Invalid model output, capture failure, unavailable verification, or exhausted resource conditions shall not be reported as successful completion or trigger unvalidated input. | Prevents false success and action on missing evidence. | Inject malformed responses, capture/model failures, and memory errors; inspect action logs and final status. |
| NFR-04 | Security and Safety | Before consequential desktop input, the system shall validate the action and require the configured operator approval; remote clients shall not perform desktop-only mutations, and remote control shall remain disabled until enabled from the desktop. | Desktop input can delete, send, purchase, or alter access. | Test risky-target fixtures, plan review, just-in-time approval, remote permissions, and disabled-by-default policy. |
| NFR-05 | Privacy | Local mode shall keep model inference and persisted memory on the host; recall shall be opt-in, and typed demonstration values and common secrets shall be redacted before persistence. Any external provider or search use shall be disclosed as external processing. | Aligns the privacy goal with actual opt-in and external integrations. | Inspect network calls in local-only and external modes; seed synthetic secrets and inspect stored skills, memory, logs, and status. |
| NFR-06 | Usability | The operator shall be able to identify run state, review and approve a plan, see action/verification feedback, and pause or stop a run from the desktop interface. | Supervision and recoverability depend on visible control. | Scenario-based usability inspection with task-state, approval, pause, stop, and failure scenarios. |
| NFR-07 | Resource efficiency | On the proposal’s 6 GB VRAM reference hardware, model startup and representative runs shall complete without out-of-memory failure; record peak VRAM and planner system RAM. | Makes the consumer-hardware constraint measurable without inventing RAM limits. | Cold-start and warm-run the fixed pack while recording peak GPU and system memory; repeat after model/config changes. |
| NFR-08 | Maintainability | Safety policy, HTTP control, agent lifecycle, perception, native input, and model runtime shall remain separately inspectable modules with automated regression coverage for their public contracts. | Supports safe changes to a multi-component system. | Review module boundaries and run focused regression tests after changes. |
| NFR-09 | Compatibility and remote access | The supported desktop target shall be Windows 10/11 x64. Optional paired LAN access shall require a short-lived pairing credential and shall be tested only on a trusted LAN; public-internet exposure is outside the supported environment. | Matches repository platform and deployment constraints. | Install/launch smoke checks on Windows 10 and 11; verify pairing expiry, authorization, and network binding. |

## 3. Final NFRS

### 1.2.2 Non-Functional Requirements

#### Performance

- **NFR-01:** For a fixed evaluation pack of at least ten cross-domain workflows, mean action latency shall be no more than 15 seconds. Median and 95th-percentile latency shall also be reported.

#### Reliability

- **NFR-02:** On the agreed evaluation pack, at least 60% of runs shall complete the task with a verified outcome. An action shall not count as successful solely because input was sent.
- **NFR-03:** Invalid model output, screen-capture failure, unavailable verification, or inference-memory failure shall not be reported as successful completion. The system shall withhold unvalidated input and expose a failure or unavailable state.

#### Security and Safety

- **NFR-04:** Desktop actions shall pass input and policy validation. Actions identified as consequential shall require operator approval before execution. Remote control shall be disabled by default; paired remote clients shall not access desktop-only mutations.

#### Privacy

- **NFR-05:** In local mode, inference and persisted memory shall remain on the host. Recall shall be opt-in. Typed demonstration values and recognized common secrets shall be redacted before persistence. Use of an external model provider or search service shall be disclosed as external processing.

#### Usability

- **NFR-06:** The desktop interface shall show whether a task is awaiting review, running, paused, stopped, completed, or failed; provide action and verification feedback; and allow the operator to pause or stop execution.

#### Resource Efficiency

- **NFR-07:** On the proposal’s 6 GB VRAM reference hardware, the configured models shall start and complete representative evaluation runs without out-of-memory failure. Peak VRAM and planner system-memory use shall be recorded for each benchmark profile.

#### Maintainability

- **NFR-08:** The control plane, agent lifecycle, perception, native input, and model runtime shall remain separately inspectable modules. Automated regression checks shall cover their external contracts and safety boundaries.

#### Compatibility and Remote Access

- **NFR-09:** The supported desktop environment shall be Windows 10 or Windows 11 x64. Optional paired LAN access shall use a short-lived pairing credential and shall be limited to trusted local networks; public-internet operation is unsupported.

**Acceptance note:** NFR-01, NFR-02, and NFR-07 require agreement on the hardware, model checkpoints, task pack, run count, and measurement procedure before they can be treated as acceptance criteria. The 80% action accuracy, 85% skill retrieval, and 75% grounding IoU values remain proposal-level evaluation metrics; they are omitted from this concise NFR section because they measure task/model functionality more directly than system quality attributes. They should still be reported in the project evaluation if retained by the team.

## 4. Implementation and Verification Matrix

| ID | Status | Supporting repository evidence | Suggested verification |
|---|---|---|---|
| NFR-01 | Implemented but Unverified | `cogniagent/agent.py` records phase timings; `benchmark_runtime.py`, `evaluate_runs.py`; `documentation/10_Local_Performance_Profile.md` defines repeatable measurement steps. No result for the proposal’s ten-workflow pack was supplied. | Run cold/warm fixed-pack benchmark; publish mean, median, p95, hardware, model hashes, and flags. |
| NFR-02 | Implemented but Unverified | `cogniagent/agent.py` uses `_verify_completion` and verified progress before success; `cogniagent/perception/verification.py` computes screen differences. No completion-rate report was supplied. | Execute controlled repeated runs and manually verify end states; compare with the 60% target. |
| NFR-03 | Implemented but Unverified | `cogniagent/perception/vlm_engine.py` validates structured steps; `cogniagent/agent.py` stops on model/resource errors; `cogniagent/perception/verification.py` detects screen evidence; `tests/test_f2_brain.py`, `tests/test_safety_grounding.py`, and `tests/test_cuda_runtime.py` contain related checks. Tests were not executed for this audit. | Fault-inject malformed output, screenshot capture failure, verifier error, and OOM; assert no native input and non-success status. |
| NFR-04 | Implemented but Unverified | `cogniagent/gui/control_plane.py` defines supervised default policy, risk assessment, pairing; `cogniagent/gui/server.py` enforces request/access controls; `cogniagent/execution/router.py` validates and risk-checks actions; `cogniagent/agent.py` implements approvals. Related tests: `tests/test_control_plane.py`, `tests/test_safety_revision.py`, `tests/test_hitl_and_otp.py`. No executed security assessment supplied. | Exercise local and paired sessions against consequential actions, unauthorized mutations, expiry, and disabled remote-control settings. |
| NFR-05 | Partially Implemented | Local model is default in `cogniagent/config.py`; settings allow `openai` and `anthropic` (`cogniagent/gui/control_plane.py`); `cogniagent/skills/` teaching flow redacts typed values; memory opt-in is a setting; `cogniagent/tools/browser_search.py` includes external search providers. `PROJECT.md` describes privacy boundaries. | Network-monitor local mode; test synthetic secrets through demonstrations, logs, memory, and status; confirm external-processing disclosure in UI. |
| NFR-06 | Implemented but Unverified | `cogniagent/gui/web/` exposes task state, review, and controls; `cogniagent/agent.py` implements pause/stop and status notifications; `PRODUCT.md` frames supervision as a design goal. No usability study or scenario report supplied. | Run representative operator scenarios and record task-state recognition, approval, pause/stop, and error recovery. |
| NFR-07 | Implemented but Unverified | `cogniagent/gui/server_manager.py` separates visual GPU model from CPU planner and serializes model starts; `cogniagent/config.py` bounds context/screenshots; `benchmark_runtime.py`; performance profile in `documentation/10_Local_Performance_Profile.md`. No current measured run results supplied. | Cold-start and benchmark on RTX 4050 6 GB; capture peak VRAM/RAM and OOM events. |
| NFR-08 | Implemented but Unverified | Distinct modules exist under `cogniagent/gui`, `execution`, `perception`, and runtime; focused tests are present in `tests/`. Test execution and maintenance review were not performed for this audit. | Run focused and full regression suite; inspect module contracts and measure changes needed for a sample feature. |
| NFR-09 | Partially Implemented | `README.md` specifies Windows 10/11 x64; native input is in `cogniagent/execution/win32_input.py`; paired LAN policy lives in `cogniagent/gui/control_plane.py` and `server.py`; `tests/electron_lan_smoke.cjs` exercises one LAN client path. Browser compatibility matrix and Windows 10/11 test results were not supplied. | Smoke-test install/launch and core workflows on both OS versions and supported browser clients; verify LAN pairing expiry and loopback binding. |

## 5. Risks and Recommendations

1. **No quality results are attached.** Run the proposal-aligned fixed task pack and report verified task completion, action accuracy, retrieval accuracy, grounding IoU, and mean/median/p95 action latency. Keep the hardware and model profile fixed and publish run counts and failures.
2. **Local-first is not local-only.** Local mode is the default, but external model providers and search integrations exist. Make the selected processing mode visible, state when a request leaves the host, and verify by observing network traffic.
3. **Screen changes are weak evidence of semantic completion.** Calibrate success criteria per workflow and use explicit postconditions where feasible. Do not treat pixel difference alone as proof that the requested result occurred.
4. **LAN pairing does not provide enterprise isolation.** Keep remote access limited to trusted LANs; do not expose the service to the public internet. Use a dedicated low-privilege Windows account for consequential demonstrations.
5. **Resource limits depend on hardware and model files.** Record GPU/driver, RAM, model hashes, quantization, runtime flags, cold-start time, and peak VRAM/RAM with every result. Do not promise a fixed latency across consumer machines.
6. **Compatibility scope is not evidenced across all clients.** Confirm the exact supported browser versions and perform Windows 10 and Windows 11 smoke checks; the README platform declaration alone is not compatibility test evidence.
7. **Audit boundary:** the FRS was not found in the workspace and test/benchmark suites were not run. This report therefore cannot confirm traceability to the FRS or mark any quality requirement as verified.
