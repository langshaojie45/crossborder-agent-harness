/* Full-Lifecycle CrossBorder Operations & Agent Harness Workbench JS (v4) */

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
  batchRows: [],
  batchFilename: "",
  batchB64: "",
  batchRunning: false,
  lastBatchResult: null,
  csPresets: [],
  csBusy: false,
  hdPresets: [],
  hdActivePresetId: "",
  hdRows: [],
  hdMatrixResult: null,
  hdAuditRevision: 0,
  hdAuditTimer: null,
  hdPolishResult: null,
  hdPolishSource: "",
  hdImages: [],
  hdBusy: false,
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

function utf8Bytes(str) {
  return new TextEncoder().encode(String(str || "")).length;
}

function cleanSearchTerms(raw, maxBytes = 250) {
  const tokens = String(raw || "")
    .split(/[\s,;，；、]+/)
    .map((t) => t.trim())
    .filter(Boolean);
  const seen = new Set();
  const kept = [];
  let bytes = 0;
  for (const tok of tokens) {
    const low = tok.toLowerCase();
    if (seen.has(low)) continue;
    seen.add(low);
    const tb = utf8Bytes(tok);
    const sep = kept.length ? 1 : 0;
    if (bytes + sep + tb <= maxBytes) {
      kept.push(tok);
      bytes += sep + tb;
    } else {
      break;
    }
  }
  return kept.join(" ");
}

function arrayBufferToBase64(buf) {
  const bytes = new Uint8Array(buf);
  let bin = "";
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

async function apiJson(url, opts = {}) {
  const resp = await fetch(url, opts);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}: ${await resp.text()}`);
  return resp.json();
}

/* ---------------- Navigation ---------------- */
function switchSettingsTab(target) {
  document.querySelectorAll("[data-settings-tab]").forEach((b) => b.classList.toggle("active", b.dataset.settingsTab === target));
  document.getElementById("settings-skills").classList.toggle("hidden", target !== "skills");
  document.getElementById("settings-batch").classList.toggle("hidden", target !== "batch");
  document.getElementById("settings-routing").classList.toggle("hidden", target !== "routing");
  if (target === "batch" && state.batchRows.length === 0 && !state.batchB64 && !state.lastBatchResult) {
    loadBatchDemo();
  }
}

function switchView(view) {
  const actualView = view === "batch" ? "settings" : view;
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === actualView));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${actualView}`));
  if (actualView === "economics") runEconomicsCalc();
  if (actualView === "cs" && state.csPresets.length === 0) loadCsPresets();
  if (actualView === "settings") {
    loadSkills();
    loadRouting();
    if (view === "batch") switchSettingsTab("batch");
  }
}

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

document.querySelectorAll("[data-settings-tab]").forEach((btn) => {
  btn.addEventListener("click", () => switchSettingsTab(btn.dataset.settingsTab));
});

function switchHdTab(tab) {
  document.querySelectorAll("[data-hd-tab]").forEach((b) => b.classList.toggle("active", b.dataset.hdTab === tab));
  ["matrix", "copy", "images"].forEach((t) => {
    document.getElementById(`hdtab-${t}`).classList.toggle("active", t === tab);
  });
  if (tab === "images" && state.hdImages.length === 0) {
    generateDemoHomeDecorImages();
  }
}

document.querySelectorAll("[data-hd-tab]").forEach((btn) => {
  btn.addEventListener("click", () => switchHdTab(btn.dataset.hdTab));
});

