"""Deterministic cross-border unit economics, landed cost & break-even ACoS engine."""

from __future__ import annotations

from typing import Any

MARKET_PROFILES: dict[str, dict[str, Any]] = {
    "US": {"currency": "USD", "symbol": "$", "fx_to_cny": 7.25, "vat_rate": 0.0, "default_duty": 0.03},
    "DE": {"currency": "EUR", "symbol": "€", "fx_to_cny": 7.85, "vat_rate": 0.19, "default_duty": 0.04},
    "UK": {"currency": "GBP", "symbol": "£", "fx_to_cny": 9.15, "vat_rate": 0.20, "default_duty": 0.04},
    "JP": {"currency": "JPY", "symbol": "¥", "fx_to_cny": 0.048, "vat_rate": 0.10, "default_duty": 0.03},
}

PLATFORM_FEES: dict[str, dict[str, float]] = {
    "Amazon FBA": {"referral_pct": 0.15, "fixed_usd": 0.0},
    "TikTok Shop": {"referral_pct": 0.06, "fixed_usd": 0.0},
    "AliExpress": {"referral_pct": 0.08, "fixed_usd": 0.0},
    "Shopify 独立站": {"referral_pct": 0.029, "fixed_usd": 0.30},
}

SHIPPING_CHANNELS: dict[str, dict[str, Any]] = {
    "air_ddp": {"label": "空派 DDP（约 7–10 天）", "rate_cny_per_kg": 38.0, "dim_divisor": 6000.0},
    "sea_fast": {"label": "快船海派（约 14–22 天）", "rate_cny_per_kg": 16.0, "dim_divisor": 6000.0},
    "express": {"label": "商业快递 DHL/UPS（约 3–5 天）", "rate_cny_per_kg": 58.0, "dim_divisor": 5000.0},
}


def _pct(num: float, denom: float) -> float:
    return round((num / denom) * 100.0, 2) if denom > 0 else 0.0


def _evaluate_return_rate(
    price: float,
    vat_factor: float,
    referral_pct: float,
    fixed_fee: float,
    cogs_foreign: float,
    first_mile_foreign: float,
    customs_foreign: float,
    fba_fee: float,
    acos: float,
    return_rate: float,
    unsellable_ratio: float,
    return_proc_fee: float,
    fx_rate: float,
) -> dict[str, float]:
    """Compute exact P&L numbers for a given return rate."""
    vat_foreign = price * vat_factor
    platform_fee = price * referral_pct + fixed_fee
    return_loss = price * return_rate * unsellable_ratio + return_rate * return_proc_fee
    profit_before_ads = (
        price - vat_foreign - cogs_foreign - first_mile_foreign - customs_foreign - platform_fee - fba_fee - return_loss
    )
    ad_spend = price * acos
    net_profit = profit_before_ads - ad_spend
    return {
        "vat_foreign": vat_foreign,
        "platform_fee": platform_fee,
        "return_loss": return_loss,
        "profit_before_ads": profit_before_ads,
        "ad_spend": ad_spend,
        "net_profit": net_profit,
        "net_profit_cny": net_profit * fx_rate,
        "net_margin_pct": _pct(net_profit, price),
        "break_even_acos_pct": _pct(profit_before_ads, price),
    }


