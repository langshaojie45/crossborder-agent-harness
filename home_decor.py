"""Home-decor & soft-furnishings multi-SKU matrix builder, imperial/FBA auditor, IP/EPA/FTC guard, and stdlib image packager."""

from __future__ import annotations

import base64
import csv
import io
import json
import math
import re
import struct
import time
import uuid
import zipfile
from typing import Any

from harness import ComplianceHarness, ModelRouter, load_routing, read_skill
from importers import _to_float, read_tabular_dicts

CM_TO_INCH = 0.3937007874
KG_TO_LB = 2.20462262185
KG_TO_OZ = 35.27396195

CATEGORY_LABELS: dict[str, str] = {
    "IP_TRADEMARK": "商标侵权风险 (IP)",
    "EPA_MEDICAL": "EPA 杀菌/医疗宣称",
    "FTC_TEXTILE_CERT": "FTC 纺织成分/认证风险",
    "EXAGGERATED": "绝对化与虚假夸大词",
}

COLOR_CODE_MAP: dict[str, str] = {
    "亚麻米白": "BEI",
    "米白": "BEI",
    "ivory": "IVR",
    "beige": "BEI",
    "oatmeal": "OAT",
    "燕麦灰": "OAT",
    "雾霾蓝": "BLU",
    "slate blue": "BLU",
    "navy": "NVY",
    "深海蓝": "NVY",
    "olive": "OLV",
    "鼠尾草绿": "SAG",
    "sage green": "SAG",
    "charcoal": "CHR",
    "炭黑灰": "CHR",
    "cream": "CRM",
    "奶油白": "CRM",
    "terracotta": "TER",
    "焦糖棕": "BRN",
}


