# 多语种上架与社媒文案 SOP 规范（Listing & Social Localization Skill）

> 适用阶段：Stage 3（Localization Drafter Agent）  
> 核心目标：将产品卖点与 Stage 2 竞品痛点洞察转化为地道、符合目标站点习惯且可直接上架的 Listing 与短视频脚本。

## 1. 目标站点语言规范
- **US / UK**：地道美式/英式母语表达，动词开头、利益点前置（Benefit-first），避免中式直译（如不要用 `high quality`、`very good` 等空词）。
- **DE**：严谨德语，注意复合名词规范与技术参数/安规表述（如 TÜV/CE 合规场景感、材质耐用性）。
- **JP**：自然礼貌的日文商业表达（です・ます体或电商简洁体），突出细节体验、静音、收纳与安心感。

## 2. 结构硬性要求
1. **Title（商品标题）**：严格控制在 **200 字符以内**，包含核心品类词 + 关键差异化卖点 + 适用场景/规格。
2. **Bullet Points（五点描述）**：**严格输出 5 条**，每条精炼控制在 120–180 字符。每条采用 `[ALL-CAPS HEADER OR SHORT HOOK] - 具体场景化利益点` 结构，优先回应 Stage 2 发现的竞品痛点（如“免拆洗结构”、“低分贝水泵”、“原装欧规插头”）。
3. **A+ 页面模块大纲**：给出 3 个模块（痛点对比图、核心技术拆解图、场景信任背书），每条一句话概括。
4. **Backend Search Terms**：提炼高意图长尾检索词（逗号或空格分隔，不重复标题词）。
5. **TikTok / Reels 30秒带货脚本**：包含前 3 秒黄金 Hook（直接戳中竞品差评痛点）、3 段简明分镜、结尾行动号召与标签。
6. **中文回译摘要**：为国内运营和审核主管提供简明扼要的中文核心翻译（每条 1 句话），方便快速拍板。

## 3. 必须输出的 JSON 结构
请严格输出合法 JSON：
```json
{
  "target_language": "en-US",
  "title": "目标语言商品标题（<=200字符）",
  "title_zh": "标题中文回译",
  "bullets": [
    "五点描述 1",
    "五点描述 2",
    "五点描述 3",
    "五点描述 4",
    "五点描述 5"
  ],
  "bullets_zh": [
    "五点 1 中文回译",
    "五点 2 中文回译",
    "五点 3 中文回译",
    "五点 4 中文回译",
    "五点 5 中文回译"
  ],
  "aplus_modules": [
    {"module_title": "模块1标题", "visual_brief": "视觉画面建议", "copy": "模块核心文案"}
  ],
  "backend_keywords": "search keyword 1, search keyword 2, ...",
  "tiktok_script": {
    "hook_3s": "前3秒强痛点开场（目标语言 + 中文备注）",
    "storyboard": [
      {"time": "0-5s", "visual": "画面", "voiceover": "口播文案"},
      {"time": "5-20s", "visual": "画面", "voiceover": "口播文案"},
      {"time": "20-30s", "visual": "画面", "voiceover": "口播文案"}
    ],
    "hashtags": ["#Tag1", "#Tag2", "#Tag3", "#Tag4"]
  }
}
```
