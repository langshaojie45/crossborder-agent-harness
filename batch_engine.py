"""Batch multi-SKU compliance audit, 250-byte Search Terms cleanup & concurrent AI repair engine."""

from __future__ import annotations

import asyncio
import csv
import io
import json
import time
import uuid
from typing import Any, AsyncIterator, Callable

from economics import calculate_unit_economics
from harness import (
    ComplianceHarness,
    ModelRouter,
    load_routing,
    parse_compliance_rules,
    read_skill,
)


def _quick_margin_snapshot(sku_item: dict[str, Any]) -> dict[str, Any] | None:
    cost_cny = float(sku_item.get("cost_cny") or 0)
    price = float(sku_item.get("price") or 0)
    if cost_cny <= 0 or price <= 0:
        return None
    econ = calculate_unit_economics(
        {
            "market": sku_item.get("market") or "US",
            "platform": sku_item.get("platform") or "Amazon FBA",
            "selling_price": price,
            "cost_cny": cost_cny,
            "weight_kg": float(sku_item.get("weight_kg") or 0.5),
            "return_rate_pct": 6.0,
            "acos_pct": 15.0,
        }
    )
    return {
        "net_margin_pct": econ["net_margin_pct"],
        "break_even_acos_pct": econ["break_even_acos_pct"],
        "verdict": econ["verdict"],
    }


def _audit_single_sku(sku_item: dict[str, Any], compliance_skill: str) -> dict[str, Any]:
    """Run zero-cost deterministic compliance + 250B Search Terms + margin audit on one SKU."""
    listing_obj = {
        "title": str(sku_item.get("title") or "").strip(),
        "bullets": list(sku_item.get("bullets") or []),
        "backend_keywords": str(sku_item.get("backend_keywords") or "").strip(),
    }
    val = ComplianceHarness.validate({}, listing_obj, set(), compliance_skill)
    # Exclude pain_points count error because batch audit checks Listing copy only
    violations = [v for v in val["violations"] if "痛点" not in str(v.get("rule", ""))]
    kw_audit = ComplianceHarness.audit_backend_keywords(listing_obj["backend_keywords"])
    margin = _quick_margin_snapshot(sku_item)
    return {
        "sku": sku_item.get("sku") or "",
        "product_name": sku_item.get("product_name") or "",
        "market": sku_item.get("market") or "US",
        "platform": sku_item.get("platform") or "Amazon FBA",
        "original_title": listing_obj["title"],
        "original_bullets": listing_obj["bullets"],
        "original_backend_keywords": listing_obj["backend_keywords"],
        "kw_audit": kw_audit,
        "initial_passed": len(violations) == 0,
        "initial_violations": violations,
        "final_title": listing_obj["title"],
        "final_bullets": listing_obj["bullets"],
        "final_backend_keywords": listing_obj["backend_keywords"],
        "final_passed": len(violations) == 0,
        "final_violations": violations,
        "repaired": False,
        "repair_cost_rmb": 0.0,
        "margin": margin,
    }


async def _repair_single_sku(
    audited: dict[str, Any],
    compliance_skill: str,
    routing: dict[str, str],
    router: ModelRouter,
) -> dict[str, Any]:
    """Repair flagged title/bullets/backend_keywords via Magpie AI and re-validate."""
    if audited["initial_passed"]:
        return audited

    parsed = parse_compliance_rules(compliance_skill)
    sys_prompt = (
        "你是资深跨境合规审校专家。请仅对违规字段做最小精准改写，彻底清除违禁词、"
        "控制标题在站点字数上限内，并生成无逗号、无重复词、<=250 UTF-8字节的后台 Search Terms。\n"
        f"禁用词表：{json.dumps(parsed['banned_phrases'], ensure_ascii=False)}\n"
        '严格返回单个合法 JSON 对象：{"title": "...", "bullets": ["...", ...], "backend_keywords": "..."}'
    )
    user_prompt = (
        f"SKU：{audited['sku']} | 站点：{audited['market']} | 平台：{audited['platform']}\n"
        f"触发的违规清单：\n{json.dumps(audited['initial_violations'], ensure_ascii=False)}\n\n"
        f"原标题：{audited['original_title']}\n"
        f"原五点：{json.dumps(audited['original_bullets'], ensure_ascii=False)}\n"
        f"原后台词（清洗建议：{audited['kw_audit']['cleaned']}）：{audited['original_backend_keywords']}\n\n"
        "请输出合规修复后的 JSON 对象。"
    )
    fixed, meta = await router.chat_json(
        stage="batch_repair",
        model=routing["repair_model"],
        fallback_model=routing["fallback_model"],
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        temperature=0.2,
        max_tokens=2400,
    )

    new_title = str(fixed.get("title") or audited["original_title"]).strip()
    new_bullets = [str(b).strip() for b in (fixed.get("bullets") or audited["original_bullets"]) if str(b).strip()]
    raw_kw = str(fixed.get("backend_keywords") or audited["kw_audit"]["cleaned"]).strip()
    # Deterministic cleanup guarantees <=250 UTF-8 bytes and zero wasted punctuation
    clean_kw = ComplianceHarness.audit_backend_keywords(raw_kw)["cleaned"]

    recheck = ComplianceHarness.validate(
        {},
        {"title": new_title, "bullets": new_bullets, "backend_keywords": clean_kw},
        set(),
        compliance_skill,
    )
    rem_violations = [v for v in recheck["violations"] if "痛点" not in str(v.get("rule", ""))]

    audited["final_title"] = new_title
    audited["final_bullets"] = new_bullets
    audited["final_backend_keywords"] = clean_kw
    audited["final_violations"] = rem_violations
    audited["final_passed"] = len(rem_violations) == 0
    audited["repaired"] = True
    audited["repair_cost_rmb"] = float(meta.get("cost_rmb") or 0.0)
    return audited


