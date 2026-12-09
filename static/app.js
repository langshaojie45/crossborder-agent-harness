/* Minimalist 2-Zone Workbench JS (Relative API paths for /crossborder/) */

const state = {
  presets: [],
  activePresetId: "",
  skills: [],
  activeSkillName: "",
  routingData: null,
  currentRun: null,
  isRunning: false,
  timerHandle: null,
  runStartTs: 0,
};

const STAGE_LABELS = {
  ingest_model: "Stage 1 · 语料预处理模型",
  insight_model: "Stage 2 · 竞品洞察与归因（强模型）",
  draft_model: "Stage 3 · 本土化初稿生成（快模型）",
  repair_model: "Stage 4b · 合规拦截自动重写（强模型）",
  fallback_model: "容灾兜底模型",
};

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function linkifyRefs(text) {
  return esc(text).replace(/\[(R\d+)\]/g, (_, rid) => {
    return `<button type="button" class="ref-btn" data-rid="${rid}" title="查看原始评论 ${rid}">[${rid}]</button>`;
  });
}

function highlightViolations(rawText, violations) {
  let html = esc(rawText || "");
  const phrases = Array.from(
    new Set((violations || []).map((v) => String(v.match || "").trim()).filter((p) => p.length >= 2))
  ).sort((a, b) => b.length - a.length);
  for (const p of phrases) {
    const escapedP = esc(p).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    html = html.replace(new RegExp(`(${escapedP})`, "gi"), '<span class="hl-bad">$1</span>');
  }
  return html;
}

async function apiJson(url, opts = {}) {
  const resp = await fetch(url, opts);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}: ${await resp.text()}`);
  return resp.json();
}

/* ---------------- Navigation ---------------- */
function switchView(view) {
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${view}`));
  if (view === "skills") loadSkills();
  if (view === "routing") loadRouting();
}

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

function switchTab(tab) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
}

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

document.querySelectorAll(".step-item").forEach((item) => {
  item.addEventListener("click", () => {
    if (item.dataset.targetTab) switchTab(item.dataset.targetTab);
  });
});

/* ---------------- Slim Stepper ---------------- */
function resetStepper() {
  document.querySelectorAll(".step-item").forEach((el) => {
    el.classList.remove("running", "done", "intercept", "repaired", "error");
    const dot = el.querySelector(".step-dot");
    const idxMap = { ingest: "1", insight: "2", draft: "3", validate: "4", hitl: "5" };
    if (dot) dot.textContent = idxMap[el.dataset.stage] || "";
  });
  document.getElementById("step4Label").textContent = "合规拦截自愈";
}

function setStepState(stage, cls, dotChar = null, labelText = null) {
  const el = document.querySelector(`.step-item[data-stage="${stage}"]`);
  if (!el) return;
  el.classList.remove("running", "done", "intercept", "repaired", "error");
  if (cls) el.classList.add(cls);
  const dot = el.querySelector(".step-dot");
  if (dot && dotChar) dot.textContent = dotChar;
  if (labelText && stage === "validate") {
    document.getElementById("step4Label").textContent = labelText;
  }
}

function applyEventToStepper(ev) {
  if (ev.type === "stage_start") {
    const target = ev.stage === "repair" ? "validate" : ev.stage;
    setStepState(target, "running", null, ev.stage === "repair" ? "自动重写中" : null);
  } else if (ev.type === "stage_done") {
    if (ev.stage === "validate") {
      setStepState("validate", "done", "✓", "合规一次通过");
    } else {
      setStepState(ev.stage, "done", "✓");
    }
  } else if (ev.type === "harness_intercept") {
    const cnt = (ev.violations || []).length;
    setStepState("validate", "intercept", "!", `拦截 ${cnt} 项→重写中`);
  } else if (ev.type === "harness_repaired") {
    const cnt = (state.currentRun?.compliance_audit?.initial_violations || []).length;
    setStepState("validate", "repaired", "✓", cnt ? `拦截 ${cnt} 项→已修复` : "拦截→已修复");
  } else if (ev.type === "awaiting_approval") {
    const approved = ev.run && ev.run.status === "approved";
    setStepState("hitl", approved ? "done" : "running", approved ? "✓" : "5");
  } else if (ev.type === "error") {
    document.querySelectorAll(".step-item.running").forEach((n) => setStepState(n.dataset.stage, "error", "×"));
  }
}

