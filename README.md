# 跨境出海 Agent Harness 工作台

面向跨境电商运营的工作台，覆盖家居软装变体建档、评论洞察与 Listing 生成、单件利润测算、批量合规排查和买家沟通。接入 Magpie 网关后，可按任务阶段选择模型，并结合规则复检与人工审核完成交付。

[线上体验入口](https://101.201.108.202/crossborder/)

## 旗舰模块《家居软装多变体（SKU）批量建档与合规排雷小助手》

![家居软装多变体 SKU 建档工作台截图](docs/workbench_homedecor.png)

- **工厂表转 SKU 矩阵**。提供窗帘、抱枕套、盖毯三组预设，支持 CSV / XLSX 导入和颜色 × 尺寸组合生成。可在表格内新增、删除和编辑子 SKU，自动刷新厘米／英寸、千克／磅换算、体积重、FBA 尺寸分段和异常统计。对漏填重量单位和疑似小数点错位提供一键修复。
- **单个 SKU 一键测算利润**。点击「算利润」后，自动带入 SKU 名称、变体属性、美元售价、人民币采购成本、包装尺寸和克重，按美国站 Amazon FBA 场景计算广告前利润、净利和盈亏平衡 ACoS。尾程费留空时按计费重估算，可输入实际报价复算。
- **文案排雷与平台建档导出**。按可编辑规则扫描商标、EPA 医疗或杀菌宣称、FTC 纺织成分或认证宣称及夸大表达。支持 AI 改写和复检。导出 Amazon Flat File 或 Shopify Variant CSV 前，显示剩余合规命中数及尺寸／重量异常行数，下载可继续。 [文案排雷界面](docs/workbench_hd_copy.png)
- **商品图体检与 ZIP 打包**。校验 PNG、JPEG、WebP 的像素尺寸、主图比例与放大镜门槛，结合浏览器采样检查主图四角白底。按 SKU 和 MAIN／PT01 等槽位重命名，打包原图和 CSV 体检报告。 [图片体检界面](docs/workbench_images.png)

## 五大核心工作台

| 工作台 | 主要功能 | 界面 |
| --- | --- | --- |
| 家居软装 SKU 建档 | 工厂表导入、父子变体编辑、FBA 尺寸体检、文案排雷、图片打包及平台 CSV 导出 | [SKU 矩阵](docs/workbench_homedecor.png) |
| 商品洞察与内容工作台 | 竞品评论分层采样与证据编号，多语种 Listing、Search Terms、A+ 视觉模块及 TikTok 30 秒脚本，支持 SSE 进度、规则拦截和人工审核 | [改写对比](docs/workbench_diff.png) |
| 利润与 ACoS | 按站点、渠道和包裹参数估算体积重、头程、平台费用、税费、尾程和退货成本，给出盈亏平衡 ACoS 与 GO／CAUTION／KILL 结论 | [利润面板](docs/workbench_econ.png) |
| 多 SKU 批量合规 | 从「设置」进入批量页，导入 SKU 后集中体检、清洗 250 字节 Search Terms、并发修复并导出复检 CSV | [批量处理](docs/workbench_batch.png) |
| 客服与买家沟通 | 按场景生成多语种回复，对 Amazon 站内信的诱导好评、改评和站外引流等表达执行规则校验 | [客服工作台](docs/workbench_cs.png) |

商品洞察以 `[R#]` 绑定评论原文，运营可在审核时核对证据。规则保存在 [SOP 技能目录](skills/)，可在工作台中编辑并在下次运行时生效。模型由 Magpie 按语料处理、洞察、起草、修复和兜底阶段路由。

## 目录结构

```text
crossborder-agent-harness/
├── app.py                   # FastAPI 路由、SQLite 持久化、SSE 与导出
├── harness.py               # 模型路由、合规校验与商品洞察流水线
├── home_decor.py            # 家居软装预设、变体体检、词库扫描、CSV 和图片包
├── economics.py             # 体积重、单件利润与盈亏平衡 ACoS
├── importers.py             # CSV/XLSX、评论采样与商品链接导入
├── cs_agent.py              # 客服回复与买家沟通合规
├── batch_engine.py          # 多 SKU 体检、并发改写与批量导出
├── exporters.py             # HTML 选品报告与 Listing CSV
├── presets.py               # 通用商品与评论示例
├── skills/                  # 可在线更新的 Markdown SOP 和规则
├── static/                  # 原生 HTML、CSS 和 JavaScript
├── tests/
│   └── test_workbench.py    # 标准库 unittest 回归及 API 冒烟测试
├── docs/                    # 工作台界面截图
└── portfolio/               # 项目展示材料与原始截图
```

## 本地运行与验证

运行依赖为 `fastapi`、`uvicorn`、`aiohttp` 和 `pydantic`。CSV／XLSX 读取、PNG／JPEG／WebP 宽高解析、ZIP 打包与测试框架使用 Python 标准库。网页通过 JSON 和 Base64 上传文件。基础运行和测试无需安装 `python-multipart`、`Pillow` 或 `pytest`。

```bash
pip install fastapi uvicorn aiohttp pydantic
python -m uvicorn app:app --host 127.0.0.1 --port 18100
```

本地打开 [工作台](http://127.0.0.1:18100/)。使用 AI 洞察、改写或客服生成前，为进程设置 `MAGPIE_BASE_URL` 和 `MAGPIE_API_KEY`。SKU 体检、利润测算、规则扫描及文件导出可在未配置网关时运行。

```bash
python -m unittest discover -s tests -v
node --check static/app.js
```

测试无需访问 Magpie 或外部网站。路由冒烟优先使用可用的 FastAPI `TestClient`。缺少可选 HTTP 客户端时，测试直接向 ASGI 应用发送请求。Node 仅用于前端语法检查。

## 作者

**郎少杰** · 河北东方学院 人工智能专业（大三）  
Email: `langshaojie45@gmail.com` ｜ 手机/微信: `15311719061`