async def run_batch_stream(
    skus: list[dict[str, Any]],
    mode: str,
    router: ModelRouter,
    save_batch_fn: Callable[[dict[str, Any]], None],
) -> AsyncIterator[dict[str, Any]]:
    """Run batch SKU compliance audit (and optional concurrent AI repair) yielding SSE events."""
    batch_id = f"batch-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:5]}"
    created_at = time.strftime("%Y-%m-%d %H:%M:%S")
    clean_mode = "repair" if mode == "repair" else "audit"
    compliance_skill = read_skill("compliance-guard.md")
    routing = load_routing()
    rows = skus[:30]

    yield {
        "type": "batch_start",
        "batch_id": batch_id,
        "total": len(rows),
        "mode": clean_mode,
    }

    audited_list = [_audit_single_sku(item, compliance_skill) for item in rows]
    sem = asyncio.Semaphore(3)

    async def _process(idx: int, rec: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        if clean_mode == "repair" and not rec["initial_passed"]:
            async with sem:
                try:
                    rec = await _repair_single_sku(rec, compliance_skill, routing, router)
                except Exception as exc:
                    rec["repair_error"] = str(exc)
        return idx, rec

    tasks = [asyncio.create_task(_process(i, rec)) for i, rec in enumerate(audited_list)]
    results_map: dict[int, dict[str, Any]] = {}
    for fut in asyncio.as_completed(tasks):
        idx, rec = await fut
        results_map[idx] = rec
        yield {"type": "sku_done", "index": idx, "done": len(results_map), "total": len(rows), "item": rec}

    ordered_results = [results_map[i] for i in range(len(rows))]
    total_cost = round(sum(float(r.get("repair_cost_rmb") or 0.0) for r in ordered_results), 6)
    flagged_count = sum(1 for r in ordered_results if not r["initial_passed"])
    repaired_count = sum(1 for r in ordered_results if r["repaired"] and r["final_passed"])
    passed_count = sum(1 for r in ordered_results if r["final_passed"])

    batch_record = {
        "batch_id": batch_id,
        "created_at": created_at,
        "mode": clean_mode,
        "total": len(ordered_results),
        "flagged_count": flagged_count,
        "repaired_count": repaired_count,
        "final_passed_count": passed_count,
        "total_cost_rmb": total_cost,
        "items": ordered_results,
    }
    save_batch_fn(batch_record)
    yield {"type": "batch_done", "batch": batch_record}


def render_batch_export_csv(batch: dict[str, Any]) -> bytes:
    """Export batch compliance audit & repaired copy as UTF-8 BOM Excel CSV."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "SKU",
        "Product Name",
        "Market",
        "Platform",
        "Initial Audit",
        "Initial Violations",
        "Final Status",
        "Auto Repaired",
        "Net Margin %",
        "Break-even ACoS %",
        "Original Title",
        "Final Title (Ready to Upload)",
        "Final Bullets",
        "Cleaned Search Terms (<=250B)",
        "Search Terms Bytes",
    ])
    for item in batch.get("items") or []:
        v_str = "; ".join(f"{v.get('field')}: {v.get('match')}" for v in (item.get("initial_violations") or []))
        margin = item.get("margin") or {}
        kw_bytes = len(str(item.get("final_backend_keywords") or "").encode("utf-8"))
        w.writerow([
            item.get("sku", ""),
            item.get("product_name", ""),
            item.get("market", ""),
            item.get("platform", ""),
            "PASS" if item.get("initial_passed") else "FLAGGED",
            v_str,
            "PASS" if item.get("final_passed") else "NEEDS_REVIEW",
            "YES" if item.get("repaired") else "NO",
            margin.get("net_margin_pct", ""),
            margin.get("break_even_acos_pct", ""),
            item.get("original_title", ""),
            item.get("final_title", ""),
            " || ".join(item.get("final_bullets") or []),
            item.get("final_backend_keywords", ""),
            kw_bytes,
        ])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")
