"""Standalone HTML Executive Report & UTF-8 BOM CSV Exporter."""

from __future__ import annotations

import csv
import html
import io
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_listing_csv(run: dict[str, Any]) -> bytes:
    """Export localized listing & compliance telemetry as UTF-8 BOM CSV for Excel/WPS."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Run ID",
            "Status",
            "Market",
            "Platform",
            "Product Name",
            "Localized Title",
            "Title (ZH)",
            "Bullet 1",
            "Bullet 2",
            "Bullet 3",
            "Bullet 4",
            "Bullet 5",
            "Backend Keywords",
            "TikTok 3s Hook",
            "Compliance Initial Passed",
            "Compliance Repaired",
            "Compliance Final Passed",
            "Reviews Cited Count",
            "Total Tokens",
            "Estimated Cost (RMB)",
        ]
    )

    listing = run.get("listing") or {}
    bullets = list(listing.get("bullets") or [])
    while len(bullets) < 5:
        bullets.append("")
    tiktok = listing.get("tiktok_script") or {}
    audit = run.get("compliance_audit") or {}
    telemetry = run.get("telemetry") or {}

    writer.writerow(
        [
            run.get("run_id", ""),
            run.get("status", ""),
            run.get("market", ""),
            run.get("platform", ""),
            run.get("product_name", ""),
            listing.get("title", ""),
            listing.get("title_zh", ""),
            bullets[0],
            bullets[1],
            bullets[2],
            bullets[3],
            bullets[4],
            listing.get("backend_keywords", ""),
            tiktok.get("hook_3s", "") if isinstance(tiktok, dict) else "",
            "PASS" if audit.get("initial_passed") else "INTERCEPTED",
            "YES" if audit.get("repaired") else "NO",
            "PASS" if audit.get("final_passed") else "FAIL",
            len(run.get("reviews") or []),
            telemetry.get("total_tokens", 0),
            telemetry.get("total_cost_rmb", 0.0),
        ]
    )
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def render_standalone_report_html(run: dict[str, Any]) -> str:
    """Render a zero-dependency standalone HTML executive report."""
    insight = run.get("insight") or {}
    listing = run.get("listing") or {}
    audit = run.get("compliance_audit") or {}
    telemetry = run.get("telemetry") or {}
    reviews = run.get("reviews") or []
    pain_points = insight.get("pain_points") or []
    winning_angles = insight.get("winning_angles") or []
    bullets = listing.get("bullets") or []
    bullets_zh = listing.get("bullets_zh") or []
    tiktok = listing.get("tiktok_script") or {}

    status_label = "已人工审核放行" if run.get("status") == "approved" else "待人工审核确认"
    status_color = "#0D7A6F" if run.get("status") == "approved" else "#C25E00"

    pain_rows = ""
    for pp in pain_points:
        share = int(pp.get("share_pct") or 0)
        pain_rows += f"""
        <div class="card">
          <div class="card-head">
            <strong>{_esc(pp.get('category'))}</strong>
            <span class="badge">占比约 {share}% / 严重度: {_esc(pp.get('severity', '中'))}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:{min(max(share, 4), 100)}%"></div></div>
          <p>{_esc(pp.get('summary'))}</p>
          <p class="fix"><strong>改款/运营建议：</strong>{_esc(pp.get('actionable_fix'))}</p>
        </div>"""

    angle_rows = ""
    for ag in winning_angles:
        angle_rows += f"""
        <li><strong>{_esc(ag.get('angle'))}：</strong>{_esc(ag.get('why_it_works'))}</li>"""

    bullet_rows = ""
    for idx, b in enumerate(bullets):
        zh = bullets_zh[idx] if idx < len(bullets_zh) else ""
        bullet_rows += f"""
        <li>
          <div class="b-en">{_esc(b)}</div>
          {f'<div class="b-zh">中文回译：{_esc(zh)}</div>' if zh else ''}
        </li>"""

    sb_rows = ""
    if isinstance(tiktok, dict):
        for s in tiktok.get("storyboard") or []:
            sb_rows += f"<tr><td>{_esc(s.get('time'))}</td><td>{_esc(s.get('visual'))}</td><td>{_esc(s.get('voiceover'))}</td></tr>"

    audit_html = "<p>初稿一次通过全部违禁词与结构校验，无需重写。</p>"
    if audit.get("initial_violations"):
        v_items = "".join(
            f"<li><strong>[{_esc(v.get('field'))}]</strong> 命中 <code>{_esc(v.get('match'))}</code> — {_esc(v.get('detail'))}</li>"
            for v in audit["initial_violations"]
        )
        audit_html = f"""
        <p><strong>拦截记录（共 {len(audit['initial_violations'])} 项）：</strong></p>
        <ul>{v_items}</ul>
        <p><strong>原始问题标题：</strong><code>{_esc(audit.get('before_title'))}</code></p>
        <p><strong>自愈结果：</strong>经过 {audit.get('repair_rounds', 1)} 轮自动重写并复检，当前状态为 <strong>{'合规通过' if audit.get('final_passed') else '仍需人工复核'}</strong>。</p>
        """

    rev_rows = "".join(f"<tr><td class='rid'>[{_esc(r.get('id'))}]</td><td>{_esc(r.get('text'))}</td></tr>" for r in reviews)

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>跨境出海选品洞察与上架交付报告 - {_esc(run.get('product_name'))}</title>
<style>
  body {{ font-family: "PingFang SC", "Microsoft YaHei", system-ui, sans-serif; background:#F6F7F9; color:#182230; margin:0; padding:32px 20px; line-height:1.65; }}
  .wrap {{ max-width:960px; margin:0 auto; background:#fff; border:1px solid #D9DDE3; border-radius:10px; padding:36px 40px; }}
  h1 {{ font-size:22px; margin:0 0 8px; color:#0F2942; }}
  h2 {{ font-size:16px; margin:28px 0 12px; padding-bottom:6px; border-bottom:1px solid #E5E8ED; color:#0F2942; }}
  .meta {{ display:flex; flex-wrap:wrap; gap:12px 24px; font-size:13px; color:#526071; margin-bottom:20px; }}
  .pill {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:12px; font-weight:600; color:#fff; background:{status_color}; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:16px 0 24px; }}
  .kpi {{ background:#F8FAFC; border:1px solid #E5E8ED; border-radius:8px; padding:12px 14px; }}
  .kpi .k {{ font-size:12px; color:#526071; }}
  .kpi .v {{ font-size:18px; font-weight:700; color:#0F2942; margin-top:4px; font-variant-numeric:tabular-nums; }}
  .card {{ border:1px solid #E5E8ED; border-radius:8px; padding:14px 16px; margin-bottom:12px; background:#FAFBFC; }}
  .card-head {{ display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px; }}
  .badge {{ font-size:12px; color:#0F2942; background:#E8EEF5; padding:2px 8px; border-radius:4px; }}
  .bar-track {{ height:7px; background:#E5E8ED; border-radius:999px; overflow:hidden; margin-bottom:8px; }}
  .bar-fill {{ height:100%; background:#0F2942; }}
  .fix {{ font-size:13px; color:#0D7A6F; margin:6px 0 0; }}
  .title-box {{ background:#F4F7FA; border-left:4px solid #0F2942; padding:12px 16px; border-radius:4px; margin-bottom:14px; }}
  .b-en {{ font-weight:500; }}
  .b-zh {{ font-size:13px; color:#526071; margin-top:2px; margin-bottom:8px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ border:1px solid #E5E8ED; padding:8px 10px; text-align:left; vertical-align:top; }}
  th {{ background:#F6F7F9; color:#0F2942; }}
  .rid {{ font-weight:700; color:#0F2942; white-space:nowrap; width:64px; }}
  code {{ background:#F1F3F6; padding:1px 5px; border-radius:4px; font-size:12px; }}
  @media (max-width:700px) {{ .kpi-grid {{ grid-template-columns:repeat(2,1fr); }} .wrap {{ padding:20px; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="meta">
    <span class="pill">{status_label}</span>
    <span>站点：<strong>{_esc(run.get('market'))}</strong></span>
    <span>平台：<strong>{_esc(run.get('platform'))}</strong></span>
    <span>运行编号：<code>{_esc(run.get('run_id'))}</code></span>
    <span>生成时间：{_esc(run.get('created_at'))}</span>
  </div>
  <h1>{_esc(run.get('product_name'))} — 出海选品洞察与上架交付报告</h1>
  <p>{_esc(insight.get('executive_summary'))}</p>

  <div class="kpi-grid">
    <div class="kpi"><div class="k">溯源评论样本</div><div class="v">{len(reviews)} 条</div></div>
    <div class="kpi"><div class="k">合规校验状态</div><div class="v">{'100% 通过' if audit.get('final_passed') else '待复核'}</div></div>
    <div class="kpi"><div class="k">总 Token 消耗</div><div class="v">{int(telemetry.get('total_tokens', 0)):,}</div></div>
    <div class="kpi"><div class="k">单次估算成本</div><div class="v">¥{float(telemetry.get('total_cost_rmb', 0.0)):.4f}</div></div>
  </div>

  <h2>1. 竞品评论痛点聚类（含 [R#] 证据引用）</h2>
  {pain_rows}
  <p><strong>核心买家画像：</strong>{_esc(insight.get('buyer_persona'))}</p>
  <p><strong>差异化主推卖点：</strong></p>
  <ul>{angle_rows}</ul>

  <h2>2. Harness 合规拦截与自动重写审计</h2>
  {audit_html}

  <h2>3. 本土化 Listing 交付包（{_esc(listing.get('target_language', run.get('market')))}）</h2>
  <div class="title-box">
    <div><strong>Title：</strong>{_esc(listing.get('title'))}</div>
    <div class="b-zh">中文回译：{_esc(listing.get('title_zh'))}</div>
  </div>
  <ol>{bullet_rows}</ol>
  <p><strong>后台检索词（Backend Search Terms）：</strong><code>{_esc(listing.get('backend_keywords'))}</code></p>

  <h2>4. TikTok / Reels 30 秒带货脚本</h2>
  <p><strong>前 3 秒 Hook：</strong>{_esc(tiktok.get('hook_3s') if isinstance(tiktok, dict) else '')}</p>
  <table>
    <thead><tr><th>时间段</th><th>画面建议</th><th>口播文案</th></tr></thead>
    <tbody>{sb_rows}</tbody>
  </table>

  <h2>5. 原始买家评论证据索引</h2>
  <table>
    <thead><tr><th>编号</th><th>原始评论内容</th></tr></thead>
    <tbody>{rev_rows}</tbody>
  </table>
</div>
</body>
</html>"""