function syncStepperFromRun(run) {
  resetStepper();
  (run.trace_events || []).forEach(applyEventToStepper);
  const audit = run.compliance_audit || {};
  if (audit.repaired) {
    const cnt = (audit.initial_violations || []).length;
    setStepState("validate", "repaired", "✓", `拦截 ${cnt} 项→已修复`);
  }
  const approved = run.status === "approved";
  setStepState("hitl", approved ? "done" : "running", approved ? "✓" : "5");
}

function startTimer() {
  stopTimer();
  state.runStartTs = performance.now();
  const el = document.getElementById("runStateLabel");
  state.timerHandle = setInterval(() => {
    el.textContent = `运行中 ${((performance.now() - state.runStartTs) / 1000).toFixed(1)}s`;
  }, 100);
}

function stopTimer() {
  if (state.timerHandle) {
    clearInterval(state.timerHandle);
    state.timerHandle = null;
  }
}

/* ---------------- Presets & Custom Modal ---------------- */
function applyPreset(preset) {
  state.activePresetId = preset.id;
  document.querySelectorAll(".preset-item").forEach((b) => b.classList.toggle("active", b.dataset.id === preset.id));
  document.getElementById("productName").value = preset.product_name;
  document.getElementById("marketSelect").value = preset.market;
  document.getElementById("platformInput").value = preset.platform;
  document.getElementById("sellingPoints").value = preset.selling_points;
  document.getElementById("reviewsText").value = preset.reviews_text;
  document.getElementById("referenceUrl").value = preset.reference_url || "";
}

async function loadPresets() {
  const data = await apiJson("api/presets");
  state.presets = data.presets || [];
  const row = document.getElementById("presetRow");
  row.innerHTML = state.presets
    .map((p) => {
      const shortTitle = p.label.includes("·") ? p.label.split("·")[1].trim() : p.label;
      return `
        <button type="button" class="preset-item" data-id="${esc(p.id)}">
          <span class="preset-code">${esc(p.market)}</span>
          <div style="min-width:0;">
            <div class="preset-name">${esc(shortTitle)}</div>
            <div class="preset-sub">${esc(p.platform)}</div>
          </div>
        </button>`;
    })
    .join("");
  row.querySelectorAll(".preset-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      const found = state.presets.find((x) => x.id === btn.dataset.id);
      if (found) applyPreset(found);
    });
  });
  if (state.presets.length > 0) applyPreset(state.presets[0]);
}

const customModal = document.getElementById("customModal");
document.getElementById("openCustomBtn").addEventListener("click", () => customModal.showModal());
document.getElementById("closeCustomBtn").addEventListener("click", () => customModal.close());
document.getElementById("saveCustomOnlyBtn").addEventListener("click", () => {
  customModal.close();
  document.getElementById("runStateLabel").textContent = "已更新自定义资料，点击上方启动";
});
document.getElementById("customForm").addEventListener("submit", (e) => {
  e.preventDefault();
  customModal.close();
  startPipeline();
});

/* ---------------- Trace Logs (Tab 4) ---------------- */
function resetLogs() {
  document.getElementById("traceList").innerHTML = "";
}

