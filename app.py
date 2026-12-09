"""FastAPI backend for CrossBorder Agent Harness."""

from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from batch_engine import render_batch_export_csv, run_batch_stream
from cs_agent import CS_PRESETS, CS_SCENARIOS, generate_cs_reply
from economics import calculate_unit_economics
from exporters import render_listing_csv, render_standalone_report_html
from harness import (
    ALLOWED_SKILLS,
    ComplianceHarness,
    DATA_DIR,
    ModelRouter,
    ensure_data_dir,
    list_skills,
    load_routing,
    read_skill,
    reset_skill,
    run_pipeline_stream,
    save_routing,
    write_skill,
)
from importers import (
    DEMO_BATCH_SKUS,
    build_batch_template_csv,
    extract_uploaded_file,
    fetch_product_from_url,
    parse_reviews_upload,
    parse_sku_batch_upload,
)
from presets import get_presets
from home_decor import (
    HOME_DECOR_PRESETS,
    audit_sku_matrix,
    build_home_decor_template_csv,
    export_amazon_flat_file_csv,
    export_shopify_variants_csv,
    generate_variant_matrix,
    inspect_and_pack_images,
    parse_home_decor_upload,
    polish_home_decor_listing,
    scan_home_decor_compliance,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DB_PATH = DATA_DIR / "harness.db"

app = FastAPI(title="CrossBorder Agent Harness", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

router_client = ModelRouter()


def _db_conn() -> sqlite3.Connection:
    ensure_data_dir()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _db_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                approved_at TEXT DEFAULT '',
                status TEXT NOT NULL,
                product_name TEXT NOT NULL,
                market TEXT NOT NULL,
                platform TEXT NOT NULL,
                total_tokens INTEGER DEFAULT 0,
                total_cost_rmb REAL DEFAULT 0.0,
                repaired INTEGER DEFAULT 0,
                payload_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS batch_runs (
                batch_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                mode TEXT NOT NULL,
                total INTEGER DEFAULT 0,
                flagged_count INTEGER DEFAULT 0,
                repaired_count INTEGER DEFAULT 0,
                total_cost_rmb REAL DEFAULT 0.0,
                payload_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_batch_record(batch_record: dict[str, Any]) -> None:
    with _db_conn() as conn:
        conn.execute(
            """
            INSERT INTO batch_runs (
                batch_id, created_at, mode, total, flagged_count, repaired_count, total_cost_rmb, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(batch_id) DO UPDATE SET
                payload_json = excluded.payload_json
            """,
            (
                batch_record["batch_id"],
                batch_record["created_at"],
                batch_record["mode"],
                int(batch_record.get("total") or 0),
                int(batch_record.get("flagged_count") or 0),
                int(batch_record.get("repaired_count") or 0),
                float(batch_record.get("total_cost_rmb") or 0.0),
                json.dumps(batch_record, ensure_ascii=False),
            ),
        )
        conn.commit()


def load_batch_record(batch_id: str) -> dict[str, Any] | None:
    with _db_conn() as conn:
        row = conn.execute("SELECT payload_json FROM batch_runs WHERE batch_id = ?", (batch_id,)).fetchone()
        if not row:
            return None
        return json.loads(row["payload_json"])


init_db()


def save_run_record(run_record: dict[str, Any]) -> None:
    telemetry = run_record.get("telemetry") or {}
    audit = run_record.get("compliance_audit") or {}
    with _db_conn() as conn:
        conn.execute(
            """
            INSERT INTO runs (
                run_id, created_at, approved_at, status, product_name, market, platform,
                total_tokens, total_cost_rmb, repaired, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                approved_at = excluded.approved_at,
                status = excluded.status,
                product_name = excluded.product_name,
                market = excluded.market,
                platform = excluded.platform,
                total_tokens = excluded.total_tokens,
                total_cost_rmb = excluded.total_cost_rmb,
                repaired = excluded.repaired,
                payload_json = excluded.payload_json
            """,
            (
                run_record["run_id"],
                run_record["created_at"],
                run_record.get("approved_at", ""),
                run_record["status"],
                run_record["product_name"],
                run_record["market"],
                run_record["platform"],
                int(telemetry.get("total_tokens", 0)),
                float(telemetry.get("total_cost_rmb", 0.0)),
                1 if audit.get("repaired") else 0,
                json.dumps(run_record, ensure_ascii=False),
            ),
        )
        conn.commit()


def load_run_record(run_id: str) -> dict[str, Any] | None:
    with _db_conn() as conn:
        row = conn.execute("SELECT payload_json FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if not row:
            return None
        return json.loads(row["payload_json"])


def list_run_summaries(limit: int = 30) -> list[dict[str, Any]]:
    with _db_conn() as conn:
        rows = conn.execute(
            """
            SELECT run_id, created_at, approved_at, status, product_name, market, platform,
                   total_tokens, total_cost_rmb, repaired
            FROM runs
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def compute_telemetry_summary() -> dict[str, Any]:
    with _db_conn() as conn:
        agg = conn.execute(
            """
            SELECT COUNT(*) AS total_runs,
                   SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) AS approved_runs,
                   SUM(CASE WHEN repaired = 1 THEN 1 ELSE 0 END) AS intercepted_runs,
                   COALESCE(SUM(total_tokens), 0) AS total_tokens,
                   COALESCE(SUM(total_cost_rmb), 0.0) AS total_cost_rmb
            FROM runs
            """
        ).fetchone()
        recent_rows = conn.execute(
            "SELECT payload_json FROM runs ORDER BY created_at DESC LIMIT 8"
        ).fetchall()

    total_runs = int(agg["total_runs"] or 0)
    total_cost = float(agg["total_cost_rmb"] or 0.0)
    recent_calls: list[dict[str, Any]] = []
    for r in recent_rows:
        data = json.loads(r["payload_json"])
        for m in data.get("call_metrics") or []:
            recent_calls.append(
                {
                    "run_id": data["run_id"],
                    "product_name": data["product_name"],
                    "stage": m.get("stage"),
                    "model": m.get("model"),
                    "latency_ms": m.get("latency_ms", 0),
                    "total_tokens": m.get("total_tokens", 0),
                    "reasoning_tokens": m.get("reasoning_tokens", 0),
                    "cost_rmb": m.get("cost_rmb", 0.0),
                    "fallback_used": m.get("fallback_used", False),
                }
            )
    return {
        "total_runs": total_runs,
        "approved_runs": int(agg["approved_runs"] or 0),
        "intercepted_runs": int(agg["intercepted_runs"] or 0),
        "total_tokens": int(agg["total_tokens"] or 0),
        "total_cost_rmb": round(total_cost, 6),
        "avg_cost_rmb": round(total_cost / total_runs, 6) if total_runs > 0 else 0.0,
        "recent_calls": recent_calls[:20],
    }


class SkillUpdateBody(BaseModel):
    content: str = Field(..., min_length=10)


class RoutingUpdateBody(BaseModel):
    ingest_model: str | None = None
    insight_model: str | None = None
    draft_model: str | None = None
    repair_model: str | None = None
    fallback_model: str | None = None


class RunRequestBody(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=200)
    market: str = Field(default="US", max_length=20)
    platform: str = Field(default="Amazon", max_length=80)
    selling_points: str = Field(..., min_length=2)
    reviews_text: str = Field(..., min_length=2)
    reference_url: str = Field(default="", max_length=500)
    stress_test_compliance: bool = Field(default=False)


class ApproveRequestBody(BaseModel):
    title: str | None = None
    bullets: list[str] | None = None
    backend_keywords: str | None = None
    approval_note: str = Field(default="业务复核通过，准予导出上架。", max_length=300)


@app.get("/healthz")
async def healthz() -> dict[str, Any]:
    return {"ok": True, "service": "crossborder-agent-harness"}


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(content=html, headers={"Cache-Control": "no-store"})


@app.get("/api/presets")
async def api_presets() -> dict[str, Any]:
    return {"presets": get_presets()}


@app.get("/api/skills")
async def api_skills() -> dict[str, Any]:
    return {"skills": list_skills()}


@app.put("/api/skills/{name}")
async def api_update_skill(name: str, body: SkillUpdateBody) -> dict[str, Any]:
    if name not in ALLOWED_SKILLS:
        raise HTTPException(status_code=404, detail="Skill not found")
    updated = write_skill(name, body.content)
    return {"ok": True, "skill": updated}


@app.post("/api/skills/{name}/reset")
async def api_reset_skill(name: str) -> dict[str, Any]:
    if name not in ALLOWED_SKILLS:
        raise HTTPException(status_code=404, detail="Skill not found")
    updated = reset_skill(name)
    return {"ok": True, "skill": updated}


@app.get("/api/routing")
async def api_get_routing() -> dict[str, Any]:
    gateway = await router_client.list_models()
    return {
        "gateway": gateway,
        "routing": load_routing(),
        "telemetry": compute_telemetry_summary(),
    }


@app.put("/api/routing")
async def api_put_routing(body: RoutingUpdateBody) -> dict[str, Any]:
    saved = save_routing(body.model_dump(exclude_none=True))
    return {"ok": True, "routing": saved}


@app.get("/api/runs")
async def api_list_runs() -> dict[str, Any]:
    return {"runs": list_run_summaries()}


@app.get("/api/runs/{run_id}")
async def api_get_run(run_id: str) -> dict[str, Any]:
    rec = load_run_record(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run": rec}


@app.post("/api/runs/{run_id}/approve")
async def api_approve_run(run_id: str, body: ApproveRequestBody) -> dict[str, Any]:
    rec = load_run_record(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Run not found")

    listing = rec.get("listing") or {}
    if body.title is not None and body.title.strip():
        listing["title"] = body.title.strip()
    if body.bullets is not None and len(body.bullets) > 0:
        listing["bullets"] = [b.strip() for b in body.bullets if b.strip()]
    if body.backend_keywords is not None:
        listing["backend_keywords"] = body.backend_keywords.strip()
    rec["listing"] = listing

    # Re-run deterministic validator after manual edit to keep audit accurate
    valid_ids = {r["id"] for r in (rec.get("reviews") or [])}
    recheck = ComplianceHarness.validate(rec.get("insight") or {}, listing, valid_ids, read_skill("compliance-guard.md"))
    audit = rec.get("compliance_audit") or {}
    audit["final_passed"] = recheck["passed"]
    audit["final_violations"] = recheck["violations"]
    rec["compliance_audit"] = audit

    rec["status"] = "approved"
    rec["approved_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    rec["approval_note"] = body.approval_note.strip()
    save_run_record(rec)
    return {"ok": True, "run": rec}


@app.post("/api/runs/stream")
async def api_runs_stream(body: RunRequestBody, request: Request) -> StreamingResponse:
    async def event_generator():
        try:
            async for ev in run_pipeline_stream(body.model_dump(), router_client, save_run_record):
                if await request.is_disconnected():
                    break
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as exc:
            err_ev = {"type": "error", "message": str(exc)}
            yield f"data: {json.dumps(err_ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/runs/{run_id}/export/report.html")
async def api_export_report(run_id: str) -> Response:
    rec = load_run_record(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Run not found")
    html_str = render_standalone_report_html(rec)
    return HTMLResponse(
        content=html_str,
        headers={"Content-Disposition": f'inline; filename="{run_id}-report.html"'},
    )


@app.get("/api/runs/{run_id}/export/listing.csv")
async def api_export_csv(run_id: str) -> Response:
    rec = load_run_record(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Run not found")
    csv_bytes = render_listing_csv(rec)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{run_id}-listing.csv"'},
    )


@app.get("/api/runs/{run_id}/export/payload.json")
async def api_export_json(run_id: str) -> Response:
    rec = load_run_record(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Run not found")
    body = json.dumps(rec, ensure_ascii=False, indent=2).encode("utf-8")
    return Response(
        content=body,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{run_id}-payload.json"'},
    )


class EconomicsCalcBody(BaseModel):
    market: str = Field(default="US", max_length=12)
    platform: str = Field(default="Amazon FBA", max_length=60)
    shipping_channel: str = Field(default="air_ddp", max_length=32)
    selling_price: float = Field(..., gt=0)
    cost_cny: float = Field(default=0.0, ge=0)
    packaging_cny: float = Field(default=3.5, ge=0)
    weight_kg: float = Field(default=0.5, gt=0)
    length_cm: float = Field(default=22.0, ge=0)
    width_cm: float = Field(default=16.0, ge=0)
    height_cm: float = Field(default=10.0, ge=0)
    freight_rate_cny: float | None = None
    fx_rate: float | None = None
    customs_rate_pct: float | None = None
    vat_rate_pct: float | None = None
    referral_pct: float | None = None
    fba_fee: float | None = None
    return_rate_pct: float | None = 6.0
    unsellable_ratio_pct: float | None = 45.0
    return_proc_fee: float | None = None
    acos_pct: float | None = 15.0


class UrlImportBody(BaseModel):
    url: str = Field(..., min_length=8, max_length=800)


class CsGenerateBody(BaseModel):
    scenario: str = Field(default="review_recovery", max_length=40)
    market: str = Field(default="US", max_length=12)
    product_name: str = Field(default="", max_length=200)
    order_id: str = Field(default="", max_length=80)
    customer_message: str = Field(..., min_length=4, max_length=4000)
    policy_stance: str = Field(default="", max_length=1000)


@app.post("/api/economics/calc")
async def api_economics_calc(body: EconomicsCalcBody) -> dict[str, Any]:
    return {"ok": True, "result": calculate_unit_economics(body.model_dump())}


@app.post("/api/import/reviews")
async def api_import_reviews(request: Request) -> dict[str, Any]:
    try:
        filename, file_bytes, _ = await extract_uploaded_file(request)
        if not file_bytes:
            raise ValueError("未接收到文件内容。")
        parsed = parse_reviews_upload(filename, file_bytes)
        return {"ok": True, **parsed}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/import/url")
async def api_import_url(body: UrlImportBody) -> dict[str, Any]:
    try:
        return await fetch_product_from_url(body.url)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/cs/presets")
async def api_cs_presets() -> dict[str, Any]:
    return {"scenarios": CS_SCENARIOS, "presets": CS_PRESETS}


@app.post("/api/cs/generate")
async def api_cs_generate(body: CsGenerateBody) -> dict[str, Any]:
    try:
        return await generate_cs_reply(body.model_dump(), router_client)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/batch/template.csv")
async def api_batch_template_csv() -> Response:
    csv_bytes = build_batch_template_csv()
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="crossborder-batch-sku-template.csv"'},
    )


@app.get("/api/batch/demo")
async def api_batch_demo() -> dict[str, Any]:
    return {"skus": DEMO_BATCH_SKUS}


@app.post("/api/batch/run")
async def api_batch_run(request: Request) -> StreamingResponse:
    try:
        filename, file_bytes, data = await extract_uploaded_file(request)
        mode = str(data.get("mode") or "audit").strip().lower()
        if file_bytes:
            skus = parse_sku_batch_upload(filename, file_bytes)
        elif isinstance(data.get("rows"), list) and data["rows"]:
            skus = data["rows"][:30]
        else:
            skus = DEMO_BATCH_SKUS
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    async def event_generator():
        try:
            async for ev in run_batch_stream(skus, mode, router_client, save_batch_record):
                if await request.is_disconnected():
                    break
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as exc:
            err_ev = {"type": "error", "message": str(exc)}
            yield f"data: {json.dumps(err_ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


@app.get("/api/batch/{batch_id}/export.csv")
async def api_batch_export_csv(batch_id: str) -> Response:
    batch = load_batch_record(batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Batch record not found")
    csv_bytes = render_batch_export_csv(batch)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{batch_id}-audit.csv"'},
    )


# ---------------- Home-Decor Multi-SKU Archiving & Compliance Workbench ----------------
class HomeDecorMatrixBody(BaseModel):
    mode: str = Field(default="audit", max_length=24)  # "audit" or "expand"
    rows: list[dict[str, Any]] = Field(default_factory=list)
    parent_sku: str = Field(default="HD-SKU-01", max_length=80)
    colors: str = Field(default="", max_length=600)
    sizes: str = Field(default="", max_length=600)
    pkg_dims: str = Field(default="36*28*7 cm", max_length=80)
    weight: str = Field(default="1.35 kg", max_length=40)
    price: float = Field(default=39.99)
    cost_cny: float = Field(default=62.0)
    selling_points: str = Field(default="", max_length=3000)
    raw_title: str = Field(default="", max_length=500)
    raw_bullets: list[str] = Field(default_factory=list)
    raw_keywords: str = Field(default="", max_length=800)


class HomeDecorPolishBody(BaseModel):
    market: str = Field(default="US", max_length=12)
    product_name: str = Field(default="", max_length=250)
    selling_points: str = Field(default="", max_length=3000)
    raw_title: str = Field(default="", max_length=500)
    raw_bullets: list[str] = Field(default_factory=list)
    raw_keywords: str = Field(default="", max_length=800)


class HomeDecorImagePackBody(BaseModel):
    images: list[dict[str, Any]] = Field(..., min_length=1)


class HomeDecorExportBody(BaseModel):
    rows: list[dict[str, Any]] = Field(default_factory=list)
    polished: dict[str, Any] | None = None
    raw_title: str = Field(default="")
    raw_bullets: list[str] = Field(default_factory=list)
    raw_keywords: str = Field(default="")


@app.get("/api/homedecor/presets")
async def api_homedecor_presets() -> dict[str, Any]:
    return {"presets": HOME_DECOR_PRESETS}


@app.get("/api/homedecor/template.csv")
async def api_homedecor_template_csv() -> Response:
    return Response(
        content=build_home_decor_template_csv(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="home-decor-sku-template.csv"'},
    )


@app.post("/api/homedecor/import")
async def api_homedecor_import(request: Request) -> dict[str, Any]:
    try:
        filename, file_bytes, _ = await extract_uploaded_file(request)
        if not file_bytes:
            raise ValueError("未接收到上传文件内容。")
        rows = parse_home_decor_upload(filename, file_bytes)
        matrix = audit_sku_matrix(rows)
        return {"ok": True, "filename": filename, **matrix}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/homedecor/matrix")
async def api_homedecor_matrix(body: HomeDecorMatrixBody) -> dict[str, Any]:
    try:
        if body.mode == "expand":
            matrix = generate_variant_matrix(body.model_dump())
        else:
            matrix = audit_sku_matrix(body.rows)
        compliance = scan_home_decor_compliance({
            "selling_points": body.selling_points,
            "title": body.raw_title,
            "bullets": body.raw_bullets,
            "backend_keywords": body.raw_keywords,
            "variant_rows": matrix["rows"],
        })
        return {"ok": True, **matrix, "compliance": compliance}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/homedecor/polish")
async def api_homedecor_polish(body: HomeDecorPolishBody) -> dict[str, Any]:
    try:
        return await polish_home_decor_listing(body.model_dump(), router_client)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/homedecor/images/pack")
async def api_homedecor_images_pack(body: HomeDecorImagePackBody) -> dict[str, Any]:
    try:
        zip_bytes, summary = inspect_and_pack_images(body.images)
        packs_dir = DATA_DIR / "packs"
        packs_dir.mkdir(parents=True, exist_ok=True)
        # Keep only the 6 most recent ZIP packs on disk
        existing = sorted(packs_dir.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in existing[5:]:
            old.unlink(missing_ok=True)
        zip_path = packs_dir / f"{summary['pack_id']}.zip"
        zip_path.write_bytes(zip_bytes)
        return {"ok": True, "download_url": f"api/homedecor/images/{summary['pack_id']}.zip", **summary}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/homedecor/images/{pack_id}.zip")
async def api_homedecor_images_download(pack_id: str) -> Response:
    if not re.fullmatch(r"imgpack-\d{8}-\d{6}-[a-f0-9]+", pack_id):
        raise HTTPException(status_code=400, detail="Invalid pack id")
    zip_path = DATA_DIR / "packs" / f"{pack_id}.zip"
    if not zip_path.exists():
        raise HTTPException(status_code=404, detail="Image pack expired or not found")
    return Response(
        content=zip_path.read_bytes(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{pack_id}.zip"'},
    )


@app.post("/api/homedecor/export/amazon.csv")
async def api_homedecor_export_amazon(body: HomeDecorExportBody) -> Response:
    csv_bytes = export_amazon_flat_file_csv(body.model_dump())
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="amazon-homedecor-flatfile.csv"'},
    )


@app.post("/api/homedecor/export/shopify.csv")
async def api_homedecor_export_shopify(body: HomeDecorExportBody) -> Response:
    csv_bytes = export_shopify_variants_csv(body.model_dump())
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="shopify-homedecor-variants.csv"'},
    )
