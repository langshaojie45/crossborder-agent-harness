"""Overseas Buyer Customer Service, Review Recovery & B2B RFQ Email Agent with Amazon Policy Guard."""

from __future__ import annotations

import json
import re
from typing import Any

from harness import ModelRouter, load_routing, read_skill

CS_SCENARIOS: list[dict[str, str]] = [
    {"id": "review_recovery", "label": "差评挽回（亚马逊站内信）", "target": "Amazon Buyer-Seller Messaging"},
    {"id": "damage_refund", "label": "破损漏发售后与部分退款", "target": "Amazon / Shopify 客服"},
    {"id": "shipping_delay", "label": "物流延误与清关安抚", "target": "DTC / 跨境独立站客服"},
    {"id": "b2b_rfq", "label": "B2B 外贸大宗询盘与报价回复", "target": "外贸业务开发 / RFQ 邮件"},
]

CS_PRESETS: list[dict[str, Any]] = [
    {
        "id": "cs-review-pump",
        "scenario": "review_recovery",
        "label": "美区 · 饮水机水泵异响 1★ 差评挽回",
        "market": "US",
        "order_id": "114-8923410-5521004",
        "product_name": "Wireless Motion-Sensor Stainless Cat Water Fountain (3.2L)",
        "customer_message": (
            "1★ Review by Sarah M.: Bought this 3 weeks ago for my two cats. The cordless design was nice at first, "
            "but last night the motor started humming loudly in my bedroom and the pump felt slimy inside. "
            "Not worth $40 if the pump fails in under a month!"
        ),
        "policy_stance": "免费补寄全新静音二代磁吸泵（无需退回旧机），附3步拆洗保养图解，诚恳致歉但严禁提改评/删评字眼。",
    },
    {
        "id": "cs-damage-de",
        "scenario": "damage_refund",
        "label": "德区 · 外盒破损+少欧规插头售后",
        "market": "DE",
        "order_id": "302-4419802-1192341",
        "product_name": "Foldable 3-in-1 Qi2 Magnetic Travel Charging Station (15W)",
        "customer_message": (
            "Hallo, mein Paket kam heute stark beschädigt an und das 30W EU-Netzteil fehlt im Karton! "
            "Ich fliege am Freitag in den Urlaub und brauche das Ladegerät dringend. Was machen wir jetzt?"
        ),
        "policy_stance": "致歉并提供两个可选方案：A）24小时内从德国本地仓加急补发 30W 欧规头；B）保留主机直接部分退款 €10 应急购买本地插头。",
    },
    {
        "id": "cs-delay-us",
        "scenario": "shipping_delay",
        "label": "独立站 · 清关延误催单安抚（防拒付）",
        "market": "US",
        "order_id": "SHOP-88412",
        "product_name": "Telescopic Camping Lantern 8000mAh",
        "customer_message": (
            "Order #SHOP-88412 hasn't moved from customs since 6 days ago! Is this a scam? "
            "If I don't get a clear update today I will file a chargeback with my credit card."
        ),
        "policy_stance": "2小时内主动稳住买家防止信用卡拒付（Chargeback）：给出明确清关预计放行时间窗、本地备货兜底重发承诺与 $8 无门槛补偿券。",
    },
    {
        "id": "cs-b2b-rfq",
        "scenario": "b2b_rfq",
        "label": "B2B 德国批发商 · MOQ 500pcs 询盘报价",
        "market": "DE",
        "order_id": "RFQ-2026-DE-09",
        "product_name": "Foldable 3-in-1 Qi2 Magnetic Travel Charging Station (15W)",
        "customer_message": (
            "Dear Sales Team, we operate a chain of 18 consumer electronics retail stores in Munich. "
            "We saw your Qi2 3-in-1 foldable charger and would like to know your FOB Shenzhen / CIF Hamburg pricing "
            "for 500 pcs & 2,000 pcs with CE/UKCA/RoHS certificates, custom logo laser engraving, and sample lead time."
        ),
        "policy_stance": (
            "报出梯度单价（500pcs: FOB Shenzhen $11.80 / CIF Hamburg $12.65；2000pcs: FOB $10.60），"
            "说明 Qi2 + CE/RoHS/REACH 认证齐全，激光镭雕 Logo MOQ 300pcs，打样 5–7 天、大货 18–22 天，支持 30% 定金 + 70% 见提单副本。"
        ),
    },
]


def parse_messaging_banned(skill_markdown: str | None = None) -> list[str]:
    """Parse BANNED_MESSAGING_PHRASES from skills/buyer-messaging-guard.md."""
    text = skill_markdown if skill_markdown is not None else read_skill("buyer-messaging-guard.md")
    banned: list[str] = []
    in_banned = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            in_banned = "BANNED_MESSAGING_PHRASES" in line.upper()
            continue
        if in_banned and line.startswith("- "):
            phrase = line[2:].strip()
            if phrase:
                banned.append(phrase)
    return banned


class BuyerMessageComplianceGuard:
    """Deterministic guard preventing Amazon Buyer-Seller Messaging suspension triggers."""

    @staticmethod
    def validate(subject: str, body: str, scenario: str, skill_markdown: str | None = None) -> dict[str, Any]:
        banned = parse_messaging_banned(skill_markdown)
        combined = f"{subject}\n{body}".lower()
        allow_external = scenario == "b2b_rfq"
        violations: list[dict[str, str]] = []

        for phrase in banned:
            p = phrase.lower()
            if allow_external and p in ("http://", "https://", "gmail.com", "whatsapp", "wechat"):
                continue
            if p in combined:
                violations.append(
                    {
                        "phrase": phrase,
                        "detail": f"检测到买家沟通红线词「{phrase}」，存在触发亚马逊站内信封号/警告风险。",
                    }
                )

        # Regex check for subtle review manipulation phrasing
        subtle_patterns = [
            (r"\b(?:change|update|remove|delete|modify)\b.{0,28}\b(?:review|rating|feedback|comment)\b", "暗示引导买家修改或删除评价"),
            (r"\b(?:leave|give)\b.{0,20}\b(?:5[\s-]*star|positive|good)\b.{0,16}\b(?:review|feedback)\b", "索要五星/好评诱导"),
        ]
        if scenario != "b2b_rfq":
            for pat, desc in subtle_patterns:
                m = re.search(pat, combined)
                if m:
                    violations.append({"phrase": m.group(0), "detail": f"政策风险：{desc}（Amazon Buyer-Seller Policy 禁止）。"})

        return {"passed": len(violations) == 0, "violations": violations}