HOME_DECOR_PRESETS: list[dict[str, Any]] = [
    {
        "id": "curtain-linen",
        "label": "亚麻质感遮光窗帘 · 9 变体",
        "parent_sku": "HD-CURT-01",
        "product_name": "亚麻质感高克重遮光窗帘（双片装 · 挂钩/穿杆两用）",
        "product_name_en": "Heavyweight Linen Textured Room-Darkening Curtains 2 Panels",
        "market": "US",
        "platform": "Amazon FBA",
        "raw_selling_points": (
            "IKEA style 极简北欧风重磅亚麻混纺遮光窗帘（含 bamboo 竹纤维混纺面料，320GSM）；"
            "背面带可拆洗 Velcro 魔术贴绑带；100% blackout 隔热遮光 + antibacterial 抗菌防螨 + mold-proof 防霉；"
            "附带调节挂钩，支持穿杆、韩褶、挂环三种装法，垂感好、never fade 永不褪色。"
        ),
        "raw_title": "IKEA Style Linen Bamboo Blackout Curtains 2 Panels, 100% Blackout Antibacterial & Mold-Proof Drapes with Velcro Tiebacks",
        "raw_bullets": [
            "100% Blackout & Heat Insulation: Heavy 320GSM bamboo linen weave blocks sunlight completely and helps cure insomnia.",
            "Antibacterial & Mold-Proof Fabric: Special coating stays hygienic in humid bedrooms with zero mildew.",
            "Convenient Velcro Tiebacks Included: Easily hold curtains open with sewn-in Velcro straps.",
            "Minimalist Scandinavian IKEA Style: Matches modern living room, nursery, and patio sliding doors.",
            "100% Safe & Never Fade: Guaranteed colorfast after 50+ machine washes.",
        ],
        "raw_keywords": "blackout curtains, linen drapes bamboo curtains, ikea curtains, antibacterial window curtain, bedroom drapes drapes",
        "rows": [
            {"sku": "HD-CURT-01", "parent_child": "Parent", "parent_sku": "", "color": "", "size": "", "pkg_dims": "", "weight": "", "price": "", "cost_cny": "", "notes": "父体母ASIN，仅承载共性文案与变体关系"},
            {"sku": "HD-CURT-01-BEI-52X63", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "亚麻米白 / Oatmeal Beige", "size": "52×63 in (2 Panels)", "pkg_dims": "34*26*6 cm", "weight": "1.15 kg", "price": 34.99, "cost_cny": 56, "notes": "常规短窗"},
            {"sku": "HD-CURT-01-BEI-52X84", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "亚麻米白 / Oatmeal Beige", "size": "52×84 in (2 Panels)", "pkg_dims": "36*28*7 cm", "weight": "1.52 kg", "price": 42.99, "cost_cny": 68, "notes": "主推标准层高"},
            {"sku": "HD-CURT-01-BEI-52X108", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "亚麻米白 / Oatmeal Beige", "size": "52×108 in (2 Panels)", "pkg_dims": "48*34*10 cm", "weight": "2.05 kg", "price": 54.99, "cost_cny": 86, "notes": "挑高大尺寸，注意折叠边长"},
            {"sku": "HD-CURT-01-SAG-52X63", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "鼠尾草绿 / Sage Green", "size": "52×63 in (2 Panels)", "pkg_dims": "34*26*6 cm", "weight": "1150", "price": 34.99, "cost_cny": 56, "notes": "工厂手填漏写单位 g"},
            {"sku": "HD-CURT-01-SAG-52X84", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "鼠尾草绿 / Sage Green", "size": "52×84 in (2 Panels)", "pkg_dims": "36*28*7 cm", "weight": "1.52 kg", "price": 42.99, "cost_cny": 68, "notes": ""},
            {"sku": "HD-CURT-01-SAG-52X108", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "鼠尾草绿 / Sage Green", "size": "52×108 in (2 Panels)", "pkg_dims": "48*34*10 cm", "weight": "2.05 kg", "price": 54.99, "cost_cny": 86, "notes": ""},
            {"sku": "HD-CURT-01-CHR-52X63", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "炭黑灰 / Charcoal", "size": "52×63 in (2 Panels)", "pkg_dims": "34*26*6 cm", "weight": "1.15 kg", "price": 34.99, "cost_cny": 56, "notes": ""},
            {"sku": "HD-CURT-01-CHR-52X84", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "炭黑灰 / Charcoal", "size": "52×84 in (2 Panels)", "pkg_dims": "36*28*7 cm", "weight": "15.2 kg", "price": 42.99, "cost_cny": 68, "notes": "工厂小数点点错成 15.2kg"},
            {"sku": "HD-CURT-01-CHR-52X108", "parent_child": "Child", "parent_sku": "HD-CURT-01", "color": "炭黑灰 / Charcoal", "size": "52×108 in (2 Panels)", "pkg_dims": "48*34*10 cm", "weight": "2.05 kg", "price": 54.99, "cost_cny": 86, "notes": ""},
        ],
    },
    {
        "id": "pillow-linen",
        "label": "法式亚麻刺绣抱枕套 · 6 变体",
        "parent_sku": "HD-PILW-02",
        "product_name": "法式水洗亚麻包边抱枕套（2件装 · 隐形拉链）",
        "product_name_en": "French Washed Linen Decorative Cushion Covers Set of 2",
        "market": "DE",
        "platform": "Amazon FBA",
        "raw_selling_points": (
            "100% organic 有机亚麻面布，anti-mite 物理防螨 + hypoallergenic 低敏亲肤；"
            "Pottery Barn 同款法式粗线包边 + 隐藏式 YKK 同色拉链；内层防泼水 100% waterproof 保护芯子；"
            "适用沙发/卧室/飘窗，机洗不变形不缩水。"
        ),
        "raw_title": "Pottery Barn Style 100% Organic Linen Kissenbezug 2er Set, Hypoallergenic Anti-Mite & 100% Waterproof Couch Cushion Cover",
        "raw_bullets": [
            "100% Organic & Hypoallergenic Fabric: Anti-mite weave safe for babies and sensitive skin.",
            "100% Waterproof Inner Layer: Protects pillow inserts from coffee and pet spills.",
            "French Piping Design: Inspired by classic Pottery Barn coastal living room decor.",
            "Hidden Smooth Zipper: Easy insertion with zero snagging.",
            "Guaranteed No Shrinkage: Machine washable cold, line dry.",
        ],
        "raw_keywords": "kissenbezug 45x45 leinen, sofakissen bezug 2er set, kissenbezug, deko kissen boho",
        "rows": [
            {"sku": "HD-PILW-02", "parent_child": "Parent", "parent_sku": "", "color": "", "size": "", "pkg_dims": "", "weight": "", "price": "", "cost_cny": "", "notes": "父体 SKU"},
            {"sku": "HD-PILW-02-CRM-18X18", "parent_child": "Child", "parent_sku": "HD-PILW-02", "color": "奶油白 / Cream", "size": "18×18 in (45×45 cm)", "pkg_dims": "24*20*3 cm", "weight": "380 g", "price": 23.99, "cost_cny": 28, "notes": ""},
            {"sku": "HD-PILW-02-CRM-20X20", "parent_child": "Child", "parent_sku": "HD-PILW-02", "color": "奶油白 / Cream", "size": "20×20 in (50×50 cm)", "pkg_dims": "26*22*3.5 cm", "weight": "440 g", "price": 26.99, "cost_cny": 32, "notes": ""},
            {"sku": "HD-PILW-02-TER-18X18", "parent_child": "Child", "parent_sku": "HD-PILW-02", "color": "焦糖棕 / Terracotta", "size": "18×18 in (45×45 cm)", "pkg_dims": "24*20 cm", "weight": "380 g", "price": 23.99, "cost_cny": 28, "notes": "缺少包装厚度"},
            {"sku": "HD-PILW-02-TER-20X20", "parent_child": "Child", "parent_sku": "HD-PILW-02", "color": "焦糖棕 / Terracotta", "size": "20×20 in (50×50 cm)", "pkg_dims": "26*22*3.5 cm", "weight": "440 g", "price": 26.99, "cost_cny": 32, "notes": ""},
            {"sku": "HD-PILW-02-NVY-18X18", "parent_child": "Child", "parent_sku": "HD-PILW-02", "color": "深海蓝 / Navy", "size": "18×18 in (45×45 cm)", "pkg_dims": "24*20*3 cm", "weight": "380 g", "price": 23.99, "cost_cny": 28, "notes": ""},
            {"sku": "HD-PILW-02-NVY-20X20", "parent_child": "Child", "parent_sku": "HD-PILW-02", "color": "深海蓝 / Navy", "size": "20×20 in (50×50 cm)", "pkg_dims": "26*22*3.5 cm", "weight": "440 g", "price": 26.99, "cost_cny": 32, "notes": ""},
        ],
    },
    {
        "id": "throw-waffle",
        "label": "华夫格针织沙发盖毯 · 4 变体",
        "parent_sku": "HD-THRW-03",
        "product_name": "立体华夫格轻奢沙发空调盖毯（带手工流苏）",
        "product_name_en": "Waffle Knit Throw Blanket with Hand-Knotted Tassels",
        "market": "US",
        "platform": "Shopify 独立站",
        "raw_selling_points": (
            "高支 bamboo fiber 竹纤维 + 精梳棉华夫格三维立体织法（无提供 OEKO-TEX 证书先占位）；"
            "fireproof 阻燃家居级纱线，四季透气不闷汗；West Elm 同款立体流苏；"
            "真空压缩包装控制体积重，兼顾追剧披肩、空调被与沙发搭毯。"
        ),
        "raw_title": "West Elm Inspired Bamboo Fiber Waffle Throw Blanket, OEKO-TEX Fireproof Soft Sofa Bed Cover with Tassels",
        "raw_bullets": [
            "Ultra-Soft Bamboo Fiber Blend: Breathable 3D waffle weave keeps you cozy year-round.",
            "OEKO-TEX Standard 100 & Fireproof Weave: Extra peace of mind for family living rooms.",
            "West Elm Designer Aesthetic: Artisan hand-knotted fringe elevates couch & armchair texture.",
            "Multi-Purpose Decor: Ideal as bed runner, travel shawl, or housewarming gift.",
            "Best in the World Craftsmanship: Double-stitched hems resist pilling.",
        ],
        "raw_keywords": "waffle throw blanket, couch blanket bamboo, sofa throw with tassels, lightweight knit blanket",
        "rows": [
            {"sku": "HD-THRW-03", "parent_child": "Parent", "parent_sku": "", "color": "", "size": "", "pkg_dims": "", "weight": "", "price": "", "cost_cny": "", "notes": "父体 SKU"},
            {"sku": "HD-THRW-03-OAT-50X60", "parent_child": "Child", "parent_sku": "HD-THRW-03", "color": "燕麦灰 / Oatmeal", "size": "50×60 in (127×152 cm)", "pkg_dims": "34*28*11 cm", "weight": "0.82 kg", "price": 32.99, "cost_cny": 44, "notes": "未压缩泡袋抛重偏大"},
            {"sku": "HD-THRW-03-OAT-60X80", "parent_child": "Child", "parent_sku": "HD-THRW-03", "color": "燕麦灰 / Oatmeal", "size": "60×80 in (152×203 cm)", "pkg_dims": "38*30*13 cm", "weight": "1.18 kg", "price": 44.99, "cost_cny": 62, "notes": ""},
            {"sku": "HD-THRW-03-BLU-50X60", "parent_child": "Child", "parent_sku": "HD-THRW-03", "color": "雾霾蓝 / Slate Blue", "size": "50×60 in (127×152 cm)", "pkg_dims": "34*28*11 cm", "weight": "0.82 kg", "price": 32.99, "cost_cny": 44, "notes": ""},
            {"sku": "HD-THRW-03-BLU-60X80", "parent_child": "Child", "parent_sku": "HD-THRW-03", "color": "雾霾蓝 / Slate Blue", "size": "60×80 in (152×203 cm)", "pkg_dims": "38*30*13 cm", "weight": "1.18 kg", "price": 44.99, "cost_cny": 62, "notes": ""},
        ],
    },
]