function upsertTraceRow(ev) {
  const list = document.getElementById("traceList");
  const key = ev.type === "harness_intercept" ? "intercept" : ev.type === "harness_repaired" ? `repaired-${ev.round}` : ev.stage;
  let row = list.querySelector(`[data-trace-key="${key}"]`);
  if (!row) {
    row = document.createElement("div");
    row.dataset.traceKey = key;
    list.appendChild(row);
  }

  if (ev.type === "stage_start") {
    row.className = "trace-row";
    row.innerHTML = `
      <div class="trace-row-top"><span>${esc(ev.label)}</span><span class="trace-model">${esc(ev.model)}</span></div>
      <div class="trace-meta">执行中...</div>`;
  } else if (ev.type === "stage_done") {
    row.className = "trace-row";
    const tok = ev.total_tokens ? `${ev.total_tokens} tok` : "0 tok";
    const cost = ev.cost_rmb ? `¥${Number(ev.cost_rmb).toFixed(4)}` : "¥0.0000";
    row.innerHTML = `
      <div class="trace-row-top"><span>${esc(ev.label)}</span><span class="trace-model">${esc(ev.model)}${ev.fallback_used ? " [容灾]" : ""}</span></div>
      <div class="trace-meta">${ev.latency_ms} ms · ${tok} · ${cost}</div>
      <div class="trace-desc">${esc(ev.summary)}</div>`;
  } else if (ev.type === "harness_intercept") {
    row.className = "trace-row intercept";
    const items = (ev.violations || [])
      .map((v) => `<li><strong>[${esc(v.field)}]</strong> 命中 <code>${esc(v.match)}</code> — ${esc(v.detail)}</li>`)
      .join("");
    row.innerHTML = `
      <div class="trace-row-top"><span>${esc(ev.label)}</span><span class="trace-model">${esc(ev.model)}</span></div>
      <div class="trace-desc">${esc(ev.summary)}</div>
      <ul class="violation-list">${items}</ul>`;
  } else if (ev.type === "harness_repaired") {
    row.className = "trace-row repaired";
    const cost = ev.cost_rmb ? `¥${Number(ev.cost_rmb).toFixed(4)}` : "¥0.0000";
    row.innerHTML = `
      <div class="trace-row-top"><span>${esc(ev.label)}</span><span class="trace-model">${esc(ev.model)}</span></div>
      <div class="trace-meta">${ev.latency_ms} ms · ${ev.total_tokens || 0} tok · ${cost}</div>
      <div class="trace-desc">${esc(ev.summary)}</div>`;
  } else if (ev.type === "error") {
    row.className = "trace-row intercept";
    row.innerHTML = `<div class="trace-row-top"><span>执行报错</span></div><div class="trace-desc">${esc(ev.message)}</div>`;
  }
}