function switchTab(tab) {
  document.querySelectorAll("#view-workspace .tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll("#view-workspace .tab-pane").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
}

document.querySelectorAll("#view-workspace .tab-btn").forEach((btn) => {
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

/* ---------------- Presets, CSV/XLSX & URL Importer ---------------- */
function applyPresetEconomics(preset) {
  const ec = preset && preset.economics;
  if (!ec) return;
  document.getElementById("econProductName").value = preset.product_name || "";
  document.getElementById("econMarket").value = ec.market || "US";
  document.getElementById("econPlatform").value = ec.platform || "Amazon FBA";
  document.getElementById("econPrice").value = ec.selling_price ?? 39.99;
  document.getElementById("econCostCny").value = ec.cost_cny ?? 46;
  document.getElementById("econPkgCny").value = ec.packaging_cny ?? 4;
  document.getElementById("econChannel").value = ec.shipping_channel || "air_ddp";
  document.getElementById("econWeightGrams").value = Math.round((ec.weight_kg ?? 0.65) * 1000);
  document.getElementById("econFbaFee").value = ec.fba_fee ?? 5.5;
  document.getElementById("econLen").value = ec.length_cm ?? 22;
  document.getElementById("econWid").value = ec.width_cm ?? 16;
  document.getElementById("econHei").value = ec.height_cm ?? 10;
  document.getElementById("econReturnPct").value = ec.return_rate_pct ?? 6;
  document.getElementById("econAcosPct").value = ec.acos_pct ?? 15;
}

function applyPreset(preset, updateEconomics = true) {
  state.activePresetId = preset.id;
  document.querySelectorAll(".preset-item").forEach((b) => b.classList.toggle("active", b.dataset.id === preset.id));
  document.getElementById("productName").value = preset.product_name;
  document.getElementById("marketSelect").value = preset.market;
  document.getElementById("platformInput").value = preset.platform;
  document.getElementById("sellingPoints").value = preset.selling_points;
  document.getElementById("reviewsText").value = preset.reviews_text;
  document.getElementById("referenceUrl").value = preset.reference_url || "";
  if (updateEconomics) applyPresetEconomics(preset);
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
  if (state.presets.length > 0) {
    applyPreset(state.presets[0], !document.getElementById("econProductName").value);
  }
}

document.getElementById("jumpEconBtn").addEventListener("click", () => {
  switchView("economics");
});

const customModal = document.getElementById("customModal");
document.getElementById("openCustomBtn").addEventListener("click", () => customModal.showModal());
document.getElementById("closeCustomBtn").addEventListener("click", () => customModal.close());
document.getElementById("saveCustomOnlyBtn").addEventListener("click", () => {
  customModal.close();
  document.getElementById("runStateLabel").textContent = "已更新商品资料，点击上方启动";
});
document.getElementById("customForm").addEventListener("submit", (e) => {
  e.preventDefault();
  customModal.close();
  startPipeline();
});

document.getElementById("fetchUrlBtn").addEventListener("click", async () => {
  const url = document.getElementById("referenceUrl").value.trim();
  const msgEl = document.getElementById("importStatusMsg");
  if (!url) return (msgEl.textContent = "请先填写商品页面 URL");
  msgEl.textContent = "正在抓取网页字段...";
  try {
    const res = await apiJson("api/import/url", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    if (res.product_name) document.getElementById("productName").value = res.product_name;
    if (res.selling_points) document.getElementById("sellingPoints").value = res.selling_points;
    if (res.reviews_text) document.getElementById("reviewsText").value = res.reviews_text;
    if (res.price) document.getElementById("econPrice").value = res.price;
    msgEl.textContent = res.reviews_text
      ? `已抓取商品信息与内嵌评论`
      : `已抓商品标题与卖点（若目标站不含评论请再上传 CSV/XLSX）`;
  } catch (err) {
    msgEl.textContent = `抓取提示：${err.message}`;
  }
});

document.getElementById("reviewsFileInput").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const msgEl = document.getElementById("importStatusMsg");
  msgEl.textContent = `正在解析 ${file.name}...`;
  try {
    const buf = await file.arrayBuffer();
    const res = await apiJson("api/import/reviews", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, content_b64: arrayBufferToBase64(buf) }),
    });
    document.getElementById("reviewsText").value = res.reviews_text || "";
    const avg = res.stats && res.stats.avg_rating ? ` · 均分 ${res.stats.avg_rating}★` : "";
    msgEl.textContent = `✓ 已从 ${res.total_rows} 条中分层抽取 ${res.sampled_rows} 条高信号样本${avg}`;
  } catch (err) {
    msgEl.textContent = `导入失败：${err.message}`;
  } finally {
    e.target.value = "";
  }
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

/* ---------------- Render Single SKU Outputs ---------------- */
function renderRunOutputs(run) {
  state.currentRun = run;
  const insight = run.insight || {};
  const listing = run.listing || {};
  const audit = run.compliance_audit || {};
  const telemetry = run.telemetry || {};
  const isApproved = run.status === "approved";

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

  const rs = insight.review_stats || {};
  let starHtml = "";
  if (rs.rated > 0 && rs.counts) {
    const c = rs.counts;
    starHtml = `
      <div class="star-strip">
        <div class="star-pills">
          <strong>实测星级分布 (均分 ${rs.avg_rating}★)</strong>
          ${[5, 4, 3, 2, 1].map((s) => `<span class="star-pill">${s}★:${c[s] || 0}</span>`).join("")}
        </div>
        <button type="button" class="btn ghost small" id="draftRecoveryFromInsightBtn">✉ 基于差评生成挽回邮件</button>
      </div>`;
  }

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

    ${starHtml}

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

  insightBox.querySelector("#draftRecoveryFromInsightBtn")?.addEventListener("click", () => {
    const firstNeg = (run.reviews || []).find((r) => /[12]★/.test(r.text)) || (run.reviews || [])[0];
    document.getElementById("csScenario").value = "review_recovery";
    document.getElementById("csMarket").value = run.market || "US";
    document.getElementById("csProduct").value = run.product_name || "";
    document.getElementById("csCustomerMsg").value = firstNeg ? firstNeg.text : "";
    const topFix = (insight.pain_points || [])[0]?.actionable_fix || "致歉并提供免费更换新配件或部分退款方案（严禁提改评/删评）";
    document.getElementById("csPolicyStance").value = topFix;
    switchView("cs");
  });

  // Tab 2: Storefront & Diff + 250-Byte Search Terms Meter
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

  const rawKw = String(listing.backend_keywords || "");
  const kwBytes = utf8Bytes(rawKw);
  const kwHasPunct = /[,;，；、]/.test(rawKw);
  const kwOk = kwBytes <= 250 && !kwHasPunct;

  const bullets = listing.bullets || [];
  const bulletsZh = listing.bullets_zh || [];
  const kwChips = rawKw
    .split(/[\s,，\n]+/)
    .map((k) => k.trim())
    .filter(Boolean)
    .slice(0, 18)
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
      <div class="btn-row">
        <button type="button" class="btn ghost small" id="goEconFromListingBtn">算利润与 ACoS</button>
        <button type="button" class="btn ghost small" id="toggleEditListingBtn">编辑文案</button>
      </div>
    </div>

    <div id="listingEditorWrap" class="hidden editor-panel">
      <div class="edit-block">
        <div class="edit-block-head"><strong>商品标题</strong><button type="button" class="copy-btn" id="copyTitleBtn">复制标题</button></div>
        <textarea id="editTitleInput" rows="2">${esc(listing.title || "")}</textarea>
      </div>
      ${bulletInputs}
      <div class="edit-block" style="margin-bottom:0;">
        <div class="edit-block-head">
          <strong>后台检索词 (Search Terms)</strong>
          <div style="display:flex;gap:6px;align-items:center;">
            <span class="kw-meter ${kwOk ? "ok" : "bad"}" id="kwByteMeter">${kwBytes} / 250 B${kwHasPunct ? " · 含标点" : ""}</span>
            <button type="button" class="copy-btn" id="cleanKwBtn">一键去重清标点</button>
          </div>
        </div>
        <textarea id="editKeywordsInput" rows="2">${esc(rawKw)}</textarea>
      </div>
    </div>

    <div class="sf-title">${esc(listing.title || "")}</div>
    <div class="sf-zh">中文回译：${esc(listing.title_zh || "")}</div>
    <ol class="sf-bullets">${sfBullets}</ol>

    <div class="kw-row">
      <span class="muted" style="font-weight:600;">后台检索词：</span>
      <span class="kw-meter ${kwOk ? "ok" : "bad"}">${kwBytes} / 250 B</span>
      ${kwChips}
    </div>

    <div>
      <h3 class="section-title">A+ 视觉模块建议</h3>
      <ul class="angle-list">${aplusHtml}</ul>
    </div>
  `;

  listingBox.querySelector("#goEconFromListingBtn")?.addEventListener("click", () => switchView("economics"));
  listingBox.querySelector("#toggleEditListingBtn")?.addEventListener("click", () => {
    document.getElementById("listingEditorWrap").classList.toggle("hidden");
  });
  listingBox.querySelector("#copyTitleBtn")?.addEventListener("click", () => {
    navigator.clipboard?.writeText(document.getElementById("editTitleInput").value);
  });
  listingBox.querySelector("#cleanKwBtn")?.addEventListener("click", () => {
    const inp = document.getElementById("editKeywordsInput");
    inp.value = cleanSearchTerms(inp.value, 250);
    const meter = document.getElementById("kwByteMeter");
    const b = utf8Bytes(inp.value);
    meter.textContent = `${b} / 250 B · 已清洗`;
    meter.className = "kw-meter ok";
  });
  listingBox.querySelector("#editKeywordsInput")?.addEventListener("input", (ev) => {
    const val = ev.target.value;
    const b = utf8Bytes(val);
    const hp = /[,;，；、]/.test(val);
    const meter = document.getElementById("kwByteMeter");
    meter.textContent = `${b} / 250 B${hp ? " · 含标点" : ""}`;
    meter.className = b <= 250 && !hp ? "kw-meter ok" : "kw-meter bad";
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

/* ---------------- Single SKU Pipeline Runner ---------------- */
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

/* ---------------- Module 2: Unit Economics & Break-even ACoS ---------------- */
let economicsRequest = 0;

async function runEconomicsCalc() {
  const request = ++economicsRequest;
  const fee = document.getElementById("econFbaFee").value;
  const payload = {
    market: document.getElementById("econMarket").value,
    platform: document.getElementById("econPlatform").value,
    shipping_channel: document.getElementById("econChannel").value,
    selling_price: Number(document.getElementById("econPrice").value) || 0.01,
    cost_cny: Number(document.getElementById("econCostCny").value) || 0,
    packaging_cny: Number(document.getElementById("econPkgCny").value) || 0,
    weight_kg: Number(document.getElementById("econWeightGrams").value) / 1000 || 0.01,
    fba_fee: fee === "" ? null : Number(fee),
    length_cm: Number(document.getElementById("econLen").value) || 0,
    width_cm: Number(document.getElementById("econWid").value) || 0,
    height_cm: Number(document.getElementById("econHei").value) || 0,
    return_rate_pct: Number(document.getElementById("econReturnPct").value) || 0,
    acos_pct: Number(document.getElementById("econAcosPct").value) || 0,
  };

  try {
    const data = await apiJson("api/economics/calc", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (request === economicsRequest) renderEconomicsResult(data.result, fee === "");
  } catch (err) {
    if (request !== economicsRequest) return;
    document.getElementById("econOutput").innerHTML = `<div class="panel-box" style="color:var(--danger);">计算异常：${esc(err.message)}</div>`;
  }
}

function renderEconomicsResult(r, estimatedFee) {
  const barColors = {
    cogs: "#0F2942",
    first_mile: "#3B82F6",
    platform: "#8B5CF6",
    fba: "#F59E0B",
    returns: "#EF4444",
    ads: "#EC4899",
    profit: "#0D7A6F",
  };
  const segs = (r.breakdown || [])
    .filter((b) => b.pct_of_price > 0)
    .map((b) => `<div style="width:${b.pct_of_price}%;background:${barColors[b.key] || "#94A3B8"}" title="${esc(b.label)}: ${b.pct_of_price}%"></div>`)
    .join("");

  const bRows = (r.breakdown || [])
    .map(
      (b) => `
      <tr>
        <td><span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:${barColors[b.key]};margin-right:6px;"></span>${esc(b.label)}</td>
        <td>¥${Number(b.cny).toFixed(2)}</td>
        <td>${Number(b.pct_of_price).toFixed(1)}%</td>
      </tr>`
    )
    .join("");

  const sensRows = (r.return_sensitivity || [])
    .map(
      (s) => `
      <tr>
        <td><strong>${s.return_rate_pct}%</strong> 退货率</td>
        <td>${esc(r.symbol)}${Number(s.net_profit_foreign).toFixed(2)} (¥${Number(s.net_profit_cny).toFixed(1)})</td>
        <td style="color:${s.net_margin_pct < 5 ? "var(--danger)" : "var(--teal)"};font-weight:600;">${s.net_margin_pct}%</td>
        <td>${s.break_even_acos_pct}%</td>
      </tr>`
    )
    .join("");

  document.getElementById("econOutput").innerHTML = `
    <div class="verdict-banner ${esc(r.verdict)}">
      <div class="verdict-title">${esc(r.verdict_label)}</div>
      <div class="verdict-sub">${esc(r.verdict_summary)}</div>
    </div>

    <div class="econ-kpi-grid">
      <div class="econ-kpi"><div class="k">单件预估净利润</div><div class="v">${esc(r.symbol)}${r.net_profit_foreign}</div><div class="s">约 ¥${r.net_profit_cny} RMB</div></div>
      <div class="econ-kpi"><div class="k">纯净利率 (Net Margin)</div><div class="v">${r.net_margin_pct}%</div><div class="s">ROI 资金回报 ${r.roi_pct}%</div></div>
      <div class="econ-kpi"><div class="k">广告盈亏平衡 ACoS 上限</div><div class="v" style="color:var(--teal);">${r.break_even_acos_pct}%</div><div class="s">超过此线即赔本跑广告</div></div>
      <div class="econ-kpi"><div class="k">保本底价 / 20%净利价</div><div class="v">${esc(r.symbol)}${r.break_even_price ?? "-"}</div><div class="s">20% 净利建议价 ${r.target_price_20pct ? esc(r.symbol) + r.target_price_20pct : "需先降成本"}</div></div>
      <div class="econ-kpi"><div class="k">头程计费重 (实重 vs 体积重)</div><div class="v">${r.billable_weight_kg} kg</div><div class="s">${r.is_volumetric ? `⚠ 触发抛货 (${r.dim_weight_kg}kg)` : `实重主导 (体积 ${r.dim_weight_kg}kg)`}</div></div>
      <div class="econ-kpi"><div class="k">单件到仓总成本 (Landed)</div><div class="v">¥${r.landed_cost_cny}</div><div class="s">含头程 ¥${r.first_mile_cny}</div></div>
      <div class="econ-kpi"><div class="k">广告前单件利润</div><div class="v">${esc(r.symbol)}${r.profit_before_ads_foreign}</div></div>
      <div class="econ-kpi"><div class="k">FBA 尾程费${estimatedFee ? "（估算）" : ""}</div><div class="v">${esc(r.symbol)}${r.fba_fee}</div></div>
    </div>

    <div class="panel-box">
      <div style="font-size:13.5px;font-weight:700;color:var(--navy);">成本结构占比 &amp; 10 年操盘优化建议</div>
      <div class="cost-bar-track">${segs}</div>
      <ul class="insight-bullets">${(r.insights || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
      <div class="panel-box" style="padding:12px 14px;">
        <div style="font-size:13px;font-weight:700;color:var(--navy);margin-bottom:6px;">逐项费用拆解</div>
        <table class="data-table"><thead><tr><th>科目</th><th>折合人民币</th><th>占售价比</th></tr></thead><tbody>${bRows}</tbody></table>
      </div>
      <div class="panel-box" style="padding:12px 14px;">
        <div style="font-size:13px;font-weight:700;color:var(--navy);margin-bottom:6px;">退货率敏感度压测</div>
        <table class="data-table"><thead><tr><th>退货率假设</th><th>单件净利</th><th>净利率</th><th>打平 ACoS</th></tr></thead><tbody>${sensRows}</tbody></table>
      </div>
    </div>
  `;
}

document.getElementById("calcEconBtn").addEventListener("click", runEconomicsCalc);
document.querySelectorAll("#view-economics input, #view-economics select").forEach((el) => {
  el.addEventListener("change", runEconomicsCalc);
});

/* ---------------- Module 3: Batch Multi-SKU Compliance Audit & Repair ---------------- */
async function loadBatchDemo() {
  const res = await apiJson("api/batch/demo");
  state.batchRows = res.skus || [];
  state.batchFilename = "";
  state.batchB64 = "";
  document.getElementById("batchSourceInfo").textContent = `已加载 ${state.batchRows.length} 个跨境演示 SKU（含高危违禁词、250B 超限、德国夸张声明等实测样本）`;
  document.getElementById("batchTbody").innerHTML = state.batchRows
    .map(
      (s) => `
      <tr>
        <td><strong>${esc(s.sku)}</strong><div class="muted">${esc(s.product_name)}</div></td>
        <td>${esc(s.market)} · ${esc(s.platform)}</td>
        <td><span class="pill-tag warn">待巡检</span></td>
        <td><span class="kw-meter">${utf8Bytes(s.backend_keywords)} B</span></td>
        <td>成本 ¥${s.cost_cny} / 售价 ${s.price}</td>
        <td>—</td>
        <td>—</td>
      </tr>`
    )
    .join("");
}

document.getElementById("loadBatchDemoBtn").addEventListener("click", loadBatchDemo);

document.getElementById("batchFileInput").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const buf = await file.arrayBuffer();
  state.batchFilename = file.name;
  state.batchB64 = arrayBufferToBase64(buf);
  state.batchRows = [];
  document.getElementById("batchSourceInfo").textContent = `已选择表格：${file.name}（点击右侧「开始批量巡检」即可解析并逐行扫描）`;
  e.target.value = "";
});

