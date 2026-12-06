const shell = document.querySelector("#execution-shell");
const beacon = document.querySelector("#run-beacon");
const overlayDock = document.querySelector("#overlay-hud-dock");
const satPauseBtn = document.querySelector("#sat-pause-btn");
const satStopBtn = document.querySelector("#sat-stop-btn");
const gooMainRect = document.querySelector("#goo-main-rect");
const gooTrailRect = document.querySelector("#goo-trail-rect");
const beaconToggle = document.querySelector("#beacon-toggle");
const actionText = document.querySelector("#action-text");
const capsuleActionText = document.querySelector("#capsule-action-text");
const traceList = document.querySelector("#trace-list");

const traceCount = document.querySelector("#trace-count");
const hitlPanel = document.querySelector("#hitl-panel");
const hitlQuestion = document.querySelector("#hitl-question");
const hitlInput = document.querySelector("#hitl-input");
const hitlSubmit = document.querySelector("#hitl-submit");
const pauseButton = document.querySelector("#pause-button");
const retryButton = document.querySelector("#overlay-retry-button");
const stopButton = document.querySelector("#stop-button");
const traceTargetPill = document.querySelector("#trace-target-pill");
const hitlSteerToggle = document.querySelector("#hitl-steer-toggle");
const closeButton = document.querySelector("#beacon-close-btn");
const statusIndicator = document.querySelector(".status-indicator");
let overlayOrbCtrl = null;

function resolveOverlayOrbState(phase, action, pausedFlag) {
  const p = String(phase || "").toLowerCase();
  const text = String(action || "").toLowerCase();
  if (pausedFlag || p === "hitl" || p === "paused") return "breathing";
  if (p === "planning") return "weaving";
  if (p === "verifying") return "shaping";
  if (/\b(search|browse|look|find|fetch|query|read|inspect)\b/.test(text)) return "searching";
  if (/\b(run|exec|code|shell|bash|powershell|script|debug|fix|test|solve)\b/.test(text)) return "solving";
  if (/\b(writ|draft|compos|synthes|summar|report)\b/.test(text)) return "composing";
  return "working";
}

function syncOverlayOrb(active, phase, action, pausedFlag) {
  if (!statusIndicator) return;
  if (!active || !window.OmniLibraries?.mountThinkingOrb) {
    if (overlayOrbCtrl) {
      overlayOrbCtrl.destroy();
      overlayOrbCtrl = null;
      statusIndicator.innerHTML = "<i></i>";
    }
    return;
  }
  const orbState = resolveOverlayOrbState(phase, action, pausedFlag);
  if (!overlayOrbCtrl) {
    overlayOrbCtrl = window.OmniLibraries.mountThinkingOrb(statusIndicator, {
      state: orbState,
      size: 20,
      cssSize: 20,
      theme: "dark",
      decorative: true,
    });
  } else {
    overlayOrbCtrl.update({ state: orbState, paused: Boolean(pausedFlag) });
  }
}

let waveDropAnim = 0;
let lastStepKey = "";
const unifiedTrail = { x: 36, y: 36, w: 320, h: 44, rx: 22, ready: false };

function syncGooeyGeometry(dx = 0, dy = 0, dw = 0, dh = 0, drx = 0) {
  if (!overlayDock || !gooMainRect || !gooTrailRect || !beacon) return null;
  const layoutW = beacon.offsetWidth || beacon.getBoundingClientRect().width;
  const layoutH = beacon.offsetHeight || beacon.getBoundingClientRect().height;
  if (!layoutW || !layoutH) return null;

  const pad = 36;
  const mx = (beacon.offsetLeft || 0) + pad + dx;
  const my = (beacon.offsetTop || 0) + pad + dy;
  const mw = Math.max(44, layoutW + dw);
  const mh = Math.max(28, layoutH + dh);
  const baseRx = beacon.classList.contains("is-expanded") || !hitlPanel.hidden ? 18 : 22;
  const mrx = Math.max(12, baseRx + drx);

  gooMainRect.setAttribute("x", mx.toFixed(1));
  gooMainRect.setAttribute("y", my.toFixed(1));
  gooMainRect.setAttribute("width", mw.toFixed(1));
  gooMainRect.setAttribute("height", mh.toFixed(1));
  gooMainRect.setAttribute("rx", String(mrx));

  if (!waveDropAnim || !unifiedTrail.ready) {
    unifiedTrail.x = mx;
    unifiedTrail.y = my;
    unifiedTrail.w = mw;
    unifiedTrail.h = mh;
    unifiedTrail.rx = mrx;
    unifiedTrail.ready = true;
    gooTrailRect.setAttribute("x", mx.toFixed(1));
    gooTrailRect.setAttribute("y", my.toFixed(1));
    gooTrailRect.setAttribute("width", mw.toFixed(1));
    gooTrailRect.setAttribute("height", mh.toFixed(1));
    gooTrailRect.setAttribute("rx", String(mrx));
  }

  return { mx, my, mw, mh, mrx };
}