/* ---------------- Render Deliverables ---------------- */
function renderRunOutputs(run) {
  state.currentRun = run;
  const insight = run.insight || {};
  const listing = run.listing || {};
  const audit = run.compliance_audit || {};
  const telemetry = run.telemetry || {};
  const isApproved = run.status === "approved";

  // Canvas Header
  document.getElementById("canvasProductTitle").textContent = run.product_name;
  document.getElementById("canvasMeta").textContent =
    `${run.market} · ${run.platform} · ${isApproved ? "已审核放行" : "待人工审核"} · 耗时 ${(Number(telemetry.total_latency_ms || 0) / 1000).toFixed(1)}s`;

  const actions = document.getElementById("canvasActions");
  actions.classList.remove("hidden");
  document.getElementById("btnExportHtml").href = `api/runs/${encodeURIComponent(run.run_id)}/export/report.html`;
  document.getElementById("btnExportCsv").href = `api/runs/${encodeURIComponent(run.run_id)}/export/listing.csv`;
  document.getElementById("approveBtn").classList.toggle("hidden", isApproved);
  document.getElementById("approvedPill").classList.toggle("hidden", !isApproved);

  // Tab 1: Unified Insight
  document.getElementById("insightEmpty").classList.add("hidden");
  const insightBox = document.getElementById("insightContent");
  insightBox.classList.remove("hidden");
  const sb = insight.sentiment_breakdown || {};
  const pos = Number(sb.positive_pct || 55);
  const neu = Number(sb.neutral_pct || 15);
  const neg = Number(sb.negative_pct || 30);

  const painRows = (insight.pain_points || [])
    .map((pp) => {
      const pct = Math.min(Math.max(Number(pp.share_pct) || 10, 4), 100);
      return `
        <div class="pain-row">
          <div class="pain-row-top">
            <div><span class="pain-name">${esc(pp.category)}</span><span class="pain-sev">严重度 ${esc(pp.severity || "中")}</span></div>
            <div class="pain-bar-track"><div class="pain-bar-fill" style="width:${pct}%"></div></div>
            <div class="pain-pct">${pct}%</div>
          </div>
          <div class="pain-summary">${linkifyRefs(pp.summary)}</div>
          <div class="pain-fix">应对建议：${esc(pp.actionable_fix)}</div>
        </div>`;
    })
    .join("");

  const winHtml = (insight.winning_angles || [])
    .map((w) => `<li><strong>${esc(w.angle)}：</strong>${linkifyRefs(w.why_it_works)}</li>`)
    .join("");

  insightBox.innerHTML = `
    <div class="metric-strip">
      <div class="metric-cell"><div class="metric-k">溯源评论</div><div class="metric-v">${(run.reviews || []).length} 条</div></div>
      <div class="metric-cell"><div class="metric-k">合规状态</div><div class="metric-v">${audit.final_passed ? "100% 通过" : "待复核"}</div></div>
      <div class="metric-cell"><div class="metric-k">Token 消耗</div><div class="metric-v">${Number(telemetry.total_tokens || 0).toLocaleString()}</div></div>
      <div class="metric-cell"><div class="metric-k">估算成本</div><div class="metric-v">¥${Number(telemetry.total_cost_rmb || 0).toFixed(4)}</div></div>
    </div>

    <div class="sent-wrap">
      <div class="sent-head">
        <span>海外买家情感分布</span>
        <span>正向 ${pos}% · 中性 ${neu}% · 差评 ${neg}%</span>
      </div>
      <div class="sent-bar">
        <div class="sent-pos" style="width:${pos}%"></div>
        <div class="sent-neu" style="width:${neu}%"></div>
        <div class="sent-neg" style="width:${neg}%"></div>
      </div>
    </div>

    <div class="exec-quote">${linkifyRefs(insight.executive_summary || "")}</div>

    <h3 class="section-title">核心痛点与改进建议（点击 [R#] 可溯源原文）</h3>
    <div class="pain-list">${painRows}</div>

    <div class="angle-box">
      <h3 class="section-title">差异化主打卖点</h3>
      <div class="muted">${esc(insight.buyer_persona || "")}</div>
      <ul class="angle-list">${winHtml}</ul>
    </div>
  `;

  // Tab 2: Storefront & Diff
  document.getElementById("listingEmpty").classList.add("hidden");
  const listingBox = document.getElementById("listingContent");
  listingBox.classList.remove("hidden");

  let diffHtml = "";
  if ((audit.initial_violations || []).length > 0) {
    diffHtml = `
      <div class="diff-strip">
        <div class="diff-col">
          <div class="diff-label bad">初稿标题 · 已被 Harness 拦下（命中 ${audit.initial_violations.length} 项违规）</div>
          <div>${highlightViolations(audit.before_title, audit.initial_violations)}</div>
        </div>
        <div class="diff-col">
          <div class="diff-label good">终稿标题 · 1 轮自动重写复检通过</div>
          <div style="font-weight:600;">${esc(listing.title)}</div>
        </div>
      </div>`;
  } else {
    diffHtml = `<div class="diff-strip clean">✓ 初稿一次性通过全部违禁词、字数与结构校验。</div>`;
  }

  const bullets = listing.bullets || [];
  const bulletsZh = listing.bullets_zh || [];
  const kwChips = String(listing.backend_keywords || "")
    .split(/[,，\n]+/)
    .map((k) => k.trim())
    .filter(Boolean)
    .slice(0, 14)
    .map((k) => `<span class="kw-chip">${esc(k)}</span>`)
    .join("");

  const sfBullets = bullets
    .map(
      (b, idx) => `
      <li>
        <div>${esc(b)}</div>
        ${bulletsZh[idx] ? `<div class="sf-bzh">中文回译：${esc(bulletsZh[idx])}</div>` : ""}
      </li>`
    )
    .join("");

  const bulletInputs = bullets
    .map(
      (b, idx) => `
      <div class="edit-block">
        <div class="edit-block-head"><strong>Bullet #${idx + 1}</strong><button type="button" class="copy-btn" data-copy-idx="${idx}">复制</button></div>
        <textarea class="edit-bullet" data-idx="${idx}" rows="2">${esc(b)}</textarea>
      </div>`
    )
    .join("");

  const aplusHtml = (listing.aplus_modules || [])
    .map((m) => `<li><strong>${esc(m.module_title)}：</strong>${esc(m.copy)} <span class="muted">（${esc(m.visual_brief)}）</span></li>`)
    .join("");

  listingBox.innerHTML = `
    ${diffHtml}
    <div class="sf-header">
      <span class="muted">${esc(run.market)} · ${esc(run.platform)} 上架详情预览</span>
      <button type="button" class="btn ghost small" id="toggleEditListingBtn">编辑文案</button>
    </div>

    <div id="listingEditorWrap" class="hidden editor-panel">
      <div class="edit-block">
        <div class="edit-block-head"><strong>商品标题</strong><button type="button" class="copy-btn" id="copyTitleBtn">复制标题</button></div>
        <textarea id="editTitleInput" rows="2">${esc(listing.title || "")}</textarea>
      </div>
      ${bulletInputs}
      <div class="edit-block" style="margin-bottom:0;">
        <div class="edit-block-head"><strong>后台检索词</strong></div>
        <textarea id="editKeywordsInput" rows="2">${esc(listing.backend_keywords || "")}</textarea>
      </div>
    </div>

    <div class="sf-title">${esc(listing.title || "")}</div>
    <div class="sf-zh">中文回译：${esc(listing.title_zh || "")}</div>
    <ol class="sf-bullets">${sfBullets}</ol>

    <div class="kw-row">
      <span class="muted" style="font-weight:600;">SEO 关键词：</span>
      ${kwChips}
    </div>

    <div>
      <h3 class="section-title">A+ 视觉模块建议</h3>
      <ul class="angle-list">${aplusHtml}</ul>
    </div>
  `;

  listingBox.querySelector("#toggleEditListingBtn")?.addEventListener("click", () => {
    document.getElementById("listingEditorWrap").classList.toggle("hidden");
  });
  listingBox.querySelector("#copyTitleBtn")?.addEventListener("click", () => {
    navigator.clipboard?.writeText(document.getElementById("editTitleInput").value);
  });
  listingBox.querySelectorAll("[data-copy-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const el = listingBox.querySelector(`.edit-bullet[data-idx="${btn.dataset.copyIdx}"]`);
      if (el) navigator.clipboard?.writeText(el.value);
    });
  });

  // Tab 3: TikTok Script
  document.getElementById("socialEmpty").classList.add("hidden");
  const socialBox = document.getElementById("socialContent");
  socialBox.classList.remove("hidden");
  const tk = listing.tiktok_script || {};
  const sbCols = (tk.storyboard || [])
    .map(
      (s) => `
      <div class="sb-col">
        <div class="sb-time">${esc(s.time)}</div>
        <span class="sb-label">画面</span>
        <div class="sb-text">${esc(s.visual)}</div>
        <span class="sb-label">口播</span>
        <div class="sb-text" style="margin-bottom:0;">${esc(s.voiceover)}</div>
      </div>`
    )
    .join("");
  const tags = (tk.hashtags || []).map((t) => `<span class="kw-chip">${esc(t)}</span>`).join(" ");

  socialBox.innerHTML = `
    <div class="exec-quote"><strong>前 3 秒黄金 Hook：</strong>${esc(tk.hook_3s || "")}</div>
    <div class="storyboard-grid">${sbCols}</div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;">${tags}</div>
  `;
}