document.getElementById("runBatchBtn").addEventListener("click", async () => {
  if (state.batchRunning) return;
  if (!state.batchB64 && state.batchRows.length === 0) {
    const demo = await apiJson("api/batch/demo");
    state.batchRows = demo.skus || [];
  }
  state.batchRunning = true;
  const btn = document.getElementById("runBatchBtn");
  btn.disabled = true;
  btn.textContent = "批量巡检中...";
  document.getElementById("exportBatchCsvBtn").classList.add("hidden");
  document.getElementById("batchSummaryStrip").classList.add("hidden");

  const mode = document.getElementById("batchModeSelect").value;
  const reqBody = state.batchB64
    ? { filename: state.batchFilename, content_b64: state.batchB64, mode }
    : { rows: state.batchRows, mode };

  const tbody = document.getElementById("batchTbody");
  tbody.innerHTML = `<tr><td colspan="7" class="muted" style="text-align:center;padding:24px;">正在并发巡检与合规诊断...</td></tr>`;
  const renderedItems = [];

  try {
    const resp = await fetch("api/batch/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reqBody),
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
        if (ev.type === "sku_done") {
          renderedItems[ev.index] = ev.item;
          renderBatchTable(renderedItems.filter(Boolean));
          document.getElementById("batchSourceInfo").textContent = `巡检进度：${ev.done} / ${ev.total} SKU`;
        } else if (ev.type === "batch_done") {
          const b = ev.batch;
          state.lastBatchResult = b;
          renderBatchTable(b.items || []);
          document.getElementById("batchSourceInfo").textContent = `巡检完成：共 ${b.total} 个 SKU，命中 ${b.flagged_count} 个问题，自动修复 ${b.repaired_count} 个`;
          const strip = document.getElementById("batchSummaryStrip");
          strip.classList.remove("hidden");
          strip.innerHTML = `
            <div class="metric-cell"><div class="metric-k">巡检 SKU 数</div><div class="metric-v">${b.total}</div></div>
            <div class="metric-cell"><div class="metric-k">初检命中违规</div><div class="metric-v" style="color:var(--danger);">${b.flagged_count}</div></div>
            <div class="metric-cell"><div class="metric-k">AI 自动修复通过</div><div class="metric-v" style="color:var(--teal);">${b.repaired_count}</div></div>
            <div class="metric-cell"><div class="metric-k">本次巡检成本</div><div class="metric-v">¥${Number(b.total_cost_rmb || 0).toFixed(4)}</div></div>
          `;
          const expBtn = document.getElementById("exportBatchCsvBtn");
          expBtn.href = `api/batch/${encodeURIComponent(b.batch_id)}/export.csv`;
          expBtn.classList.remove("hidden");
        } else if (ev.type === "error") {
          throw new Error(ev.message);
        }
      }
    }
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="7" style="color:var(--danger);text-align:center;padding:24px;">巡检报错：${esc(err.message)}</td></tr>`;
  } finally {
    state.batchRunning = false;
    btn.disabled = false;
    btn.textContent = "开始批量巡检";
  }
});

function renderBatchTable(items) {
  const tbody = document.getElementById("batchTbody");
  tbody.innerHTML = items
    .map((it, idx) => {
      const vList = (it.initial_violations || []).map((v) => `<code>${esc(v.match)}</code>`).join(" ");
      const kw = it.kw_audit || {};
      const finalBytes = utf8Bytes(it.final_backend_keywords);
      const mg = it.margin;
      const mgHtml = mg
        ? `<strong>${mg.net_margin_pct}%</strong> / 打平 ${mg.break_even_acos_pct}% <span class="pill-tag ${mg.verdict === "GO" ? "ok" : mg.verdict === "CAUTION" ? "warn" : "bad"}">${mg.verdict}</span>`
        : `<span class="muted">未填成本/售价</span>`;
      const finalBadge = it.repaired
        ? (it.final_passed ? `<span class="pill-tag ok">✓ AI 已修复通过</span>` : `<span class="pill-tag warn">部分修复</span>`)
        : (it.final_passed ? `<span class="pill-tag ok">✓ 合规</span>` : `<span class="pill-tag bad">待修复 (${(it.final_violations || []).length})</span>`);

      return `
        <tr>
          <td><strong>${esc(it.sku)}</strong><div class="muted">${esc(it.product_name)}</div></td>
          <td>${esc(it.market)}<div class="muted">${esc(it.platform)}</div></td>
          <td>${it.initial_passed ? `<span class="pill-tag ok">一次性通过</span>` : `<span class="pill-tag bad">命中 ${it.initial_violations.length} 项</span><div style="margin-top:4px;">${vList}</div>`}</td>
          <td><span class="kw-meter ${finalBytes <= 250 && !/[,;，；、]/.test(it.final_backend_keywords) ? "ok" : "bad"}">${kw.byte_len || 0}B → ${finalBytes}B</span></td>
          <td>${mgHtml}</td>
          <td>${finalBadge}</td>
          <td><button type="button" class="copy-btn" data-batch-idx="${idx}">查看对比</button></td>
        </tr>`;
    })
    .join("");

  tbody.querySelectorAll("[data-batch-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const it = items[Number(btn.dataset.batchIdx)];
      if (!it) return;
      document.getElementById("batchDetailTitle").textContent = `${it.sku} · ${it.product_name}`;
      document.getElementById("batchDetailBody").innerHTML = `
        <div class="diff-strip" style="margin-top:0;">
          <div class="diff-col">
            <div class="diff-label bad">原标题（命中：${(it.initial_violations || []).map((v) => esc(v.match)).join(" / ") || "无"}）</div>
            <div>${highlightViolations(it.original_title, it.initial_violations)}</div>
          </div>
          <div class="diff-col">
            <div class="diff-label good">终稿标题（可直接上架）</div>
            <div style="font-weight:600;">${esc(it.final_title)}</div>
          </div>
        </div>
        <div style="margin-top:12px;">
          <div class="muted" style="font-weight:600;">清洗后后台检索词（${utf8Bytes(it.final_backend_keywords)} / 250 Bytes）：</div>
          <div class="evidence-body" style="margin-top:4px;font-family:var(--mono);font-size:12px;">${esc(it.final_backend_keywords)}</div>
        </div>
      `;
      document.getElementById("batchDetailDialog").showModal();
    });
  });
}

document.getElementById("closeBatchDetailBtn").addEventListener("click", () => {
  document.getElementById("batchDetailDialog").close();
});

/* ---------------- Module 4: Overseas Buyer CS & B2B RFQ Agent ---------------- */
async function loadCsPresets() {
  const data = await apiJson("api/cs/presets");
  state.csPresets = data.presets || [];
  const box = document.getElementById("csPresetBtns");
  box.innerHTML = state.csPresets
    .map((p) => `<button type="button" class="cs-preset-btn" data-cs-id="${esc(p.id)}"><strong>${esc(p.label)}</strong></button>`)
    .join("");
  box.querySelectorAll("[data-cs-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = state.csPresets.find((x) => x.id === btn.dataset.csId);
      if (!p) return;
      document.getElementById("csScenario").value = p.scenario;
      document.getElementById("csMarket").value = p.market;
      document.getElementById("csProduct").value = p.product_name;
      document.getElementById("csOrderId").value = p.order_id;
      document.getElementById("csCustomerMsg").value = p.customer_message;
      document.getElementById("csPolicyStance").value = p.policy_stance;
    });
  });
  if (state.csPresets[0]) box.querySelector("[data-cs-id]")?.click();
}

document.getElementById("csForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (state.csBusy) return;
  state.csBusy = true;
  const btn = document.getElementById("csGenerateBtn");
  btn.disabled = true;
  btn.textContent = "正在生成并做政策合规体检...";

  try {
    const res = await apiJson("api/cs/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scenario: document.getElementById("csScenario").value,
        market: document.getElementById("csMarket").value,
        product_name: document.getElementById("csProduct").value.trim(),
        order_id: document.getElementById("csOrderId").value.trim(),
        customer_message: document.getElementById("csCustomerMsg").value.trim(),
        policy_stance: document.getElementById("csPolicyStance").value.trim(),
      }),
    });
    const check = res.policy_check || {};
    const bannerCls = check.passed ? (res.repaired ? "warn" : "GO") : "KILL";
    const bannerTxt = check.passed
      ? (res.repaired
          ? "⚡ 初稿触发站内信政策风险，Harness 已自动拦截并重写至 100% 合规"
          : "✓ 通过 Amazon 站内信政策红线校验（无诱导删评/索评/站外导流表达）")
      : `⚠ 仍有政策风险：${(check.violations || []).map((v) => v.detail).join("；")}`;

    document.getElementById("csOutput").innerHTML = `
      <div class="verdict-banner ${bannerCls === "GO" ? "GO" : bannerCls === "warn" ? "CAUTION" : "KILL"}" style="padding:10px 14px;margin-bottom:12px;">
        <div style="font-size:13px;font-weight:700;">${esc(bannerTxt)}</div>
      </div>
      <div class="edit-block-head">
        <strong>邮件标题：${esc(res.subject)}</strong>
        <button type="button" class="copy-btn" id="copyCsBtn">一键复制外文正文</button>
      </div>
      <div class="cs-reply-grid">
        <div>
          <div class="muted" style="font-weight:600;margin-bottom:4px;">外文回复正文（可直接发送）</div>
          <div class="cs-email-box" id="csForeignBody">${esc(res.reply_foreign)}</div>
        </div>
        <div>
          <div class="muted" style="font-weight:600;margin-bottom:4px;">中文完整对照译文</div>
          <div class="cs-email-box">${esc(res.reply_zh)}</div>
        </div>
      </div>
      <div style="margin-top:12px;">
        <div class="muted" style="font-weight:600;">应对策略与风控说明（本次耗时成本 ¥${Number(res.total_cost_rmb || 0).toFixed(4)}）：</div>
        <ul class="insight-bullets">${(res.strategy_notes || []).map((n) => `<li>${esc(n)}</li>`).join("")}</ul>
      </div>
    `;
    document.getElementById("copyCsBtn")?.addEventListener("click", () => {
      navigator.clipboard?.writeText(`Subject: ${res.subject}\n\n${res.reply_foreign}`);
    });
  } catch (err) {
    document.getElementById("csOutput").innerHTML = `<div style="color:var(--danger);">生成失败：${esc(err.message)}</div>`;
  } finally {
    state.csBusy = false;
    btn.disabled = false;
    btn.textContent = "生成合规回复邮件";
  }
});

/* ---------------- Module 5: Skills & Magpie Routing ---------------- */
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

/* ---------------- Module 0 (Flagship): Home-Decor Multi-Variant Assistant ---------------- */
function renderHdPresets() {
  const row = document.getElementById("hdPresetRow");
  row.innerHTML = state.hdPresets
    .map((p) => {
      const title = p.label.split("·")[0].trim();
      const sub = p.label.includes("·") ? p.label.split("·")[1].trim() : p.platform;
      return `
        <button type="button" class="preset-item ${p.id === state.hdActivePresetId ? "active" : ""}" data-hd-id="${esc(p.id)}">
          <span class="preset-code">${esc(p.market)}</span>
          <div style="min-width:0;">
            <div class="preset-name">${esc(title)}</div>
            <div class="preset-sub">${esc(sub)} · ${esc(p.platform)}</div>
          </div>
        </button>`;
    })
    .join("");
  row.querySelectorAll("[data-hd-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const found = state.hdPresets.find((x) => x.id === btn.dataset.hdId);
      if (found) applyHdPreset(found);
    });
  });
}

function applyHdPreset(p) {
  state.hdActivePresetId = p.id;
  setHdRows((p.rows || []).map((row) => ({ ...row })));
  state.hdPolishResult = null;
  document.getElementById("hdMarketSelect").value = p.market || "US";
  document.getElementById("hdProductTitle").textContent = `${p.product_name}（父体 ${p.parent_sku}）`;
  document.getElementById("hdProductMeta").textContent = `${p.market} · ${p.platform} · 已加载 ${(p.rows || []).length} 行（含父体与子变体，支持在线修改参数实时重算）`;
  document.getElementById("hdRawSellingPoints").value = p.raw_selling_points || "";
  document.getElementById("hdRawTitle").value = p.raw_title || "";
  document.getElementById("hdRawBullets").value = (p.raw_bullets || []).join("\n");
  document.getElementById("hdRawKeywords").value = p.raw_keywords || "";
  document.getElementById("hdPolishOutput").innerHTML = "";
  renderHdPresets();
  runHdAudit();
}

async function loadHdPresets() {
  const res = await apiJson("api/homedecor/presets");
  state.hdPresets = res.presets || [];
  if (state.hdPresets[0]) applyHdPreset(state.hdPresets[0]);
}

function getHdCopyPayload() {
  return {
    market: document.getElementById("hdMarketSelect").value,
    product_name: document.getElementById("hdProductTitle").textContent.trim(),
    selling_points: document.getElementById("hdRawSellingPoints").value.trim(),
    raw_title: document.getElementById("hdRawTitle").value.trim(),
    raw_bullets: document.getElementById("hdRawBullets").value.split("\n").map((s) => s.trim()).filter(Boolean),
    raw_keywords: document.getElementById("hdRawKeywords").value.trim(),
  };
}

const hdMatrixBody = document.getElementById("hdMatrixTbody");
const hdMatrixStatus = document.getElementById("hdMatrixStatus");
const hdExportWarning = document.getElementById("hdExportWarning");
const hdDimensionFields = { length_cm: "l_cm", width_cm: "w_cm", height_cm: "h_cm" };

function invalidateHdAudit() {
  clearTimeout(state.hdAuditTimer);
  state.hdAuditRevision += 1;
  state.hdMatrixResult = null;
  hdExportWarning.classList.add("hidden");
  hdMatrixStatus.textContent = "";
}

function setHdRows(rows) {
  invalidateHdAudit();
  state.hdRows = rows;
  renderHdRows();
  document.getElementById("hdQuickFixUnitsBtn").classList.add("hidden");
  if (state.hdImages.length > 0) renderHdImages();
}

function requestHdMatrix(payload) {
  return apiJson("api/homedecor/matrix", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

async function runHdAudit() {
  clearTimeout(state.hdAuditTimer);
  const revision = ++state.hdAuditRevision;
  try {
    const data = await requestHdMatrix({ rows: state.hdRows, ...getHdCopyPayload() });
    if (revision !== state.hdAuditRevision) return null;
    state.hdMatrixResult = data;
    data.rows.forEach((row, idx) => Object.assign(state.hdRows[idx], row));
    renderHdAuditResults(data);
    renderHdCompliance(data.compliance);
    hdMatrixStatus.textContent = "体检已更新";
    return data;
  } catch (err) {
    if (revision === state.hdAuditRevision) {
      hdMatrixStatus.textContent = `体检失败：${err.message}`;
      document.getElementById("hdStatusLabel").textContent = hdMatrixStatus.textContent;
    }
    return null;
  }
}

function hdInput(field, label, value, numeric = false) {
  const type = numeric ? 'type="number" min="0" step="any"' : 'type="text"';
  return `<label class="hd-cell-field"><span>${label}</span><input class="hd-inline-input" ${type} data-hd-field="${field}" value="${esc(value)}"></label>`;
}

function renderHdRows() {
  hdMatrixBody.innerHTML = state.hdRows.map((row, idx) => {
    const isParent = row.parent_child === "Parent";
    const dimensions = [
      hdInput("length_cm", "长", row.length_cm ?? row.l_cm, true),
      hdInput("width_cm", "宽", row.width_cm ?? row.w_cm, true),
      hdInput("height_cm", "高", row.height_cm ?? row.h_cm, true),
    ].join("");
    return `
      <tr data-hd-idx="${idx}">
        <td>${isParent ? `<strong>${esc(row.sku)}</strong>` : hdInput("sku", "子 SKU", row.sku)}</td>
        <td>${isParent ? `<span class="muted">${esc(row.notes || "父体")}</span>` : hdInput("color", "颜色", row.color) + hdInput("size", "尺寸", row.size)}</td>
        <td>${isParent ? "—" : `<div class="hd-dimensions">${dimensions}</div><div class="hd-subval" data-hd-result="dims"></div>`}</td>
        <td>${isParent ? "—" : `${hdInput("weight_kg", "kg", row.weight_kg, true)}<div class="hd-subval" data-hd-result="weight"></div>`}</td>
        <td>${isParent ? "—" : hdInput("selling_price", "USD", row.price, true) + hdInput("cost_rmb", "RMB", row.cost_cny, true)}</td>
        <td data-hd-result="tier">${isParent ? "父体" : "—"}</td>
        <td><div class="hd-warn-list" data-hd-result="warnings"></div></td>
        <td>${isParent ? "—" : `<div class="hd-row-actions">
          <button type="button" class="btn ghost small" data-hd-action="profit">算利润</button>
          <button type="button" class="link-btn subtle" data-hd-action="remove">删除</button>
        </div>`}</td>
      </tr>`;
  }).join("") || '<tr><td colspan="8" class="muted">暂无 SKU 行</td></tr>';
  state.hdRows.forEach(renderHdRowResults);
}

function renderHdRowResults(row, idx) {
  const tr = hdMatrixBody.rows[idx];
  const show = (name, html) => { tr.querySelector(`[data-hd-result="${name}"]`).innerHTML = html; };
  if (row.parent_child !== "Parent") {
    for (const [field, key] of Object.entries(hdDimensionFields)) {
      const input = tr.querySelector(`[data-hd-field="${field}"]`);
      if (document.activeElement !== input) input.value = row[field] ?? row[key] ?? "";
    }
    const weight = tr.querySelector('[data-hd-field="weight_kg"]');
    if (document.activeElement !== weight) weight.value = row.weight_kg ?? "";
    weight.title = row.weight ? `原始重量：${row.weight}` : "";
    const inches = [row.l_in, row.w_in, row.h_in];
    show("dims", inches.some((value) => value != null) ? `${inches.map((value) => value ?? "?").join(" × ")} in` : "");
    show("weight", row.weight_lb != null ? `${row.weight_lb} lb${row.dim_kg != null ? ` · 抛重 ${row.dim_kg} kg` : ""}` : "");
    const tierStyle = row.is_oversize || !row.l_cm || !row.w_cm || !row.h_cm || !row.weight_kg ? "warn" : "ok";
    if (row.fba_tier) show("tier", `<span class="pill-tag ${tierStyle}">${esc(row.fba_tier)}</span>`);
  }
  const warnings = (row.warnings || []).map((warning) =>
    `<span class="pill-tag ${warning.includes("Oversize") || warning.includes("轻抛") ? "warn" : "bad"}">${esc(warning)}</span>`
  ).join("");
  show("warnings", warnings || (row.has_anomaly === false && row.parent_child !== "Parent" ? '<span class="pill-tag ok">✓ 参数通过</span>' : "—"));
}

function renderHdAuditResults(data) {
  const { summary: sum, rows, compliance } = data;
  document.getElementById("hdQuickFixUnitsBtn").classList.toggle("hidden", !rows.some((row) => row.suggested_kg));
  document.getElementById("hdSummaryStrip").innerHTML = `
    <div class="metric-cell"><div class="metric-k">父/子 SKU 矩阵</div><div class="metric-v">${sum.parent_count} 父 / ${sum.child_count} 子</div></div>
    <div class="metric-cell"><div class="metric-k">参数异常</div><div class="metric-v" style="color:${sum.anomaly_count ? "var(--danger)" : "var(--teal)"};">${sum.anomaly_count} 行</div></div>
    <div class="metric-cell"><div class="metric-k">FBA Oversize 预警</div><div class="metric-v" style="color:${sum.oversize_count ? "var(--amber)" : "var(--teal)"};">${sum.oversize_count} 行</div></div>
    <div class="metric-cell"><div class="metric-k">侵权/违禁词命中</div><div class="metric-v" style="color:${compliance.hits.length ? "var(--danger)" : "var(--teal)"};">${compliance.hits.length} 处</div></div>
  `;
  rows.forEach(renderHdRowResults);
}

hdMatrixBody.addEventListener("input", (event) => {
  const input = event.target;
  const field = input.dataset.hdField;
  if (!field) return;
  const row = state.hdRows[Number(input.closest("tr").dataset.hdIdx)];
  const value = input.value.trim();
  if (field in hdDimensionFields) {
    for (const [dimension, key] of Object.entries(hdDimensionFields)) {
      row[dimension] ??= row[key] ?? "";
    }
    row[field] = value;
  } else if (field === "weight_kg") {
    row.weight = value === "" ? "" : `${value} kg`;
    row.weight_kg = value;
  } else {
    const storageField = { selling_price: "price", cost_rmb: "cost_cny" }[field] || field;
    row[storageField] = value;
  }
  invalidateHdAudit();
  state.hdAuditTimer = setTimeout(runHdAudit, 250);
});

hdMatrixBody.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-hd-action]");
  if (!button) return;
  const idx = Number(button.closest("tr").dataset.hdIdx);
  if (button.dataset.hdAction === "remove") {
    setHdRows(state.hdRows.filter((_, i) => i !== idx));
    document.getElementById("hdAddSkuBtn").focus();
    runHdAudit();
    return;
  }

  const row = state.hdRows[idx];
  if (!state.hdMatrixResult && !(await runHdAudit())) return;
  if (state.hdRows[idx] !== row) return;
  if (![row.price, row.weight_kg, row.l_cm, row.w_cm, row.h_cm].every((value) => Number(value) > 0)
      || String(row.cost_cny ?? "").trim() === "" || !(Number(row.cost_cny) >= 0) || !row.sku) {
    hdMatrixStatus.textContent = "请补全该子 SKU 的编码、售价、采购成本、有效包装长宽高和重量后再算利润。";
    return;
  }
  const fields = {
    econProductName: [row.sku, row.color, row.size].filter(Boolean).join(" · "),
    econMarket: "US",
    econPlatform: "Amazon FBA",
    econPrice: row.price,
    econCostCny: row.cost_cny,
    econWeightGrams: Math.round(row.weight_kg * 1000),
    econLen: row.l_cm,
    econWid: row.w_cm,
    econHei: row.h_cm,
    econFbaFee: "",
  };
  for (const [id, value] of Object.entries(fields)) document.getElementById(id).value = value;
  switchView("economics");
});

document.getElementById("hdAddSkuBtn").addEventListener("click", () => {
  const parent = state.hdRows.find((row) => row.parent_child === "Parent")?.sku
    || state.hdRows.find((row) => row.parent_sku)?.parent_sku || "";
  const skus = new Set(state.hdRows.map((row) => row.sku));
  let number = 1;
  while (skus.has(`${parent || "HD"}-NEW-${number}`)) number += 1;
  setHdRows([...state.hdRows, { sku: `${parent || "HD"}-NEW-${number}`, parent_sku: parent, parent_child: "Child" }]);
  hdMatrixBody.lastElementChild.querySelector('input[data-hd-field="color"]').focus();
  runHdAudit();
});

for (const id of ["hdRawSellingPoints", "hdRawTitle", "hdRawBullets", "hdRawKeywords", "hdMarketSelect"]) {
  document.getElementById(id).addEventListener("input", invalidateHdAudit);
}

function renderHdCompliance(comp) {
  const box = document.getElementById("hdCompliancePanel");
  if (!comp) return;
  const hits = comp.hits || [];
  const kw = comp.kw_audit || {};
  if (hits.length === 0 && !kw.over_limit && !kw.has_punctuation) {
    box.innerHTML = `<div class="verdict-banner GO" style="padding:12px 14px;"><strong>✓ 当前文案已通过家居软装 IP / EPA / FTC 违禁词扫描，后台词 ${kw.byte_len || 0}/250 字节规范。</strong></div>`;
    return;
  }

  const byCat = {};
  for (const h of hits) {
    if (!byCat[h.category]) byCat[h.category] = { label: h.category_label, items: [] };
    byCat[h.category].items.push(h);
  }
  const catCards = Object.values(byCat)
    .map(
      (g) => `
      <div class="hd-cat-card">
        <div class="hd-cat-title"><span>${esc(g.label)}</span><span class="pill-tag bad">${g.items.length} 项</span></div>
        ${g.items
          .map(
            (h) => `
          <div class="hd-hit-row">
            <span class="muted">[${esc(h.field)}]</span> 命中 <span class="hl-bad">${esc(h.term)}</span> → <span class="hd-sug">建议：${esc(h.suggestion)}</span>
          </div>`
          )
          .join("")}
      </div>`
    )
    .join("");

  const kwWarn = kw.over_limit || kw.has_punctuation
    ? `<div style="margin-top:8px;font-size:12px;">后台 Search Terms：当前 <strong>${kw.byte_len} 字节</strong>${kw.has_punctuation ? " · 含逗号浪费字节" : ""} → 一键清洗建议：<code>${esc(kw.cleaned)}</code></div>`
    : "";

  box.innerHTML = `
    <div class="verdict-banner CAUTION" style="padding:12px 14px;margin-bottom:10px;">
      <strong>${hits.length ? `⚠ 命中 ${hits.length} 处。文案可通过 AI 改写后复检，颜色和尺寸变体可在表格中修正。` : "⚠ 后台 Search Terms 需要整理。"}</strong>
      ${kwWarn}
    </div>
    <div class="hd-cat-grid">${catCards}</div>
  `;
}

document.getElementById("hdQuickFixUnitsBtn").addEventListener("click", async () => {
  const data = state.hdMatrixResult || await runHdAudit();
  if (!data) return;
  for (const row of state.hdRows) {
    if (row.suggested_kg) row.weight = `${row.suggested_kg} kg`;
  }
  invalidateHdAudit();
  if (await runHdAudit()) {
    document.getElementById("hdStatusLabel").textContent = "已规范异常单位并重算尺寸重量。";
  }
});

document.getElementById("hdRecalcBtn").addEventListener("click", runHdAudit);
document.getElementById("hdAuditBtn").addEventListener("click", async () => {
  if (await runHdAudit()) {
    document.getElementById("hdStatusLabel").textContent = "参数与词库排雷校验已刷新。";
  }
});

document.getElementById("hdPolishBtn").addEventListener("click", async () => {
  if (state.hdBusy) return;
  state.hdBusy = true;
  const btn = document.getElementById("hdPolishBtn");
  const st = document.getElementById("hdStatusLabel");
  btn.disabled = true;
  btn.textContent = "AI 翻译润色排雷中...";
  st.textContent = "正在调用 Magpie 网关做本土化润色与自动消雷...";

  try {
    const copy = getHdCopyPayload();
    const res = await apiJson("api/homedecor/polish", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(copy),
    });
    if (JSON.stringify(copy) !== JSON.stringify(getHdCopyPayload())) {
      st.textContent = "原文已修改，请重新润色当前文案。";
      return;
    }
    state.hdPolishResult = res;
    state.hdPolishSource = JSON.stringify(copy);
    hdExportWarning.classList.add("hidden");
    switchHdTab("copy");
    const p = res.polished || {};
    const afterOk = res.after_scan && res.after_scan.passed;
    const beforeHits = (res.before_scan && res.before_scan.hits) || [];

    const bHtml = (p.bullets || [])
      .map((b, i) => `<li><div>${esc(b)}</div>${p.bullets_zh && p.bullets_zh[i] ? `<div class="sf-bzh">中文对照：${esc(p.bullets_zh[i])}</div>` : ""}</li>`)
      .join("");
    const notesHtml = (p.replaced_notes || []).map((n) => `<li>${esc(n)}</li>`).join("");

    document.getElementById("hdPolishOutput").innerHTML = `
      <div class="verdict-banner ${afterOk ? "GO" : "CAUTION"}" style="margin-top:14px;padding:12px 14px;">
        <div class="verdict-title">${afterOk ? "✓ 已清除全部侵权/违禁词，润色后复检 100% 通过" : "⚠ 部分词条仍需人工复核"}</div>
        <div class="verdict-sub">改写前命中 ${beforeHits.length} 处风险${res.repaired ? "（经强模型二次复检修复）" : ""} · 本次成本 ¥${Number(res.total_cost_rmb || 0).toFixed(4)}</div>
      </div>

      <div class="diff-strip" style="margin-top:12px;">
        <div class="diff-col">
          <div class="diff-label bad">原始标题初稿（含 ${beforeHits.length} 处隐患）</div>
          <div>${esc(copy.raw_title || copy.selling_points)}</div>
        </div>
        <div class="diff-col">
          <div class="diff-label good">润色后标题</div>
          <div style="font-weight:700;">${esc(p.title)}</div>
          <div class="muted" style="margin-top:4px;">中文对照：${esc(p.title_zh)}</div>
        </div>
      </div>

      <div class="panel-box" style="margin-top:12px;">
        <ol class="sf-bullets">${bHtml}</ol>
        <div class="kw-row" style="margin-bottom:8px;">
          <span class="muted" style="font-weight:600;">清洗后 Search Terms：</span>
          <span class="kw-meter ok">${utf8Bytes(p.backend_keywords)} / 250 B</span>
          <code>${esc(p.backend_keywords)}</code>
        </div>
        ${notesHtml ? `<div class="muted" style="font-weight:600;">关键排雷替换记录：</div><ul class="insight-bullets">${notesHtml}</ul>` : ""}
      </div>
    `;
    st.textContent = afterOk ? "文案润色与复检通过，可导出平台建档表。" : "润色已完成，仍有文案命中需要复核。";
  } catch (err) {
    st.textContent = `润色失败：${err.message}`;
  } finally {
    state.hdBusy = false;
    btn.disabled = false;
    btn.textContent = "2. AI 翻译润色 + 自动消雷";
  }
});

document.getElementById("hdToggleGenBtn").addEventListener("click", () => {
  document.getElementById("hdVariantGenBox").classList.toggle("hidden");
});

document.getElementById("hdGenExpandBtn").addEventListener("click", async () => {
  const status = document.getElementById("hdStatusLabel");
  try {
    const data = await requestHdMatrix({
      mode: "expand",
      parent_sku: document.getElementById("hdGenParent").value.trim(),
      colors: document.getElementById("hdGenColors").value.trim(),
      sizes: document.getElementById("hdGenSizes").value.trim(),
      pkg_dims: document.getElementById("hdGenDims").value.trim(),
      weight: document.getElementById("hdGenWeight").value.trim(),
      ...getHdCopyPayload(),
    });
    setHdRows(data.rows);
    await runHdAudit();
    status.textContent = `已自动展开 ${state.hdRows.length} 行父子变体。`;
  } catch (err) {
    status.textContent = `展开变体失败：${err.message}`;
  }
});

document.getElementById("hdFileInput").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const buf = await file.arrayBuffer();
    const data = await apiJson("api/homedecor/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, content_b64: arrayBufferToBase64(buf) }),
    });
    setHdRows(data.rows || []);
    await runHdAudit();
    document.getElementById("hdProductMeta").textContent = `已导入工厂表：${file.name}（共 ${state.hdRows.length} 行）`;
  } catch (err) {
    document.getElementById("hdStatusLabel").textContent = `导入失败：${err.message}`;
  } finally {
    e.target.value = "";
  }
});

function showHdExportWarning(message) {
  hdExportWarning.textContent = message;
  hdExportWarning.classList.toggle("hidden", !message);
  if (message) hdExportWarning.scrollIntoView({ block: "nearest" });
}

async function exportHdCsv(endpoint, filename) {
  const copy = getHdCopyPayload();
  const polished = state.hdPolishSource === JSON.stringify(copy) ? state.hdPolishResult?.polished : null;
  const rows = state.hdRows;
  const body = JSON.stringify({
    rows,
    polished,
    raw_title: copy.raw_title,
    raw_bullets: copy.raw_bullets,
    raw_keywords: copy.raw_keywords,
  });
  try {
    const audit = await requestHdMatrix({
      rows,
      raw_title: polished?.title || copy.raw_title,
      raw_bullets: polished?.bullets || copy.raw_bullets,
      raw_keywords: polished?.backend_keywords || copy.raw_keywords,
    });
    const hits = audit.compliance.hits.length;
    const anomalies = audit.summary.shipping_anomaly_count;
    showHdExportWarning(hits || anomalies
      ? `导出预警 · 剩余合规命中 ${hits} 处，尺寸／重量异常 ${anomalies} 行。CSV 仍可下载。上架前可一键规范异常单位、核对包装尺寸，或修改命中的变体属性和文案。`
      : "");
  } catch (err) {
    showHdExportWarning("导出前的体检未完成。CSV 仍可下载，请在上架前重新体检。");
  }

  try {
    const resp = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const url = URL.createObjectURL(await resp.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  } catch (err) {
    showHdExportWarning(`CSV 导出失败：${err.message}`);
  }
}

document.getElementById("hdExportAmzBtn").addEventListener("click", () => exportHdCsv("api/homedecor/export/amazon.csv", "amazon-homedecor-flatfile.csv"));
document.getElementById("hdExportShopBtn").addEventListener("click", () => exportHdCsv("api/homedecor/export/shopify.csv", "shopify-homedecor-variants.csv"));

/* ---------------- HD Tab 3: Image QA & SKU-Renamed ZIP Packager ---------------- */
async function analyzeImageDataUrl(dataUrl, origName, defaultSku, slot) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      const w = img.naturalWidth;
      const h = img.naturalHeight;
      const cv = document.createElement("canvas");
      cv.width = 64;
      cv.height = 64;
      const ctx = cv.getContext("2d");
      ctx.drawImage(img, 0, 0, 64, 64);
      const pts = [[2, 2], [60, 2], [2, 60], [60, 60]];
      let totalLuma = 0;
      for (const [px, py] of pts) {
        const d = ctx.getImageData(px, py, 1, 1).data;
        totalLuma += 0.299 * d[0] + 0.587 * d[1] + 0.114 * d[2];
      }
      const avgLuma = Math.round(totalLuma / pts.length);
      resolve({
        filename: origName,
        sku: defaultSku,
        slot,
        dataUrl,
        content_b64: dataUrl,
        width: w,
        height: h,
        corner_luma: avgLuma,
        white_bg_ok: avgLuma >= 245,
      });
    };
    img.src = dataUrl;
  });
}

function renderHdImages() {
  const grid = document.getElementById("hdImgGrid");
  const packBtn = document.getElementById("hdPackImgsBtn");
  document.getElementById("hdDownloadZipBtn").classList.add("hidden");
  document.getElementById("hdImgPackSummary").classList.add("hidden");

  if (state.hdImages.length === 0) {
    packBtn.classList.add("hidden");
    return;
  }
  packBtn.classList.remove("hidden");

  const skuOpts = Array.from(new Set(state.hdRows.map((r) => r.sku).filter(Boolean)));
  const slotOpts = ["MAIN", "PT01", "PT02", "PT03", "PT04", "SWATCH"];

  grid.innerHTML = state.hdImages
    .map((im, idx) => {
      const zoomOk = Math.min(im.width, im.height) >= 1000;
      const isMain = im.slot === "MAIN";
      const ratioOk = !isMain || Math.abs(im.width - im.height) <= Math.max(im.width, im.height) * 0.08;
      const bgOk = !isMain || im.white_bg_ok;
      const ext = im.dataUrl.startsWith("data:image/jpeg") ? "jpg" : "png";
      const targetPath = `${im.sku}/${im.sku}.${im.slot}.${ext}`;

      return `
        <div class="img-qa-card">
          <div class="img-qa-thumb"><img src="${im.dataUrl}" alt="${esc(im.filename)}"></div>
          <div class="img-qa-body">
            <div style="font-size:12px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(im.filename)}</div>
            <div class="img-qa-badges">
              <span class="pill-tag ${zoomOk ? "ok" : "bad"}">${im.width}×${im.height} ${zoomOk ? "✓ 满足放大镜" : "✕ 低于1000px"}</span>
              ${isMain ? `<span class="pill-tag ${bgOk ? "ok" : "warn"}">${bgOk ? "✓ 纯白底" : `⚠ 灰底(${im.corner_luma}/255)`}</span>` : ""}
              ${!ratioOk ? `<span class="pill-tag warn">⚠ 非1:1比例</span>` : ""}
            </div>
            <div class="img-qa-selects">
              <select data-img-sku="${idx}">${skuOpts.map((s) => `<option value="${esc(s)}" ${s === im.sku ? "selected" : ""}>${esc(s)}</option>`).join("")}</select>
              <select data-img-slot="${idx}">${slotOpts.map((sl) => `<option value="${sl}" ${sl === im.slot ? "selected" : ""}>${sl}</option>`).join("")}</select>
            </div>
            <div class="img-qa-target" title="${esc(targetPath)}">→ ${esc(targetPath)}</div>
          </div>
        </div>`;
    })
    .join("");

  grid.querySelectorAll("[data-img-sku]").forEach((sel) => {
    sel.addEventListener("change", () => {
      state.hdImages[Number(sel.dataset.imgSku)].sku = sel.value;
      renderHdImages();
    });
  });
  grid.querySelectorAll("[data-img-slot]").forEach((sel) => {
    sel.addEventListener("change", () => {
      state.hdImages[Number(sel.dataset.imgSlot)].slot = sel.value;
      renderHdImages();
    });
  });
}

document.getElementById("hdImgInput").addEventListener("change", async (e) => {
  const files = Array.from(e.target.files || []).slice(0, 20);
  if (!files.length) return;
  const childSku = (state.hdRows.find((r) => r.parent_child === "Child") || state.hdRows[0] || {}).sku || "HD-SKU-01";
  const slots = ["MAIN", "PT01", "PT02", "PT03", "SWATCH"];
  const results = [];
  for (let i = 0; i < files.length; i++) {
    const f = files[i];
    const dataUrl = await new Promise((res) => {
      const fr = new FileReader();
      fr.onload = () => res(fr.result);
      fr.readAsDataURL(f);
    });
    results.push(await analyzeImageDataUrl(dataUrl, f.name, childSku, slots[i] || `PT0${i}`));
  }
  state.hdImages = results;
  renderHdImages();
  e.target.value = "";
});

async function generateDemoHomeDecorImages() {
  const children = state.hdRows.filter((r) => r.parent_child === "Child");
  const sku1 = (children[0] || state.hdRows[0] || {}).sku || "HD-CURT-01-BEI-52X63";
  const sku2 = (children[1] || children[0] || {}).sku || "HD-CURT-01-BEI-52X84";

  function makeCanvasUrl(w, h, bg, label, sub, accent) {
    const cv = document.createElement("canvas");
    cv.width = w;
    cv.height = h;
    const ctx = cv.getContext("2d");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = accent;
    ctx.fillRect(Math.round(w * 0.2), Math.round(h * 0.16), Math.round(w * 0.6), Math.round(h * 0.56));
    ctx.fillStyle = "#0F2942";
    ctx.font = `bold ${Math.round(w * 0.05)}px sans-serif`;
    ctx.textAlign = "center";
    ctx.fillText(label, w / 2, Math.round(h * 0.82));
    ctx.fillStyle = "#64748B";
    ctx.font = `${Math.round(w * 0.032)}px monospace`;
    ctx.fillText(sub, w / 2, Math.round(h * 0.9));
    return cv.toDataURL("image/png");
  }

  const samples = [
    { url: makeCanvasUrl(1200, 1200, "#FFFFFF", "Linen Blackout Main", "1200x1200 White BG", "#D6CEC2"), fn: "微信图片_20261210_白底主图.png", sku: sku1, slot: "MAIN" },
    { url: makeCanvasUrl(1200, 1200, "#D8DDE3", "Grey Background Main", "RGB 218 Non-White", "#8DA290"), fn: "IMG_0821_灰底问题图.png", sku: sku2, slot: "MAIN" },
    { url: makeCanvasUrl(650, 650, "#F8FAFC", "Low Res Detail", "650x650 Fails 1000px", "#C2B9AC"), fn: "手机直拍小图_详情.png", sku: sku1, slot: "PT01" },
    { url: makeCanvasUrl(1200, 1200, "#F5F2EB", "Dimension Spec Diagram", "52x84 in / Fabric Weave", "#4B5563"), fn: "工厂提供_尺寸图.png", sku: sku1, slot: "PT02" },
  ];
  state.hdImages = await Promise.all(samples.map((s) => analyzeImageDataUrl(s.url, s.fn, s.sku, s.slot)));
  renderHdImages();
}

document.getElementById("hdGenDemoImgsBtn").addEventListener("click", generateDemoHomeDecorImages);

document.getElementById("hdPackImgsBtn").addEventListener("click", async () => {
  if (!state.hdImages.length) return;
  const btn = document.getElementById("hdPackImgsBtn");
  btn.disabled = true;
  btn.textContent = "正在体检重命名打包...";
  try {
    const res = await apiJson("api/homedecor/images/pack", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        images: state.hdImages.map((im) => ({
          filename: im.filename,
          sku: im.sku,
          slot: im.slot,
          content_b64: im.content_b64,
          white_bg_ok: im.white_bg_ok,
          corner_luma: im.corner_luma,
        })),
      }),
    });
    const sum = document.getElementById("hdImgPackSummary");
    sum.classList.remove("hidden");
    sum.innerHTML = `
      <div class="metric-cell"><div class="metric-k">已打包图片</div><div class="metric-v">${res.total} 张</div></div>
      <div class="metric-cell"><div class="metric-k">合规通过</div><div class="metric-v" style="color:var(--teal);">${res.passed} 张</div></div>
      <div class="metric-cell"><div class="metric-k">异常拦截/提醒</div><div class="metric-v" style="color:${res.issues_count ? "var(--danger)" : "var(--teal)"};">${res.issues_count} 张</div></div>
      <div class="metric-cell"><div class="metric-k">规范结构</div><div class="metric-v">SKU/SKU.MAIN + CSV</div></div>
    `;
    const dl = document.getElementById("hdDownloadZipBtn");
    dl.href = res.download_url;
    dl.classList.remove("hidden");
    document.getElementById("hdImgStatusInfo").textContent = `✓ 已完成规范重命名打包（内含 image_audit_report.csv），点击右侧即可下载 .zip`;
  } catch (err) {
    document.getElementById("hdImgStatusInfo").textContent = `打包失败：${err.message}`;
  } finally {
    btn.disabled = false;
    btn.textContent = "📦 校验重命名并打包 .zip";
  }
});

async function init() {
  await loadHdPresets();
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
  const params = new URLSearchParams(location.search);
  const qView = params.get("view");
  if (qView && ["homedecor", "workspace", "economics", "batch", "cs", "settings"].includes(qView)) {
    switchView(qView);
  }
  const qHdTab = params.get("hdtab");
  if (qHdTab && ["matrix", "copy", "images"].includes(qHdTab)) {
    switchHdTab(qHdTab);
  }
  const qTab = params.get("tab");
  if (qTab && ["insight", "listing", "social", "logs"].includes(qTab)) {
    switchTab(qTab);
  }
}

init();