let stepMorphTimer = 0;

function triggerGooeyStepMorph() {
  const geom = syncGooeyGeometry();
  if (!geom || !gooTrailRect) return;
  if (typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  shell.classList.remove("step-morph");
  void shell.offsetWidth;
  shell.classList.add("step-morph");
  if (stepMorphTimer) window.clearTimeout(stepMorphTimer);
  stepMorphTimer = window.setTimeout(() => {
    shell.classList.remove("step-morph");
    stepMorphTimer = 0;
  }, 780);

  if (waveDropAnim) cancelAnimationFrame(waveDropAnim);
  const start = performance.now();
  const dur = 600;
  // Seed trail slightly pinched inward toward a unified liquid center pill,
  // so the single card morphs smoothly from rounded core -> final width without any separate side circle.
  const pinchW = Math.max(64, geom.mw * 0.62);
  unifiedTrail.x = geom.mx + (geom.mw - pinchW) * 0.5;
  unifiedTrail.y = geom.my - 2;
  unifiedTrail.w = pinchW;
  unifiedTrail.h = geom.mh + 5;
  unifiedTrail.rx = Math.min(28, geom.mrx + 6);
  unifiedTrail.ready = true;

  const step = (now) => {
    const t = Math.min(1, (now - start) / dur);
    const wave = Math.sin(t * Math.PI);
    const stretch = Math.sin(t * Math.PI * 1.4) * (1 - t);
    const g = syncGooeyGeometry(-stretch * 8, -wave * 2, stretch * 16, wave * 4, wave * 4);
    if (g) {
      const k = 1 - Math.pow(1 - t, 3);
      const tx = unifiedTrail.x + (g.mx - unifiedTrail.x) * k;
      const ty = unifiedTrail.y + (g.my - unifiedTrail.y) * k;
      const tw = unifiedTrail.w + (g.mw - unifiedTrail.w) * k;
      const th = unifiedTrail.h + (g.mh - unifiedTrail.h) * k;
      const trx = unifiedTrail.rx + (g.mrx - unifiedTrail.rx) * k;
      gooTrailRect.setAttribute("x", tx.toFixed(1));
      gooTrailRect.setAttribute("y", ty.toFixed(1));
      gooTrailRect.setAttribute("width", tw.toFixed(1));
      gooTrailRect.setAttribute("height", th.toFixed(1));
      gooTrailRect.setAttribute("rx", trx.toFixed(1));
    }
    if (t < 1) {
      waveDropAnim = requestAnimationFrame(step);
    } else {
      waveDropAnim = 0;
      syncGooeyGeometry();
    }
  };
  waveDropAnim = requestAnimationFrame(step);
}

if (typeof ResizeObserver !== "undefined" && beacon) {
  const ro = new ResizeObserver(() => syncGooeyGeometry());
  ro.observe(beacon);
}
const phaseDuration = document.querySelector("#phase-duration");



let paused = false;
let requestInFlight = false;
let activePhaseName = "idle";
let phaseStartedAt = null;
let phaseTimer = null;

const WORKING_STATES = new Set(["thinking", "acting", "verifying", "hitl", "queued", "stopping", "paused"]);

const phaseCopy = {
  thinking: "Reading the screen",
  acting: "Taking the next action",
  verifying: "Checking the result",
  hitl: "Input needed",
  paused: "Paused",
  stopping: "Stopping",
  done: "Completed",
  failed: "Needs attention",
  error: "Needs attention",
};

let sessionToken = "";
let intervention = null;
const api = async (path, options = {}) => {
  if (!sessionToken) {
    const session = await fetch("/api/session", { cache: "no-store" });
    if (!session.ok) throw new Error("Desktop session unavailable");
    sessionToken = (await session.json()).token;
  }
  const headers = new Headers(options.headers || {});
  headers.set("X-OmniVLA-Session", sessionToken);
  if (options.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, {
    cache: "no-store",
    ...options,
    headers,
  });
  if (response.status === 401) sessionToken = "";
  if (!response.ok) throw new Error((await response.json()).error || "Request failed");
  return response;
};

let lastOverlayActive = null;

const setOverlayActive = (enabled) => {
  const next = Boolean(enabled);
  if (next === lastOverlayActive) return;
  lastOverlayActive = next;
  window.overlayAPI?.setOverlayActive?.(next);
};

const setInteractive = (enabled) => {
  if (window.overlayAPI) window.overlayAPI.setIgnoreMouseEvents(!enabled, !enabled);
};

const toTitleCase = (value) =>
  String(value || "idle")
    .replace(/[_-]/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

const activePhase = (data) => (data.paused ? "paused" : data.phase || data.status || "idle");

const formatElapsed = (seconds) => {
  const value = Math.max(0, Math.floor(Number(seconds) || 0));
  if (value < 60) return String(value) + "s";
  return String(Math.floor(value / 60)) + "m " + String(value % 60).padStart(2, "0") + "s";
};

const updatePhaseDuration = () => {
  const active = WORKING_STATES.has(activePhaseName);
  if (!active || !phaseStartedAt) {
    phaseDuration.textContent = activePhaseName === "done" ? "Complete" : "Standing by";
    return;
  }
  phaseDuration.textContent = formatElapsed(Date.now() / 1000 - phaseStartedAt);
};

const syncPhaseClock = (phase, startedAt, active) => {
  const parsedStart = Number(startedAt);
  const normalizedStart = Number.isFinite(parsedStart) && parsedStart > 0 ? parsedStart : null;
  if (phase !== activePhaseName || (normalizedStart !== null && normalizedStart !== phaseStartedAt)) {
    activePhaseName = phase;
    phaseStartedAt = normalizedStart ?? Date.now() / 1000;
  }
  if (active && !phaseTimer) phaseTimer = window.setInterval(updatePhaseDuration, 250);
  if (!active && phaseTimer) {
    window.clearInterval(phaseTimer);
    phaseTimer = null;
  }
  updatePhaseDuration();
};

const appendTrace = (label, current = false) => {
  const item = document.createElement("li");
  if (current) item.classList.add("is-current");
  const text = document.createElement("span");
  text.textContent = label;
  item.append(text);
  traceList.append(item);
};

const renderTrace = (data, phase) => {
  traceList.replaceChildren();
  const steps = Array.isArray(data.steps) ? data.steps.slice(-3) : [];
  const knownActions = steps
    .map((step) => String(step.action_text || step.output || "Action completed").trim())
    .filter(Boolean);
  knownActions.forEach((action) => appendTrace(action));

  if (WORKING_STATES.has(phase)) {
    appendTrace(data.current_action || phaseCopy[phase] || "Working locally", true);
  }
  if (!traceList.children.length) appendTrace("Waiting for the first action");

  const completed = Array.isArray(data.steps) ? data.steps.length : 0;
  traceCount.textContent = completed ? String(completed) + " recorded" : "No actions yet";
};

const renderStatus = (data) => {
  const phase = activePhase(data);
  const active = WORKING_STATES.has(phase) || WORKING_STATES.has(data.status);
  setOverlayActive(active);

  const previousPhase = shell.dataset.tone;
  shell.classList.toggle("is-visible", active);
  shell.dataset.tone = phase;
  const stepKey = `${phase}|${data.current_action || ""}|${Array.isArray(data.steps) ? data.steps.length : 0}`;
  const stepChanged = active && stepKey !== lastStepKey;
  lastStepKey = active ? stepKey : "";

  if (active && (previousPhase !== phase || stepChanged)) {
    shell.classList.remove("phase-shift");
    void shell.offsetWidth;
    shell.classList.add("phase-shift");
    triggerGooeyStepMorph();
    window.setTimeout(() => shell.classList.remove("phase-shift"), 800);
  }
  syncGooeyGeometry();
  if (!active) {
    beacon.classList.remove("is-expanded");
    beaconToggle.setAttribute("aria-expanded", "false");
  }
  syncPhaseClock(phase, data.phase_started_at, active);
  paused = Boolean(data.paused);
  actionText.textContent = data.current_action || phaseCopy[phase] || "Working";
  if (capsuleActionText) capsuleActionText.textContent = data.current_action || phaseCopy[phase] || "Working";
  pauseButton.textContent = paused ? "Resume" : "Pause";
  if (satPauseBtn) {
    satPauseBtn.innerHTML = paused
      ? '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 4l7 4-7 4z" fill="currentColor" stroke="none" /></svg>'
      : '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5.5 4v8M10.5 4v8" /></svg>';
  }
  syncOverlayOrb(active, phase, data.current_action, paused);

  renderTrace(data, phase);


  intervention = data.intervention || null;
  const needsHitl = Boolean(intervention);
  hitlPanel.dataset.requestId = intervention?.id || "";
  const approval = ["approval", "completion"].includes(intervention?.kind);
  document.getElementById("hitl-approve").hidden = !approval;
  document.getElementById("hitl-deny").hidden = !needsHitl;
  if (hitlSteerToggle) hitlSteerToggle.hidden = !(needsHitl && approval);
  const steerOpen = Boolean(hitlPanel.dataset.steerOpen === "1");
  hitlInput.hidden = approval && !steerOpen;
  hitlSubmit.hidden = approval && !steerOpen;
  hitlInput.type = intervention?.kind === "secret" ? "password" : "text";
  hitlPanel.hidden = !needsHitl;
  if (!needsHitl) hitlPanel.dataset.steerOpen = "";

  if (traceTargetPill) {
    const targetParts = [];
    if (intervention?.tool_name) targetParts.push(String(intervention.tool_name));
    if (intervention?.element) targetParts.push(String(intervention.element));
    const explicitTarget = targetParts.join(" · ") || data.current_target || "";
    traceTargetPill.hidden = !explicitTarget;
    if (explicitTarget) traceTargetPill.textContent = explicitTarget;
  }

  if (retryButton) {
    retryButton.hidden = !["failed", "error", "paused", "stopped"].includes(phase) && !paused;
  }
  if (needsHitl) {
    hitlQuestion.textContent = intervention.question;
    setInteractive(true);
    const wantsTextFocus = !approval || Boolean(hitlPanel.dataset.steerOpen === "1");
    window.overlayAPI?.setInteractiveFocus?.(wantsTextFocus);
    if (wantsTextFocus && document.activeElement !== hitlInput) hitlInput.focus();
  } else if (!active) {
    window.overlayAPI?.setInteractiveFocus?.(false);
    setInteractive(false);
  } else {
    window.overlayAPI?.setInteractiveFocus?.(false);
  }
};

const submitHitl = () => {
  const response = hitlInput.value.trim();
  if (!response) return;
  api("/api/hitl_submit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...intervention, response }),
  })
    .then(() => {
      hitlInput.value = "";
      setInteractive(false);
    })
    .catch(error => { hitlQuestion.textContent = error.message; });
};

beacon.addEventListener("mouseenter", () => setInteractive(true));
overlayDock?.addEventListener("mouseleave", () => {
  if (!hitlPanel.hidden) return;
  beacon.classList.remove("is-expanded");
  beaconToggle.setAttribute("aria-expanded", "false");
  setInteractive(false);
});

let suppressNextToggle = false;

beaconToggle.addEventListener("click", () => {
  if (suppressNextToggle) {
    suppressNextToggle = false;
    return;
  }
  const expanded = beacon.classList.toggle("is-expanded");
  beaconToggle.setAttribute("aria-expanded", String(expanded));
  requestAnimationFrame(() => syncGooeyGeometry());
});

if (overlayDock) {
  let dragState = null;
  const resetDockPosition = () => {
    overlayDock.style.left = "";
    overlayDock.style.top = "";
    overlayDock.style.transform = "";
    requestAnimationFrame(() => syncGooeyGeometry());
  };
  overlayDock.addEventListener("dblclick", (e) => {
    if (e.target.closest("button, input, .hitl-panel, .trace-panel")) return;
    resetDockPosition();
  });
  overlayDock.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    if (e.target.closest(".beacon-inline-controls, .drawer-content button, .drawer-content input")) return;
    const rect = overlayDock.getBoundingClientRect();
    dragState = {
      id: e.pointerId,
      startX: e.clientX,
      startY: e.clientY,
      origLeft: rect.left,
      origTop: rect.top,
      width: rect.width,
      height: rect.height,
      moved: false,
    };
    setInteractive(true);
  });
  window.addEventListener("pointermove", (e) => {
    if (!dragState || e.pointerId !== dragState.id) return;
    const dx = e.clientX - dragState.startX;
    const dy = e.clientY - dragState.startY;
    if (!dragState.moved && Math.hypot(dx, dy) < 6) return;
    dragState.moved = true;
    overlayDock.classList.add("is-dragging");
    const maxL = Math.max(10, window.innerWidth - dragState.width - 10);
    const maxT = Math.max(10, window.innerHeight - dragState.height - 10);
    const nextL = Math.max(10, Math.min(maxL, dragState.origLeft + dx));
    const nextT = Math.max(10, Math.min(maxT, dragState.origTop + dy));
    overlayDock.style.left = `${nextL.toFixed(1)}px`;
    overlayDock.style.top = `${nextT.toFixed(1)}px`;
    overlayDock.style.transform = "none";
    syncGooeyGeometry();
  });
  const endDrag = (e) => {
    if (!dragState || (e.pointerId !== undefined && e.pointerId !== dragState.id)) return;
    if (dragState.moved) {
      suppressNextToggle = true;
      window.setTimeout(() => { suppressNextToggle = false; }, 120);
    }
    overlayDock.classList.remove("is-dragging");
    dragState = null;
  };
  window.addEventListener("pointerup", endDrag);
  window.addEventListener("pointercancel", endDrag);
}

