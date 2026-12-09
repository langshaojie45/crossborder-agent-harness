/**
 * Build 9-slide 16:9 visual-first PowerPoint deck for 郎少杰.
 * Includes real screenshots of desktop tools, Magpie multi-agent routing & cost savings,
 * GitHub profile, live websites, and CrossBorder Agent Harness UI + compliance diff.
 */

const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(
  "C:/Users/qiyvfenlang/.gemini/config/plugins/anthropic-skills/skills/pptx/scripts/apply_theme.js"
);

const PORTFOLIO_DIR = path.resolve(__dirname, "..");
const ASSETS_DIR = path.join(PORTFOLIO_DIR, "assets");
const OUT_PPTX = path.join(PORTFOLIO_DIR, "郎少杰-AI工程与项目能力介绍.pptx");

const IMG_TOOLS = path.join(ASSETS_DIR, "tools_wall.png");
const IMG_MAGPIE_AGENTS = path.join(ASSETS_DIR, "magpie_agents.png");
const IMG_MAGPIE_USAGE = path.join(ASSETS_DIR, "magpie_usage.png");
const IMG_GITHUB = path.join(ASSETS_DIR, "github_profile.png");
const IMG_WORKBENCH = path.join(ASSETS_DIR, "workbench_live.png");
const IMG_DIFF = path.join(ASSETS_DIR, "workbench_diff.png");
const IMG_AIDAILY = path.join(ASSETS_DIR, "ai_daily.png");
const IMG_CREATOR = path.join(ASSETS_DIR, "creator_hub.png");
const IMG_SERVER_PANEL = path.join(ASSETS_DIR, "server_panel.png");
const IMG_NETWORK = path.join(ASSETS_DIR, "network_routing.png");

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
            y: 0.35,
            w: 8.9,
            h: 0.52,
            fontSize: 23,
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
            w: 8.2,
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

  pres.addSection({ title: "个人定位与工具体系" });

  // ==================== SLIDE 1: COVER ====================
  {
    const s = pres.addSlide({ masterName: "COVER_DARK", sectionTitle: "个人定位与工具体系" });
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
    s.addText("个人工具体系、Vibe Coding 工程实践与线上真实产出", {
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

    const tiles = [
      { v: "1 套云端底座", d: "阿里云 Linux + Docker\nMagpie 多模型网关 + Caddy" },
      { v: "4 项线上产出", d: "跨境工作台 · 定时内容工厂\n浏览器 RPA · 全栈资源站" },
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
      hyperlink: { url: "https://101.201.108.202/crossborder/" },
      isTextBox: true,
      margin: 0,
    });

    s.addNotes("开场亮明身份、实测数据、线上工作台与 GitHub 开源地址。");
  }

  // ==================== SLIDE 2: REAL TOOLS WALL + 3 LAYERS ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("日常主力工具实拍：从 AI 协同到云端运维的完整栈", { placeholder: "title" });
    s.addText("桌面高频使用工具按“编排 — 网关 — 工程交付”三层协作，直接服务真实项目产出", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Left: Real Desktop Tools Wall Image
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.3,
      w: 4.35,
      h: 3.74,
      rectRadius: 0.07,
      fill: { color: "0F2942" },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_TOOLS,
      x: 0.63,
      y: 1.38,
      w: 4.19,
      h: 3.58,
      sizing: { type: "contain", w: 4.19, h: 3.58 },
    });

    // Right: 3 Stacked Tool Layer Cards
    const layers = [
      {
        badge: "Layer 1 · Agent & Harness",
        bg: THEME.colors.lt2,
        badgeColor: THEME.colors.accent1,
        title: "Claude Code · Antigravity · DeepSeek Harness · ZCode",
        desc: "通过 Skills/SOP 文档约束行为边界、MCP/CLI 调本地与云端工具、确定性校验+自动重试，摆脱脆弱的静态拖拉拽连线。",
      },
      {
        badge: "Layer 2 · 多模型云端网关",
        bg: THEME.colors.accent4,
        badgeColor: THEME.colors.accent2,
        title: "自建 Magpie 网关 · Claude · DeepSeek · Gemini · Kimi",
        desc: "不绑死单一模型：低成本 Flash 负责清洗与起草，强推理 Pro 负责深度归因与合规修复，支持异常容灾与成本计量。",
      },
      {
        badge: "Layer 3 · 全栈开发与运维",
        bg: THEME.colors.lt2,
        badgeColor: THEME.colors.accent1,
        title: "VS Code · PyCharm · Docker · Playwright · 小程序/DevEco",
        desc: "独立完成 Python (FastAPI/SQLite)、Web 看板、无头浏览器 RPA 与 Linux 容器化部署，具备跨端与生产运维能力。",
      },
    ];

    layers.forEach((ly, i) => {
      const lyY = 1.3 + i * 1.28;
      s.addShape(pres.ShapeType.roundRect, {
        x: 5.1,
        y: lyY,
        w: 4.35,
        h: 1.16,
        rectRadius: 0.06,
        fill: { color: ly.bg },
        shadow: softShadow(),
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: 5.24,
        y: lyY + 0.11,
        w: 1.65,
        h: 0.24,
        rectRadius: 0.04,
        fill: { color: ly.badgeColor },
      });
      s.addText(ly.badge, {
        x: 5.24,
        y: lyY + 0.12,
        w: 1.65,
        h: 0.22,
        fontSize: 9.5,
        bold: true,
        color: C.background1,
        align: "center",
        isTextBox: true,
        margin: 0,
      });
      s.addText(ly.title, {
        x: 5.24,
        y: lyY + 0.4,
        w: 4.08,
        h: 0.24,
        fontSize: 11.5,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(ly.desc, {
        x: 5.24,
        y: lyY + 0.66,
        w: 4.08,
        h: 0.44,
        fontSize: 10,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("左侧直接放自己真实的工作桌面截图，证明每天都在高频使用前沿 AI 工程与全栈开发工具，不是临时凑概念。");
  }

  // ==================== SLIDE 3: MAGPIE MULTI-AGENT INTEGRATION ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("多 Agent 统一接入实拍：6 大工具挂载 40 路模型", { placeholder: "title" });
    s.addText("通过 Magpie 统一接管 Claude Code、Codex、DeepSeek Harness 等主流工具，按场景秒切模型", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Full-width Framed Screenshot Card
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.24,
      w: 8.9,
      h: 2.62,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_MAGPIE_AGENTS,
      x: 0.63,
      y: 1.31,
      w: 8.74,
      h: 2.48,
      sizing: { type: "contain", w: 8.74, h: 2.48 },
    });

    // Bottom 3 Insight Cards
    const agentCards = [
      {
        title: "6 大 Agent 统一接管",
        desc: "Claude Code、Codex、DeepSeek Harness、ZCode、Orca 与 Antigravity CLI 统一走 Magpie 网关入口。",
        bg: THEME.colors.lt2,
        titleColor: C.dk2,
      },
      {
        title: "40 路模型按场景秒切",
        desc: "编码、长上下文与复杂推理按需切换 GLM / Gemini / DeepSeek / Claude 档位，不绑死单一厂商。",
        bg: THEME.colors.accent4,
        titleColor: THEME.colors.accent2,
      },
      {
        title: "本地与云端无缝复用",
        desc: "开发机与云服务器共用 OpenAI 兼容协议与路由策略，新业务项目接入几乎零改造成本。",
        bg: THEME.colors.lt2,
        titleColor: C.dk2,
      },
    ];
    agentCards.forEach((ac, idx) => {
      const ax = 0.55 + idx * 3.03;
      s.addShape(pres.ShapeType.roundRect, {
        x: ax,
        y: 3.98,
        w: 2.84,
        h: 1.1,
        rectRadius: 0.06,
        fill: { color: ac.bg },
        shadow: softShadow(),
      });
      s.addText(ac.title, {
        x: ax + 0.14,
        y: 4.08,
        w: 2.56,
        h: 0.28,
        fontSize: 12.5,
        bold: true,
        color: ac.titleColor,
        isTextBox: true,
        margin: 0,
      });
      s.addText(ac.desc, {
        x: ax + 0.14,
        y: 4.39,
        w: 2.56,
        h: 0.6,
        fontSize: 10.2,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("全幅高清展示 Magpie 统一接管 6 大主流 Coding Agent 与 40 路模型的实拍图，底部 3 张卡片概括统一接入与可迁移性。");
  }

  // ==================== SLIDE 4: MAGPIE USAGE & COST SAVINGS ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("多模型用量观测与智能路由降本实拍（省费 52%）", { placeholder: "title" });
    s.addText("实时追踪多供应商配速与额度趋势，近 30 天通过快/强模型分流智能省费 ¥236.74", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Left Large Framed Screenshot Card
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.24,
      w: 6.42,
      h: 3.68,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_MAGPIE_USAGE,
      x: 0.62,
      y: 1.38,
      w: 6.28,
      h: 3.38,
      sizing: { type: "contain", w: 6.28, h: 3.38 },
    });

    // Right 3 Stacked KPI Cards
    const usageCards = [
      {
        num: "少花 52%",
        sub: "近 30 天省 ¥236.74",
        desc: "常规清洗与起草走低价快模型，高难推理走 Pro，自带企业级控本意识。",
        bg: THEME.colors.accent4,
        numColor: THEME.colors.accent2,
      },
      {
        num: "5h / 7d 监控",
        sub: "多供应商滑动窗口",
        desc: "实时观测 DeepSeek、ChatGPT、Gemini、BigModel 与积分余额配速。",
        bg: THEME.colors.lt2,
        numColor: THEME.colors.accent1,
      },
      {
        num: "容灾防断流",
        sub: "触顶自动切换通道",
        desc: "额度接近上限自动切换备用账号或重置策略，保障流水线持续运行。",
        bg: THEME.colors.lt2,
        numColor: THEME.colors.accent1,
      },
    ];
    usageCards.forEach((uc, idx) => {
      const uy = 1.24 + idx * 1.27;
      s.addShape(pres.ShapeType.roundRect, {
        x: 7.13,
        y: uy,
        w: 2.32,
        h: 1.14,
        rectRadius: 0.06,
        fill: { color: uc.bg },
        shadow: softShadow(),
      });
      s.addText(uc.num, {
        x: 7.25,
        y: uy + 0.08,
        w: 2.08,
        h: 0.28,
        fontSize: 15.5,
        bold: true,
        color: uc.numColor,
        isTextBox: true,
        margin: 0,
      });
      s.addText(uc.sub, {
        x: 7.25,
        y: uy + 0.37,
        w: 2.08,
        h: 0.2,
        fontSize: 10.2,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(uc.desc, {
        x: 7.25,
        y: uy + 0.59,
        w: 2.08,
        h: 0.48,
        fontSize: 9.2,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("单独一页大图展示 Magpie 用量与省费面板（智能路由已省 ¥236.74，少花 52%），数字和曲线全部清晰可读。");
  }

  // ==================== SLIDE 4: VIBE CODING + GITHUB PROOF ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("工程化 Vibe Coding 工作流 & GitHub 实绩", { placeholder: "title" });
    s.addText("不是“随便让 AI 生成几行报错代码”，而是 SOP 约束 → AI 迭代 → 自动化验货的工程闭环", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Left: Real GitHub Profile Screenshot
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.3,
      w: 5.3,
      h: 3.74,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_GITHUB,
      x: 0.61,
      y: 1.36,
      w: 5.18,
      h: 3.62,
      sizing: { type: "contain", w: 5.18, h: 3.62 },
    });

    // Right: 4-Step Vibe Coding Engineering Loop
    const steps = [
      { n: "01", t: "需求拆解与 SOP 先行", d: "先定清晰接口契约、数据边界与 Markdown Skill 规范，再让 Coding Agent 动工。" },
      { n: "02", t: "多 Agent 协同编码", d: "用 Antigravity / Claude Code / DeepSeek Harness 并行完成前后端与脚本构建。" },
      { n: "03", t: "确定性校验与真机复测", d: "跑单元测试、无头浏览器实拍与真实 API 压测，不靠肉眼猜结果。" },
      { n: "04", t: "Git 沉淀与云端上线", d: "脱敏后同步 GitHub & 私有 Gitea，通过 systemd / Docker / Caddy 稳定上线。" },
    ];
    steps.forEach((st, i) => {
      const sy = 1.3 + i * 0.95;
      s.addShape(pres.ShapeType.roundRect, {
        x: 6.05,
        y: sy,
        w: 3.4,
        h: 0.84,
        rectRadius: 0.06,
        fill: { color: i === 2 ? THEME.colors.accent4 : THEME.colors.lt2 },
        shadow: softShadow(),
      });
      s.addShape(pres.ShapeType.roundRect, {
        x: 6.18,
        y: sy + 0.14,
        w: 0.38,
        h: 0.26,
        rectRadius: 0.04,
        fill: { color: i === 2 ? THEME.colors.accent2 : THEME.colors.accent1 },
      });
      s.addText(st.n, {
        x: 6.18,
        y: sy + 0.15,
        w: 0.38,
        h: 0.24,
        fontSize: 10,
        bold: true,
        color: C.background1,
        align: "center",
        isTextBox: true,
        margin: 0,
      });
      s.addText(st.t, {
        x: 6.66,
        y: sy + 0.12,
        w: 2.68,
        h: 0.24,
        fontSize: 12,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(st.d, {
        x: 6.18,
        y: sy + 0.44,
        w: 3.16,
        h: 0.34,
        fontSize: 10,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("用真实 GitHub 主页截图（langshaojie45）配合右侧4步工程化 Vibe Coding 闭环，打消“只会用 AI 糊代码”的顾虑。");
  }

  // ==================== SLIDE 4: CLOUD ARCHITECTURE ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("个人云端生产架构（阿里云 Linux 7x24 运行）", { placeholder: "title" });
    s.addText("低配云主机高效统筹多模型网关、私有代码仓、HTTPS 门户与多套线上业务服务", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Tier 1
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.38,
      w: 2.55,
      h: 3.58,
      rectRadius: 0.08,
      fill: { color: THEME.colors.lt2 },
      line: { color: "CBD5E1", width: 1 },
    });
    s.addText("入口网关与安全运维", { x: 0.7, y: 1.52, w: 2.25, h: 0.32, fontSize: 14, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
    const tier1 = [
      { t: "Caddy HTTPS 网关", s: "自动证书 · SSE 流式透传" },
      { t: "Server Hub 门户", s: "统一入口聚合与健康检测" },
      { t: "Gitea + Docker + systemd", s: "私有代码仓与内存限额隔离" },
      { t: "frps + fail2ban", s: "安全防护与内网设备穿透" },
    ];
    tier1.forEach((item, idx) => {
      const iy = 1.95 + idx * 0.73;
      s.addShape(pres.ShapeType.roundRect, { x: 0.72, y: iy, w: 2.21, h: 0.6, rectRadius: 0.05, fill: { color: C.background1 }, line: { color: "D9E0E8", width: 0.75 } });
      s.addText(item.t, { x: 0.82, y: iy + 0.07, w: 2.0, h: 0.22, fontSize: 11, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
      s.addText(item.s, { x: 0.82, y: iy + 0.31, w: 2.0, h: 0.2, fontSize: 9.5, color: C.accent6, isTextBox: true, margin: 0 });
    });

    s.addShape(pres.ShapeType.rightArrow, { x: 3.18, y: 3.02, w: 0.32, h: 0.26, fill: { color: THEME.colors.accent2 } });

    // Tier 2
    s.addShape(pres.ShapeType.roundRect, {
      x: 3.58,
      y: 1.38,
      w: 2.8,
      h: 3.58,
      rectRadius: 0.08,
      fill: { color: THEME.colors.accent4 },
      line: { color: THEME.colors.accent2, width: 1.2 },
    });
    s.addText("AI 路由与 Harness 核心", { x: 3.74, y: 1.52, w: 2.48, h: 0.32, fontSize: 14, bold: true, color: C.accent2, isTextBox: true, margin: 0 });
    const tier2 = [
      { t: "Magpie 多模型网关 (:8000)", s: "Flash 起草 + Pro 洞察/重写 + 容灾", bg: "FFFFFF" },
      { t: "SOP Rules (Markdown Skills)", s: "评论规范 · 多语种 · 违禁词热更新", bg: "FFFFFF" },
      { t: "Deterministic Harness 校验", s: "[R#] 证据溯源 · 违禁词拦截自愈", bg: THEME.colors.accent5 },
    ];
    tier2.forEach((item, idx) => {
      const iy = 1.98 + idx * 0.96;
      s.addShape(pres.ShapeType.roundRect, { x: 3.74, y: iy, w: 2.48, h: 0.82, rectRadius: 0.06, fill: { color: item.bg }, line: { color: idx === 2 ? THEME.colors.accent3 : "99D3CB", width: 1 } });
      s.addText(item.t, { x: 3.84, y: iy + 0.12, w: 2.28, h: 0.26, fontSize: 11.5, bold: true, color: idx === 2 ? THEME.colors.accent3 : C.dk2, isTextBox: true, margin: 0 });
      s.addText(item.s, { x: 3.84, y: iy + 0.42, w: 2.28, h: 0.28, fontSize: 10, color: C.dk1, isTextBox: true, margin: 0 });
    });

    s.addShape(pres.ShapeType.rightArrow, { x: 6.46, y: 3.02, w: 0.32, h: 0.26, fill: { color: THEME.colors.accent1 } });

    // Tier 3
    s.addShape(pres.ShapeType.roundRect, {
      x: 6.86,
      y: 1.38,
      w: 2.6,
      h: 3.58,
      rectRadius: 0.08,
      fill: { color: THEME.colors.lt2 },
      line: { color: "CBD5E1", width: 1 },
    });
    s.addText("线上运行业务服务", { x: 7.02, y: 1.52, w: 2.28, h: 0.32, fontSize: 14, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
    const tier3 = [
      { t: "1. 跨境出海 Agent 工作台", s: "/crossborder/ · 常驻 38MB", highlight: true },
      { t: "2. AI 每日内容自动工厂", s: "07:00 Cron 抓取+出稿+TTS", highlight: false },
      { t: "3. 创作集 & Playwright RPA", s: "全栈 Docker 站点 + 调度引擎", highlight: false },
      { t: "4. 多端学习与 PDF 管线", s: "规则校验 + WebDAV 自动分发", highlight: false },
    ];
    tier3.forEach((item, idx) => {
      const iy = 1.95 + idx * 0.73;
      s.addShape(pres.ShapeType.roundRect, { x: 7.02, y: iy, w: 2.28, h: 0.6, rectRadius: 0.05, fill: { color: item.highlight ? THEME.colors.accent4 : C.background1 }, line: { color: item.highlight ? THEME.colors.accent2 : "D9E0E8", width: item.highlight ? 1.2 : 0.75 } });
      s.addText(item.t, { x: 7.12, y: iy + 0.07, w: 2.08, h: 0.22, fontSize: 11, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
      s.addText(item.s, { x: 7.12, y: iy + 0.31, w: 2.08, h: 0.2, fontSize: 9.5, color: item.highlight ? C.accent2 : C.accent6, isTextBox: true, margin: 0 });
    });

    s.addNotes("说明所有项目不是本机跑一下，而是统一部署在个人阿里云服务器上协同运行。");
  }

  // ==================== SLIDE 7: SERVER OPS MONITOR & FRP ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("云端 7×24 运维监控与自建内网穿透实拍", { placeholder: "title" });
    s.addText("阿里云 ECS 生产主机实时可观测面板（101.201.108.202/static/server-panel.html）", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.2,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Left Large Framed Server Panel Screenshot
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.22,
      w: 6.1,
      h: 3.86,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_SERVER_PANEL,
      x: 0.63,
      y: 1.3,
      w: 5.94,
      h: 3.7,
      sizing: { type: "contain", w: 5.94, h: 3.7 },
    });

    // Right 3 Stacked Cards
    const opsCards = [
      {
        title: "32 天+ 稳定运行",
        sub: "7 Docker 容器 + 9 项服务",
        desc: "实时监控 CPU、内存、磁盘与 14 天趋势，支持令牌鉴权远程查日志与重启。",
        bg: THEME.colors.lt2,
        titleColor: THEME.colors.accent1,
      },
      {
        title: "Caddy 自动 HTTPS",
        sub: "SSE 透传与同源排障",
        desc: "自动签发短生命周期 TLS 证书，亲手定位并解决 HTTPS 混合内容拦截。",
        bg: THEME.colors.accent4,
        titleColor: THEME.colors.accent2,
      },
      {
        title: "自建 frps 内网穿透",
        sub: "7000/8088 端口互联",
        desc: "配合本地 frpc 打通内网服务与公网联调，叠加 fail2ban SSH 防爆破。",
        bg: THEME.colors.lt2,
        titleColor: THEME.colors.accent1,
      },
    ];
    opsCards.forEach((oc, idx) => {
      const oy = 1.22 + idx * 1.33;
      s.addShape(pres.ShapeType.roundRect, {
        x: 6.82,
        y: oy,
        w: 2.63,
        h: 1.2,
        rectRadius: 0.06,
        fill: { color: oc.bg },
        shadow: softShadow(),
      });
      s.addText(oc.title, {
        x: 6.95,
        y: oy + 0.1,
        w: 2.37,
        h: 0.28,
        fontSize: 13.5,
        bold: true,
        color: oc.titleColor,
        isTextBox: true,
        margin: 0,
      });
      s.addText(oc.sub, {
        x: 6.95,
        y: oy + 0.39,
        w: 2.37,
        h: 0.2,
        fontSize: 10.2,
        bold: true,
        color: C.dk2,
        isTextBox: true,
        margin: 0,
      });
      s.addText(oc.desc, {
        x: 6.95,
        y: oy + 0.62,
        w: 2.37,
        h: 0.5,
        fontSize: 9.4,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("单独一页大图展示阿里云 ECS 2x Retina 运维监控面板：7 个 Docker 容器、14 天资源趋势、Caddy HTTPS 反代排障与自建 frps 内网穿透。");
  }

  // ==================== SLIDE 8: SELF-BUILT CROSSBORDER NETWORK ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "个人定位与工具体系" });
    s.addText("全链路自建跨境网络：规则分流与链式落地实拍", { placeholder: "title" });
    s.addText("独立部署海外服务端节点、多线路中转与自定义订阅规则，保障海外 AI 与出海业务高可用", {
      x: 0.55,
      y: 0.9,
      w: 8.9,
      h: 0.28,
      fontSize: 12.2,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Left Large Framed Clash Verge Screenshot
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.22,
      w: 5.0,
      h: 3.86,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_NETWORK,
      x: 0.63,
      y: 1.3,
      w: 4.84,
      h: 3.7,
      sizing: { type: "contain", w: 4.84, h: 3.7 },
    });

    // Right 3 Stacked Cards
    const netCards = [
      {
        title: "服务端到客户端全链路自建",
        desc: "并非套用现成第三方订阅，而是独立完成海外节点与协议服务端部署（Trojan / UDP）、多线路中转与自定义订阅规则维护。",
        bg: THEME.colors.lt2,
        titleColor: THEME.colors.accent1,
      },
      {
        title: "多策略组精细规则分流",
        desc: "采用规则模式按域名拆分 AI-Chain、Gemini-US、US-Exit 等专属策略组，既保障海外 AI 与跨境平台连通，又不干扰国内及内网服务。",
        bg: THEME.colors.accent4,
        titleColor: THEME.colors.accent2,
      },
      {
        title: "URLTest 择优 + 家宽 Fallback 容灾",
        desc: "主线路走低延迟 IEPL 专线（214–225ms 自动测速择优），风控或波动时通过链式代理自动切换纯净美国住宅/家宽落地出口，确保流水线不断流。",
        bg: THEME.colors.lt2,
        titleColor: THEME.colors.accent1,
      },
    ];
    netCards.forEach((nc, idx) => {
      const ny = 1.22 + idx * 1.33;
      s.addShape(pres.ShapeType.roundRect, {
        x: 5.73,
        y: ny,
        w: 3.72,
        h: 1.2,
        rectRadius: 0.06,
        fill: { color: nc.bg },
        shadow: softShadow(),
      });
      s.addText(nc.title, {
        x: 5.88,
        y: ny + 0.12,
        w: 3.42,
        h: 0.26,
        fontSize: 12.2,
        bold: true,
        color: nc.titleColor,
        isTextBox: true,
        margin: 0,
      });
      s.addText(nc.desc, {
        x: 5.88,
        y: ny + 0.42,
        w: 3.42,
        h: 0.68,
        fontSize: 9.8,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      });
    });

    s.addNotes("单独一页大图展示全链路自建跨境网络：海外服务端节点（Trojan/UDP）、多线路中转订阅规则、AI-Chain/Gemini-US 规则分流以及家宽 Fallback 链式容灾。");
  }

  pres.addSection({ title: "核心线上项目实战" });

  // ==================== SLIDE 5: CASE 01 INSIGHT UI ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "核心线上项目实战" });
    s.addText("核心实战 01：跨境出海工作台（选品洞察与溯源）", { placeholder: "title" });

    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.05,
      w: 5.75,
      h: 3.96,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_WORKBENCH,
      x: 0.62,
      y: 1.12,
      w: 5.61,
      h: 3.82,
      sizing: { type: "contain", w: 5.61, h: 3.82 },
    });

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
      const by = 1.05 + idx * 1.34;
      s.addShape(pres.ShapeType.roundRect, { x: 6.52, y: by, w: 2.93, h: 1.22, rectRadius: 0.06, fill: { color: b.bg }, shadow: softShadow() });
      s.addText(b.title, { x: 6.66, y: by + 0.1, w: 2.65, h: 0.26, fontSize: 12.5, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
      s.addText(b.txt, { x: 6.66, y: by + 0.39, w: 2.65, h: 0.76, fontSize: 10.5, color: C.dk1, isTextBox: true, margin: 0 });
    });

    s.addNotes("展示工作台首页的极简两栏布局、5步流水线进度条、买家情绪占比条和[R#]证据溯源点击机制。");
  }

  // ==================== SLIDE 6: REAL INTERCEPTION DIFF SCREENSHOT + METRICS ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "核心线上项目实战" });
    s.addText("工程护城河：违禁词实时拦截自愈与多语种上架", { placeholder: "title" });

    // Left: Real Workbench Diff & DE Listing Screenshot
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.05,
      w: 5.75,
      h: 3.96,
      rectRadius: 0.06,
      fill: { color: C.background1 },
      line: { color: "CBD5E1", width: 1 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_DIFF,
      x: 0.62,
      y: 1.12,
      w: 5.61,
      h: 3.82,
      sizing: { type: "contain", w: 5.61, h: 3.82 },
    });

    // Right: 3 Stat / Value Callout Cards
    const stats = [
      { num: "自动拦截自愈", label: "德国站实测命中 3 项违禁词", sub: "100% safe / guaranteed 被确定性规则直接拦下并 1 轮重写通过", bg: THEME.colors.accent5, numColor: THEME.colors.accent3 },
      { num: "¥0.07–0.11", label: "单次全链路成本 · 仅 38MB 内存", sub: "Flash 起草 + Pro 洞察/修复分级路由，低配云主机稳定运行", bg: THEME.colors.accent4, numColor: THEME.colors.accent2 },
      { num: "SOP 热更新", label: "运营改 Markdown 即生效", sub: "违禁词与多语种规范完全解耦在规则库中，无需改动任何代码", bg: THEME.colors.lt2, numColor: THEME.colors.accent1 },
    ];
    stats.forEach((st, i) => {
      const sy = 1.05 + i * 1.34;
      s.addShape(pres.ShapeType.roundRect, { x: 6.52, y: sy, w: 2.93, h: 1.22, rectRadius: 0.06, fill: { color: st.bg }, shadow: softShadow() });
      s.addText(st.num, { x: 6.66, y: sy + 0.1, w: 2.65, h: 0.36, fontSize: 18, bold: true, color: st.numColor, isTextBox: true, margin: 0 });
      s.addText(st.label, { x: 6.66, y: sy + 0.48, w: 2.65, h: 0.24, fontSize: 11.5, bold: true, color: C.dk2, isTextBox: true, margin: 0 });
      s.addText(st.sub, { x: 6.66, y: sy + 0.74, w: 2.65, h: 0.42, fontSize: 10, color: C.dk1, isTextBox: true, margin: 0 });
    });

    s.addNotes("这一页直接用德国站折叠磁吸充的真实拦截截图证明：红框划掉的 100% safe 和 guaranteed 是真实运行后被后端 Python 规则拦截并自动重写通过的。");
  }

  // ==================== SLIDE 7: LIVE WEBSITES & PRODUCTION GALLERY ====================
  {
    const s = pres.addSlide({ masterName: "CONTENT_LIGHT", sectionTitle: "核心线上项目实战" });
    s.addText("更多线上真实网站与自动化工程产出", { placeholder: "title" });

    // Top Left: AI Daily Screenshot Card
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 1.02,
      w: 4.32,
      h: 2.86,
      rectRadius: 0.06,
      fill: { color: THEME.colors.lt2 },
      line: { color: "CBD5E1", width: 0.9 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_AIDAILY,
      x: 0.65,
      y: 1.1,
      w: 4.12,
      h: 2.15,
      sizing: { type: "contain", w: 4.12, h: 2.15 },
    });
    s.addText("AI 每日内容自动工厂（101.201.108.202:8080）", {
      x: 0.68,
      y: 3.31,
      w: 4.06,
      h: 0.22,
      fontSize: 11,
      bold: true,
      color: C.dk2,
      isTextBox: true,
      margin: 0,
    });
    s.addText("systemd + Cron 每日 07:00 自动抓取 → LLM 出稿 → TTS 合成 → 推送与 Web 后台", {
      x: 0.68,
      y: 3.54,
      w: 4.06,
      h: 0.28,
      fontSize: 9.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Top Right: Creator Hub Screenshot Card
    s.addShape(pres.ShapeType.roundRect, {
      x: 5.13,
      y: 1.02,
      w: 4.32,
      h: 2.86,
      rectRadius: 0.06,
      fill: { color: THEME.colors.lt2 },
      line: { color: "CBD5E1", width: 0.9 },
      shadow: softShadow(),
    });
    s.addImage({
      path: IMG_CREATOR,
      x: 5.23,
      y: 1.1,
      w: 4.12,
      h: 2.15,
      sizing: { type: "contain", w: 4.12, h: 2.15 },
    });
    s.addText("创作集 · 全栈资源站（/sites/creator-hub/）", {
      x: 5.26,
      y: 3.31,
      w: 4.06,
      h: 0.22,
      fontSize: 11,
      bold: true,
      color: C.dk2,
      isTextBox: true,
      margin: 0,
    });
    s.addText("Docker 容器化部署 · 粉丝公开下载端 + 后台发布管理系统", {
      x: 5.26,
      y: 3.54,
      w: 4.06,
      h: 0.28,
      fontSize: 9.5,
      color: C.accent6,
      isTextBox: true,
      margin: 0,
    });

    // Bottom Strip: Playwright RPA & Multi-user PDF Pipeline
    s.addShape(pres.ShapeType.roundRect, {
      x: 0.55,
      y: 4.02,
      w: 8.9,
      h: 1.04,
      rectRadius: 0.06,
      fill: { color: THEME.colors.accent4 },
      line: { color: "99D3CB", width: 1 },
    });
    s.addText("通用自动化与交付底座（已服务真实生产与终端场景）", {
      x: 0.72,
      y: 4.11,
      w: 8.56,
      h: 0.24,
      fontSize: 11.5,
      bold: true,
      color: C.accent2,
      isTextBox: true,
      margin: 0,
    });
    s.addText(
      "• Playwright 无头浏览器调度引擎：复杂网页状态机 + Worker 队列 + Web 监控面板，可直接迁移用于无开放 API 的海外电商后台 RPA 自动填报。\n" +
        "• 多端学习系统与 PDF 自动化管线：构建“词表规则硬校验 → 无头浏览器高清 PDF 渲染 → WebDAV 自动同步分发”完整文件交付链路。",
      {
        x: 0.72,
        y: 4.38,
        w: 8.56,
        h: 0.6,
        fontSize: 10.5,
        color: C.dk1,
        isTextBox: true,
        margin: 0,
      }
    );

    s.addNotes("这一页展示另外两个直接可访问的真实网站截图（每日内容工厂的连续日期列表 + 全栈创作集），配合底部 RPA 与自动化文档管线说明工程广度。");
  }

  // ==================== SLIDE 8: CLOSING & ONBOARDING ====================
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
        fontSize: 14,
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

    s.addNotes("收尾强调进组即插即用、不拖累团队培养节奏，欢迎随时线上面试并现场改规则验证。");
  }

  await pres.writeFile({ fileName: OUT_PPTX });
  await applyTheme(OUT_PPTX, THEME);
  console.log("12-slide PPTX generated & themed:", OUT_PPTX);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
