/**
 * Build 7-slide 16:9 structured PowerPoint deck for 郎少杰.
 * Strictly follows pptx skill rules: LAYOUT_16x9 (10" x 5.625"), no # in hex,
 * fresh objects per call, scheme colors + applyTheme, and speaker notes on every slide.
 */

const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(
  "C:/Users/qiyvfenlang/.gemini/config/plugins/anthropic-skills/skills/pptx/scripts/apply_theme.js"
);

const PORTFOLIO_DIR = path.resolve(__dirname, "..");
const OUT_PPTX = path.join(PORTFOLIO_DIR, "郎少杰-AI工程与项目能力介绍.pptx");
const WORKBENCH_IMG = path.join(PORTFOLIO_DIR, "assets", "workbench_live.png");

const THEME = {
  name: "MaritimeEngineering",
  headFontFace: "Microsoft YaHei",
  bodyFontFace: "Microsoft YaHei",
  colors: {
    dk1: "182230",
    lt1: "FFFFFF",
    dk2: "0F2942",
    lt2: "F3F6F9",
    accent1: "0F2942",
    accent2: "0D7A6F",
    accent3: "C25E00",
    accent4: "E6F4F2",
    accent5: "FFF4E8",
    accent6: "556375",
    hlink: "0D7A6F",
    folHlink: "0F2942",
  },
};

