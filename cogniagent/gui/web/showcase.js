/* Zero-backend interactive full-app simulator for OmniVLA Showcase */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  const SIM = {
    workspace: "chat",
    skillTab: "library",
    domainFilter: "all",
    activeChatId: "c1",
    executionOpen: false,
    timers: [],
    clockTimer: null,
    runStart: 0,
    phase: "ready",
    skills: [
      { name: "daily_briefing", title: "Daily Briefing Note", domain: "productivity", description: "Compile unread priorities and save a structured daily summary.", triggers: ["daily briefing", "morning summary"], runs: "4 / 4 runs" },
      { name: "web_benchmark_lookup", title: "Research UI Benchmarks", domain: "browser", description: "Open browser, gather benchmark citations, and summarize findings.", triggers: ["research web", "lookup docs"], runs: "6 / 6 runs" },
      { name: "sort_downloads_folder", title: "Organize Downloads", domain: "desktop", description: "Classify recent Downloads into Documents and report moved files.", triggers: ["organize downloads", "sort files"], runs: "3 / 3 runs" },
      { name: "pytest_layout_check", title: "Verify UI & Layout Suite", domain: "system", description: "Run layout & Electron smoke verification scripts cleanly.", triggers: ["verify layout", "run checks"], runs: "8 / 8 runs" },
    ],
    facts: [
      "Save exported reports to D:/Research",
      "Always ask operator approval before external email dispatch",
      "Use Microsoft Edge for web research tasks",
    ],
    chats: {
      c1: { id: "c1", title: "New chat", messages: [], plan: null, steps: [], screenIndex: 0 },
      c2: {
        id: "c2",
        title: "UI Component Audit Summary",
        messages: [
          { role: "user", content: "Summarize the OmniVLA frontend libraries and test coverage." },
          {
            role: "assistant",
            content: [
              "> **All UI layers audited offline:** Strict `script-src 'self'` CSP verified with 0 console errors.",
              "",
              "```powershell",
              "python -m pytest -q tests/test_command_center_layout.py",
              "# 6 passed · Electron smoke clean",
              "```",
              "",
              "| Library Component | Role in OmniVLA | Surface |",
              "| --- | --- | --- |",
              "| `BotAvatar` | Interactive plush agent mascot | Empty Hero & Chat Replies |",
              "| `ThinkingOrb` | 9-state dotted agent activity | Pill, Drawer & Overlay |",
              "| `BorderBeam` | Single active focus highlight | Composer & HITL Card |",
              "| `DistortionWave` | WebGL2 skill result reveal | Skills Studio |",
              "| `LiquidGooey` | Spring-damped segmented pills | Tabs & Filters |",
            ].join("\n"),
            contextRefs: [
              { label: "Prefer Edge for documentation lookups", source: "Observed preference" },
              { label: "Confirm before sending external items", source: "Safety rule" },
            ],
            receipts: [
              { name: "WINDOW_SCAN", ok: true, elapsed: 18, fingerprint: "9c4f82e1a40b" },
              { name: "PYTEST_LAYOUT", ok: true, elapsed: 42, fingerprint: "7b19d3e0f18a" },
              { name: "ELECTRON_SMOKE", ok: true, elapsed: 31, fingerprint: "3e6a02c5b842" },
            ],
          },
        ],
        plan: null,
        steps: [
          { title: "Audit chat & composer surfaces", state: "done", detail: "Mounted ThinkingOrb & BorderBeam" },
          { title: "Upgrade Skills Studio & Settings Bento", state: "done", detail: "Wired LiquidGooey & DistortionWave" },
        ],
        screenIndex: 1,
      },
    },
  };

  function clearTimers() {
    while (SIM.timers.length) clearTimeout(SIM.timers.pop());
    if (SIM.clockTimer) {
      clearInterval(SIM.clockTimer);
      SIM.clockTimer = null;
    }
  }

  function later(fn, ms) {
    const id = setTimeout(fn, ms);
    SIM.timers.push(id);
    return id;
  }

  let simWaveAnim = 0;
  let simMorphTimer = 0;
  function applySimGooRect(el, x, y, w, h, rx) {
    if (!el) return;
    el.setAttribute("x", x.toFixed(1));
    el.setAttribute("y", y.toFixed(1));
    el.setAttribute("width", Math.max(24, w).toFixed(1));
    el.setAttribute("height", Math.max(24, h).toFixed(1));
    el.setAttribute("rx", String(Math.max(12, rx)));
  }

  function syncSimOverlayGoo(trail = null) {
    const dock = $("sim-overlay-beacon");
    const cap = $("sim-overlay-capsule");
    const mainRect = $("sim-goo-main");
    const trailRect = $("sim-goo-trail");
    if (!dock || !cap || !mainRect || !trailRect) return null;
    const dr = dock.getBoundingClientRect();
    const cr = cap.getBoundingClientRect();
    if (!dr.width || !cr.width) return null;
    const pad = 36;
    const mx = cr.left - dr.left + pad;
    const my = cr.top - dr.top + pad;
    const baseRx = cap.classList.contains("is-expanded") ? 18 : 22;
    applySimGooRect(mainRect, mx, my, cr.width, cr.height, baseRx);
    if (trail && typeof trail === "object" && "x" in trail) {
      applySimGooRect(trailRect, trail.x, trail.y, trail.w, trail.h, trail.rx);
    } else if (!simWaveAnim) {
      applySimGooRect(trailRect, mx, my, cr.width, cr.height, baseRx);
    }
    return { mx, my, mw: cr.width, mh: cr.height, rx: baseRx };
  }

  function triggerSimOverlayWave() {
    const dock = $("sim-overlay-beacon");
    const geom = syncSimOverlayGoo();
    if (!geom || !dock) return;

    dock.classList.remove("phase-shift", "step-morph");
    void dock.offsetWidth;
    dock.classList.add("phase-shift", "step-morph");
    if (simMorphTimer) clearTimeout(simMorphTimer);
    simMorphTimer = setTimeout(() => {
      dock.classList.remove("phase-shift", "step-morph");
      simMorphTimer = 0;
    }, 780);

    if (simWaveAnim) cancelAnimationFrame(simWaveAnim);
    const start = performance.now();
    const dur = 540;
    const step = (now) => {
      const t = Math.min(1, (now - start) / dur);
      const ease = 1 - Math.pow(1 - t, 3);
      const bulge = Math.sin(t * Math.PI);
      const cap = $("sim-overlay-capsule");
      const dr = dock.getBoundingClientRect();
      const cr = cap ? cap.getBoundingClientRect() : null;
      if (dr.width && cr && cr.width) {
        const mx = cr.left - dr.left + 36;
        const my = cr.top - dr.top + 36;
        const rx = cap.classList.contains("is-expanded") ? 18 : 22;
        const pinchW = cr.width * (0.62 + 0.38 * ease);
        const bulgeH = cr.height + bulge * 8;
        syncSimOverlayGoo({
          x: mx + (cr.width - pinchW) * 0.5,
          y: my - bulge * 4,
          w: pinchW,
          h: bulgeH,
          rx: Math.min(26, rx + bulge * 4),
        });
      }
      if (t < 1) {
        simWaveAnim = requestAnimationFrame(step);
      } else {
        simWaveAnim = 0;
        syncSimOverlayGoo();
      }
    };
    simWaveAnim = requestAnimationFrame(step);
  }

  function toast(msg) {
    const region = $("toast-region");
    if (!region) return;
    const item = document.createElement("div");
    item.className = "toast";
    item.textContent = msg;
    region.appendChild(item);
    setTimeout(() => item.remove(), 2800);
  }

  function buildScreenFrame(title, subtitle, accent, step) {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">
      <rect width="640" height="360" fill="#f3f3ef"/>
      <rect x="20" y="18" width="600" height="36" rx="9" fill="#ffffff" stroke="#dcdcd5"/>
      <circle cx="40" cy="36" r="5" fill="#eb7575"/><circle cx="56" cy="36" r="5" fill="#efdb8e"/><circle cx="72" cy="36" r="5" fill="#2fcb7a"/>
      <text x="94" y="40" font-family="system-ui, sans-serif" font-size="12.5" font-weight="600" fill="#2e2e2a">Step ${step} · ${esc(title)}</text>
      <rect x="20" y="68" width="166" height="270" rx="10" fill="#ffffff" stroke="#e2e2db"/>
      <rect x="34" y="88" width="110" height="10" rx="4" fill="#e6e6df"/>
      <rect x="34" y="110" width="132" height="26" rx="6" fill="${accent}" opacity="0.14"/>
      <rect x="200" y="68" width="420" height="270" rx="10" fill="#ffffff" stroke="#e2e2db"/>
      <text x="224" y="104" font-family="system-ui, sans-serif" font-size="14" font-weight="650" fill="#1f1f1d">${esc(subtitle)}</text>
      <rect x="224" y="122" width="360" height="10" rx="4" fill="#ebebe5"/>
      <rect x="224" y="142" width="300" height="10" rx="4" fill="#ebebe5"/>
      <rect x="224" y="178" width="162" height="38" rx="9" fill="${accent}"/>
      <text x="252" y="201" font-family="system-ui, sans-serif" font-size="13" font-weight="600" fill="#ffffff">Simulated Action</text>
      <circle cx="305" cy="197" r="24" fill="none" stroke="${accent}" stroke-width="2" stroke-dasharray="5 3"/>
    </svg>`;
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  function renderSidebar() {
    const q = ($("chat-search")?.value || "").trim().toLowerCase();
    const list = Object.values(SIM.chats).filter((c) => c.title.toLowerCase().includes(q));
    $("chat-list").innerHTML = list.map((c) => `
      <div class="chat-row ${c.id === SIM.activeChatId ? "is-active" : ""}" data-chat-id="${c.id}">
        <button class="chat-row-open" type="button"><span class="chat-row-title">${esc(c.title)}</span></button>
      </div>
    `).join("");
  }

  function renderConversation() {
    const chat = SIM.chats[SIM.activeChatId];
    const empty = $("chat-empty");
    const conv = $("conversation");
    const planning = SIM.phase === "planning";
    const acting = SIM.phase === "acting" || SIM.phase === "hitl";
    empty.hidden = chat.messages.length > 0 || planning;

    let lastAssistantIdx = -1;
    chat.messages.forEach((msg, idx) => {
      if (msg.role === "assistant") lastAssistantIdx = idx;
    });

    const blocks = chat.messages.map((m, idx) => {
      if (m.role === "user") {
        return `<article class="message is-user"><div class="message-avatar" aria-hidden="true">You</div><div class="message-body"><p>${esc(m.content)}</p></div></article>`;
      }
      const avatarState = !planning && acting && idx === lastAssistantIdx ? "working" : "default";
      const avatarHtml = `<div class="message-avatar"><span class="message-avatar-slot" data-avatar-key="sim-${esc(SIM.activeChatId)}-${idx}" data-avatar-state="${avatarState}">O</span></div>`;
      const contextItems = Array.isArray(m.contextRefs) && m.contextRefs.length
        ? m.contextRefs
        : [{ label: SIM.facts[0] || "Desktop policy", source: "Stated preference" }, { label: "Confirm before sending external items", source: "Safety rule" }];
      if (m.plan) {
        const contextHtml = window.OmniUI.renderContextTrayHtml({
          summaryText: "Personal context supplied to the planner",
          count: contextItems.length,
          badgeLabel: "Grounded",
          tone: "context",
          iconId: "i-spark",
          items: contextItems,
          escapeHtml: esc,
        });
        const cardHtml = window.OmniUI.renderPlanCardHtml({
          title: "Proposed Action Plan",
          steps: m.plan.steps,
          expectedOutput: m.plan.expected,
          successCriteria: m.plan.criteria || ["Grounded target controls verified", "Operator confirmation honored before dispatch"],
          prescribedSteps: m.plan.steps.length,
          contextHtml,
          executeAttrHtml: "data-sim-run-plan",
          executeLabel: "Run plan",
          escapeHtml: esc,
        });
        return `
          <article class="message is-assistant">
            ${avatarHtml}
            <div class="message-body">
              ${window.OmniUI.renderRichMarkdown(m.content, esc)}
              ${cardHtml}
            </div>
          </article>
        `;
      }
      if (m.recovery) {
        return `<section class="recovery-card"><strong>Recovery checkpoint</strong><p>${esc(m.content)}</p></section>`;
      }
      const html = window.OmniUI.renderRichMarkdown(m.content, esc);
      const contextBlock = Array.isArray(m.contextRefs) && m.contextRefs.length
        ? window.OmniUI.renderContextTrayHtml({
            summaryText: "Personal context supplied to the planner",
            count: m.contextRefs.length,
            badgeLabel: "Grounded",
            tone: "context",
            iconId: "i-spark",
            items: m.contextRefs,
            escapeHtml: esc,
          })
        : "";
      const receipts = m.receipts
        ? window.OmniUI.renderContextTrayHtml({
            summaryText: "Tool receipts",
            count: m.receipts.length,
            badgeLabel: `${m.receipts.length} tools run`,
            tone: "tools",
            iconId: "i-terminal",
            items: m.receipts.map((r) => typeof r === "string"
              ? { label: r, status: "returned successfully", ok: true }
              : { label: r.name, status: r.ok ? "returned successfully" : "failed", ok: Boolean(r.ok), source: `Result fingerprint ${r.fingerprint || "a81c4f"} · ${r.elapsed || 20} ms` }),
            note: "Receipts show tool dispatch and returned status. They do not prove an external outcome.",
            escapeHtml: esc,
          })
        : "";
      return `<article class="message is-assistant">${avatarHtml}<div class="message-body">${html}${contextBlock}${receipts}<div class="message-meta-bar"><button type="button" class="message-copy-btn" data-copy-message data-copy-text="${esc(m.content)}">Copy</button></div></div></article>`;
    });

    if (planning) {
      const orbState = window.OmniUI.mapActivityToOrbState("planning", SIM.planActivity || "Planning...", "");
      blocks.push(`
        <article class="message is-assistant is-pending">
          <div class="message-avatar"><span class="message-avatar-slot" data-avatar-key="sim-${esc(SIM.activeChatId)}-pending" data-avatar-state="working">O</span></div>
          <div class="message-body message-thinking">
            <div class="thinking-progress-pill" aria-live="polite">
              <span class="thinking-orb-slot" id="chat-thinking-orb" aria-hidden="true"></span>
              <span class="thinking-phase-tag">Planning</span>
              <span class="thinking-label">${esc(SIM.planActivity || "Preparing plan...")}</span>
              <span class="thinking-shimmer" aria-hidden="true"></span>
            </div>
            <div class="message-skeleton" aria-hidden="true"><span></span><span></span><span></span></div>
          </div>
        </article>
      `);
      conv.innerHTML = blocks.join("");
      window.OmniUI.mountOrUpdateOrb($("chat-thinking-orb"), "chat-thinking", { state: orbState, size: 20, cssSize: 20, theme: "light", decorative: true });
    } else {
      window.OmniUI.destroyOrb("chat-thinking");
      conv.innerHTML = blocks.join("");
    }
    window.OmniUI.syncChatAvatars(conv);
    const scroller = $("chat-scroll");
    if (scroller) scroller.scrollTop = scroller.scrollHeight;
  }

  function setExecutionOpen(open) {
    SIM.executionOpen = Boolean(open);
    document.body.classList.toggle("execution-closed", !SIM.executionOpen);
  }

  function renderStatusChrome() {
    const chat = SIM.chats[SIM.activeChatId];
    $("session-title").textContent = chat.title;
    const statusMap = {
      ready: { label: "Ready", tone: "" },
      planning: { label: "Planning", tone: "working" },
      plan_created: { label: "Plan ready", tone: "working" },
      acting: { label: "Executing", tone: "working" },
      hitl: { label: "Review needed", tone: "attention" },
      completed: { label: "Completed", tone: "success" },
      stopped: { label: "Stopped", tone: "attention" },
    };
    const info = statusMap[SIM.phase] || statusMap.ready;
    const statusEl = $("session-status");
    statusEl.textContent = info.label;
    statusEl.dataset.tone = info.tone;
    document.body.classList.toggle("has-executable-task", Boolean(chat.plan || chat.steps.length));
    document.body.classList.toggle("is-executing", SIM.phase === "acting" || SIM.phase === "hitl");

    // Composer beam + hero sync
    const busy = SIM.phase === "planning" || SIM.phase === "acting";
    window.OmniUI.setComposerBeamActive(busy);
    window.OmniUI.syncHeroState(busy);
    $("stop-planning").hidden = SIM.phase !== "planning";
    $("send-message").hidden = SIM.phase === "planning";
    const blocked = busy || SIM.phase === "hitl";
    $("composer-input").disabled = blocked;
    if ($("composer-skill-chip")) $("composer-skill-chip").disabled = blocked;
    $("send-message").disabled = blocked || !$("composer-input").value.trim();

    // Execution panel summary & steps
    const liveOrb = SIM.phase === "planning" || SIM.phase === "acting";
    $("execution-summary").dataset.tone = info.tone;
    $("execution-summary").innerHTML = `<div class="summary-icon" id="exec-summary-icon">${liveOrb ? '<span class="thinking-orb-slot" id="exec-summary-orb"></span>' : '<svg width="16" height="16"><use href="#i-panel" /></svg>'}</div><div><strong>${esc(info.label)}</strong><p>${esc(SIM.summaryDetail || "Interactive simulation ready.")}</p></div>`;
    if (liveOrb && $("exec-summary-orb")) {
      window.OmniUI.mountOrUpdateOrb($("exec-summary-orb"), "exec-summary", {
        state: window.OmniUI.mapActivityToOrbState(SIM.phase, SIM.summaryDetail || "", ""),
        size: 20, cssSize: 20, theme: "light", decorative: true,
      });
    } else {
      window.OmniUI.destroyOrb("exec-summary");
    }

    $("approval").hidden = !chat.plan || Boolean(chat.plan) || SIM.phase === "acting" || SIM.phase === "completed";
    if (chat.plan && !$("conversation")?.querySelector(".message-plan-card")) {
      $("approval").hidden = false;
      $("plan-copy").innerHTML = window.OmniUI.renderRichMarkdown(chat.plan.steps.map((s, i) => `${i + 1}. ${s}`).join("\n"), esc);
    }

    $("activity-count").textContent = `${chat.steps.length} actions`;
    $("activity-empty").hidden = chat.steps.length > 0;
    $("activity-list").innerHTML = chat.steps.map((s, i) => `
      <li>
        <span class="activity-check" data-tone="${s.state === "done" ? "success" : s.state === "blocked" ? "attention" : ""}"><svg><use href="#${s.state === "done" ? "i-check" : s.state === "blocked" ? "i-alert" : "i-play"}" /></svg></span>
        <div><strong>${esc(s.title)}</strong><p>${esc(s.detail || "")}</p></div>
        <span class="activity-index">${i + 1}</span>
      </li>
    `).join("");

    $("execution-controls").hidden = !(SIM.phase === "acting" || SIM.phase === "hitl");
    $("operator-request").hidden = SIM.phase !== "hitl";
    $("intervention-card").hidden = SIM.phase !== "hitl";
    window.OmniUI.setInterventionBeamActive(SIM.phase === "hitl");

    // Live Simulated Dark Obsidian Gooey-Wave Overlay Capsule
    const overlay = $("sim-overlay-beacon");
    const showOverlay = SIM.phase === "acting" || SIM.phase === "hitl" || SIM.forceOverlay;
    const wasShown = overlay.classList.contains("is-visible");
    overlay.hidden = !showOverlay;
    overlay.classList.toggle("is-visible", showOverlay);
    if (showOverlay) {
      const title = SIM.summaryDetail || "Inspecting desktop landmarks";
      const prevTitle = $("sim-overlay-title").textContent;
      $("sim-overlay-title").textContent = title;
      const traceEl = $("sim-overlay-trace");
      if (traceEl) {
        const items = chat.steps.length ? chat.steps : [{ title: "Locate target window" }, { title: "Ground UI controls" }];
        traceEl.innerHTML = items.map((s) => `<li><span>${esc(s.title)}</span></li>`).join("");
      }
      const targetEl = $("sim-overlay-target");
      if (targetEl) {
        targetEl.textContent = SIM.currentTarget || (SIM.phase === "hitl" ? "click · Approve outbound report" : "uia · Inspect active window");
      }
      window.OmniUI.mountOrUpdateOrb($("sim-overlay-orb"), "sim-overlay", {
        state: window.OmniUI.mapActivityToOrbState(SIM.phase === "ready" ? "acting" : SIM.phase, title, ""),
        size: 20, cssSize: 20, theme: "dark", decorative: true, paused: Boolean(SIM.overlayPaused),
      });
      if (!wasShown || prevTitle !== title) triggerSimOverlayWave();
      else requestAnimationFrame(() => syncSimOverlayGoo());
    } else {
      window.OmniUI.destroyOrb("sim-overlay");
    }

    // Live banner if user switched to Skills/Settings mid-run
    const away = (SIM.phase === "planning" || SIM.phase === "acting") && SIM.workspace !== "chat";
    $("live-task-banner").hidden = !away;
    if (away) {
      $("live-task-copy").textContent = `${info.label}: ${SIM.summaryDetail || "Task active in background"}`;
      window.OmniUI.mountOrUpdateOrb($("live-task-orb"), "live-task", { state: "working", size: 20, cssSize: 20, theme: "light", decorative: true });
    } else {
      window.OmniUI.destroyOrb("live-task");
    }
  }

  function renderAll() {
    renderSidebar();
    renderConversation();
    renderStatusChrome();
  }

  function switchWorkspace(name) {
    SIM.workspace = name;
    document.querySelectorAll("[data-workspace-view]").forEach((v) => v.classList.toggle("is-active", v.dataset.workspaceView === name));
    $("open-skills")?.classList.toggle("is-active", name === "skills");
    $("open-settings")?.classList.toggle("is-active", name === "settings");
    renderStatusChrome();
    if (name === "skills") {
      renderSkills();
      requestAnimationFrame(() => {
        window.OmniUI.syncGooeySegmented("skill-tabs", true);
        window.OmniUI.syncGooeySegmented("skill-filters", true);
      });
    }
  }

  function switchSkillTab(tab) {
    SIM.skillTab = tab;
    document.querySelectorAll("[data-skill-tab]").forEach((b) => b.classList.toggle("is-active", b.dataset.skillTab === tab));
    document.querySelectorAll("[data-skill-view]").forEach((v) => v.classList.toggle("is-active", v.dataset.skillView === tab));
    requestAnimationFrame(() => {
      window.OmniUI.syncGooeySegmented("skill-tabs");
      if (tab === "library") window.OmniUI.syncGooeySegmented("skill-filters", true);
    });
  }

  function renderSkills() {
    const q = ($("skill-search")?.value || "").trim().toLowerCase();
    const filtered = SIM.skills.filter((s) => {
      const domOk = SIM.domainFilter === "all" || s.domain === SIM.domainFilter;
      const textOk = !q || `${s.title} ${s.name} ${s.description}`.toLowerCase().includes(q);
      return domOk && textOk;
    });
    $("skill-count-badge").textContent = `${filtered.length} skills`;
    $("skill-list").innerHTML = filtered.map((s) => `
      <article class="skill-card" data-skill="${esc(s.name)}">
        <div>
          <div class="skill-card-top">
            <div class="skill-card-title-wrap"><h3 class="skill-card-title">${esc(s.title)}</h3><span class="skill-card-slug">@${esc(s.name)}</span></div>
            <span class="intel-pill intel-pill-domain">${esc(s.domain)}</span>
          </div>
          <p class="skill-card-desc">${esc(s.description)}</p>
        </div>
        <div class="skill-card-bottom">
          <span class="badge-safe">${esc(s.runs)}</span>
          <div class="skill-card-actions">
            <button class="secondary-button" type="button" data-use-skill="${esc(s.name)}">Use @</button>
            <button class="secondary-button" type="button" data-edit-skill="${esc(s.name)}">Edit</button>
          </div>
        </div>
      </article>
    `).join("");
  }

  function renderFacts() {
    $("profile-facts-list").innerHTML = SIM.facts.map((f, idx) => `
      <li class="profile-fact-item"><span>${esc(f)}</span><button type="button" class="profile-fact-del" data-del-fact="${idx}" aria-label="Remove"><svg><use href="#i-close" /></svg></button></li>
    `).join("");
  }

  function startSimulatedPrompt(promptText) {
    clearTimers();
    const chat = SIM.chats[SIM.activeChatId];
    chat.title = promptText.slice(0, 38) || "Simulated Task";
    chat.messages.push({ role: "user", content: promptText });
    chat.steps = [];
    chat.plan = null;
    SIM.phase = "planning";
    SIM.planActivity = "Searching personal context & skills...";
    SIM.summaryDetail = SIM.planActivity;
    $("composer-input").value = "";
    renderAll();

    later(() => {
      SIM.planActivity = "Drafting structured action plan...";
      SIM.summaryDetail = SIM.planActivity;
      renderAll();
    }, 950);

    later(() => {
      SIM.phase = "plan_created";
      SIM.summaryDetail = "Waiting for operator to click Run plan.";
      chat.plan = {
        steps: [
          `Inspect active desktop window for "${promptText.slice(0, 42)}"`,
          "Capture screen frame and ground target controls",
          "Confirm operator approval before finalizing action",
          "Verify completion state & return structured report",
        ],
        expected: "Verified summary with code snippet, structured table, and tool receipts.",
        criteria: [
          "Saved report filename matches requested path in D:/Research",
          "Operator approval confirmed before dispatching outbound mail",
          "No unrequested windows closed during verification",
        ],
      };
      chat.messages.push({
        role: "assistant",
        content: "Prepared an action plan grounded to your learned rules. Click **Run plan** to watch the live execution drawer, screen dissolve, overlay HUD, and HITL checkpoint.",
        plan: chat.plan,
      });
      setExecutionOpen(true);
      renderAll();
    }, 2000);
  }

  function runSimulatedExecution() {
    clearTimers();
    const chat = SIM.chats[SIM.activeChatId];
    if (!chat.plan) return;
    setExecutionOpen(true);
    SIM.phase = "acting";
    SIM.runStart = Date.now();
    SIM.clockTimer = setInterval(() => {
      $("sim-overlay-clock").textContent = `${Math.max(0, Math.round((Date.now() - SIM.runStart) / 1000))}s`;
    }, 500);

    const revealFrame = (title, sub, color, stepNum) => {
      $("screen-evidence").hidden = false;
      $("screen-step").textContent = `Action ${stepNum}`;
      window.OmniUI.revealEvidenceFrame($("latest-screen"), $("screen-reveal-canvas"), buildScreenFrame(title, sub, color, stepNum), $("screen-stamp"));
    };

    chat.steps = [{ title: chat.plan.steps[0], state: "running", detail: "Inspecting window bounds" }];
    SIM.summaryDetail = "Scanning active window layout...";
    revealFrame("Inspect Window", "Scanning desktop landmarks", "#3974d8", 1);
    renderAll();

    later(() => {
      chat.steps[0].state = "done";
      chat.steps.push({ title: chat.plan.steps[1], state: "running", detail: "Grounding controls & coordinates" });
      SIM.summaryDetail = "Running vision grounding & script check...";
      revealFrame("Grounding Controls", "Button & input coordinates verified", "#2b9348", 2);
      renderAll();
    }, 1200);

    later(() => {
      chat.steps[1].state = "done";
      chat.steps.push({ title: chat.plan.steps[2], state: "blocked", detail: "Awaiting operator decision" });
      SIM.phase = "hitl";
      SIM.summaryDetail = "Paused for operator confirmation.";
      $("operator-question").textContent = "Approve dispatching the automated desktop action and writing the summary?";
      $("intervention-question").textContent = $("operator-question").textContent;
      revealFrame("HITL Checkpoint", "Operator review card active", "#c76d1f", 3);
      renderAll();
    }, 2400);
  }

  function resolveSimulatedHitl(approved) {
    clearTimers();
    const chat = SIM.chats[SIM.activeChatId];
    if (!approved) {
      SIM.phase = "stopped";
      SIM.summaryDetail = "Stopped by operator at review checkpoint.";
      if (chat.steps.length) chat.steps[chat.steps.length - 1].detail = "Denied by operator";
      chat.messages.push({ role: "assistant", recovery: true, content: "Stopped cleanly before dispatching the pending action. No external modifications were made." });
      renderAll();
      return;
    }

    SIM.phase = "acting";
    if (chat.steps.length) {
      chat.steps[chat.steps.length - 1].state = "done";
      chat.steps[chat.steps.length - 1].detail = "Approved by operator";
    }
    chat.steps.push({ title: "Verify result & compose report", state: "running", detail: "Checking completion criteria" });
    SIM.summaryDetail = "Verifying final desktop state...";
    renderAll();

    later(() => {
      SIM.phase = "completed";
      SIM.summaryDetail = "Completed all 4 steps cleanly.";
      chat.steps[chat.steps.length - 1].state = "done";
      chat.steps[chat.steps.length - 1].detail = "Verified visible completion";
      $("screen-step").textContent = "Action 4";
      window.OmniUI.revealEvidenceFrame($("latest-screen"), $("screen-reveal-canvas"), buildScreenFrame("Verified Complete", "All success criteria confirmed", "#2f7a49", 4), $("screen-stamp"));
      chat.messages.push({
        role: "assistant",
        content: [
          "> **Execution Verified:** Desktop workflow finished and visual completion evidence was recorded.",
          "",
          "```json",
          "{",
          '  "status": "completed",',
          '  "verifiedCriteria": 3,',
          '  "mode": "simulated-showcase"',
          "}",
          "```",
          "",
          "| Stage | Engine Used | Outcome |",
          "| --- | --- | --- |",
          "| Planning | `ThinkingOrb` + `BorderBeam` | 4-step plan generated |",
          "| Review | `BorderBeam (sunset)` | Operator approved |",
          "| Evidence | Canvas Pixel Dissolve | Frame #4 verified |",
        ].join("\n"),
        receipts: [
          { name: "WINDOW_SCAN", ok: true, elapsed: 18, fingerprint: "418c2d9f7b20" },
          { name: "SCREEN_VERIFY", ok: true, elapsed: 24, fingerprint: "e803a5d1c649" },
        ],
      });
      renderAll();
    }, 900);
  }

  function init() {
    window.OmniUI.initEmptyHero($("chat-empty-hero"), false);
    window.OmniUI.initComposerBeam($("composer-beam"));
    window.OmniUI.initInterventionBeam($("intervention-beam"));
    window.OmniUI.initGooeySegmented(document.querySelector(".utility-tabs"), "skill-tabs", { itemSelector: "[data-skill-tab]", fill: "#1f1f1d", blur: 5 });
    window.OmniUI.initGooeySegmented($("library-filters"), "skill-filters", { itemSelector: ".filter-chip", fill: "#1f1f1d", blur: 4 });
    window.OmniUI.initIntelResultWave($("intel-result-wave-stage"), $("intel-preview-placeholder"), $("intel-preview-card"));
    window.OmniUI.attachCopyDelegation($("conversation"));

    renderAll();
    renderSkills();
    renderFacts();

    // Sidebar & nav events
    $("open-skills")?.addEventListener("click", () => switchWorkspace("skills"));
    $("open-settings")?.addEventListener("click", () => switchWorkspace("settings"));
    document.querySelectorAll(".back-to-chat").forEach((b) => b.addEventListener("click", () => switchWorkspace("chat")));
    $("new-chat")?.addEventListener("click", () => {
      clearTimers();
      const id = "c" + Date.now();
      SIM.chats[id] = { id, title: "New chat", messages: [], plan: null, steps: [], screenIndex: 0 };
      SIM.activeChatId = id;
      SIM.phase = "ready";
      setExecutionOpen(false);
      switchWorkspace("chat");
      renderAll();
    });
    $("chat-list")?.addEventListener("click", (e) => {
      const row = e.target.closest("[data-chat-id]");
      if (!row) return;
      SIM.activeChatId = row.dataset.chatId;
      SIM.phase = "ready";
      switchWorkspace("chat");
      renderAll();
    });
    $("chat-search")?.addEventListener("input", renderSidebar);
    $("toggle-execution")?.addEventListener("click", () => setExecutionOpen(!SIM.executionOpen));
    $("close-execution")?.addEventListener("click", () => setExecutionOpen(false));
    $("view-live-task")?.addEventListener("click", () => switchWorkspace("chat"));
    $("stop-live-task")?.addEventListener("click", () => resolveSimulatedHitl(false));
    $("stop-planning")?.addEventListener("click", () => {
      clearTimers();
      SIM.phase = "ready";
      renderAll();
    });
    $("stop-run")?.addEventListener("click", () => resolveSimulatedHitl(false));
    $("sim-overlay-stop")?.addEventListener("click", () => {
      SIM.forceOverlay = false;
      resolveSimulatedHitl(false);
    });
    $("quit-app")?.addEventListener("click", () => $("new-chat").click());

    // Composer & autocomplete
    const input = $("composer-input");
    const auto = $("skill-autocomplete");
    const updateAutocomplete = () => {
      const val = input.value;
      const m = val.match(/@([a-z0-9_]*)$/i);
      if (!m) {
        auto.hidden = true;
        return;
      }
      const q = m[1].toLowerCase();
      const hits = SIM.skills.filter((s) => s.name.includes(q) || s.title.toLowerCase().includes(q));
      if (!hits.length) {
        auto.hidden = true;
        return;
      }
      auto.hidden = false;
      auto.innerHTML = hits.map((s, idx) => `
        <div class="skill-autocomplete-item ${idx === 0 ? "is-selected" : ""}" data-auto-skill="${esc(s.name)}">
          <div class="skill-autocomplete-left"><strong class="skill-autocomplete-title">${esc(s.title)}</strong><span class="skill-autocomplete-desc">${esc(s.description)}</span></div>
          <span class="skill-autocomplete-tag">@${esc(s.name)}</span>
        </div>
      `).join("");
    };
    auto?.addEventListener("click", (e) => {
      const row = e.target.closest("[data-auto-skill]");
      if (!row) return;
      input.value = input.value.replace(/@[a-z0-9_]*$/i, `@${row.dataset.autoSkill} `);
      auto.hidden = true;
      input.focus();
      $("send-message").disabled = !input.value.trim();
    });
    input?.addEventListener("input", () => {
      $("send-message").disabled = !input.value.trim();
      updateAutocomplete();
    });
    input?.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        if (input.value.trim()) $("composer-form").requestSubmit();
      }
    });
    $("composer-skill-chip")?.addEventListener("click", () => {
      if (input.disabled) return;
      input.value = (input.value ? input.value.trimEnd() + " " : "") + "@";
      input.focus();
      updateAutocomplete();
      $("send-message").disabled = !input.value.trim();
    });
    $("composer-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      auto.hidden = true;
      startSimulatedPrompt(text);
    });
    $("chat-empty")?.addEventListener("click", (e) => {
      const card = e.target.closest("[data-suggestion]");
      if (!card) return;
      startSimulatedPrompt(card.dataset.suggestion);
    });

    // Execution & HITL buttons
    $("conversation")?.addEventListener("click", (e) => {
      if (e.target.closest("[data-sim-run-plan]")) runSimulatedExecution();
    });
    $("run-plan")?.addEventListener("click", runSimulatedExecution);
    $("intervention-approve")?.addEventListener("click", () => resolveSimulatedHitl(true));
    $("operator-approve")?.addEventListener("click", () => resolveSimulatedHitl(true));
    $("intervention-deny")?.addEventListener("click", () => resolveSimulatedHitl(false));
    $("operator-deny")?.addEventListener("click", () => resolveSimulatedHitl(false));

    // Skills Studio
    document.querySelectorAll("[data-skill-tab]").forEach((b) => b.addEventListener("click", () => switchSkillTab(b.dataset.skillTab)));
    $("library-filters")?.addEventListener("click", (e) => {
      const chip = e.target.closest(".filter-chip");
      if (!chip) return;
      document.querySelectorAll(".library-filter-chips .filter-chip").forEach((c) => c.classList.remove("is-active"));
      chip.classList.add("is-active");
      SIM.domainFilter = chip.dataset.filter || "all";
      renderSkills();
      window.OmniUI.syncGooeySegmented("skill-filters");
    });
    $("skill-search")?.addEventListener("input", renderSkills);
    $("skill-list")?.addEventListener("click", (e) => {
      const useBtn = e.target.closest("[data-use-skill]");
      if (useBtn) {
        switchWorkspace("chat");
        input.value = `@${useBtn.dataset.useSkill} `;
        input.focus();
        $("send-message").disabled = false;
        return;
      }
      const editBtn = e.target.closest("[data-edit-skill]");
      if (editBtn) {
        const sk = SIM.skills.find((x) => x.name === editBtn.dataset.editSkill);
        if (sk) {
          $("skill-editor-title").textContent = sk.title;
          $("skill-markdown").value = `---\nname: ${sk.name}\ntitle: ${sk.title}\ndomain: ${sk.domain}\ndescription: ${sk.description}\n---\n\n## Steps\n1. Inspect window state\n2. Verify completion visually`;
          switchSkillTab("editor");
        }
      }
    });
    $("intel-skill-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      $("generate-intel-skill").disabled = true;
      $("intel-spinner").hidden = false;
      window.OmniUI.mountOrUpdateOrb($("intel-spinner-orb"), "intel-spinner", { state: "shaping", size: 20, cssSize: 20, theme: "light", decorative: true });
      later(() => {
        $("generate-intel-skill").disabled = false;
        $("intel-spinner").hidden = true;
        const name = ($("intel-name").value || "custom_skill").trim();
        const goal = ($("intel-goal").value || "Automated workflow").trim();
        $("preview-skill-title").textContent = goal.slice(0, 42);
        $("preview-skill-slug").textContent = `@${name}`;
        $("preview-skill-domain").textContent = $("intel-domain").value;
        window.OmniUI.setIntelResultRevealed(true, $("generate-intel-skill"));
        toast("Skill synthesized with DistortionWave reveal!");
      }, 950);
    });
    $("use-intel-in-chat")?.addEventListener("click", () => {
      const slug = $("preview-skill-slug").textContent || "@triage_unread_inbox";
      switchWorkspace("chat");
      input.value = `${slug} `;
      input.focus();
      $("send-message").disabled = false;
    });
    $("intel-open-lib")?.addEventListener("click", () => switchSkillTab("library"));

    // Settings facts
    $("add-fact-btn")?.addEventListener("click", () => {
      const val = ($("new-fact-input")?.value || "").trim();
      if (!val) return;
      SIM.facts.push(val);
      $("new-fact-input").value = "";
      renderFacts();
      toast("Learned rule added to simulated profile.");
    });
    $("profile-facts-list")?.addEventListener("click", (e) => {
      const del = e.target.closest("[data-del-fact]");
      if (!del) return;
      SIM.facts.splice(Number(del.dataset.delFact), 1);
      renderFacts();
    });

    // Top Showcase Tour Bar quick shortcuts
    $("demo-empty-hero")?.addEventListener("click", () => {
      SIM.forceOverlay = false;
      $("new-chat").click();
    });
    $("demo-overlay-only")?.addEventListener("click", () => {
      SIM.forceOverlay = !SIM.forceOverlay;
      if (SIM.forceOverlay && !SIM.summaryDetail) SIM.summaryDetail = "Running vision grounding & script check";
      renderStatusChrome();
    });
    const DEMO_STEPS = [
      { action: "Scanning active window layout...", target: "uia · Desktop Explorer" },
      { action: "Clicking search input & filtering unread...", target: "click · Search bar" },
      { action: "Extracting top 3 thread summaries...", target: "read · Inbox threads" },
      { action: "Verifying saved Markdown report...", target: "verify · D:/Research/brief.md" },
    ];
    let demoStepCursor = 0;
    $("demo-next-step")?.addEventListener("click", () => {
      SIM.forceOverlay = true;
      const item = DEMO_STEPS[demoStepCursor % DEMO_STEPS.length];
      demoStepCursor += 1;
      SIM.summaryDetail = item.action;
      SIM.currentTarget = item.target;
      const chat = SIM.chats[SIM.activeChatId];
      if (chat) chat.steps.push({ title: item.action, state: "done", detail: item.target });
      renderStatusChrome();
    });
    // Collapsible Sidebar (Ctrl+B)
    const toggleSimSidebar = () => {
      const collapsed = document.body.classList.toggle("sidebar-collapsed");
      $("toggle-sidebar")?.setAttribute("aria-expanded", String(!collapsed));
    };
    $("toggle-sidebar")?.addEventListener("click", toggleSimSidebar);
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "b") {
        e.preventDefault();
        toggleSimSidebar();
      }
    });

    // Draggable Gooey Overlay + Inline Steer
    const overlayDock = $("sim-overlay-beacon");
    let suppressOverlayClick = false;
    if (overlayDock) {
      if (typeof ResizeObserver !== "undefined" && $("sim-overlay-capsule")) {
        const ro = new ResizeObserver(() => syncSimOverlayGoo());
        ro.observe($("sim-overlay-capsule"));
      }
      let drag = null;
      overlayDock.addEventListener("dblclick", (e) => {
        if (e.target.closest("button, input")) return;
        overlayDock.style.left = "";
        overlayDock.style.top = "";
        overlayDock.style.transform = "";
        requestAnimationFrame(() => syncSimOverlayGoo());
      });
      overlayDock.addEventListener("pointerdown", (e) => {
        if (e.button !== 0 || e.target.closest(".sim-overlay-inline-controls, input, button")) return;
        const r = overlayDock.getBoundingClientRect();
        drag = { id: e.pointerId, sx: e.clientX, sy: e.clientY, ox: r.left, oy: r.top, w: r.width, h: r.height, moved: false };
      });
      window.addEventListener("pointermove", (e) => {
        if (!drag || e.pointerId !== drag.id) return;
        const dx = e.clientX - drag.sx;
        const dy = e.clientY - drag.sy;
        if (!drag.moved && Math.hypot(dx, dy) < 6) return;
        drag.moved = true;
        overlayDock.classList.add("is-dragging");
        overlayDock.style.left = `${Math.max(10, Math.min(window.innerWidth - drag.w - 10, drag.ox + dx)).toFixed(1)}px`;
        overlayDock.style.top = `${Math.max(44, Math.min(window.innerHeight - drag.h - 10, drag.oy + dy)).toFixed(1)}px`;
        overlayDock.style.transform = "none";
        syncSimOverlayGoo();
      });
      const finishDrag = (e) => {
        if (!drag || (e.pointerId !== undefined && e.pointerId !== drag.id)) return;
        if (drag.moved) {
          suppressOverlayClick = true;
          setTimeout(() => { suppressOverlayClick = false; }, 120);
        }
        overlayDock.classList.remove("is-dragging");
        drag = null;
      };
      window.addEventListener("pointerup", finishDrag);
      window.addEventListener("pointercancel", finishDrag);
    }

    $("sim-overlay-toggle")?.addEventListener("click", () => {
      if (suppressOverlayClick) { suppressOverlayClick = false; return; }
      const cap = $("sim-overlay-capsule");
      if (cap) {
        const expanded = cap.classList.toggle("is-expanded");
        $("sim-overlay-toggle")?.setAttribute("aria-expanded", String(expanded));
      }
      setTimeout(() => syncSimOverlayGoo(), 240);
      requestAnimationFrame(() => syncSimOverlayGoo());
    });
    $("sim-overlay-steer-form")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const val = ($("sim-overlay-steer-input")?.value || "").trim();
      if (!val) return;
      $("sim-overlay-steer-input").value = "";
      SIM.summaryDetail = `Steered: ${val}`;
      SIM.currentTarget = `steer · ${val.slice(0, 28)}`;
      if (SIM.chats[SIM.activeChatId]) {
        SIM.chats[SIM.activeChatId].steps.push({ title: `Operator steer: ${val}`, state: "running", detail: "Updated live instruction" });
      }
      renderAll();
      triggerSimOverlayWave();
      toast(`Applied steering guidance: "${val}"`);
    });
    $("sim-overlay-pause")?.addEventListener("click", () => {
      SIM.overlayPaused = !SIM.overlayPaused;
      $("sim-overlay-pause").innerHTML = SIM.overlayPaused
        ? '<svg viewBox="0 0 16 16"><path d="M5 4l7 4-7 4z" fill="currentColor" stroke="none" /></svg>'
        : '<svg viewBox="0 0 16 16"><path d="M5.5 4v8M10.5 4v8" /></svg>';
      renderStatusChrome();
    });
    $("demo-rich-reply")?.addEventListener("click", () => {
      clearTimers();
      SIM.forceOverlay = false;
      SIM.activeChatId = "c2";
      SIM.phase = "completed";
      SIM.summaryDetail = "Completed UI audit summary.";
      setExecutionOpen(false);
      switchWorkspace("chat");
      renderAll();
    });
    $("demo-full-run")?.addEventListener("click", () => {
      SIM.forceOverlay = false;
      switchWorkspace("chat");
      if (SIM.activeChatId !== "c1") SIM.activeChatId = "c1";
      startSimulatedPrompt("Check my unread emails and prepare a summary report");
      later(() => runSimulatedExecution(), 2300);
    });
    $("demo-settings")?.addEventListener("click", () => switchWorkspace("settings"));
  }

  document.addEventListener("DOMContentLoaded", init);
})();