async def generate_cs_reply(payload: dict[str, Any], router: ModelRouter) -> dict[str, Any]:
    """Generate native buyer reply or B2B RFQ quotation email + policy compliance audit & repair."""
    scenario = str(payload.get("scenario") or "review_recovery").strip()
    market = str(payload.get("market") or "US").strip().upper()
    product_name = str(payload.get("product_name") or "").strip()
    order_id = str(payload.get("order_id") or "").strip()
    customer_message = str(payload.get("customer_message") or "").strip()
    policy_stance = str(payload.get("policy_stance") or "").strip()

    if not customer_message:
        raise ValueError("请输入海外买家消息或询盘内容。")

    lang_map = {"US": "地道美式商务英语", "UK": "地道英式商务英语", "DE": "地道德国商务德语（Sie 敬语）", "JP": "地道日本商务敬语日语"}
    target_lang = lang_map.get(market, "地道英语")
    guard_skill = read_skill("buyer-messaging-guard.md")
    routing = load_routing()

    is_b2b = scenario == "b2b_rfq"
    sys_prompt = (
        "你是有10年一线经验的跨境电商客服总监与资深外贸业务经理。请根据买家来信与我方处理方案，"
        f"起草一封使用「{target_lang}」的回复邮件（附带中文完整译文与沟通策略说明）。\n"
        + (
            "当前为 B2B 外贸询盘报价场景：邮件需包含清晰分点报价表/梯度MOQ、认证说明、交期、付款方式及清晰的下一步打样建议。\n"
            if is_b2b
            else "当前为零售跨境售后/站内信场景：必须严格遵守 Amazon Buyer-Seller Messaging 政策，严禁以任何形式要求修改/删除差评、索要五星好评或引导站外联系。\n"
        )
        + f"\n合规红线参考：\n{guard_skill}\n\n"
        "请严格返回单个合法 JSON 对象：\n"
        '{"subject": "邮件标题", "reply_foreign": "外文正文（分段清晰）", "reply_zh": "中文完整翻译", "strategy_notes": ["处理要点1", "风控要点2"]}'
    )

    user_prompt = (
        f"业务场景：{scenario}\n"
        f"目标站点：{market}\n"
        f"订单/询盘号：{order_id or '未提供'}\n"
        f"涉及产品：{product_name or '未指定'}\n"
        f"买家来信/评论原文：\n{customer_message}\n\n"
        f"我方售后底线/报价政策：{policy_stance or '提供专业解决方案并安抚买家情绪'}\n"
        "请直接输出 JSON 对象。"
    )

    draft, meta1 = await router.chat_json(
        stage="cs_draft",
        model=routing["draft_model"],
        fallback_model=routing["fallback_model"],
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        temperature=0.3,
        max_tokens=3072,
    )

    subject = str(draft.get("subject") or "").strip()
    reply_foreign = str(draft.get("reply_foreign") or "").strip()
    reply_zh = str(draft.get("reply_zh") or "").strip()
    strategy_notes = [str(x).strip() for x in (draft.get("strategy_notes") or []) if str(x).strip()]

    check = BuyerMessageComplianceGuard.validate(subject, reply_foreign, scenario, guard_skill)
    repaired = False
    metrics = [meta1]

    if not check["passed"]:
        repair_prompt = (
            f"刚才生成的外文邮件触发了以下平台合规红线：\n{json.dumps(check['violations'], ensure_ascii=False)}\n\n"
            f"原标题：{subject}\n原正文：\n{reply_foreign}\n\n"
            "请彻底删除所有涉及删评/改评/好评交换或违规站外导流表达，保持真诚专业并保留原解决方案，输出修正后的 JSON："
            '{"subject": "...", "reply_foreign": "...", "reply_zh": "...", "strategy_notes": ["..."]}'
        )
        fixed, meta2 = await router.chat_json(
            stage="cs_repair",
            model=routing["repair_model"],
            fallback_model=routing["fallback_model"],
            system_prompt=sys_prompt,
            user_prompt=repair_prompt,
            temperature=0.2,
            max_tokens=3072,
        )
        metrics.append(meta2)
        subject = str(fixed.get("subject") or subject).strip()
        reply_foreign = str(fixed.get("reply_foreign") or reply_foreign).strip()
        reply_zh = str(fixed.get("reply_zh") or reply_zh).strip()
        if fixed.get("strategy_notes"):
            strategy_notes = [str(x).strip() for x in fixed["strategy_notes"] if str(x).strip()]
        check = BuyerMessageComplianceGuard.validate(subject, reply_foreign, scenario, guard_skill)
        repaired = True

    return {
        "ok": True,
        "scenario": scenario,
        "market": market,
        "subject": subject,
        "reply_foreign": reply_foreign,
        "reply_zh": reply_zh,
        "strategy_notes": strategy_notes,
        "policy_check": check,
        "repaired": repaired,
        "total_cost_rmb": round(sum(float(m.get("cost_rmb") or 0.0) for m in metrics), 6),
        "metrics": metrics,
    }