function softShadow() {
  return { type: "outer", color: "0F2942", blur: 6, offset: 2, angle: 45, opacity: 0.08 };
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.author = "郎少杰";
  pres.company = "河北东方学院 人工智能专业";
  pres.subject = "AI Agent 工程与自动化工作流项目能力介绍";
  pres.title = "郎少杰 - AI工程与项目能力介绍";

  const C = pres.SchemeColor;

  // Define Layouts (Slide Masters in pptxgenjs terminology)
  pres.defineSlideMaster({
    title: "COVER_DARK",
    background: { color: THEME.colors.dk2 },
  });

  pres.defineSlideMaster({
    title: "CONTENT_LIGHT",
    background: { color: THEME.colors.lt1 },
    objects: [
      {
        placeholder: {
          options: {
            name: "title",
            type: "title",
            x: 0.55,
            y: 0.38,
            w: 8.9,
            h: 0.55,
            fontSize: 24,
            bold: true,
            color: THEME.colors.dk2,
            margin: 0,
          },
          text: "",
        },
      },
      {
        text: {
          text: "郎少杰 · 河北东方学院 · GitHub: https://github.com/langshaojie45 · 演示: https://101.201.108.202/crossborder/",
          options: {
            x: 0.55,
            y: 5.26,
            w: 7.8,
            h: 0.25,
            fontSize: 9.5,
            color: THEME.colors.accent6,
            margin: 0,
          },
        },
      },
    ],
    slideNumber: { x: 9.0, y: 5.24, w: 0.45, h: 0.25, fontSize: 9.5, color: THEME.colors.accent6, align: "right" },
  });

  pres.defineSlideMaster({
    title: "CLOSING_DARK",
    background: { color: THEME.colors.dk2 },
  });

  // Section 1: Overview
  pres.addSection({ title: "个人定位与工程能力" });

  // ==================== SLIDE 1: COVER ====================
  {
    const s = pres.addSlide({ masterName: "COVER_DARK", sectionTitle: "个人定位与工程能力" });
    s.addText("AI Agent 工程与自动化工作流", {
      x: 0.65,
      y: 0.85,
      w: 8.7,
      h: 0.75,
      fontSize: 36,
      bold: true,
      color: C.background1,
      isTextBox: true,
      margin: 0,
    });
    s.addText("个人项目实战与工程交付能力汇报", {
      x: 0.65,
      y: 1.62,
      w: 8.7,
      h: 0.42,
      fontSize: 18,
      color: "A8C5E2",
      isTextBox: true,
      margin: 0,
    });
    s.addText("郎少杰  |  河北东方学院 · 人工智能专业（大三）  |  英语 CET-4 / CET-6", {
      x: 0.65,
      y: 2.22,
      w: 8.7,
      h: 0.34,
      fontSize: 13.5,
      bold: true,
      color: "5EEAD4",
      isTextBox: true,
      margin: 0,
    });

    // 3 Metric Tiles
    const tiles = [
      { v: "1 套云端底座", d: "阿里云 Linux + Docker\nMagpie 多模型网关 + Caddy" },
      { v: "4 项线上产出", d: "跨境工作台 · 定时内容工厂\n浏览器 RPA · 多端学习管线" },
      { v: "¥0.07 / 次", d: "跨境全链路实测成本\n常驻内存仅 38MB" },
    ];
    tiles.forEach((t, i) => {
      const tx = 0.65 + i * 2.98;
      s.addShape(pres.ShapeType.roundRect, {
        x: tx,
        y: 2.95,
        w: 2.74,
        h: 1.4,
        rectRadius: 0.08,
        fill: { color: "FFFFFF", transparency: 90 },
        line: { color: "FFFFFF", transparency: 78, width: 1 },
      });
      s.addText(t.v, {
        x: tx + 0.18,
        y: 3.12,
        w: 2.38,
        h: 0.4,
        fontSize: 18,
        bold: true,
        color: C.background1,
        isTextBox: true,
        margin: 0,
      });
      s.addText(t.d, {
        x: tx + 0.18,
        y: 3.58,
        w: 2.38,
        h: 0.65,
        fontSize: 11.5,
        color: "CBD5E1",
        isTextBox: true,
        margin: 0,
      });
    });

    // Live Demo Link Box
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.65,
      y: 4.65,
      w: 8.7,
      h: 0.52,
      rectRadius: 0.06,
      fill: { color: THEME.colors.accent2 },
    });
    s.addText("工作台：https://101.201.108.202/crossborder/   |   GitHub：https://github.com/langshaojie45   |   15311719061", {
      x: 0.72,
      y: 4.74,
      w: 8.56,
      h: 0.34,
      fontSize: 10.5,
      bold: true,
      align: "center",
      color: C.background1,
      hyperlink: { url: "https://github.com/langshaojie45" },
      isTextBox: true,
      margin: 0,
    });

    s.addNotes("开场直接亮明身份与已上线的跨境出海工作台入口，强调不是概念 PPT，而是有云服务器和真实产出的工程实战能力。");
  }

  // ==================== SLIDE 2: TOOLCHAIN (3 COLUMNS) ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工程能力" });
    s.addText("日常主力工具链：三层 AI 工程与交付能力", { placeholder: "title" });
    s.addText("不局限于单轮问答或静态拖拉拽，已形成从 Agent 编排、模型路由到生产运维的完整工作流", {
      x: 0.55,
      y: 0.96,
      w: 8.9,
      h: 0.3,
      fontSize: 13,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    const cols = [
      {
        tag: "Layer 1 · 编排范式",
        title: "Agent 与 Harness 工程",
        bg: THEME.colors.lt2,
        tagBg: THEME.colors.accent1,
        tools: "Claude Code · Antigravity\nDeepSeek Harness · ZCode\nCC Switch · ClawdShelf",
        points: [
          "通过 Skills/SOP 规则文档约束 Agent 行为边界",
          "用 MCP 与 CLI 连接本地脚本及云端环境",
          "用确定性代码校验与自动重写消灭 AI 幻觉",
        ],
      },
      {
        tag: "Layer 2 · 网关与成本",
        title: "多模型网关与分级路由",
        bg: THEME.colors.accent4,
        tagBg: THEME.colors.accent2,
        tools: "自建 Magpie 云端网关\nClaude · DeepSeek Pro/Flash\nGemini · ChatGPT · Kimi · 豆包",
        points: [
          "自部署统一 OpenAI 协议网关，不绑死单家模型",
          "起草走 Flash 快模型，洞察与合规重写走 Pro",
          "内置异常自动容灾切换与 Token 成本实时计量",
        ],
      },
      {
        tag: "Layer 3 · 全栈与运维",
        title: "工程开发与 Linux 上线",
        bg: THEME.colors.lt2,
        tagBg: THEME.colors.accent1,
        tools: "VS Code · PyCharm · Anaconda\nGitHub · 私有 Gitea · Docker\nCaddy · systemd · Playwright · frp",
        points: [
          "FastAPI + Asyncio + SQLite 构建轻量实时后端",
          "Playwright 无头浏览器实现无 API 后台自动化",
          "独立完成反向代理、内存限额调优与 7x24 运维",
        ],
      },
    ];

    cols.forEach((col, i) => {
      const cx = 0.55 + i * 3.05;
      s.addShape(pres.ShapeType.roundRect, {
        x: cx,
        y: 1.42,
        w: 2.82,
        h: 3.58,
        rectRadius: 0.08,
        fill: { color: col.bg },
        shadow: softShadow(),
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: cx + 0.18,
        y: 1.6,
        w: 1.45,
        h: 0.28,
        rectRadius: 0.05,
        fill: { color: col.tagBg },
      });
      s.addText(col.tag, {
        x: cx + 0.18,
        y: 1.62,
        w: 1.45,
        h: 0.24,
        fontSize: 10,
        bold: true,
        color: C.background1,
        align: "center",
        isTextBox: true,
        margin: 0,
      });
      s.addText(col.title, {
        x: cx + 0.18,
        y: 1.98,
        w: 2.46,
        h: 0.34,
        fontSize: 15,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: cx + 0.18,
        y: 2.38,
        w: 2.46,
        h: 0.85,
        rectRadius: 0.05,
        fill: { color: C.background1 },
        line: { color: "D9E0E8", width: 0.75 },
      });
      s.addText(col.tools, {
        x: cx + 0.26,
        y: 2.45,
        w: 2.3,
        h: 0.72,
        fontSize: 10.5,
        bold: true,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });

      const bulletRuns = col.points.map((p, idx) => ({
        text: p,
        options: { bullet: true, breakLine: idx < col.points.length - 1, paraSpaceAfter: 6 },
      }));
      s.addText(bulletRuns, {
        x: cx + 0.18,
        y: 3.36,
        w: 2.46,
        h: 1.5,
        fontSize: 11.5,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("这一页解释日常使用的工具如何形成三层闭环能力：上层用 Harness 与 Skills 管住 AI，中层用 Magpie 控成本与稳定性，底层用 Python/Docker/Playwright 落地。");
  }

  // ==================== SLIDE 3: CLOUD ARCHITECTURE ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工程能力" });
    s.addText("个人云端生产架构（阿里云 Linux 7x24 运行）", { placeholder: "title" });
    s.addText("低配云主机高效统筹多模型网关、私有代码仓、HTTPS 门户与 4 套自动化业务系统", {
      x: 0.55,
      y: 0.96,
      w: 8.9,
      h: 0.3,
      fontSize: 13,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Tier 1: Ingress & Ops
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.45,
      w: 2.55,
      h: 3.52,
      rectRadius: 0.08,
      fill: { color: THEME.colors.lt2 },
      line: { color: "CBD5E1", width: 1 },
    });
    s.addText("入口网关与安全运维", {
      x: 0.7,
      y: 1.6,
      w: 2.25,
      h: 0.32,
      fontSize: 14,
      bold: true,
      color: C.dk2,
      isTextBox: true,
      margin: 0,
    });
    const tier1 = [
      { t: "Caddy HTTPS 网关", s: "自动证书 · SSE 流式透传" },
      { t: "Server Hub 门户", s: "统一入口聚合与健康检测" },
      { t: "Gitea + Docker + systemd", s: "私有代码仓与内存限额隔离" },
      { t: "frps + fail2ban", s: "安全防护与内网设备穿透" },
    ];
    tier1.forEach((item, idx) => {
      const iy = 2.02 + idx * 0.72;
      s.addShape(pres.ShapeType.roundRect, {
        x: 0.72,
        y: iy,
        w: 2.21,
        h: 0.6,
        rectRadius: 0.05,
        fill: { color: C.background1 },
        line: { color: "D9E0E8", width: 0.75 },
      });
      s.addText(item.t, { x: 0.82, y: iy + 0.07, w: 2.0, h: 0.22, fontSize: 11, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
      s.addText(item.s, { x: 0.82, y: iy + 0.31, w: 2.0, h: 0.2, fontSize: 9.5, color: C.accent6, isTextBox: true, margin: 0 });
    });

    // Connector 1 -> 2
    s.addShape(pres.ShapeType.rightArrow, { x: 3.18, y: 3.05, w: 0.32, h: 0.26, fill: { color: THEME.colors.accent2 } });

    // Tier 2: Core AI Engine
    s.addShape(pres.ShapeType.roundRect, {
      x: 3.58,
      y: 1.45,
      w: 2.8,
      h: 3.52,
      rectRadius: 0.08,
      fill: { color: THEME.colors.accent4 },
      line: { color: THEME.colors.accent2, width: 1.2 },
    });
    s.addText("AI 路由与 Harness 核心", {
      x: 3.74,
      y: 1.6,
      w: 2.48,
      h: 0.32,
      fontSize: 14,
      bold: true,
      color: C.accent2,
      isTextBox: true,
      margin: 0,
    });
    const tier2 = [
      { t: "Magpie 多模型网关 (:8000)", s: "Flash 起草 + Pro 洞察/重写 + 容灾", bg: "FFFFFF" },
      { t: "SOP Rules (Markdown Skills)", s: "评论规范 · 多语种 · 违禁词热更新", bg: "FFFFFF" },
      { t: "Deterministic Harness 校验", s: "[R#] 证据溯源 · 违禁词拦截自愈", bg: THEME.colors.accent5 },
    ];
    tier2.forEach((item, idx) => {
      const iy = 2.04 + idx * 0.95;
      s.addShape(pres.ShapeType.roundRect, {
        x: 3.74,
        y: iy,
        w: 2.48,
        h: 0.82,
        rectRadius: 0.06,
        fill: { color: item.bg },
        line: { color: idx === 2 ? THEME.colors.accent3 : "99D3CB", width: 1 },
      });
      s.addText(item.t, {
        x: 3.84,
        y: iy + 0.12,
        w: 2.28,
        h: 0.26,
        fontSize: 11.5,
        bold: true,
        color: idx === 2 ? THEME.colors.accent3 : C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(item.s, { x: 3.84, y: iy + 0.42, w: 2.28, h: 0.28, fontSize: 10, color: C.dk1, isTextBox: true, margin: 0 });
    });

    // Connector 2 -> 3
    s.addShape(pres.ShapeType.rightArrow, { x: 6.46, y: 3.05, w: 0.32, h: 0.26, fill: { color: THEME.colors.accent1 } });

    // Tier 3: 4 Production Services
    s.addShape(pres.ShapeType.roundRect, {
      x: 6.86,
      y: 1.45,
      w: 2.6,
      h: 3.52,
      rectRadius: 0.08,
      fill: { color: THEME.colors.lt2 },
      line: { color: "CBD5E1", width: 1 },
    });
    s.addText("4 套线上运行业务服务", {
      x: 7.02,
      y: 1.6,
      w: 2.28,
      h: 0.32,
      fontSize: 14,
      bold: true,
      color: C.dk2,
      isTextBox: true,
      margin: 0,
    });
    const tier3 = [
      { t: "1. 跨境出海 Agent 工作台", s: "/crossborder/ · 常驻 38MB", highlight: true },
      { t: "2. AI 每日内容自动工厂", s: "07:00 Cron 抓取+出稿+TTS", highlight: false },
      { t: "3. Playwright 调度引擎", s: "无头浏览器 RPA + Worker", highlight: false },
      { t: "4. 多端学习与 PDF 管线", s: "规则校验 + WebDAV 自动分发", highlight: false },
    ];
    tier3.forEach((item, idx) => {
      const iy = 2.02 + idx * 0.72;
      s.addShape(pres.ShapeType.roundRect, {
        x: 7.02,
        y: iy,
        w: 2.28,
        h: 0.6,
        rectRadius: 0.05,
        fill: { color: item.highlight ? THEME.colors.accent4 : C.background1 },
        line: { color: item.highlight ? THEME.colors.accent2 : "D9E0E8", width: item.highlight ? 1.2 : 0.75 },
      });
      s.addText(item.t, { x: 7.12, y: iy + 0.07, w: 2.08, h: 0.22, fontSize: 11, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
      s.addText(item.s, { x: 7.12, y: iy + 0.31, w: 2.08, h: 0.2, fontSize: 9.5, color: item.highlight ? C.accent2 : C.accent6, isTextBox: true, margin: 0 });
    });

    s.addNotes("展示整体服务器架构能力：同一台 2GB 内存阿里云主机上稳定跑网关、容器、代码仓和 4 套业务应用，体现资源控制与架构条理。");
  }

  // Section 2: Production Cases
  pres.addSection({ title: "核心线上项目实战" });

  // ==================== SLIDE 4: CASE 01 LIVE WORKBENCH ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "核心线上项目实战" });
    s.addText("核心实战 01：跨境出海 Agent Harness 工作台", { placeholder: "title" });

    // Left: Real Live Screenshot Frame
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.08,
      w: 5.75,
      h: 3.92,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: WORKBENCH_IMG,
      x: 0.63,
      y: 1.15,
      w: 5.59,
      h: 3.74,
      sizing: { type: "contain", w: 5.59, h: 3.74 },
    });

    // Right: 3 Structured Value Callouts
    const notesRight = [
      {
        title: "贴合出海业务的 5 步流式闭环",
        bg: THEME.colors.lt2,
        txt: "输入卖点与海外买家评论后，自动完成：[R#] 编码 → 4 大痛点归因 → US/DE/JP 多语种 Listing & TikTok 脚本 → 合规拦截重写 → 人工审核放行。",
      },
      {
        title: "拒绝 AI 幻觉：原文可点击溯源",
        bg: THEME.colors.accent4,
        txt: "所有痛点结论强制绑定真实买家评论编号 [R1]..[Rn]，点击即可核对原文；支持内置美/德/日实战预设或粘贴任意商品评论。",
      },
      {
        title: "直接交付业务可用的标准产物",
        bg: THEME.colors.lt2,
        txt: "审核后一键导出独立 HTML 选品报告（微信可打开）、UTF-8 BOM Excel CSV 表格与结构化 JSON，方便直接导入飞书或 ERP。",
      },
    ];
    notesRight.forEach((b, idx) => {
      const by = 1.08 + idx * 1.33;
      s.addShape(pres.ShapeType.roundRect, {
        x: 6.52,
        y: by,
        w: 2.93,
        h: 1.2,
        rectRadius: 0.06,
        fill: { color: b.bg },
        shadow: softShadow(),
      });
      s.addText(b.title, {
        x: 6.66,
        y: by + 0.1,
        w: 2.65,
        h: 0.26,
        fontSize: 12.5,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(b.txt, {
        x: 6.66,
        y: by + 0.39,
        w: 2.65,
        h: 0.74,
        fontSize: 10.5,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("这一页用真实的线上工作台截图说话。演示时重点带看左边场景选择、上面5步进度条和中间的[R#]溯源点击交互。");
  }

  // ==================== SLIDE 5: ENGINEERING MOAT (DIFF + METRICS) ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "核心线上项目实战" });
    s.addText("工程护城河：合规拦截自愈、规则热更新与控成本", { placeholder: "title" });
    s.addText("真实线上实测：第 4 步 Python 确定性校验器拦截高风险违禁词后，1 轮自动重写复检通过", {
      x: 0.55,
      y: 0.96,
      w: 8.9,
      h: 0.3,
      fontSize: 13,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Left Card: Before (Intercepted)
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.42,
      w: 4.3,
      h: 1.92,
      rectRadius: 0.07,
      fill: { color: THEME.colors.accent5 },
      line: { color: "F2D3B3", width: 1.2 },
    });
    s.addText("拦截前初稿（普通 AI / 新手易写出的高风险文案）", {
      x: 0.72,
      y: 1.54,
      w: 3.96,
      h: 0.28,
      fontSize: 12,
      bold: true,
      color: THEME.colors.accent3,
      isTextBox: true,
      margin: 0,
    });
    s.addText(
      "“Wireless Cat Water Fountain, 100% Safe Stainless Steel, Guaranteed Best in the World 45-Day Battery...”",
      {
        x: 0.72,
        y: 1.88,
        w: 3.96,
        h: 0.7,
        fontSize: 12,
        color: "991B1B",
        isTextBox: true,
        margin: 0,
      }
    );
    s.addText("Harness 命中拦截：100% / 100% safe / guaranteed / best in the world", {
      x: 0.72,
      y: 2.7,
      w: 3.96,
      h: 0.45,
      fontSize: 11,
      bold: true,
      color: THEME.colors.accent3,
      isTextBox: true,
      margin: 0,
    });

    // Right Card: After (Auto-repaired)
    s.addShape(pres.ShapeType.roundRect, {
      x: 5.15,
      y: 1.42,
      w: 4.3,
      h: 1.92,
      rectRadius: 0.07,
      fill: { color: THEME.colors.accent4 },
      line: { color: "99D3CB", width: 1.2 },
    });
    s.addText("自愈重写终稿（Pro 模型按诊断补丁修复 · 复检 100% 通过）", {
      x: 5.32,
      y: 1.54,
      w: 3.96,
      h: 0.28,
      fontSize: 12,
      bold: true,
      color: THEME.colors.accent2,
      isTextBox: true,
      margin: 0,
    });
    s.addText(
      "“Wireless Motion-Sensor Cat Water Fountain 3.2L, 304 Stainless Steel Tray, 45-Day Battery, 24dB Quiet Magnetic Pump”",
      {
        x: 5.32,
        y: 1.88,
        w: 3.96,
        h: 0.7,
        fontSize: 12,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      }
    );
    s.addText("核心保障：业务规范保存在 Markdown SOP 中，运营改文档即热更新规则，无需改 Python 代码", {
      x: 5.32,
      y: 2.7,
      w: 3.96,
      h: 0.45,
      fontSize: 11,
      bold: true,
      color: THEME.colors.accent2,
      isTextBox: true,
      margin: 0,
    });

    // Bottom 3 Big Stat Callouts
    const stats = [
      { num: "¥0.07–0.11", label: "单次全链路模型估算成本", sub: "Flash 起草 + Pro 洞察/重写分层路由" },
      { num: "38 MB", label: "线上服务实测常驻内存", sub: "Python FastAPI 轻量运行，无冗余容器" },
      { num: "100% 溯源", label: "痛点结论强制绑定 [R#]", sub: "拦截未引用或编造编号，消除 AI 幻觉" },
    ];
    stats.forEach((st, i) => {
      const sx = 0.55 + i * 3.05;
      s.addShape(pres.ShapeType.roundRect, {
        x: sx,
        y: 3.55,
        w: 2.82,
        h: 1.48,
        rectRadius: 0.07,
        fill: { color: THEME.colors.lt2 },
        shadow: softShadow(),
      });
      s.addText(st.num, {
        x: sx + 0.18,
        y: 3.7,
        w: 2.46,
        h: 0.52,
        fontSize: 26,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(st.label, {
        x: sx + 0.18,
        y: 4.28,
        w: 2.46,
        h: 0.25,
        fontSize: 12,
        bold: true,
        color: C.accent2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(st.sub, {
        x: sx + 0.18,
        y: 4.56,
        w: 2.46,
        h: 0.34,
        fontSize: 10.5,
        color: C.accent6,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("这一页直接回答冯经理最关心的三个工程问题：1. 会不会乱写违禁词？2. 团队接手好不好改规则？3. 跑一次贵不贵、稳不稳？");
  }

  // ==================== SLIDE 6: MORE PRODUCTION OUTPUTS ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "核心线上项目实战" });
    s.addText("更多线上真实产出：定时工厂、浏览器 RPA 与文档管线", { placeholder: "title" });
    s.addText("不仅能做单点 Demo，更具备长期无人值守调度、网页自动化与多端文件交付的生产经验", {
      x: 0.55,
      y: 0.96,
      w: 8.9,
      h: 0.3,
      fontSize: 13,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    const cases = [
      {
        badge: "案例 02 · 无人值守定时",
        title: "AI 每日内容自动化生产工厂",
        stack: "Python · systemd · LLM · TTS · Web 后台",
        desc: "每日 07:00 自动定时执行：抓取行业资讯 → 调用大模型按结构化模板出稿 → 合成语音播报 → 写入历史库并自动推送通知。",
        value: "证明工程能力：定时调度稳定性、日志审计、内存限额控制与持续无人值守交付。",
      },
      {
        badge: "案例 03 · 浏览器自动化",
        title: "Playwright 无头浏览器调度引擎",
        stack: "Playwright · 异步 Worker · Caddy 反代",
        desc: "基于 Playwright 构建复杂多步骤网页状态机与表单自动交互流，结合后台任务调度队列与独立 Web 监控管理面板。",
        value: "出海迁移价值：可直接用于无开放 API 的海外电商后台草稿自动填报、竞品采集与运营 RPA。",
      },
      {
        badge: "案例 04 · 规则校验与分发",
        title: "多端学习系统与 PDF 自动化管线",
        stack: "FastAPI · SQLite · 无头浏览器 PDF · WebDAV",
        desc: "云端运行多用户训练端与 PDF 解析接口；本地构建词表校验 → 高清 PDF 渲染 → WebDAV 自动同步。",
        value: "证明工程能力：服务多名真实终端用户，打通 AI 内容到标准化文档成品的完整链路。",
      },
    ];

    cases.forEach((c, i) => {
      const cy = 1.42 + i * 1.2;
      s.addShape(pres.ShapeType.roundRect, {
        x: 0.55,
        y: cy,
        w: 8.9,
        h: 1.06,
        rectRadius: 0.06,
        fill: { color: THEME.colors.lt2 },
        shadow: softShadow(),
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: 0.72,
        y: cy + 0.14,
        w: 1.75,
        h: 0.28,
        rectRadius: 0.04,
        fill: { color: i === 1 ? THEME.colors.accent2 : THEME.colors.accent1 },
      });
      s.addText(c.badge, {
        x: 0.72,
        y: cy + 0.16,
        w: 1.75,
        h: 0.24,
        fontSize: 10,
        bold: true,
        color: C.background1,
        align: "center",
        isTextBox: true,
        margin: 0,
      });
      s.addText(c.title, {
        x: 2.6,
        y: cy + 0.14,
        w: 3.6,
        h: 0.28,
        fontSize: 14,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(c.stack, {
        x: 6.25,
        y: cy + 0.16,
        w: 3.0,
        h: 0.24,
        fontSize: 10.5,
        bold: true,
        color: C.accent2,
        align: "right",
        isTextBox: true,
        margin: 0,
      });
      s.addText(c.desc + "\n" + c.value, {
        x: 0.72,
        y: cy + 0.48,
        w: 8.55,
        h: 0.52,
        fontSize: 11,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("用另外 3 套真实上线项目证明通用工程底盘，尤其是 Playwright 浏览器自动化对跨境电商无 API 平台后台非常有实战价值。");
  }

  // ==================== SLIDE 7: CLOSING & ONBOARDING ====================
  {
    const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "核心线上项目实战" });
    s.addText("低学习成本进组：如何快速为出海业务产出价值", {
      x: 0.65,
      y: 0.65,
      w: 8.7,
      h: 0.55,
      fontSize: 28,
      bold: true,
      color: C.background1,
      isTextBox: true,
      margin: 0,
    });
    s.addText("不占用团队大量培训精力，入组即可按既定业务痛点直接写工作流并上线验证", {
      x: 0.65,
      y: 1.24,
      w: 8.7,
      h: 0.35,
      fontSize: 14,
      color: "A8C5E2",
      isTextBox: true,
      margin: 0,
    });

    const phases = [
      {
        step: "Day 1–2 · 对齐 SOP",
        title: "梳理现有人工重复流程",
        desc: "跟随业务同学明确高频场景（选品评论分析、多语种 Listing、售后邮件或社媒脚本），将口头规范沉淀为 Markdown Skills 与合规红线。",
      },
      {
        step: "Day 3–5 · 打通输入输出",
        title: "接入企业表格与业务后台",
        desc: "将工作台输入端与贵司评论 CSV、飞书多维表格或 Playwright 采集流接通，保留人工审核卡点，先在小类目上跑出可量化工时节省。",
      },
      {
        step: "Week 2+ · 稳定扩展",
        title: "批量化交付与团队可接手",
        desc: "按效果迭代规则文档与模型路由降本策略，沉淀清晰部署文档与后台入口，保证业务团队随时可自行改规则、可长期接管维护。",
      },
    ];

    phases.forEach((p, i) => {
      const px = 0.65 + i * 2.98;
      s.addShape(pres.ShapeType.roundRect, {
        x: px,
        y: 1.85,
        w: 2.74,
        h: 2.38,
        rectRadius: 0.08,
        fill: { color: "FFFFFF", transparency: 91 },
        line: { color: "FFFFFF", transparency: 76, width: 1 },
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: px + 0.18,
        y: 2.04,
        w: 1.55,
        h: 0.28,
        rectRadius: 0.04,
        fill: { color: THEME.colors.accent2 },
      });
      s.addText(p.step, {
        x: px + 0.18,
        y: 2.06,
        w: 1.55,
        h: 0.24,
        fontSize: 10.5,
        bold: true,
        color: C.background1,
        align: "center",
        isTextBox: true,
        margin: 0,
      });
      s.addText(p.title, {
        x: px + 0.18,
        y: 2.44,
        w: 2.38,
        h: 0.34,
        fontSize: 14.5,
        bold: true,
        color: C.background1,
        isTextBox: true,
        margin: 0,
      });
      s.addText(p.desc, {
        x: px + 0.18,
        y: 2.86,
        w: 2.38,
        h: 1.2,
        fontSize: 11.5,
        color: "DCE7F3",
        isTextBox: true,
        margin: 0,
      });
    });

    s.addShape(pres.ShapeType.roundRect, {
      x: 0.65,
      y: 4.52,
      w: 8.7,
      h: 0.58,
      rectRadius: 0.06,
      fill: { color: "FFFFFF", transparency: 88 },
    });
    s.addText("郎少杰  |  15311719061  |  langshaojie45@gmail.com  |  GitHub：https://github.com/langshaojie45", {
      x: 0.72,
      y: 4.65,
      w: 8.56,
      h: 0.32,
      fontSize: 10.8,
      bold: true,
      align: "center",
      color: "5EEAD4",
      hyperlink: { url: "https://github.com/langshaojie45" },
      isTextBox: true,
      margin: 0,
    });

    s.addNotes("收尾强调进组后的实际节奏：不拖泥带水，前两天对齐 SOP，一周内接通业务数据跑出首批产出。");
  }

  await pres.writeFile({ fileName: OUT_PPTX });
  await applyTheme(OUT_PPTX, THEME);
  console.log("PPTX generated & themed:", OUT_PPTX);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