// Delegated [R#] click handler
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".ref-btn");
  if (!btn || !state.currentRun) return;
  const rid = btn.dataset.rid;
  const rev = (state.currentRun.reviews || []).find((r) => r.id === rid);
  document.getElementById("evidenceTitle").textContent = `原始买家评论 [${rid}]`;
  document.getElementById("evidenceBody").textContent = rev ? rev.text : "未找到对应编号。";
  document.getElementById("evidenceDialog").showModal();
});
document.getElementById("closeEvidenceBtn").addEventListener("click", () => {
  document.getElementById("evidenceDialog").close();
});

/* ---------------- Pipeline Runner ---------------- */
async function startPipeline() {
  if (state.isRunning) return;
  state.isRunning = true;
  const runBtn = document.getElementById("runBtn");
  const stateLabel = document.getElementById("runStateLabel");
  runBtn.disabled = true;
  runBtn.textContent = "流水线运行中...";
  document.getElementById("canvasActions").classList.add("hidden");
  resetStepper();
  resetLogs();
  startTimer();

  const body = {
    product_name: document.getElementById("productName").value.trim(),
    market: document.getElementById("marketSelect").value,
    platform: document.getElementById("platformInput").value.trim(),
    selling_points: document.getElementById("sellingPoints").value.trim(),
    reviews_text: document.getElementById("reviewsText").value.trim(),
    reference_url: document.getElementById("referenceUrl").value.trim(),
    stress_test_compliance: document.getElementById("stressTestToggle").checked,
  };

  try {
    const resp = await fetch("api/runs/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`);

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop() || "";

      for (const chunk of parts) {
        const line = chunk.split("\n").find((l) => l.startsWith("data: "));
        if (!line) continue;
        const ev = JSON.parse(line.slice(6));
        applyEventToStepper(ev);
        if (ev.type === "awaiting_approval") {
          stopTimer();
          renderRunOutputs(ev.run);
          syncStepperFromRun(ev.run);
          stateLabel.textContent = `完成 · 耗时 ${(ev.run.telemetry.total_latency_ms / 1000).toFixed(1)}s`;
          refreshRecentRuns(ev.run.run_id);
        } else {
          upsertTraceRow(ev);
          if (ev.type === "error") {
            stopTimer();
            stateLabel.textContent = `报错: ${ev.message}`;
          }
        }
      }
    }
  } catch (err) {
    stopTimer();
    upsertTraceRow({ type: "error", message: err.message });
    stateLabel.textContent = `失败: ${err.message}`;
  } finally {
    stopTimer();
    state.isRunning = false;
    runBtn.disabled = false;
    runBtn.textContent = "启动 AI 流水线";
  }
}