hitlSteerToggle?.addEventListener("click", () => {
  const next = hitlPanel.dataset.steerOpen !== "1";
  hitlPanel.dataset.steerOpen = next ? "1" : "";
  hitlInput.hidden = !next;
  hitlSubmit.hidden = !next;
  window.overlayAPI?.setInteractiveFocus?.(next);
  if (next) {
    hitlInput.focus();
  }
  requestAnimationFrame(() => syncGooeyGeometry());
});

retryButton?.addEventListener("click", () => {
  api("/api/chats/retry", { method: "POST", body: "{}" }).catch(() => undefined);
});

const togglePause = () => {
  api(paused ? "/api/resume" : "/api/pause", { method: "POST", body: "{}" }).catch(() => undefined);
};
const triggerStop = () => {
  api("/api/stop", { method: "POST", body: "{}" }).catch(() => undefined);
};

pauseButton.addEventListener("click", togglePause);
satPauseBtn?.addEventListener("click", togglePause);
stopButton.addEventListener("click", triggerStop);
satStopBtn?.addEventListener("click", triggerStop);

if (closeButton) {
  closeButton.addEventListener("click", (e) => {
    e.stopPropagation();
    if (confirm("Quit OmniVLA and stop the current task?")) {
      api("/api/shutdown", { method: "POST", body: "{}" }).catch(() => undefined);
      window.close();
    }
  });
}


document.getElementById("hitl-approve").addEventListener("click", () => { hitlInput.value = "approve"; submitHitl(); });
document.getElementById("hitl-deny").addEventListener("click", () => { hitlInput.value = "deny"; submitHitl(); });
hitlSubmit.addEventListener("click", submitHitl);
hitlInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    submitHitl();
  }
});

const pollStatus = async () => {
  if (!requestInFlight) {
    requestInFlight = true;
    try {
      const response = await api("/api/status");
      if (response.ok) {
        const payload = await response.json();
        renderStatus(payload.execution_live || payload);
      }
    } catch {
      // The overlay simply stays quiet while the local command center restarts.
    } finally {
      requestInFlight = false;
    }
  }
  window.setTimeout(pollStatus, shell.classList.contains("is-visible") ? 450 : 900);
};

setInteractive(false);
pollStatus();
