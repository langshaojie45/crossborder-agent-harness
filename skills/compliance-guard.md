# 跨境合规与证据溯源校验规则（Compliance & Grounding Guard Skill）

> 适用阶段：Stage 4（Deterministic Harness Validator）  
> 说明：本文件既是给运营团队看的合规 SOP，也是系统后端 **确定性校验器** 实时解析的规则源。在工作台修改并保存本文件后，下一次流水线运行会**立即生效**。

## 业务说明
- 亚马逊、TikTok Shop 及欧美独立站对绝对化用词、医疗功效宣称、虚假官方认证非常敏感，极易触发下架或封店审核。
- 同时，内部 AI 产出必须有真实评论编号 `[R#]` 作为依据，防止大模型“一本正经地编造市场结论”。

## BANNED_PHRASES
- 100%
- guaranteed
- fda approved
- best in the world
- cure
- no.1
- free shipping
- miracle
- lifetime warranty
- zero defect
- 100% safe
- medically proven
- risk-free
- absolut beste
- 100% sicher
- 絶対に壊れない
- 世界一

## STRUCTURAL_RULES
- max_title_length: 200
- required_bullets: 5
- require_evidence_citations: true
- min_pain_points: 4