document.getElementById("runBtn").addEventListener("click", startPipeline);

/* ---------------- HitL Approval ---------------- */
document.getElementById("approveBtn").addEventListener("click", async () => {
  if (!state.currentRun) return;
  const runId = state.currentRun.run_id;
  const titleEl = document.getElementById("editTitleInput");
  const kwEl = document.getElementById("editKeywordsInput");
  const bullets = Array.from(document.querySelectorAll(".edit-bullet")).map((el) => el.value);

  const res = await apiJson(`api/runs/${encodeURIComponent(runId)}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: titleEl ? titleEl.value : undefined,
      bullets: bullets.length ? bullets : undefined,
      backend_keywords: kwEl ? kwEl.value : undefined,
      approval_note: "业务审核放行",
    }),
  });
  if (res.run) {
    renderRunOutputs(res.run);
    syncStepperFromRun(res.run);
    refreshRecentRuns(res.run.run_id);
  }
});

/* ---------------- Recent Runs Sidebar ---------------- */
async function refreshRecentRuns(activeRunId = null) {
  try {
    const data = await apiJson("api/runs");
    const runs = (data.runs || []).slice(0, 4);
    const box = document.getElementById("recentRunsList");
    if (runs.length === 0) {
      box.innerHTML = `<div class="side-empty">暂无历史记录</div>`;
      return null;
    }
    const targetId = activeRunId || (state.currentRun && state.currentRun.run_id) || runs[0].run_id;
    box.innerHTML = runs
      .map((r) => {
        const shortName = r.product_name.length > 22 ? r.product_name.slice(0, 22) + "…" : r.product_name;
        return `
          <button type="button" class="recent-item ${r.run_id === targetId ? "active" : ""}" data-run-id="${esc(r.run_id)}">
            <span class="recent-left">
              <span class="recent-dot ${r.status === "approved" ? "approved" : ""}"></span>
              <span class="recent-title">${esc(shortName)}</span>
            </span>
            <span class="recent-cost">¥${Number(r.total_cost_rmb || 0).toFixed(3)}</span>
          </button>`;
      })
      .join("");
    box.querySelectorAll(".recent-item").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const detail = await apiJson(`api/runs/${encodeURIComponent(btn.dataset.runId)}`);
        if (detail.run) {
          loadRunIntoView(detail.run);
          refreshRecentRuns(detail.run.run_id);
        }
      });
    });
    return runs;
  } catch (e) {
    return null;
  }
}

function loadRunIntoView(run) {
  renderRunOutputs(run);
  syncStepperFromRun(run);
  const list = document.getElementById("traceList");
  list.innerHTML = "";
  (run.trace_events || []).forEach(upsertTraceRow);
}

/* ---------------- Skills & Routing ---------------- */
async function loadSkills() {
  const data = await apiJson("api/skills");
  state.skills = data.skills || [];
  const nav = document.getElementById("skillList");
  nav.innerHTML = state.skills
    .map(
      (s) => `
      <button type="button" class="skill-item" data-name="${esc(s.name)}">
        <strong>${esc(s.title)}</strong>
        <span>${esc(s.name)} · ${esc(s.stage)}</span>
      </button>`
    )
    .join("");
  nav.querySelectorAll(".skill-item").forEach((btn) => {
    btn.addEventListener("click", () => selectSkill(btn.dataset.name));
  });
  const target = state.activeSkillName || (state.skills[0] && state.skills[0].name);
  if (target) selectSkill(target);
}

function selectSkill(name) {
  const s = state.skills.find((x) => x.name === name);
  if (!s) return;
  state.activeSkillName = s.name;
  document.querySelectorAll(".skill-item").forEach((b) => b.classList.toggle("active", b.dataset.name === s.name));
  document.getElementById("activeSkillTitle").textContent = `${s.title} (${s.name})`;
  document.getElementById("activeSkillDesc").textContent = s.description;
  document.getElementById("skillEditor").value = s.content;
  document.getElementById("skillSaveMsg").textContent = "";
}

document.getElementById("saveSkillBtn").addEventListener("click", async () => {
  if (!state.activeSkillName) return;
  const content = document.getElementById("skillEditor").value;
  await apiJson(`api/skills/${encodeURIComponent(state.activeSkillName)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
  });
  const s = state.skills.find((x) => x.name === state.activeSkillName);
  if (s) s.content = content;
  document.getElementById("skillSaveMsg").textContent = "已保存，下一次运行立即生效。";
});

