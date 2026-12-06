/* Self-hosted AI UI primitives & Libraries.dev orchestrator for OmniVLA */
(function () {
  "use strict";

  const ORB_REGISTRY = new Map();
  const GOOEY_REGISTRY = new Map();
  const AVATAR_REGISTRY = new Map();
  let heroAvatarCtrl = null;
  let heroBusy = false;
  let heroHovered = false;
  let composerBeamCtrl = null;
  let interventionBeamCtrl = null;
  let intelWaveCtrl = null;
  let lastEvidenceSrc = "";
  let revealRaf = 0;

  function prefersReducedMotion() {
    return typeof window !== "undefined" && Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
  }

  function libs() {
    return window.OmniLibraries || null;
  }

  function mapActivityToOrbState(phase, activity, stepText) {
    const p = String(phase || "").toLowerCase();
    const text = `${String(activity || "")} ${String(stepText || "")}`.toLowerCase();
    if (p === "hitl" || p === "paused") return "breathing";
    if (/\b(search|browse|look|find|fetch|query|read|inspect|scan)\b/.test(text)) return "searching";
    if (/\b(run|exec|code|shell|powershell|bash|script|debug|fix|test|compile|solve|verify)\b/.test(text)) return "solving";
    if (/\b(connect|start|launch|boot|pair|link|server|port)\b/.test(text)) return "connecting";
    if (/\b(writ|draft|compos|synthes|summar|report|format|generat)\b/.test(text)) return "composing";
    if (p === "planning" || /\b(plan|analy|think|reason|route|design)\b/.test(text)) return "weaving";
    if (p === "verifying") return "shaping";
    return "working";
  }

  function applyHeroAvatarState() {
    if (!heroAvatarCtrl) return;
    heroAvatarCtrl.update({ state: heroBusy || heroHovered ? "working" : "default" });
  }

  function initEmptyHero(hostEl, initialBusy) {
    const L = libs();
    if (!L || !hostEl) return null;
    heroBusy = Boolean(initialBusy);
    if (heroAvatarCtrl) {
      applyHeroAvatarState();
      return heroAvatarCtrl;
    }
    hostEl.dataset.omniMounted = "1";
    heroAvatarCtrl = L.mountBotAvatar(hostEl, {
      type: "mech",
      shading: "fabric",
      size: 74,
      state: heroBusy ? "working" : "default",
      theme: "light",
      interactive: true,
      ariaLabel: "OmniVLA desktop agent avatar",
    });
    const stage = hostEl.closest(".chat-empty") || hostEl;
    if (!stage.dataset.heroHoverBound) {
      stage.dataset.heroHoverBound = "1";
      hostEl.addEventListener("pointerenter", () => { heroHovered = true; applyHeroAvatarState(); });
      hostEl.addEventListener("pointerleave", () => { heroHovered = false; applyHeroAvatarState(); });
    }
    return heroAvatarCtrl;
  }

  function syncHeroState(busy) {
    heroBusy = Boolean(busy);
    applyHeroAvatarState();
  }

  function bindChatAvatarHover(containerEl) {
    if (!containerEl || containerEl.dataset.avatarHoverBound) return;
    containerEl.dataset.avatarHoverBound = "1";
    let activeKey = "";
    const setHoveredKey = (nextKey) => {
      if (activeKey === nextKey) return;
      if (activeKey && AVATAR_REGISTRY.has(activeKey)) {
        const prev = AVATAR_REGISTRY.get(activeKey);
        prev.hovered = false;
        prev.ctrl.update({ state: prev.baseState });
      }
      activeKey = nextKey;
      if (activeKey && AVATAR_REGISTRY.has(activeKey)) {
        const cur = AVATAR_REGISTRY.get(activeKey);
        cur.hovered = true;
        cur.ctrl.update({ state: "working" });
      }
    };
    containerEl.addEventListener("mouseover", (event) => {
      const msg = event.target?.closest?.(".message.is-assistant");
      const slot = msg?.querySelector?.(".message-avatar-slot[data-avatar-key]");
      setHoveredKey(slot ? slot.dataset.avatarKey || "" : "");
    });
    containerEl.addEventListener("mouseleave", () => setHoveredKey(""));
  }

  function syncChatAvatars(containerEl) {
    const L = libs();
    if (!L?.mountBotAvatar || !containerEl) return;
    bindChatAvatarHover(containerEl);

    const allSlots = Array.from(containerEl.querySelectorAll(".message-avatar-slot[data-avatar-key]"));
    const liveSlots = allSlots.slice(-10);
    const activeKeys = new Set();

    liveSlots.forEach((slot) => {
      const key = slot.dataset.avatarKey || "";
      if (!key) return;
      activeKeys.add(key);
      const baseState = slot.dataset.avatarState === "working" ? "working" : "default";
      const existing = AVATAR_REGISTRY.get(key);
      if (existing) {
        existing.baseState = baseState;
        if (existing.canvas.parentElement !== slot) {
          slot.textContent = "";
          slot.appendChild(existing.canvas);
        }
        existing.ctrl.update({ state: existing.hovered ? "working" : baseState });
        return;
      }
      slot.textContent = "";
      const ctrl = L.mountBotAvatar(slot, {
        type: "mech",
        shading: "fabric",
        size: 32,
        state: baseState,
        theme: "light",
        interactive: true,
        decorative: true,
      });
      AVATAR_REGISTRY.set(key, { ctrl, canvas: ctrl.canvas, baseState, hovered: false });
    });

    for (const [key, entry] of AVATAR_REGISTRY.entries()) {
      if (!activeKeys.has(key)) {
        entry.ctrl.destroy();
        AVATAR_REGISTRY.delete(key);
      }
    }
  }

  function mountOrUpdateOrb(slotEl, key, opts) {
    const L = libs();
    if (!L || !slotEl) return null;
    const existing = ORB_REGISTRY.get(key);
    const desired = {
      state: opts.state || "working",
      size: opts.size || 20,
      cssSize: opts.cssSize || opts.size || 20,
      theme: opts.theme || "light",
      color: opts.color,
      paused: Boolean(opts.paused),
      decorative: opts.decorative !== false,
      ariaLabel: opts.ariaLabel,
      className: opts.className,
    };

    if (existing) {
      if (existing.canvas.parentElement !== slotEl) {
        slotEl.innerHTML = "";
        slotEl.appendChild(existing.canvas);
      }
      existing.ctrl.update(desired);
      return existing.ctrl;
    }

    const ctrl = L.mountThinkingOrb(slotEl, desired);
    ORB_REGISTRY.set(key, { ctrl, canvas: ctrl.canvas });
    return ctrl;
  }

  function destroyOrb(key) {
    const existing = ORB_REGISTRY.get(key);
    if (!existing) return;
    existing.ctrl.destroy();
    ORB_REGISTRY.delete(key);
  }

  function initGooeySegmented(containerEl, key, opts) {
    const L = libs();
    if (!L?.mountGooeySegmented || !containerEl) return null;
    const existing = GOOEY_REGISTRY.get(key);
    if (existing) {
      existing.sync(Boolean(opts?.instant));
      return existing;
    }
    const ctrl = L.mountGooeySegmented(containerEl, opts || {});
    GOOEY_REGISTRY.set(key, ctrl);
    return ctrl;
  }

  function syncGooeySegmented(key, instant) {
    GOOEY_REGISTRY.get(key)?.sync(Boolean(instant));
  }

  function initComposerBeam(shellEl) {
    const L = libs();
    if (!L || !shellEl) return null;
    if (composerBeamCtrl) return composerBeamCtrl;
    composerBeamCtrl = L.mountBorderBeam(shellEl, {
      size: "md",
      colorVariant: "ocean",
      theme: "light",
      active: false,
      strength: 0.72,
      borderRadius: 16,
      glowSize: 0.9,
    });
    return composerBeamCtrl;
  }

  function setComposerBeamActive(active) {
    if (!composerBeamCtrl) {
      const el = document.getElementById("composer-beam");
      if (el) initComposerBeam(el);
    }
    composerBeamCtrl?.setActive(Boolean(active));
  }

  function initInterventionBeam(shellEl) {
    const L = libs();
    if (!L || !shellEl) return null;
    if (interventionBeamCtrl) return interventionBeamCtrl;
    interventionBeamCtrl = L.mountBorderBeam(shellEl, {
      size: "md",
      colorVariant: "sunset",
      theme: "light",
      active: false,
      strength: 0.72,
      borderRadius: 16,
      glowSize: 0.85,
    });
    return interventionBeamCtrl;
  }

  function setInterventionBeamActive(active) {
    if (!interventionBeamCtrl) {
      const el = document.getElementById("intervention-beam");
      if (el) initInterventionBeam(el);
    }
    interventionBeamCtrl?.setActive(Boolean(active));
  }

  function initIntelResultWave(rootEl, placeholderEl, cardEl) {
    const L = libs();
    if (!L?.mountDistortionWave || !rootEl || !placeholderEl || !cardEl) return null;
    if (intelWaveCtrl) return intelWaveCtrl;
    const initiallyRevealed = !cardEl.hidden;
    cardEl.hidden = false;
    placeholderEl.hidden = false;
    intelWaveCtrl = L.mountDistortionWave(rootEl, placeholderEl, cardEl, {
      type: "horizontal",
      palette: "ocean",
      revealed: initiallyRevealed,
      reducedMotion: "system",
      prewarm: false,
    });
    return intelWaveCtrl;
  }

  function setIntelResultRevealed(revealed, sourceEl) {
    const placeholder = document.getElementById("intel-preview-placeholder");
    const card = document.getElementById("intel-preview-card");
    if (intelWaveCtrl) {
      if (placeholder) placeholder.hidden = false;
      if (card) card.hidden = false;
      intelWaveCtrl.update({
        revealed: Boolean(revealed),
        source: sourceEl || document.getElementById("generate-intel-skill"),
        type: "horizontal",
        palette: "ocean",
      });
      // Guarantee target layer settles visible even if WebGL/foreignObject capture stalls
      window.setTimeout(() => {
        if (!card || !placeholder) return;
        if (revealed) {
          placeholder.style.opacity = "0";
          placeholder.style.pointerEvents = "none";
          card.style.opacity = "1";
          card.style.pointerEvents = "";
          card.removeAttribute("inert");
        } else {
          card.style.opacity = "0";
          card.style.pointerEvents = "none";
          placeholder.style.opacity = "1";
          placeholder.style.pointerEvents = "";
          placeholder.removeAttribute("inert");
        }
      }, 900);
    } else {
      if (placeholder) placeholder.hidden = Boolean(revealed);
      if (card) card.hidden = !revealed;
    }
  }

  function formatInline(raw, escapeHtml) {
    const tokens = [];
    let text = String(raw || "");
    text = text.replace(/`([^`]+)`/g, (_, code) => {
      const idx = tokens.length;
      tokens.push(`<code>${escapeHtml(code)}</code>`);
      return `\u0000TOK${idx}\u0000`;
    });
    text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => {
      const idx = tokens.length;
      const safeUrl = escapeHtml(url);
      tokens.push(
        `<a class="external-source" href="${safeUrl}" target="_blank" rel="noopener noreferrer">${escapeHtml(label)}</a>`
      );
      return `\u0000TOK${idx}\u0000`;
    });
    let escaped = escapeHtml(text)
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s).,!?:;]|$)/g, "$1<em>$2</em>");
    escaped = escaped.replace(/(https?:\/\/[^\s<]+)/g, (url) => {
      const clean = url.replace(/[.,;!?)]+$/, "");
      const trail = url.slice(clean.length);
      return `<a class="external-source" href="${clean}" target="_blank" rel="noopener noreferrer">${clean}</a>${trail}`;
    });
    return escaped.replace(/\u0000TOK(\d+)\u0000/g, (_, idx) => tokens[Number(idx)] || "");
  }

  function isTableDivider(line) {
    return /^\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?$/.test(line.trim());
  }

  function splitTableRow(line) {
    return line
      .trim()
      .replace(/^\|/, "")
      .replace(/\|$/, "")
      .split("|")
      .map((cell) => cell.trim());
  }

  function renderRichMarkdown(value, escapeHtml, inlineFn) {
    const inline = inlineFn || ((raw) => formatInline(raw, escapeHtml));
    const source = String(value || "").replace(/\r\n/g, "\n").trim();
    if (!source) return "";

    const codeBlocks = [];
    const withBlocks = source.replace(/```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```/g, (_, lang, code) => {
      const idx = codeBlocks.length;
      const cleanLang = (lang || "text").trim().toLowerCase();
      const body = code.replace(/\n$/, "");
      codeBlocks.push(
        `<div class="ai-code-block">` +
          `<div class="ai-code-head">` +
            `<span class="ai-code-lang">${escapeHtml(cleanLang)}</span>` +
            `<button type="button" class="ai-code-copy" data-copy-code="${escapeHtml(body)}">Copy</button>` +
          `</div>` +
          `<pre><code>${escapeHtml(body)}</code></pre>` +
        `</div>`
      );
      return `\n\u0000BLOCK${idx}\u0000\n`;
    });

    const lines = withBlocks.split("\n");
    const out = [];
    let i = 0;

    while (i < lines.length) {
      const line = lines[i];
      const trimmed = line.trim();
      if (!trimmed) {
        i += 1;
        continue;
      }

      const blockMatch = trimmed.match(/^\u0000BLOCK(\d+)\u0000$/);
      if (blockMatch) {
        out.push(codeBlocks[Number(blockMatch[1])] || "");
        i += 1;
        continue;
      }

      if (trimmed.includes("|") && i + 1 < lines.length && isTableDivider(lines[i + 1])) {
        const headers = splitTableRow(trimmed);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim().includes("|") && !lines[i].trim().startsWith("\u0000BLOCK")) {
          rows.push(splitTableRow(lines[i]));
          i += 1;
        }
        const thead = `<thead><tr>${headers.map((h) => `<th>${inline(h)}</th>`).join("")}</tr></thead>`;
        const tbody = rows.length
          ? `<tbody>${rows.map((r) => `<tr>${headers.map((_, ci) => `<td>${inline(r[ci] || "")}</td>`).join("")}</tr>`).join("")}</tbody>`
          : "";
        out.push(`<div class="ai-table-wrap"><table class="ai-table">${thead}${tbody}</table></div>`);
        continue;
      }

      if (trimmed.startsWith(">")) {
        const quoteLines = [];
        while (i < lines.length && lines[i].trim().startsWith(">")) {
          quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
          i += 1;
        }
        out.push(`<blockquote>${quoteLines.map((q) => inline(q)).join("<br>")}</blockquote>`);
        continue;
      }

      const heading = trimmed.match(/^(#{1,4})\s+(.+)$/);
      if (heading) {
        const tag = `h${Math.min(4, heading[1].length + 1)}`;
        out.push(`<${tag}>${inline(heading[2])}</${tag}>`);
        i += 1;
        continue;
      }

      if (/^[-*]\s+/.test(trimmed)) {
        const items = [];
        while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
          items.push(`<li>${inline(lines[i].trim().replace(/^[-*]\s+/, ""))}</li>`);
          i += 1;
        }
        out.push(`<ul>${items.join("")}</ul>`);
        continue;
      }

      if (/^\d+\.\s+/.test(trimmed)) {
        const items = [];
        while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
          items.push(`<li>${inline(lines[i].trim().replace(/^\d+\.\s+/, ""))}</li>`);
          i += 1;
        }
        out.push(`<ol>${items.join("")}</ol>`);
        continue;
      }

      const para = [];
      while (i < lines.length) {
        const t = lines[i].trim();
        if (
          !t ||
          /^\u0000BLOCK\d+\u0000$/.test(t) ||
          /^#{1,4}\s+/.test(t) ||
          /^[-*]\s+/.test(t) ||
          /^\d+\.\s+/.test(t) ||
          t.startsWith(">") ||
          (t.includes("|") && i + 1 < lines.length && isTableDivider(lines[i + 1]))
        ) {
          break;
        }
        para.push(inline(t));
        i += 1;
      }
      if (para.length) out.push(`<p>${para.join("<br>")}</p>`);
    }

    return out.join("");
  }

  function revealEvidenceFrame(imgEl, canvasEl, newSrc, stampEl) {
    if (!imgEl || !newSrc) return;
    const changed = newSrc !== lastEvidenceSrc;
    lastEvidenceSrc = newSrc;
    if (imgEl.src !== newSrc) imgEl.src = newSrc;
    if (stampEl && changed) {
      stampEl.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    }
    if (!changed || !canvasEl || prefersReducedMotion()) {
      if (canvasEl) canvasEl.hidden = true;
      return;
    }

    if (revealRaf) cancelAnimationFrame(revealRaf);
    const rect = imgEl.getBoundingClientRect();
    const w = Math.max(160, Math.round(rect.width || 300));
    const h = Math.max(100, Math.round(rect.height || 170));
    canvasEl.width = w;
    canvasEl.height = h;
    canvasEl.hidden = false;
    const ctx = canvasEl.getContext("2d");
    if (!ctx) {
      canvasEl.hidden = true;
      return;
    }

    const cell = 12;
    const cols = Math.ceil(w / cell);
    const rows = Math.ceil(h / cell);
    const start = performance.now();
    const duration = 300;

    const step = (now) => {
      const t = Math.min(1, (now - start) / duration);
      ctx.clearRect(0, 0, w, h);
      for (let r = 0; r < rows; r += 1) {
        for (let c = 0; c < cols; c += 1) {
          const threshold = ((c / Math.max(1, cols)) * 0.55 + (r / Math.max(1, rows)) * 0.25 + (((c * 31 + r * 17) % 11) / 11) * 0.2);
          if (t < threshold + 0.18) {
            const alpha = Math.max(0, Math.min(0.42, (threshold + 0.18 - t) * 1.4));
            const lum = 235 - ((c * 13 + r * 29) % 24);
            ctx.fillStyle = `rgba(${lum}, ${lum}, ${lum - 3}, ${alpha.toFixed(3)})`;
            ctx.fillRect(c * cell, r * cell, cell - 1, cell - 1);
          }
        }
      }
      if (t < 1) {
        revealRaf = requestAnimationFrame(step);
      } else {
        revealRaf = 0;
        canvasEl.hidden = true;
        ctx.clearRect(0, 0, w, h);
      }
    };
    revealRaf = requestAnimationFrame(step);
  }

  function attachCopyDelegation(rootEl) {
    if (!rootEl || rootEl.dataset.copyBound) return;
    rootEl.dataset.copyBound = "1";
    rootEl.addEventListener("click", async (event) => {
      const btn = event.target.closest("[data-copy-code], [data-copy-message]");
      if (!btn) return;
      const text = btn.hasAttribute("data-copy-code")
        ? btn.getAttribute("data-copy-code") || ""
        : btn.getAttribute("data-copy-text") || btn.closest(".message")?.querySelector(".message-body")?.textContent || "";
      if (!text) return;
      try {
        await navigator.clipboard.writeText(text);
        const orig = btn.textContent;
        btn.textContent = "Copied";
        btn.classList.add("is-copied");
        window.setTimeout(() => {
          btn.textContent = orig;
          btn.classList.remove("is-copied");
        }, 1600);
      } catch (_) {}
    });
  }

  function renderContextTrayHtml(opts) {
    const {
      extraClass = "",
      summaryText,
      count = null,
      badgeLabel = "",
      tone = "neutral",
      iconId = "i-spark",
      items = [],
      summaryLead = "",
      note = "",
      escapeHtml = (v) => String(v || ""),
    } = opts || {};
    if (!items.length && !summaryLead) return "";
    const rowsHtml = items.map((item) => {
      const obj = typeof item === "string" ? { label: item } : (item || {});
      const label = obj.label || "";
      const source = obj.source || "";
      const status = obj.status || "";
      const statusTone = obj.ok === true ? "ok" : obj.ok === false ? "fail" : (obj.statusTone || "");
      return (
        `<li class="plan-context-item${statusTone ? ` is-${escapeHtml(statusTone)}` : ""}">` +
          `<div class="plan-context-item-main">` +
            `<span class="plan-context-item-label">${escapeHtml(label)}</span>` +
            `${status ? `<span class="plan-context-item-status" data-tone="${escapeHtml(statusTone || "neutral")}">${escapeHtml(status)}</span>` : ""}` +
          `</div>` +
          `${source ? `<small class="plan-context-item-source">${escapeHtml(source)}</small>` : ""}` +
        `</li>`
      );
    }).join("");
    const safeCount = count !== null && count !== undefined && Number.isFinite(Number(count)) ? ` (${Number(count)})` : "";
    const cls = ["plan-context", extraClass].filter(Boolean).join(" ");
    return (
      `<details class="${escapeHtml(cls)}" data-context-tone="${escapeHtml(tone)}">` +
        `<summary class="plan-context-trigger">` +
          `<span class="plan-context-trigger-left">` +
            `<span class="plan-context-icon" aria-hidden="true"><svg><use href="#${escapeHtml(iconId)}" /></svg></span>` +
            `<span class="plan-context-title">${escapeHtml(summaryText)}${safeCount}</span>` +
          `</span>` +
          `<span class="plan-context-trigger-right">` +
            `${badgeLabel ? `<span class="plan-context-badge" data-tone="${escapeHtml(tone)}">${escapeHtml(badgeLabel)}</span>` : ""}` +
            `<svg class="plan-context-chevron" viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4" /></svg>` +
          `</span>` +
        `</summary>` +
        `<div class="plan-context-body">` +
          `${summaryLead ? `<p class="plan-context-lead">${escapeHtml(summaryLead)}</p>` : ""}` +
          `${items.length ? `<ul class="plan-context-list">${rowsHtml}</ul>` : ""}` +
          `${note ? `<p class="plan-context-note">${escapeHtml(note)}</p>` : ""}` +
        `</div>` +
      `</details>`
    );
  }

  function renderPlanCardHtml(opts) {
    const {
      title = "Proposed Action Plan",
      steps = [],
      expectedOutput = "",
      successCriteria = [],
      prescribedSteps = null,
      contextHtml = "",
      executeAttrHtml = "",
      executeLabel = "Execute Plan",
      footerNote = "Supervised · pauses before sensitive actions",
      escapeHtml = (v) => String(v || ""),
      inlineFormatter = (v) => formatInline(v, escapeHtml),
    } = opts || {};

    const stepsHtml = steps.map((step, idx) => (
      `<li class="plan-card-step-item">` +
        `<span class="plan-card-step-num">${idx + 1}</span>` +
        `<span class="plan-card-step-text">${inlineFormatter(step)}</span>` +
      `</li>`
    )).join("");

    const outputHtml = expectedOutput ? (
      `<div class="plan-card-output">` +
        `<span class="plan-card-kicker">Expected Output</span>` +
        `<p class="plan-card-output-copy">${escapeHtml(expectedOutput)}</p>` +
      `</div>`
    ) : "";

    const criteriaHtml = Array.isArray(successCriteria) && successCriteria.length ? (
      `<div class="plan-card-criteria">` +
        `<span class="plan-card-kicker">Success Criteria</span>` +
        `<ul>${successCriteria.map((criterion) => `<li>${escapeHtml(criterion)}</li>`).join("")}</ul>` +
      `</div>`
    ) : "";

    const stepWord = `${steps.length} step${steps.length === 1 ? "" : "s"}`;
    const budgetHtml = prescribedSteps
      ? `<span class="plan-card-budget">Planner budget: ${Number(prescribedSteps)} steps</span>`
      : `<span class="plan-card-budget">${escapeHtml(stepWord)}</span>`;

    return (
      `<div class="message-plan-card">` +
        `<div class="plan-card-header">` +
          `<div class="plan-card-title-group">` +
            `<span class="plan-card-icon"><svg><use href="#i-terminal" /></svg></span>` +
            `<div class="plan-card-title-meta"><strong>${escapeHtml(title)}</strong><small>${escapeHtml(stepWord)}</small></div>` +
          `</div>` +
          `${budgetHtml}` +
        `</div>` +
        `<div class="plan-card-body">` +
          `<ol class="plan-card-steps">${stepsHtml}</ol>` +
          `${(outputHtml || criteriaHtml) ? `<div class="plan-card-sections">${outputHtml}${criteriaHtml}</div>` : ""}` +
          `${contextHtml || ""}` +
        `</div>` +
        `<div class="plan-card-footer">` +
          `<span class="plan-card-hint">${escapeHtml(footerNote)}</span>` +
          `<button class="plan-card-execute" ${executeAttrHtml} type="button">` +
            `<svg><use href="#i-play" /></svg>` +
            `<span>${escapeHtml(executeLabel)}</span>` +
          `</button>` +
        `</div>` +
      `</div>`
    );
  }

  window.OmniUI = {
    mapActivityToOrbState,
    initEmptyHero,
    syncHeroState,
    syncChatAvatars,
    mountOrUpdateOrb,
    destroyOrb,
    initGooeySegmented,
    syncGooeySegmented,
    initComposerBeam,
    setComposerBeamActive,
    initInterventionBeam,
    setInterventionBeamActive,
    initIntelResultWave,
    setIntelResultRevealed,
    renderRichMarkdown,
    renderContextTrayHtml,
    renderPlanCardHtml,
    revealEvidenceFrame,
    attachCopyDelegation,
  };
})();