def parse_dimension_string(raw: str) -> tuple[float | None, float | None, float | None, list[str]]:
    """Parse messy L*W*H strings like '36*28*7 cm', '14x11x3 in', '24*20 cm' into (L_cm, W_cm, H_cm, warnings)."""
    s = str(raw or "").strip().lower()
    if not s:
        return None, None, None, ["缺少包装尺寸"]
    is_inch = ("in" in s or '"' in s or "inch" in s) and "cm" not in s
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
    if len(nums) < 2:
        return None, None, None, [f"尺寸格式无法识别: {raw}"]
    if len(nums) == 2:
        l_v, w_v = nums[0], nums[1]
        if is_inch:
            l_v, w_v = l_v / CM_TO_INCH, w_v / CM_TO_INCH
        return round(l_v, 1), round(w_v, 1), None, ["缺少第 3 维（包装厚度/高度）"]
    l_v, w_v, h_v = nums[0], nums[1], nums[2]
    if is_inch:
        l_v, w_v, h_v = l_v / CM_TO_INCH, w_v / CM_TO_INCH, h_v / CM_TO_INCH
    warnings = ["包装长宽高必须为有效正数"] if min(l_v, w_v, h_v) <= 0 else []
    return round(l_v, 1), round(w_v, 1), round(h_v, 1), warnings