document.getElementById("resetSkillBtn").addEventListener("click", async () => {
  if (!state.activeSkillName) return;
  const res = await apiJson(`api/skills/${encodeURIComponent(state.activeSkillName)}/reset`, { method: "POST" });
  if (res.skill) {
    document.getElementById("skillEditor").value = res.skill.content;
    const s = state.skills.find((x) => x.name === state.activeSkillName);
    if (s) s.content = res.skill.content;
    document.getElementById("skillSaveMsg").textContent = "已恢复默认规则。";
  }
});

async function loadRouting() {
  const data = await apiJson("api/routing");
  state.routingData = data;
  updateGatewayBadge(data.gateway);

  const models = (data.gateway && data.gateway.models) || [];
  const routing = data.routing || {};
  document.getElementById("routingFormBox").innerHTML = Object.entries(STAGE_LABELS)
    .map(([key, label]) => {
      const cur = routing[key] || "";
      const opts = Array.from(new Set([cur, ...models].filter(Boolean)));
      return `
        <div class="route-row">
          <label>${esc(label)}</label>
          <select class="route-select" data-key="${esc(key)}">
            ${opts.map((m) => `<option value="${esc(m)}" ${m === cur ? "selected" : ""}>${esc(m)}</option>`).join("")}
          </select>
        </div>`;
    })
    .join("");

  const tel = data.telemetry || {};
  document.getElementById("telemetryCards").innerHTML = `
    <div class="metric-cell"><div class="metric-k">运行次数</div><div class="metric-v">${tel.total_runs || 0}</div></div>
    <div class="metric-cell"><div class="metric-k">已放行</div><div class="metric-v">${tel.approved_runs || 0}</div></div>
    <div class="metric-cell"><div class="metric-k">拦截自愈</div><div class="metric-v">${tel.intercepted_runs || 0}</div></div>
    <div class="metric-cell"><div class="metric-k">平均成本</div><div class="metric-v">¥${Number(tel.avg_cost_rmb || 0).toFixed(4)}</div></div>
  `;

  const tbody = document.querySelector("#callsTable tbody");
  const calls = tel.recent_calls || [];
  tbody.innerHTML = calls.length
    ? calls
        .map(
          (c) => `
          <tr>
            <td><code>${esc(c.run_id)}</code></td>
            <td>${esc(c.stage)}</td>
            <td><code>${esc(c.model)}</code></td>
            <td>${c.latency_ms} ms</td>
            <td>${c.total_tokens} (${c.reasoning_tokens})</td>
            <td>¥${Number(c.cost_rmb || 0).toFixed(4)}</td>
          </tr>`
        )
        .join("")
    : `<tr><td colspan="6" class="muted" style="text-align:center;">暂无记录</td></tr>`;
}

