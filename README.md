# 跨境出海 Agent Harness 工作台（CrossBorder Agent Harness）

面向跨境电商出海场景的 **端到端 AI Agent 自动化工作台**：将海外竞品评论洞察、本土化多语种上架文案（US/DE/JP/UK）、TikTok 30s 带货脚本、**确定性合规拦截与自愈重写**，以及 **人工审核放行（HitL）** 收敛在同一个可热更新规则的闭环系统内。

> **线上可实时体验入口**：https://101.201.108.202/crossborder/

![跨境出海 Agent Harness 工作台界面预览](docs/workbench_preview.png)

---

## 核心工程亮点（非“聊天框 + 静态连线”）

1. **5 阶段 SSE 实时流式闭环**
   - **Stage 1 · 语料清洗与证据编号**：对买家评论绑定唯一 `[R1]..[Rn]` 溯源标识（支持选填网页参考链接并自动防爬降级）。
   - **Stage 2 · 竞品痛点洞察（强模型）**：提炼 4 大差评痛点分布、改进建议与差异化卖点，强制绑定 `[R#]` 编号，界面点击编号即可核验原文。
   - **Stage 3 · 多语种上架起草（快模型）**：一键生成目标站点标题、五点描述、中文回译、SEO 关键词、A+ 视觉模块及 TikTok 30s 分镜脚本。
   - **Stage 4 / 4b · Python 确定性合规拦截与自动重写**：硬校验高风险违禁词（`100%`、`guaranteed`、`FDA approved`、`best in the world` 等）、标题长度（≤200 字符）、五点数量及 `[R#]` 证据完整性；命中违规立即拦截打回，并按报错清单生成局部补丁触发强模型自动重写与复检。
   - **Stage 5 · 人工审核放行与标准化交付（HitL）**：支持微调文案、锁版放行，并一键导出独立 HTML 选品报告、UTF-8 BOM Excel CSV 与 JSON 业务包。
2. **规则与代码解耦（SOP Skills 热更新）**
   - 所有分析与合规规则沉淀在 [`skills/`](skills/) 目录的 Markdown 文档中（[`review-insight.md`](skills/review-insight.md)、[`listing-localization.md`](skills/listing-localization.md)、[`compliance-guard.md`](skills/compliance-guard.md)）。
   - 运营团队在网页端修改并保存规则后，后端确定性校验器与 Agent Prompt **下次运行立即生效**，无需改动代码。
3. **多模型分级路由与极致轻量化**
   - 对接自建 **Magpie** OpenAI 协议多模型网关，实施 Flash（起草）+ Pro（洞察/修复）+ 兜底模型分层调度，实测全链路单次成本约 **¥0.07–0.11**，服务端常驻内存仅 **38MB**。

---

## 目录结构

```text
crossborder-agent-harness/
├── app.py                   # FastAPI 后端、SQLite 持久化、SSE 流式接口与导出路由
├── harness.py               # ModelRouter、ComplianceHarness 确定性校验与 5 阶段流水线
├── exporters.py             # 独立 HTML 选品报告 & UTF-8 BOM CSV 生成器
├── presets.py               # 美区 / 德区 / 日区 3 套实战跨境商品预设数据集
├── skills/                  # 可在线热更新的 Markdown SOP 规则库
│   ├── review-insight.md
│   ├── listing-localization.md
│   └── compliance-guard.md
├── static/                  # 极简两栏工作台前端（原生 HTML/CSS/JS，零构建依赖）
├── portfolio/               # 个人技术简历、简介与 16:9 汇报 PPT
└── docs/                    # 项目预览图与说明文档
```

---

## 本地运行

```bash
pip install fastapi uvicorn aiohttp pydantic
export MAGPIE_BASE_URL="http://127.0.0.1:8000/v1"
export MAGPIE_API_KEY="your-gateway-key"
python -m uvicorn app:app --host 127.0.0.1 --port 18100
```

---

## 作者

**郎少杰** · 河北东方学院 人工智能专业（大三）  
Email: `langshaojie45@gmail.com` ｜ 手机/微信: `15311719061`