def parse_weight_string(raw: Any) -> tuple[float | None, list[str], float | None]:
    """Parse messy weights like '1.52 kg', '680 g', '1150', '15.2 kg' -> (kg, warnings, suggested_fix_kg)."""
    s = str(raw or "").strip().lower()
    if not s:
        return None, ["缺少重量数据"], None
    m = re.search(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?", s)
    if not m:
        return None, [f"重量格式无法识别: {raw}"], None
    val = float(m.group(0))
    if not math.isfinite(val) or val <= 0:
        return None, ["重量必须为有效正数"], None

    warnings: list[str] = []
    suggested: float | None = None
    if "lb" in s:
        kg = round(val / KG_TO_LB, 3)
    elif "oz" in s:
        kg = round(val / KG_TO_OZ, 3)
    elif "kg" in s:
        kg = val
        if kg > 8.0:
            suggested = round(kg / 10.0, 3)
            warnings.append(f"单件软装重量达 {kg}kg 疑似小数点误写（建议核对是否为 {suggested}kg）")
    elif "g" in s:
        kg = round(val / 1000.0, 3)
    else:
        # Unit omitted!
        if val >= 50:
            kg = round(val / 1000.0, 3)
            suggested = kg
            warnings.append(f"工厂未填单位「{s}」，已按克自动识别为 {kg} kg（建议补全单位）")
        else:
            kg = val
            warnings.append("未标注单位（按 kg 处理，请核对是否准确）")
    return round(kg, 3), warnings, suggested


def classify_fba_us_tier(l_cm: float | None, w_cm: float | None, h_cm: float | None, kg: float | None) -> tuple[str, bool, list[str]]:
    """Classify US Amazon FBA size tier and warn on Oversize boundaries."""
    if not (l_cm and w_cm and h_cm and kg):
        return "待补全参数", False, []
    dims_in = sorted([l_cm * CM_TO_INCH, w_cm * CM_TO_INCH, h_cm * CM_TO_INCH], reverse=True)
    lb = kg * KG_TO_LB
    # Amazon FBA Small Standard: <=15 x 12 x 0.75 in and <= 1 lb (16 oz)
    if dims_in[0] <= 15.0 and dims_in[1] <= 12.0 and dims_in[2] <= 0.75 and lb <= 1.0:
        return "Small Standard", False, []
    # Amazon FBA Large Standard: <=18 x 14 x 8 in and <= 20 lb
    if dims_in[0] <= 18.0 and dims_in[1] <= 14.0 and dims_in[2] <= 8.0 and lb <= 20.0:
        near = []
        if dims_in[0] >= 16.8:
            near.append(f"最长边 {dims_in[0]:.1f}in 贴近 18in 标准件上限")
        return "Large Standard", False, near
    reasons = []
    if dims_in[0] > 18.0:
        reasons.append(f"最长边 {dims_in[0]:.1f}in > 18in")
    if dims_in[1] > 14.0:
        reasons.append(f"次长边 {dims_in[1]:.1f}in > 14in")
    if dims_in[2] > 8.0:
        reasons.append(f"高 {dims_in[2]:.1f}in > 8in")
    if lb > 20.0:
        reasons.append(f"重 {lb:.1f}lb > 20lb")
    return "Oversize (大件运费跳档)", True, [f"触发 Amazon Oversize（{'，'.join(reasons)}），建议真空/对折压缩包装以免尾程翻倍"]


def _audit_dimensions(row: dict[str, Any]) -> tuple[float | None, float | None, float | None, list[str]]:
    fields = ("length_cm", "width_cm", "height_cm")
    if not any(field in row for field in fields):
        return parse_dimension_string(str(row.get("pkg_dims") or ""))

    dimensions = []
    warnings = []
    for field, label in zip(fields, ("长", "宽", "高")):
        try:
            value = float(row.get(field) or 0)
        except (TypeError, ValueError, OverflowError):
            value = 0
        if not math.isfinite(value) or value <= 0:
            warnings.append(f"包装{label}必须为有效正数")
            value = None
        dimensions.append(value)
    length, width, height = dimensions
    return length, width, height, warnings


def audit_sku_matrix(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Audit factory/variant SKU rows for metrics, imperial conversions, volumetric traps, duplicates & FBA tier."""
    audited: list[dict[str, Any]] = []
    seen_skus: set[str] = set()
    anomaly_count = 0
    shipping_anomaly_count = 0
    oversize_count = 0
    child_count = 0
    parent_count = 0

    for idx, row in enumerate(rows):
        sku = str(row.get("sku") or "").strip()
        p_c = str(row.get("parent_child") or ("Parent" if not row.get("parent_sku") and not row.get("size") and not row.get("color") else "Child")).strip()
        is_parent = p_c.lower() == "parent"
        if is_parent:
            parent_count += 1
        else:
            child_count += 1

        warnings: list[str] = []
        if not sku:
            warnings.append("SKU 编码为空")
        elif sku in seen_skus:
            warnings.append(f"SKU 编码重复：{sku}")
        if sku:
            seen_skus.add(sku)

        if is_parent:
            audited.append({
                **row,
                "index": idx,
                "sku": sku,
                "parent_child": "Parent",
                "l_cm": None, "w_cm": None, "h_cm": None,
                "l_in": None, "w_in": None, "h_in": None,
                "weight_kg": None, "weight_lb": None, "dim_kg": None,
                "suggested_kg": None,
                "fba_tier": "Parent (父体不发货)",
                "is_oversize": False,
                "is_volumetric": False,
                "warnings": warnings,
                "has_anomaly": len(warnings) > 0,
            })
            if warnings:
                anomaly_count += 1
            continue

        if not str(row.get("color") or "").strip():
            warnings.append("缺失颜色属性 (Color)")
        if not str(row.get("size") or "").strip():
            warnings.append("缺失尺寸属性 (Size)")

        l_cm, w_cm, h_cm, dim_w = _audit_dimensions(row)
        kg, wt_w, suggested_kg = parse_weight_string(row.get("weight"))
        shipping_warnings = dim_w + wt_w

        dim_kg = round((l_cm * w_cm * h_cm) / 6000.0, 3) if (l_cm and w_cm and h_cm) else None
        is_volumetric = bool(dim_kg and kg and dim_kg > kg * 1.25)
        if is_volumetric and not any("小数点" in x for x in wt_w):
            shipping_warnings.append(f"轻抛警告：体积重 {dim_kg}kg > 实重 {kg}kg（头程按 {dim_kg}kg 计费）")

        fba_tier, is_oversize, fba_notes = classify_fba_us_tier(l_cm, w_cm, h_cm, kg)
        shipping_warnings.extend(fba_notes)
        warnings.extend(shipping_warnings)
        if shipping_warnings:
            shipping_anomaly_count += 1
        if is_oversize:
            oversize_count += 1

        has_anomaly = len(warnings) > 0
        if has_anomaly:
            anomaly_count += 1

        audited.append({
            **row,
            "index": idx,
            "sku": sku,
            "parent_child": "Child",
            "l_cm": l_cm, "w_cm": w_cm, "h_cm": h_cm,
            "l_in": round(l_cm * CM_TO_INCH, 2) if l_cm else None,
            "w_in": round(w_cm * CM_TO_INCH, 2) if w_cm else None,
            "h_in": round(h_cm * CM_TO_INCH, 2) if h_cm else None,
            "weight_kg": kg,
            "weight_lb": round(kg * KG_TO_LB, 2) if kg else None,
            "dim_kg": dim_kg,
            "suggested_kg": suggested_kg,
            "fba_tier": fba_tier,
            "is_oversize": is_oversize,
            "is_volumetric": is_volumetric,
            "warnings": warnings,
            "has_anomaly": has_anomaly,
        })

    return {
        "rows": audited,
        "summary": {
            "total_rows": len(audited),
            "parent_count": parent_count,
            "child_count": child_count,
            "anomaly_count": anomaly_count,
            "shipping_anomaly_count": shipping_anomaly_count,
            "oversize_count": oversize_count,
        },
    }


def _short_code(text: str, max_len: int = 5) -> str:
    low = text.strip().lower()
    for k, code in COLOR_CODE_MAP.items():
        if k in low:
            return code
    ascii_only = re.sub(r"[^A-Z0-9]+", "", text.upper())
    return (ascii_only[:max_len] or "VAR")


def generate_variant_matrix(payload: dict[str, Any]) -> dict[str, Any]:
    """Expand Parent SKU + Colors list + Sizes list into a full Parent-Child variant matrix."""
    parent_sku = re.sub(r"[^A-Za-z0-9\-_]+", "-", str(payload.get("parent_sku") or "HD-SKU-01").strip()).strip("-").upper()
    colors = [c.strip() for c in re.split(r"[,，;\n]+", str(payload.get("colors") or "亚麻米白 / Beige, 鼠尾草绿 / Sage")) if c.strip()]
    sizes = [s.strip() for s in re.split(r"[,，;\n]+", str(payload.get("sizes") or "52×63 in, 52×84 in")) if s.strip()]
    base_dims = str(payload.get("pkg_dims") or "36*28*7 cm").strip()
    base_weight = str(payload.get("weight") or "1.35 kg").strip()
    base_price = _to_float(payload.get("price"), 39.99)
    base_cost = _to_float(payload.get("cost_cny"), 62.0)

    rows: list[dict[str, Any]] = [
        {"sku": parent_sku, "parent_child": "Parent", "parent_sku": "", "color": "", "size": "", "pkg_dims": "", "weight": "", "price": "", "cost_cny": "", "notes": "由变体生成器自动构建父体"}
    ]
    for c in colors[:10]:
        c_code = _short_code(c, 3)
        for s_idx, s in enumerate(sizes[:8]):
            s_code = _short_code(s, 6)
            child_sku = f"{parent_sku}-{c_code}-{s_code}"
            rows.append({
                "sku": child_sku,
                "parent_child": "Child",
                "parent_sku": parent_sku,
                "color": c,
                "size": s,
                "pkg_dims": base_dims,
                "weight": base_weight,
                "price": round(base_price + s_idx * 8.0, 2),
                "cost_cny": round(base_cost + s_idx * 12.0, 1),
                "notes": "自动展开变体",
            })
    return audit_sku_matrix(rows)


def parse_home_decor_rules(skill_markdown: str | None = None) -> list[dict[str, str]]:
    """Parse skills/home-decor-compliance.md 'term => replacement' items."""
    text = skill_markdown if skill_markdown is not None else read_skill("home-decor-compliance.md")
    rules: list[dict[str, str]] = []
    current_cat = "EXAGGERATED"
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            cat = line[3:].strip().upper()
            if cat in CATEGORY_LABELS:
                current_cat = cat
            continue
        if not line.startswith("- "):
            continue
        item = line[2:].strip()
        if "=>" in item:
            term, sug = [p.strip() for p in item.split("=>", 1)]
        else:
            term, sug = item, "请删除或替换为客观中性物理描述"
        if term:
            rules.append({
                "category": current_cat,
                "category_label": CATEGORY_LABELS.get(current_cat, current_cat),
                "term": term,
                "suggestion": sug,
            })
    return rules


def scan_home_decor_compliance(fields: dict[str, Any], skill_markdown: str | None = None) -> dict[str, Any]:
    """Scan title, bullets, selling_points, and keywords against IP/EPA/FTC/Exaggerated home-decor rules."""
    rules = parse_home_decor_rules(skill_markdown)
    scan_targets: list[tuple[str, str]] = [
        ("卖点输入", str(fields.get("selling_points") or "")),
        ("商品标题", str(fields.get("title") or "")),
        ("后台检索词", str(fields.get("backend_keywords") or "")),
    ]
    for i, b in enumerate(fields.get("bullets") or [], 1):
        scan_targets.append((f"五点 #{i}", str(b)))

    for row in fields.get("variant_rows") or []:
        if row["parent_child"] == "Child":
            label = f"变体 #{row['index'] + 1} {row['sku']}"
            scan_targets.append((f"{label} · 颜色", str(row.get("color") or "")))
            scan_targets.append((f"{label} · 尺寸", str(row.get("size") or "")))

    hits: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for field_label, content in scan_targets:
        if not content.strip():
            continue
        low = content.lower()
        for r in rules:
            term = r["term"].lower()
            if len(term) <= 5 and re.fullmatch(r"[a-z0-9.\-]+", term):
                found = re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low) is not None
            else:
                found = term in low
            if found and (field_label, r["term"]) not in seen_pairs:
                seen_pairs.add((field_label, r["term"]))
                hits.append({
                    "field": field_label,
                    "category": r["category"],
                    "category_label": r["category_label"],
                    "term": r["term"],
                    "suggestion": r["suggestion"],
                })

    kw_audit = ComplianceHarness.audit_backend_keywords(str(fields.get("backend_keywords") or ""))
    return {
        "passed": len(hits) == 0 and not kw_audit["over_limit"] and not kw_audit["has_punctuation"],
        "hits": hits,
        "kw_audit": kw_audit,
    }


async def polish_home_decor_listing(payload: dict[str, Any], router: ModelRouter) -> dict[str, Any]:
    """Translate, polish, and remove IP/EPA/FTC compliance mines from Home-Decor listing via Magpie AI."""
    market = str(payload.get("market") or "US").strip().upper()
    product_name = str(payload.get("product_name") or "").strip()
    selling_points = str(payload.get("selling_points") or "").strip()
    raw_title = str(payload.get("raw_title") or "").strip()
    raw_bullets = [str(b).strip() for b in (payload.get("raw_bullets") or []) if str(b).strip()]
    raw_keywords = str(payload.get("raw_keywords") or "").strip()

    before_scan = scan_home_decor_compliance({
        "selling_points": selling_points,
        "title": raw_title,
        "bullets": raw_bullets,
        "backend_keywords": raw_keywords,
    })

    rules_txt = read_skill("home-decor-compliance.md")
    routing = load_routing()
    lang_map = {"US": "地道美式亚马逊家居文案英语", "UK": "地道英式家居英语", "DE": "地道德国站家居德语（包含中文回译）", "JP": "地道日本站家居日语"}
    target_lang = lang_map.get(market, "地道美式英语")

    sys_prompt = (
        "你是有10年经验的家居软装/家纺类目跨境运营总监。你的任务是把工厂杂乱卖点与风险初稿，"
        f"翻译并润色成可直接上架的高转化「{target_lang}」父体 Listing，同时 100% 规避商标侵权（如 Velcro/IKEA/Pottery Barn/West Elm）、"
        "EPA 杀菌医疗违禁词（antibacterial/anti-mite/mold-proof/hypoallergenic）及 FTC 纺织纤维规范风险（bamboo 须改为 rayon/viscose derived from bamboo）。\n"
        f"\n必须严格对照以下规则替换高危词：\n{rules_txt}\n\n"
        "严格返回单个合法 JSON 对象：\n"
        '{"title": "合规外文标题(<=190字符)", "title_zh": "标题中文对照", '
        '"bullets": ["Feature 1...", "Feature 2...", "Feature 3...", "Feature 4...", "Feature 5..."], '
        '"bullets_zh": ["五点1中文...", "五点2...", "五点3...", "五点4...", "五点5..."], '
        '"backend_keywords": "空格分隔 无逗号 无重复 <=250 UTF-8字节检索词", '
        '"replaced_notes": ["已把 Velcro 替换为 hook-and-loop...", "已把 antibacterial 改为..."]}'
    )

    user_prompt = (
        f"产品：{product_name}\n"
        f"目标站点：{market}\n"
        f"工厂原始卖点：{selling_points}\n"
        f"待检查/润色的原标题：{raw_title}\n"
        f"待检查/润色的原五点：{json.dumps(raw_bullets, ensure_ascii=False)}\n"
        f"原后台词：{raw_keywords}\n"
        f"前置排雷命中清单：{json.dumps(before_scan['hits'], ensure_ascii=False)}\n\n"
        "请输出彻底排雷、符合母语习惯、突出材质垂感/洗护与安装便利性的 JSON 文案。"
    )

    polished, meta1 = await router.chat_json(
        stage="hd_polish",
        model=routing["draft_model"],
        fallback_model=routing["fallback_model"],
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        temperature=0.25,
        max_tokens=3600,
    )
    metrics = [meta1]

    def _clean_output(obj: dict[str, Any]) -> dict[str, Any]:
        kw = ComplianceHarness.audit_backend_keywords(str(obj.get("backend_keywords") or raw_keywords))["cleaned"]
        return {
            "title": str(obj.get("title") or "").strip(),
            "title_zh": str(obj.get("title_zh") or "").strip(),
            "bullets": [str(b).strip() for b in (obj.get("bullets") or []) if str(b).strip()][:5],
            "bullets_zh": [str(b).strip() for b in (obj.get("bullets_zh") or []) if str(b).strip()][:5],
            "backend_keywords": kw,
            "replaced_notes": [str(n).strip() for n in (obj.get("replaced_notes") or []) if str(n).strip()],
        }

    out = _clean_output(polished)
    after_scan = scan_home_decor_compliance({
        "title": out["title"],
        "bullets": out["bullets"],
        "backend_keywords": out["backend_keywords"],
    })

    repaired = False
    if after_scan["hits"]:
        repair_prompt = (
            f"刚才生成的文案仍残留以下家居软装违规词：\n{json.dumps(after_scan['hits'], ensure_ascii=False)}\n\n"
            f"当前文案：\n{json.dumps(out, ensure_ascii=False)}\n\n"
            "请彻底清除上述违规词并严格按替换建议改写，输出完整修正后的 JSON 对象。"
        )
        fixed, meta2 = await router.chat_json(
            stage="hd_repair",
            model=routing["repair_model"],
            fallback_model=routing["fallback_model"],
            system_prompt=sys_prompt,
            user_prompt=repair_prompt,
            temperature=0.15,
            max_tokens=3200,
        )
        metrics.append(meta2)
        out = _clean_output(fixed)
        after_scan = scan_home_decor_compliance({
            "title": out["title"],
            "bullets": out["bullets"],
            "backend_keywords": out["backend_keywords"],
        })
        repaired = True

    return {
        "ok": True,
        "before_scan": before_scan,
        "after_scan": after_scan,
        "repaired": repaired,
        "polished": out,
        "total_cost_rmb": round(sum(float(m.get("cost_rmb") or 0.0) for m in metrics), 6),
        "metrics": metrics,
    }


def _image_dimensions_from_bytes(raw: bytes) -> tuple[int | None, int | None, str]:
    """Read PNG/JPEG/WebP width & height cleanly using Python stdlib only."""
    if len(raw) < 24:
        return None, None, "unknown"
    # PNG: signature + IHDR width/height at bytes 16..24
    if raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[12:16] == b"IHDR":
        w, h = struct.unpack(">II", raw[16:24])
        return w, h, "png"
    # JPEG: parse SOF markers
    if raw[:2] == b"\xff\xd8":
        idx = 2
        n = len(raw)
        while idx + 4 < n:
            if raw[idx] != 0xFF:
                idx += 1
                continue
            while idx < n and raw[idx] == 0xFF:
                idx += 1
            if idx >= n:
                break
            marker = raw[idx]
            idx += 1
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                continue
            if idx + 2 > n:
                break
            seg_len = struct.unpack(">H", raw[idx : idx + 2])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                if idx + 7 <= n:
                    h, w = struct.unpack(">HH", raw[idx + 3 : idx + 7])
                    return w, h, "jpg"
            idx += seg_len
        return None, None, "jpg"
    # WebP
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        chunk = raw[12:16]
        if chunk == b"VP8X" and len(raw) >= 30:
            w = int.from_bytes(raw[24:27], "little") + 1
            h = int.from_bytes(raw[27:30], "little") + 1
            return w, h, "webp"
        if chunk == b"VP8 " and len(raw) >= 30:
            w = struct.unpack("<H", raw[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", raw[28:30])[0] & 0x3FFF
            return w, h, "webp"
        if chunk == b"VP8L" and len(raw) >= 25:
            b0, b1, b2, b3 = raw[21:25]
            w = 1 + (((b1 & 0x3F) << 8) | b0)
            h = 1 + (((b3 & 0xF) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
            return w, h, "webp"
    return None, None, "bin"


def inspect_and_pack_images(items: list[dict[str, Any]]) -> tuple[bytes, dict[str, Any]]:
    """Validate uploaded images with stdlib header parsing, rename per SKU/slot, and build ZIP archive."""
    pack_id = f"imgpack-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:5]}"
    audit_rows: list[dict[str, Any]] = []
    zip_buf = io.BytesIO()

    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        used_names: set[str] = set()
        for idx, it in enumerate(items[:40], 1):
            orig_name = str(it.get("filename") or f"image_{idx}.jpg")
            sku = re.sub(r"[^A-Za-z0-9\-_]+", "-", str(it.get("sku") or "HD-SKU").strip()).strip("-").upper() or "HD-SKU"
            slot = re.sub(r"[^A-Za-z0-9]+", "", str(it.get("slot") or ("MAIN" if idx == 1 else f"PT{idx-1:02d}")).upper())
            b64 = str(it.get("content_b64") or "")
            if "," in b64 and b64.startswith("data:"):
                b64 = b64.split(",", 1)[1]
            raw = base64.b64decode(b64)

            w, h, fmt = _image_dimensions_from_bytes(raw)
            ext = "jpg" if fmt == "jpg" else (fmt if fmt in ("png", "webp") else "jpg")
            target_name = f"{sku}/{sku}.{slot}.{ext}"
            if target_name in used_names:
                target_name = f"{sku}/{sku}.{slot}_{idx}.{ext}"
            used_names.add(target_name)
            zf.writestr(target_name, raw)

            white_bg_ok = it.get("white_bg_ok")
            corner_luma = it.get("corner_luma")
            issues: list[str] = []
            if w and h:
                max_side, min_side = max(w, h), min(w, h)
                if max_side < 500:
                    issues.append(f"分辨率过低 ({w}×{h})，亚马逊直接拒收（最低 500px）")
                elif min_side < 1000:
                    issues.append(f"未达 1000px 放大镜门槛 ({w}×{h})，影响详情页转化")
                if slot == "MAIN" and abs(w - h) > max(w, h) * 0.08:
                    issues.append(f"主图建议 1:1 正方形（当前 {w}×{h}）")
            else:
                issues.append("未能读取像素尺寸")
            if slot == "MAIN" and white_bg_ok is False:
                issues.append(f"主图四角非纯白底 (亮度 {corner_luma}/255，亚马逊要求 RGB 255 纯白底)")
            if len(raw) > 10 * 1024 * 1024:
                issues.append("体积超过 10MB 限制")

            audit_rows.append({
                "original_name": orig_name,
                "target_name": target_name,
                "sku": sku,
                "slot": slot,
                "width": w or 0,
                "height": h or 0,
                "size_kb": round(len(raw) / 1024.0, 1),
                "white_bg_ok": white_bg_ok,
                "passed": len(issues) == 0,
                "issues": issues,
            })

        # Add UTF-8 BOM CSV audit report inside ZIP
        csv_buf = io.StringIO()
        cw = csv.writer(csv_buf)
        cw.writerow(["Original File", "Renamed Target Path", "SKU", "Slot", "Width", "Height", "Size KB", "White BG OK", "Status", "Issues"])
        for r in audit_rows:
            cw.writerow([
                r["original_name"],
                r["target_name"],
                r["sku"],
                r["slot"],
                r["width"],
                r["height"],
                r["size_kb"],
                "PASS" if r["white_bg_ok"] is not False else "WARN",
                "PASS" if r["passed"] else "NEEDS_FIX",
                "; ".join(r["issues"]) or "OK",
            ])
        zf.writestr("image_audit_report.csv", b"\xef\xbb\xbf" + csv_buf.getvalue().encode("utf-8"))

    summary = {
        "pack_id": pack_id,
        "total": len(audit_rows),
        "passed": sum(1 for r in audit_rows if r["passed"]),
        "issues_count": sum(1 for r in audit_rows if not r["passed"]),
        "rows": audit_rows,
    }
    return zip_buf.getvalue(), summary


def parse_home_decor_upload(filename: str, raw_bytes: bytes) -> list[dict[str, Any]]:
    """Parse factory messy Excel/CSV SKU table into canonical rows ready for audit_sku_matrix."""
    headers, rows = read_tabular_dicts(filename, raw_bytes)
    def pick(*keys: str) -> str | None:
        low = {h.lower().strip(): h for h in headers}
        for k in keys:
            if k in low:
                return low[k]
        for h in headers:
            if any(k in h.lower() for k in keys):
                return h
        return None

    c_sku = pick("sku", "item_sku", "货号", "款号", "子sku")
    c_pc = pick("parent_child", "父子", "类型")
    c_par = pick("parent_sku", "父sku", "母体")
    c_col = pick("color", "颜色", "花色")
    c_siz = pick("size", "尺寸", "规格", "尺码")
    c_dim = pick("pkg_dims", "dims", "包装尺寸", "箱规", "尺寸cm")
    c_wt = pick("weight", "重量", "毛重")
    c_pr = pick("price", "售价")
    c_co = pick("cost_cny", "cost", "采购价", "成本")
    c_nt = pick("notes", "备注", "说明")

    out: list[dict[str, Any]] = []
    for idx, r in enumerate(rows[:60], 1):
        cost = _to_float(r.get(c_co, "") if c_co else "", float("nan"))
        out.append({
            "sku": (r.get(c_sku, "") if c_sku else "") or f"HD-IMP-{idx:02d}",
            "parent_child": (r.get(c_pc, "") if c_pc else ""),
            "parent_sku": (r.get(c_par, "") if c_par else ""),
            "color": (r.get(c_col, "") if c_col else ""),
            "size": (r.get(c_siz, "") if c_siz else ""),
            "pkg_dims": (r.get(c_dim, "") if c_dim else ""),
            "weight": (r.get(c_wt, "") if c_wt else ""),
            "price": _to_float(r.get(c_pr, "") if c_pr else "", 0.0) or "",
            "cost_cny": cost if math.isfinite(cost) else "",
            "notes": (r.get(c_nt, "") if c_nt else ""),
        })
    if not out:
        raise ValueError("表格中未解析到有效 SKU 行。")
    return out


def build_home_decor_template_csv() -> bytes:
    """Return downloadable UTF-8 BOM factory table template based on curtain preset."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["sku", "parent_child", "parent_sku", "color", "size", "pkg_dims", "weight", "price", "cost_cny", "notes"])
    for r in HOME_DECOR_PRESETS[0]["rows"]:
        w.writerow([r["sku"], r["parent_child"], r["parent_sku"], r["color"], r["size"], r["pkg_dims"], r["weight"], r["price"], r["cost_cny"], r["notes"]])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def export_amazon_flat_file_csv(payload: dict[str, Any]) -> bytes:
    """Export Parent + Child SKU matrix and polished copy as Amazon Flat File CSV (UTF-8 BOM)."""
    audited = audit_sku_matrix(payload.get("rows") or [])["rows"]
    listing = payload.get("polished") or {}
    title = str(listing.get("title") or payload.get("raw_title") or "").strip()
    bullets = list(listing.get("bullets") or payload.get("raw_bullets") or [])
    bullets = (bullets + ["", "", "", "", ""])[:5]
    kw = ComplianceHarness.audit_backend_keywords(str(listing.get("backend_keywords") or payload.get("raw_keywords") or ""))["cleaned"]

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "feed_product_type", "item_sku", "parent_child", "parent_sku", "relationship_type",
        "variation_theme", "color_name", "size_name", "item_name",
        "bullet_point1", "bullet_point2", "bullet_point3", "bullet_point4", "bullet_point5",
        "generic_keywords", "item_length_in", "item_width_in", "item_height_in", "item_weight_lb",
        "fba_size_tier", "standard_price", "audit_warnings",
    ])
    for r in audited:
        is_parent = r["parent_child"] == "Parent"
        child_title = title if is_parent else f"{title} - {r.get('color','')} {r.get('size','')}".strip(" -")
        w.writerow([
            "home_bed_and_bath",
            r["sku"],
            r["parent_child"],
            "" if is_parent else r.get("parent_sku", ""),
            "" if is_parent else "Variation",
            "SizeColor",
            r.get("color", ""),
            r.get("size", ""),
            child_title,
            bullets[0], bullets[1], bullets[2], bullets[3], bullets[4],
            kw,
            r.get("l_in") or "",
            r.get("w_in") or "",
            r.get("h_in") or "",
            r.get("weight_lb") or "",
            r.get("fba_tier") or "",
            r.get("price") or "",
            "; ".join(r.get("warnings") or []),
        ])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def export_shopify_variants_csv(payload: dict[str, Any]) -> bytes:
    """Export Child SKUs as Shopify Product Variants CSV (UTF-8 BOM)."""
    audited = audit_sku_matrix(payload.get("rows") or [])["rows"]
    listing = payload.get("polished") or {}
    title = str(listing.get("title") or payload.get("raw_title") or "Home Decor Product").strip()
    bullets = list(listing.get("bullets") or payload.get("raw_bullets") or [])
    body_html = "<ul>" + "".join(f"<li>{b}</li>" for b in bullets if b) + "</ul>"
    handle = re.sub(r"[^a-z0-9\-]+", "-", title.lower()).strip("-")[:50] or "home-decor-item"

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Handle", "Title", "Body (HTML)", "Option1 Name", "Option1 Value", "Option2 Name", "Option2 Value", "Variant SKU", "Variant Grams", "Variant Price", "Status"])
    first = True
    for r in audited:
        if r["parent_child"] == "Parent":
            continue
        grams = int(round((r.get("weight_kg") or 0) * 1000))
        w.writerow([
            handle,
            title if first else "",
            body_html if first else "",
            "Color",
            r.get("color", ""),
            "Size",
            r.get("size", ""),
            r["sku"],
            grams,
            r.get("price") or "",
            "active",
        ])
        first = False
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")