document.getElementById("saveRoutingBtn").addEventListener("click", async () => {
  const cfg = {};
  document.querySelectorAll(".route-select").forEach((sel) => {
    cfg[sel.dataset.key] = sel.value;
  });
  await apiJson("api/routing", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cfg),
  });
  document.getElementById("routingSaveMsg").textContent = "路由策略已保存。";
});

document.getElementById("refreshTelemetryBtn").addEventListener("click", loadRouting);

function updateGatewayBadge(gw) {
  const pill = document.getElementById("gatewayStatus");
  const text = document.getElementById("gatewayText");
  if (gw && gw.online) {
    pill.className = "gateway-pill online";
    text.textContent = `网关在线 · ${(gw.models || []).length} 模型`;
  } else {
    pill.className = "gateway-pill offline";
    text.textContent = "网关离线";
  }
}

async function init() {
  await loadPresets();
  try {
    const r = await apiJson("api/routing");
    updateGatewayBadge(r.gateway);
  } catch (e) {
    updateGatewayBadge({ online: false });
  }
  const runs = await refreshRecentRuns();
  if (runs && runs.length > 0) {
    const detail = await apiJson(`api/runs/${encodeURIComponent(runs[0].run_id)}`);
    if (detail.run) loadRunIntoView(detail.run);
  }
  const qTab = new URLSearchParams(location.search).get("tab");
  if (qTab && ["insight", "listing", "social", "logs"].includes(qTab)) {
    switchTab(qTab);
  }
}

init();