def calculate_unit_economics(payload: dict[str, Any]) -> dict[str, Any]:
    """Calculate cross-border SKU unit economics, break-even ACoS, and return sensitivity."""
    market = str(payload.get("market") or "US").strip().upper()
    m_cfg = MARKET_PROFILES.get(market, MARKET_PROFILES["US"])

    platform = str(payload.get("platform") or "Amazon FBA").strip()
    p_cfg = PLATFORM_FEES.get(platform, PLATFORM_FEES["Amazon FBA"])

    channel = str(payload.get("shipping_channel") or "air_ddp").strip()
    s_cfg = SHIPPING_CHANNELS.get(channel, SHIPPING_CHANNELS["air_ddp"])

    fx_rate = float(payload.get("fx_rate") or m_cfg["fx_to_cny"])
    if fx_rate <= 0:
        fx_rate = m_cfg["fx_to_cny"]

    price = max(0.01, float(payload.get("selling_price") or 39.99))
    cost_cny = max(0.0, float(payload["cost_cny"] if payload.get("cost_cny") is not None else 38.0))
    packaging_cny = max(0.0, float(payload["packaging_cny"] if payload.get("packaging_cny") is not None else 3.5))
    actual_kg = max(0.001, float(payload.get("weight_kg") or 0.65))

    length_cm = max(0.0, float(payload.get("length_cm") or 24.0))
    width_cm = max(0.0, float(payload.get("width_cm") or 18.0))
    height_cm = max(0.0, float(payload.get("height_cm") or 14.0))
    dim_divisor = float(s_cfg["dim_divisor"])
    dim_kg = (length_cm * width_cm * height_cm) / dim_divisor if (length_cm and width_cm and height_cm) else 0.0
    billable_kg = max(actual_kg, dim_kg)

    freight_rate_cny = float(payload.get("freight_rate_cny") or s_cfg["rate_cny_per_kg"])
    first_mile_cny = billable_kg * max(0.0, freight_rate_cny)
    customs_rate = max(0.0, min(0.5, float(payload.get("customs_rate_pct") if payload.get("customs_rate_pct") is not None else m_cfg["default_duty"] * 100) / 100.0))
    customs_cny = (cost_cny + packaging_cny) * customs_rate

    vat_rate = max(0.0, min(0.5, float(payload.get("vat_rate_pct") if payload.get("vat_rate_pct") is not None else m_cfg["vat_rate"] * 100) / 100.0))
    vat_factor = vat_rate / (1.0 + vat_rate) if vat_rate > 0 else 0.0

    referral_pct = max(0.0, min(0.5, float(payload.get("referral_pct") if payload.get("referral_pct") is not None else p_cfg["referral_pct"] * 100) / 100.0))
    # Convert fixed USD fee to target currency
    fixed_fee = (p_cfg["fixed_usd"] * 7.25) / fx_rate if p_cfg["fixed_usd"] > 0 else 0.0

    fba_fee = payload.get("fba_fee")
    if fba_fee is None or float(fba_fee) < 0:
        # Realistic rough fallback by billable weight when user hasn't entered fulfillment fee
        usd_est = 3.6 + max(0.0, billable_kg - 0.25) * 3.8
        fba_fee = (usd_est * 7.25) / fx_rate
    else:
        fba_fee = float(fba_fee)

    return_rate = max(0.0, min(0.5, float(payload.get("return_rate_pct") if payload.get("return_rate_pct") is not None else 6.0) / 100.0))
    unsellable_ratio = max(0.0, min(1.0, float(payload.get("unsellable_ratio_pct") if payload.get("unsellable_ratio_pct") is not None else 45.0) / 100.0))
    return_proc_fee = max(0.0, float(payload.get("return_proc_fee") if payload.get("return_proc_fee") is not None else (2.5 * 7.25 / fx_rate)))
    acos = max(0.0, min(1.0, float(payload.get("acos_pct") if payload.get("acos_pct") is not None else 15.0) / 100.0))

    cogs_foreign = (cost_cny + packaging_cny) / fx_rate
    first_mile_foreign = first_mile_cny / fx_rate
    customs_foreign = customs_cny / fx_rate

    res = _evaluate_return_rate(
        price=price,
        vat_factor=vat_factor,
        referral_pct=referral_pct,
        fixed_fee=fixed_fee,
        cogs_foreign=cogs_foreign,
        first_mile_foreign=first_mile_foreign,
        customs_foreign=customs_foreign,
        fba_fee=fba_fee,
        acos=acos,
        return_rate=return_rate,
        unsellable_ratio=unsellable_ratio,
        return_proc_fee=return_proc_fee,
        fx_rate=fx_rate,
    )

    landed_cost_cny = cost_cny + packaging_cny + first_mile_cny + customs_cny
    roi_pct = _pct(res["net_profit_cny"], landed_cost_cny)

    # Closed-form break-even & 20%-margin target selling prices
    fixed_foreign = cogs_foreign + first_mile_foreign + customs_foreign + fixed_fee + fba_fee + (return_rate * return_proc_fee)
    keep_ratio = 1.0 - vat_factor - referral_pct - acos - (return_rate * unsellable_ratio)
    break_even_price = round(fixed_foreign / keep_ratio, 2) if keep_ratio > 0.02 else None
    target_price_20 = round(fixed_foreign / (keep_ratio - 0.20), 2) if keep_ratio > 0.22 else None

    # Verdict & veteran levers
    margin_pct = res["net_margin_pct"]
    be_acos = res["break_even_acos_pct"]
    ad_headroom = be_acos - (acos * 100.0)
    if margin_pct >= 15.0 and ad_headroom >= 8.0:
        verdict = "GO"
        verdict_label = "建议立项上架 (GO)"
        verdict_summary = f"净利率 {margin_pct:.1f}%，广告盈亏平衡点 ACoS {be_acos:.1f}%（当前预算余量 {ad_headroom:.1f}%），抗退货与抗投放波动能力强。"
    elif margin_pct >= 5.0:
        verdict = "CAUTION"
        verdict_label = "谨慎推进 / 需调价优化 (CAUTION)"
        verdict_summary = f"净利率 {margin_pct:.1f}% 偏薄，盈亏平衡 ACoS 为 {be_acos:.1f}%；若广告或退货小幅波动即可能转亏，建议先降材积/调高客单或压低采购价。"
    else:
        verdict = "KILL"
        verdict_label = "高风险亏本 / 建议放弃或重构 (KILL)"
        verdict_summary = f"当前预估净利率仅 {margin_pct:.1f}%（广告打平上限 {be_acos:.1f}%），在平台佣金、尾程与退货损耗下极易赔本赚吆喝。"

    insights: list[str] = []
    if dim_kg > actual_kg * 1.2:
        excess_cny = (dim_kg - actual_kg) * freight_rate_cny
        insights.append(
            f"检测到明显「抛货体积重」：实际重 {actual_kg:.2f}kg vs 体积重 {dim_kg:.2f}kg，头程多掏 ¥{excess_cny:.1f}/件。压缩包装高度 15% 可直接省运费。"
        )
    if be_acos < 25.0:
        insights.append(
            f"广告盈亏平衡 ACoS 仅 {be_acos:.1f}%（行业健康线一般 >= 28%），新品冷启动期竞价空间较紧，建议通过差异化卖点提价或捆绑配件拉高客单。"
        )
    if return_rate >= 0.08:
        insights.append(
            f"退货率 {return_rate*100:.1f}% 对净利吞噬达 {m_cfg['symbol']}{res['return_loss']:.2f}/单（约 ¥{res['return_loss']*fx_rate:.1f}），务必在详情页首图与五点前置排除常见差评误解。"
        )
    if target_price_20 and target_price_20 > price:
        insights.append(
            f"若目标锁定 20% 纯净利率，建议定价上探至 {m_cfg['symbol']}{target_price_20:.2f}（或通过快船海派替空派节省头程）。"
        )
    if not insights:
        insights.append("各项成本结构健康：材积重比可控，广告容错空间充足，可配合合规 Listing 与 TikTok 素材稳步放量。")

    sensitivity = []
    for r_pct in (3.0, 6.0, 10.0, 15.0):
        sim = _evaluate_return_rate(
            price=price,
            vat_factor=vat_factor,
            referral_pct=referral_pct,
            fixed_fee=fixed_fee,
            cogs_foreign=cogs_foreign,
            first_mile_foreign=first_mile_foreign,
            customs_foreign=customs_foreign,
            fba_fee=fba_fee,
            acos=acos,
            return_rate=r_pct / 100.0,
            unsellable_ratio=unsellable_ratio,
            return_proc_fee=return_proc_fee,
            fx_rate=fx_rate,
        )
        sensitivity.append(
            {
                "return_rate_pct": r_pct,
                "net_profit_foreign": round(sim["net_profit"], 2),
                "net_profit_cny": round(sim["net_profit_cny"], 2),
                "net_margin_pct": sim["net_margin_pct"],
                "break_even_acos_pct": sim["break_even_acos_pct"],
            }
        )

    breakdown = [
        {"key": "cogs", "label": "采购+包材+关税", "cny": round(cost_cny + packaging_cny + customs_cny, 2), "pct_of_price": _pct(cogs_foreign + customs_foreign, price)},
        {"key": "first_mile", "label": "头程物流运费", "cny": round(first_mile_cny, 2), "pct_of_price": _pct(first_mile_foreign, price)},
        {"key": "platform", "label": "平台佣金+VAT税", "cny": round((res["platform_fee"] + res["vat_foreign"]) * fx_rate, 2), "pct_of_price": _pct(res["platform_fee"] + res["vat_foreign"], price)},
        {"key": "fba", "label": "尾程派送 (FBA)", "cny": round(fba_fee * fx_rate, 2), "pct_of_price": _pct(fba_fee, price)},
        {"key": "returns", "label": "退货损耗折算", "cny": round(res["return_loss"] * fx_rate, 2), "pct_of_price": _pct(res["return_loss"], price)},
        {"key": "ads", "label": "广告投放 (ACoS)", "cny": round(res["ad_spend"] * fx_rate, 2), "pct_of_price": _pct(res["ad_spend"], price)},
        {"key": "profit", "label": "预估净利润", "cny": round(res["net_profit_cny"], 2), "pct_of_price": margin_pct},
    ]

    return {
        "market": market,
        "currency": m_cfg["currency"],
        "symbol": m_cfg["symbol"],
        "fx_rate": fx_rate,
        "platform": platform,
        "shipping_channel": channel,
        "shipping_label": s_cfg["label"],
        "selling_price": round(price, 2),
        "actual_weight_kg": round(actual_kg, 3),
        "dim_weight_kg": round(dim_kg, 3),
        "billable_weight_kg": round(billable_kg, 3),
        "is_volumetric": dim_kg > actual_kg * 1.05,
        "landed_cost_cny": round(landed_cost_cny, 2),
        "first_mile_cny": round(first_mile_cny, 2),
        "profit_before_ads_foreign": round(res["profit_before_ads"], 2),
        "fba_fee": round(fba_fee, 2),
        "net_profit_foreign": round(res["net_profit"], 2),
        "net_profit_cny": round(res["net_profit_cny"], 2),
        "net_margin_pct": margin_pct,
        "roi_pct": roi_pct,
        "break_even_acos_pct": be_acos,
        "break_even_price": break_even_price,
        "target_price_20pct": target_price_20,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "verdict_summary": verdict_summary,
        "insights": insights,
        "breakdown": breakdown,
        "return_sensitivity": sensitivity,
    }
