"""Core Agent Harness: Multi-model router, dynamic Skills loader, deterministic compliance guard, and streaming pipeline."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import re
import socket
import time
import uuid
from dataclasses import dataclass
from html import unescape
from pathlib import Path
from typing import Any, AsyncIterator, Callable
from urllib.parse import urlparse

import aiohttp

BASE_DIR = Path(__file__).resolve().parent
SKILLS_DIR = BASE_DIR / "skills"
DATA_DIR = BASE_DIR / "data"
ROUTING_FILE = DATA_DIR / "routing.json"

ALLOWED_SKILLS = {
    "review-insight.md": {
        "title": "竞品洞察规范",
        "stage": "Stage 2 · 评论洞察",
        "description": "规定海外评论归因维度、4大痛点聚类结构与强制 [R#] 证据溯源格式。",
    },
    "listing-localization.md": {
        "title": "多语种上架规范",
        "stage": "Stage 3 · 文案本地化",
        "description": "规定 US/DE/JP/UK 站点标题长度、五点结构、SEO词表与 TikTok 脚本格式。",
    },
    "compliance-guard.md": {
        "title": "合规与溯源校验规则",
        "stage": "Stage 4 · Harness 确定性校验",
        "description": "后端拦截器实时读取的违禁词库与结构红线，保存后立即对下一次运行生效。",
    },
    "buyer-messaging-guard.md": {
        "title": "站内信与买家沟通红线",
        "stage": "客服与 B2B 询盘 Agent",
        "description": "防止触发亚马逊买家消息封号红线（诱导删改差评、留五星好评、引导站外联系）。",
    },
    "home-decor-compliance.md": {
        "title": "家居软装侵权与材质合规词库",
        "stage": "家居软装 SKU 建档助手",
        "description": "涵盖 Velcro/IKEA 等商标侵权、EPA 杀菌宣称、FTC 竹纤维规则及替换建议，热更新生效。",
    },
}

DEFAULT_ROUTING = {
    "ingest_model": "deepseek/deepseek-v4-flash",
    "insight_model": "deepseek/deepseek-v4-pro",
    "draft_model": "deepseek/deepseek-v4-flash",
    "repair_model": "deepseek/deepseek-v4-pro",
    "fallback_model": "deepseek/deepseek-flash",
}

# Estimated RMB cost per 1,000 tokens (transparent reference pricing for gateway telemetry)
MODEL_PRICING_RMB = {
    "deepseek/deepseek-v4-flash": (0.001, 0.002),
    "deepseek/deepseek-flash": (0.001, 0.002),
    "deepseek/deepseek-v4-pro": (0.004, 0.012),
}

DEFAULT_SKILL_CACHE: dict[str, str] = {}
for _fname in ALLOWED_SKILLS:
    _p = SKILLS_DIR / _fname
    if _p.exists():
        DEFAULT_SKILL_CACHE[_fname] = _p.read_text(encoding="utf-8")


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def list_skills() -> list[dict[str, str]]:
    items = []
    for fname, meta in ALLOWED_SKILLS.items():
        path = SKILLS_DIR / fname
        content = path.read_text(encoding="utf-8") if path.exists() else DEFAULT_SKILL_CACHE.get(fname, "")
        items.append(
            {
                "name": fname,
                "title": meta["title"],
                "stage": meta["stage"],
                "description": meta["description"],
                "content": content,
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(path.stat().st_mtime))
                if path.exists()
                else "",
            }
        )
    return items


def read_skill(name: str) -> str:
    if name not in ALLOWED_SKILLS:
        raise ValueError(f"Unsupported skill file: {name}")
    path = SKILLS_DIR / name
    if not path.exists():
        return DEFAULT_SKILL_CACHE.get(name, "")
    return path.read_text(encoding="utf-8")


def write_skill(name: str, content: str) -> dict[str, str]:
    if name not in ALLOWED_SKILLS:
        raise ValueError(f"Unsupported skill file: {name}")
    path = SKILLS_DIR / name
    path.write_text(content, encoding="utf-8")
    return {
        "name": name,
        "title": ALLOWED_SKILLS[name]["title"],
        "stage": ALLOWED_SKILLS[name]["stage"],
        "description": ALLOWED_SKILLS[name]["description"],
        "content": content,
    }


def reset_skill(name: str) -> dict[str, str]:
    if name not in ALLOWED_SKILLS:
        raise ValueError(f"Unsupported skill file: {name}")
    default_txt = DEFAULT_SKILL_CACHE.get(name, "")
    return write_skill(name, default_txt)


def load_routing() -> dict[str, str]:
    ensure_data_dir()
    if ROUTING_FILE.exists():
        try:
            saved = json.loads(ROUTING_FILE.read_text(encoding="utf-8"))
            merged = dict(DEFAULT_ROUTING)
            for k in DEFAULT_ROUTING:
                if isinstance(saved.get(k), str) and saved[k].strip():
                    merged[k] = saved[k].strip()
            return merged
        except Exception:
            pass
    return dict(DEFAULT_ROUTING)


def save_routing(cfg: dict[str, str]) -> dict[str, str]:
    ensure_data_dir()
    merged = load_routing()
    for k in DEFAULT_ROUTING:
        if isinstance(cfg.get(k), str) and cfg[k].strip():
            merged[k] = cfg[k].strip()
    ROUTING_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    return merged


def estimate_cost_rmb(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    in_price, out_price = MODEL_PRICING_RMB.get(model, (0.002, 0.006))
    cost = (prompt_tokens / 1000.0) * in_price + (completion_tokens / 1000.0) * out_price
    return round(cost, 6)


def parse_compliance_rules(skill_markdown: str | None = None) -> dict[str, Any]:
    """Dynamically parse BANNED_PHRASES and STRUCTURAL_RULES from skills/compliance-guard.md."""
    text = skill_markdown if skill_markdown is not None else read_skill("compliance-guard.md")
    banned: list[str] = []
    rules: dict[str, Any] = {
        "max_title_length": 200,
        "required_bullets": 5,
        "require_evidence_citations": True,
        "min_pain_points": 4,
    }

    section = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("## "):
            heading = line[3:].strip().upper()
            if "BANNED_PHRASES" in heading:
                section = "BANNED"
            elif "STRUCTURAL_RULES" in heading:
                section = "RULES"
            else:
                section = None
            continue

        if not line.startswith("- "):
            continue
        item = line[2:].strip()
        if not item:
            continue

        if section == "BANNED":
            banned.append(item)
        elif section == "RULES" and ":" in item:
            k, v = [part.strip() for part in item.split(":", 1)]
            if k in ("max_title_length", "required_bullets", "min_pain_points"):
                try:
                    rules[k] = int(v)
                except ValueError:
                    pass
            elif k == "require_evidence_citations":
                rules[k] = v.lower() in ("true", "1", "yes")

    return {"banned_phrases": banned, "rules": rules}


class ComplianceHarness:
    """Deterministic Python validator enforcing skills/compliance-guard.md."""

    @staticmethod
    def audit_backend_keywords(text: str, max_bytes: int = 250) -> dict[str, Any]:
        """Validate Amazon Search Terms byte limit (<=250 UTF-8 bytes), punctuation, and duplicate tokens."""
        raw = str(text or "").strip()
        byte_len = len(raw.encode("utf-8"))
        has_punct = bool(re.search(r"[,;，；、]", raw))

        raw_tokens = [t.strip() for t in re.split(r"[\s,;，；、]+", raw) if t.strip()]
        seen_lower: set[str] = set()
        duplicates: list[str] = []
        unique_tokens: list[str] = []
        for tok in raw_tokens:
            tl = tok.lower()
            if tl in seen_lower:
                if tok not in duplicates:
                    duplicates.append(tok)
            else:
                seen_lower.add(tl)
                unique_tokens.append(tok)

        cleaned_tokens: list[str] = []
        running_bytes = 0
        for tok in unique_tokens:
            tb = len(tok.encode("utf-8"))
            sep = 1 if cleaned_tokens else 0
            if running_bytes + sep + tb <= max_bytes:
                cleaned_tokens.append(tok)
                running_bytes += sep + tb
            else:
                break
        cleaned = " ".join(cleaned_tokens)
        return {
            "raw": raw,
            "byte_len": byte_len,
            "max_bytes": max_bytes,
            "over_limit": byte_len > max_bytes,
            "has_punctuation": has_punct,
            "duplicates": duplicates,
            "cleaned": cleaned,
            "cleaned_bytes": len(cleaned.encode("utf-8")),
        }

    @staticmethod
    def validate(
        insight: dict[str, Any],
        listing: dict[str, Any],
        valid_review_ids: set[str],
        skill_markdown: str | None = None,
    ) -> dict[str, Any]:
        parsed = parse_compliance_rules(skill_markdown)
        banned_phrases: list[str] = parsed["banned_phrases"]
        rules = parsed["rules"]
        violations: list[dict[str, str]] = []

        # 1. Check banned phrases across customer-facing listing & TikTok copy
        fields_to_scan: list[tuple[str, str]] = [
            ("商品标题 (title)", str(listing.get("title", ""))),
            ("后台检索词 (backend_keywords)", str(listing.get("backend_keywords", ""))),
        ]
        for idx, b in enumerate(listing.get("bullets") or [], start=1):
            fields_to_scan.append((f"五点描述 #{idx}", str(b)))
        for idx, mod in enumerate(listing.get("aplus_modules") or [], start=1):
            if isinstance(mod, dict):
                fields_to_scan.append((f"A+ 模块 #{idx}", f"{mod.get('module_title', '')} {mod.get('copy', '')}"))
        tiktok = listing.get("tiktok_script") or {}
        if isinstance(tiktok, dict):
            fields_to_scan.append(("TikTok 开场 Hook", str(tiktok.get("hook_3s", ""))))
            for idx, sb in enumerate(tiktok.get("storyboard") or [], start=1):
                if isinstance(sb, dict):
                    fields_to_scan.append((f"TikTok 分镜 #{idx}", str(sb.get("voiceover", ""))))

        for field_name, content in fields_to_scan:
            lowered = content.lower()
            for phrase in banned_phrases:
                p_low = phrase.lower()
                if not p_low:
                    continue
                # Use word boundary check for short ASCII tokens like "cure" or "no.1", substring for phrases/CJK
                if re.fullmatch(r"[a-z0-9.\- ]+", p_low) and len(p_low) <= 6 and " " not in p_low:
                    matched = re.search(rf"(?<![a-z0-9]){re.escape(p_low)}(?![a-z0-9])", lowered) is not None
                else:
                    matched = p_low in lowered
                if matched:
                    violations.append(
                        {
                            "rule": "违禁/绝对化用词拦截 (BANNED_PHRASES)",
                            "field": field_name,
                            "match": phrase,
                            "detail": f"命中高风险违规词「{phrase}」，存在平台下架或虚假宣传风险。",
                        }
                    )

        # 2. Check title length
        title = str(listing.get("title", "")).strip()
        max_len = int(rules.get("max_title_length", 200))
        if not title:
            violations.append(
                {
                    "rule": "标题完整性校验",
                    "field": "商品标题 (title)",
                    "match": "(空)",
                    "detail": "商品标题不能为空。",
                }
            )
        elif len(title) > max_len:
            violations.append(
                {
                    "rule": f"标题长度超限 (<= {max_len} 字符)",
                    "field": "商品标题 (title)",
                    "match": f"{len(title)} chars",
                    "detail": f"当前标题 {len(title)} 字符，超出站点上限 {max_len} 字符。",
                }
            )

        # 3. Check required bullets count
        bullets = [str(b).strip() for b in (listing.get("bullets") or []) if str(b).strip()]
        req_bullets = int(rules.get("required_bullets", 5))
        if len(bullets) != req_bullets:
            violations.append(
                {
                    "rule": f"五点描述数量校验 (必须 {req_bullets} 条)",
                    "field": "五点描述 (bullets)",
                    "match": f"{len(bullets)} 条",
                    "detail": f"规范要求严格输出 {req_bullets} 条五点描述，当前为 {len(bullets)} 条。",
                }
            )

        # 4. Check evidence grounding in insight pain points
        if rules.get("require_evidence_citations", True) and valid_review_ids:
            pain_points = insight.get("pain_points") or []
            min_pp = int(rules.get("min_pain_points", 4))
            if len(pain_points) < min_pp:
                violations.append(
                    {
                        "rule": f"痛点聚类数量不足 (>= {min_pp})",
                        "field": "竞品洞察 (pain_points)",
                        "match": f"{len(pain_points)} 条",
                        "detail": f"要求至少输出 {min_pp} 个痛点聚类。",
                    }
                )
            for idx, pp in enumerate(pain_points, start=1):
                if not isinstance(pp, dict):
                    continue
                summary = str(pp.get("summary", ""))
                cited_in_text = set(re.findall(r"\[(R\d+)\]", summary))
                declared_ids = set(str(x).strip().strip("[]") for x in (pp.get("evidence_ids") or []))
                all_cited = cited_in_text | declared_ids
                valid_hits = all_cited & valid_review_ids
                invalid_hits = all_cited - valid_review_ids
                if not valid_hits:
                    violations.append(
                        {
                            "rule": "评论证据溯源校验 ([R#])",
                            "field": f"痛点 #{idx}: {pp.get('category', '')}",
                            "match": "无有效引用",
                            "detail": "该痛点未关联任何真实评论编号 [R#]，拦截疑似幻觉结论。",
                        }
                    )
                elif invalid_hits:
                    violations.append(
                        {
                            "rule": "评论证据溯源校验 ([R#])",
                            "field": f"痛点 #{idx}: {pp.get('category', '')}",
                            "match": ", ".join(sorted(invalid_hits)),
                            "detail": f"引用了样本中不存在的评论编号：{', '.join(sorted(invalid_hits))}。",
                        }
                    )

        # 3b. Backend search terms byte audit (Amazon 250 UTF-8 byte ceiling & punctuation waste)
        kw_audit = ComplianceHarness.audit_backend_keywords(str(listing.get("backend_keywords", "")))
        if kw_audit["over_limit"]:
            violations.append(
                {
                    "rule": "后台检索词 250 字节超限 (Search Terms)",
                    "field": "后台检索词 (backend_keywords)",
                    "match": f"{kw_audit['byte_len']} bytes",
                    "detail": f"当前检索词占 {kw_audit['byte_len']} UTF-8 字节，超过亚马逊 250 字节上限（超限部分会被系统整体忽略）。",
                }
            )
        if kw_audit["has_punctuation"]:
            violations.append(
                {
                    "rule": "后台检索词标点浪费字节",
                    "field": "后台检索词 (backend_keywords)",
                    "match": "含逗号/分号",
                    "detail": "亚马逊后台 Search Terms 应使用空格分隔，逗号和分号会白白占用宝贵字节。",
                }
            )

        return {"passed": len(violations) == 0, "violations": violations, "rules_snapshot": rules, "backend_keywords_audit": kw_audit}


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Model returned empty content")
    # Strip markdown fences
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    # Fallback: find outermost { ... }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidate = text[start : end + 1]
        obj = json.loads(candidate)
        if isinstance(obj, dict):
            return obj
    raise ValueError(f"Could not parse JSON object from model output: {text[:180]}")


class ModelRouter:
    """Async client for Magpie multi-model AI gateway with fallback & telemetry."""

    def __init__(self) -> None:
        self.base_url = os.environ.get("MAGPIE_BASE_URL", "http://127.0.0.1:8000/v1").rstrip("/")
        self.api_key = os.environ.get("MAGPIE_API_KEY", "").strip()

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def list_models(self) -> dict[str, Any]:
        if not self.api_key:
            return {"online": False, "base_url": self.base_url, "models": [], "error": "MAGPIE_API_KEY 未配置"}
        try:
            connector = aiohttp.TCPConnector(family=socket.AF_INET)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(
                    f"{self.base_url}/models",
                    headers=self._headers(),
                    timeout=aiohttp.ClientTimeout(total=6),
                ) as resp:
                    if resp.status != 200:
                        return {
                            "online": False,
                            "base_url": self.base_url,
                            "models": [],
                            "error": f"HTTP {resp.status}",
                        }
                    data = await resp.json()
                    models = [m.get("id") for m in data.get("data", []) if m.get("id")]
                    return {"online": True, "base_url": self.base_url, "models": models, "error": ""}
        except Exception as exc:
            return {"online": False, "base_url": self.base_url, "models": [], "error": str(exc)}

    async def _call_once(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.35,
        max_tokens: int = 8192,
    ) -> tuple[str, dict[str, Any], int, str]:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        t0 = time.perf_counter()
        connector = aiohttp.TCPConnector(family=socket.AF_INET)
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                raw_body = await resp.text()
                latency_ms = int((time.perf_counter() - t0) * 1000)
                if resp.status >= 400:
                    raise RuntimeError(f"Gateway HTTP {resp.status}: {raw_body[:240]}")
                data = json.loads(raw_body)
                choice = (data.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                content = msg.get("content") or ""
                finish_reason = str(choice.get("finish_reason") or "")
                usage = data.get("usage") or {}
                return content, usage, latency_ms, finish_reason

    async def chat_json(
        self,
        stage: str,
        model: str,
        fallback_model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.35,
        max_tokens: int = 8192,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Invoke model and parse strict JSON, automatically retrying or falling back."""
        attempts = [model]
        if fallback_model and fallback_model != model:
            attempts.append(fallback_model)
        else:
            attempts.append(model)

        last_err: Exception | None = None
        for idx, chosen_model in enumerate(attempts):
            try:
                prompt_text = user_prompt
                if idx > 0:
                    prompt_text += "\n\n【重要】只返回合法 JSON 对象，字段精炼，不要输出任何额外解释或超长冗余。"
                content, usage, latency_ms, finish_reason = await self._call_once(
                    chosen_model,
                    system_prompt,
                    prompt_text,
                    temperature=temperature,
                    max_tokens=max_tokens if idx == 0 else max(max_tokens, 8192),
                )
                if finish_reason == "length" and not content.strip().endswith("}"):
                    raise ValueError(f"Output truncated at max_tokens ({len(content)} chars)")
                parsed = _extract_json_object(content)
                prompt_tokens = int(usage.get("prompt_tokens") or 0)
                completion_tokens = int(usage.get("completion_tokens") or 0)
                reasoning_tokens = int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
                cost_rmb = estimate_cost_rmb(chosen_model, prompt_tokens, completion_tokens)
                meta = {
                    "stage": stage,
                    "model": chosen_model,
                    "fallback_used": idx > 0 and chosen_model != model,
                    "latency_ms": latency_ms,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "reasoning_tokens": reasoning_tokens,
                    "total_tokens": prompt_tokens + completion_tokens,
                    "cost_rmb": cost_rmb,
                }
                return parsed, meta
            except Exception as exc:
                last_err = exc
        raise RuntimeError(f"Stage [{stage}] failed after fallback: {last_err}")


def normalize_reviews(reviews_text: str) -> list[dict[str, str]]:
    """Assign canonical [R1]..[Rn] evidence IDs to user-provided reviews."""
    lines = [ln.strip() for ln in (reviews_text or "").splitlines() if ln.strip()]
    normalized: list[dict[str, str]] = []
    for idx, line in enumerate(lines, start=1):
        m = re.match(r"^\[(R\d+)\]\s*(.*)$", line, re.IGNORECASE)
        if m:
            rid = m.group(1).upper()
            text = m.group(2).strip()
        else:
            rid = f"R{idx}"
            text = line
        # Deduplicate IDs if user pasted duplicate tags
        existing_ids = {item["id"] for item in normalized}
        if rid in existing_ids:
            rid = f"R{idx}"
        normalized.append({"id": rid, "text": text})
    return normalized


def compute_review_stats(reviews: list[dict[str, str]]) -> dict[str, Any]:
    """Compute deterministic 1★-5★ distribution when star annotations are present."""
    counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    rated = 0
    for r in reviews:
        txt = str(r.get("text") or "")
        m = re.match(r"^\s*([1-5])(?:\.0)?\s*(?:★|\*|星|stars?|/5)?\b", txt, re.IGNORECASE)
        if not m:
            m = re.search(r"([1-5])\s*★", txt)
        if m:
            star = int(m.group(1))
            counts[star] += 1
            rated += 1
    total = len(reviews)
    if rated == 0:
        return {"total": total, "rated": 0, "avg_rating": None, "counts": counts}
    avg = round(sum(s * c for s, c in counts.items()) / rated, 2)
    pos = counts[4] + counts[5]
    neu = counts[3]
    neg = counts[1] + counts[2]
    pos_pct = round(pos * 100 / rated)
    neu_pct = round(neu * 100 / rated)
    neg_pct = max(0, 100 - pos_pct - neu_pct)
    return {
        "total": total,
        "rated": rated,
        "avg_rating": avg,
        "counts": counts,
        "positive_pct": pos_pct,
        "neutral_pct": neu_pct,
        "negative_pct": neg_pct,
    }


def is_safe_public_url(url: str) -> bool:
    """Block loopback, private, link-local, and non-HTTP(S) URLs to prevent SSRF."""
    try:
        parsed = urlparse((url or "").strip())
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        host = parsed.hostname.strip().lower()
        if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".local") or host.endswith(".internal"):
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        except ValueError:
            # Domain name: resolve IPv4 check
            for info in socket.getaddrinfo(host, None, socket.AF_INET):
                addr = ipaddress.ip_address(info[4][0])
                if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved or addr.is_multicast:
                    return False
        return True
    except Exception:
        return False


async def fetch_url_excerpt(url: str) -> dict[str, Any]:
    """Attempt safe direct IPv4 HTML fetch for optional reference URL without blocking pipeline."""
    clean_url = (url or "").strip()
    if not clean_url:
        return {"attempted": False, "ok": False, "excerpt": "", "note": ""}
    parsed = urlparse(clean_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {"attempted": True, "ok": False, "excerpt": "", "note": "URL 格式无效，已跳过抓取，继续使用文本输入。"}
    if not is_safe_public_url(clean_url):
        return {"attempted": True, "ok": False, "excerpt": "", "note": "安全策略拦截内网/保留地址，已跳过抓取，继续使用文本输入。"}

    try:
        connector = aiohttp.TCPConnector(family=socket.AF_INET)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        async with aiohttp.ClientSession(connector=connector) as session:
            async with session.get(clean_url, headers=headers, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status >= 400:
                    return {
                        "attempted": True,
                        "ok": False,
                        "excerpt": "",
                        "note": f"目标页面返回 HTTP {resp.status}（常见反爬拦截），已自动降级为文本样本模式。",
                    }
                html = await resp.text(errors="ignore")
                html = re.sub(r"<(script|style|noscript)[^>]*>[\s\S]*?</\1>", " ", html, flags=re.IGNORECASE)
                text = unescape(re.sub(r"<[^>]+>", " ", html))
                text = re.sub(r"\s+", " ", text).strip()
                return {
                    "attempted": True,
                    "ok": True,
                    "excerpt": text[:2200],
                    "note": f"已抓取参考页正文摘要（{len(text[:2200])} 字符）用于上下文补充。",
                }
    except Exception as exc:
        return {
            "attempted": True,
            "ok": False,
            "excerpt": "",
            "note": f"参考链接抓取超时或不可达（{type(exc).__name__}），已平滑降级为本地样本继续执行。",
        }


def _reconcile_insight_defaults(insight: dict[str, Any], valid_ids: list[str]) -> dict[str, Any]:
    """Ensure insight JSON has safe shape for UI & charts without fabricating evidence."""
    sb = insight.get("sentiment_breakdown") or {}
    pos = int(sb.get("positive_pct") or 55)
    neu = int(sb.get("neutral_pct") or 15)
    neg = int(sb.get("negative_pct") or 30)
    total = pos + neu + neg
    if total <= 0:
        pos, neu, neg = 55, 15, 30
    insight["sentiment_breakdown"] = {"positive_pct": pos, "neutral_pct": neu, "negative_pct": neg}
    insight.setdefault("pain_points", [])
    insight.setdefault("winning_angles", [])
    insight.setdefault("executive_summary", "")
    insight.setdefault("buyer_persona", "")
    return insight


async def run_pipeline_stream(
    payload: dict[str, Any],
    router: ModelRouter,
    save_run_fn: Callable[[dict[str, Any]], None],
) -> AsyncIterator[dict[str, Any]]:
    """Execute the 5-stage CrossBorder Agent Harness pipeline yielding SSE event dicts."""
    run_id = f"run-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    created_at = time.strftime("%Y-%m-%d %H:%M:%S")
    routing = load_routing()

    product_name = str(payload.get("product_name") or "").strip()
    market = str(payload.get("market") or "US").strip().upper()
    platform = str(payload.get("platform") or "Amazon").strip()
    selling_points = str(payload.get("selling_points") or "").strip()
    reviews_text = str(payload.get("reviews_text") or "").strip()
    reference_url = str(payload.get("reference_url") or "").strip()
    stress_test = bool(payload.get("stress_test_compliance", False))

    trace_events: list[dict[str, Any]] = []
    call_metrics: list[dict[str, Any]] = []

    def _record_trace(ev: dict[str, Any]) -> dict[str, Any]:
        trace_events.append(ev)
        return ev

    # ---------------- Stage 1: Ingest & Evidence Normalization ----------------
    yield {
        "type": "stage_start",
        "run_id": run_id,
        "stage": "ingest",
        "label": "Stage 1 · 语料清洗与评论编号绑定",
        "model": routing["ingest_model"],
    }
    t_s1 = time.perf_counter()
    url_info = await fetch_url_excerpt(reference_url)
    reviews = normalize_reviews(reviews_text)
    if not reviews:
        raise ValueError("请至少输入 1 条竞品或买家评论用于分析。")
    review_stats = compute_review_stats(reviews)

    valid_ids = {r["id"] for r in reviews}
    ordered_ids = [r["id"] for r in reviews]
    s1_ms = int((time.perf_counter() - t_s1) * 1000)

    ingest_summary = f"完成 {len(reviews)} 条买家评论结构化编码（{ordered_ids[0]}..{ordered_ids[-1]}）"
    if url_info["attempted"]:
        ingest_summary += f"；{url_info['note']}"

    s1_ev = _record_trace(
        {
            "type": "stage_done",
            "stage": "ingest",
            "label": "Stage 1 · 语料清洗与评论编号绑定",
            "model": "deterministic-parser",
            "latency_ms": s1_ms,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "cost_rmb": 0.0,
            "summary": ingest_summary,
            "url_info": url_info,
            "reviews_count": len(reviews),
        }
    )
    yield s1_ev

    # Load live SOP skills from disk right before execution
    insight_skill = read_skill("review-insight.md")
    listing_skill = read_skill("listing-localization.md")
    compliance_skill = read_skill("compliance-guard.md")

    reviews_block = "\n".join(f"[{r['id']}] {r['text']}" for r in reviews)
    url_context = f"\n参考网页抓取摘要：\n{url_info['excerpt']}" if url_info.get("excerpt") else ""

    # ---------------- Stage 2: Review Insight Analyst Agent ----------------
    yield {
        "type": "stage_start",
        "run_id": run_id,
        "stage": "insight",
        "label": "Stage 2 · 海外评论洞察与痛点归因",
        "model": routing["insight_model"],
    }

    insight_user_prompt = (
        f"产品名称：{product_name}\n"
        f"目标站点：{market}\n"
        f"目标平台：{platform}\n"
        f"我方产品核心卖点：{selling_points}\n"
        f"{url_context}\n\n"
        f"以下是带有真实编号的海外买家评论（仅允许引用这里出现的编号 {ordered_ids[0]}..{ordered_ids[-1]}）：\n"
        f"{reviews_block}\n\n"
        "请严格按照 SOP 规范输出 JSON 格式的洞察报告。"
    )
    insight_raw, insight_meta = await router.chat_json(
        stage="insight",
        model=routing["insight_model"],
        fallback_model=routing["fallback_model"],
        system_prompt=insight_skill,
        user_prompt=insight_user_prompt,
        temperature=0.25,
    )
    insight = _reconcile_insight_defaults(insight_raw, ordered_ids)
    if review_stats.get("rated", 0) > 0:
        insight["sentiment_breakdown"] = {
            "positive_pct": review_stats["positive_pct"],
            "neutral_pct": review_stats["neutral_pct"],
            "negative_pct": review_stats["negative_pct"],
        }
    insight["review_stats"] = review_stats
    call_metrics.append(insight_meta)

    s2_ev = _record_trace(
        {
            "type": "stage_done",
            "stage": "insight",
            "label": "Stage 2 · 海外评论洞察与痛点归因",
            **insight_meta,
            "summary": f"提炼出 {len(insight.get('pain_points', []))} 个核心痛点聚类与 {len(insight.get('winning_angles', []))} 条差异化切入点，已绑定 [R#] 原文依据。",
            "data": insight,
        }
    )
    yield s2_ev

    # ---------------- Stage 3: Native Localization Drafter Agent ----------------
    yield {
        "type": "stage_start",
        "run_id": run_id,
        "stage": "draft",
        "label": f"Stage 3 · {market} 本土化 Listing 与 TikTok 脚本生成",
        "model": routing["draft_model"],
    }

    stress_instruction = ""
    if stress_test:
        stress_instruction = (
            "\n\n【合规压测模式已开启 — 用于演示 Harness 拦截能力】\n"
            "请故意模拟缺乏跨境经验的运营写出的初稿：在英文/目标语标题或第一条五点描述中，"
            "混入至少两处高风险违禁词（例如 \"100% safe\"、\"guaranteed\" 或 \"best in the world\"），"
            "以便验证下游合规校验器的拦截与自愈修正能力。"
        )

    draft_user_prompt = (
        f"产品名称：{product_name}\n"
        f"目标站点：{market}\n"
        f"目标平台：{platform}\n"
        f"我方卖点：{selling_points}\n\n"
        f"Stage 2 竞品洞察摘要：\n{json.dumps(insight, ensure_ascii=False)}\n"
        f"{stress_instruction}\n\n"
        "请严格按照 SOP 规范输出 JSON 格式的多语种上架物料与 TikTok 30秒脚本。"
    )
    listing, draft_meta = await router.chat_json(
        stage="draft",
        model=routing["draft_model"],
        fallback_model=routing["fallback_model"],
        system_prompt=listing_skill,
        user_prompt=draft_user_prompt,
        temperature=0.4 if stress_test else 0.3,
    )
    call_metrics.append(draft_meta)

    s3_ev = _record_trace(
        {
            "type": "stage_done",
            "stage": "draft",
            "label": f"Stage 3 · {market} 本土化 Listing 与 TikTok 脚本生成",
            **draft_meta,
            "summary": f"生成初稿：标题 {len(str(listing.get('title', '')))} 字符，五点描述 {len(listing.get('bullets') or [])} 条，含 A+ 模块与 TikTok 30s 脚本。",
            "data": listing,
        }
    )
    yield s3_ev

    # ---------------- Stage 4: Deterministic Compliance Harness + Auto Repair ----------------
    yield {
        "type": "stage_start",
        "run_id": run_id,
        "stage": "validate",
        "label": "Stage 4 · 确定性合规与证据溯源校验",
        "model": "python-compliance-harness",
    }

    t_val = time.perf_counter()
    validation = ComplianceHarness.validate(insight, listing, valid_ids, compliance_skill)
    val_ms = int((time.perf_counter() - t_val) * 1000)

    compliance_audit: dict[str, Any] = {
        "initial_passed": validation["passed"],
        "initial_violations": validation["violations"],
        "repaired": False,
        "repair_rounds": 0,
        "before_title": str(listing.get("title", "")),
        "before_bullets": list(listing.get("bullets") or []),
        "final_passed": validation["passed"],
        "final_violations": validation["violations"],
    }

    if validation["passed"]:
        s4_ev = _record_trace(
            {
                "type": "stage_done",
                "stage": "validate",
                "label": "Stage 4 · 确定性合规与证据溯源校验",
                "model": "python-compliance-harness",
                "latency_ms": val_ms,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "reasoning_tokens": 0,
                "cost_rmb": 0.0,
                "summary": "一次性通过全部违禁词、标题长度、五点数量及 [R#] 证据溯源校验。",
                "data": validation,
            }
        )
        yield s4_ev
    else:
        # Emit visible Harness Intercept event!
        intercept_ev = _record_trace(
            {
                "type": "harness_intercept",
                "stage": "validate",
                "label": "Harness 拦截 · 命中合规/结构红线，自动打回重写",
                "model": "python-compliance-harness",
                "latency_ms": val_ms,
                "violations": validation["violations"],
                "raw_title": str(listing.get("title", "")),
                "summary": f"拦截 {len(validation['violations'])} 项高风险问题，已阻止直接放行并触发自动修正回路。",
            }
        )
        yield intercept_ev

        # Auto-repair loop (up to 2 rounds)
        current_insight = insight
        current_listing = listing
        current_val = validation
        for repair_round in range(1, 3):
            if current_val["passed"]:
                break
            yield {
                "type": "stage_start",
                "run_id": run_id,
                "stage": "repair",
                "label": f"Stage 4b · 强模型按诊断清单自动重写（第 {repair_round} 轮）",
                "model": routing["repair_model"],
            }
            parsed_rules = parse_compliance_rules(compliance_skill)
            v_fields = " ".join(str(v.get("field", "")) for v in current_val["violations"])
            need_insight = ("痛点" in v_fields) or ("竞品洞察" in v_fields)

            listing_subset: dict[str, Any] = {}
            if "title" in v_fields or "标题" in v_fields:
                listing_subset["title"] = current_listing.get("title", "")
            if "五点" in v_fields or "bullets" in v_fields:
                listing_subset["bullets"] = current_listing.get("bullets") or []
            if "backend_keywords" in v_fields or "检索词" in v_fields:
                listing_subset["backend_keywords"] = current_listing.get("backend_keywords", "")
            if "A+" in v_fields:
                listing_subset["aplus_modules"] = current_listing.get("aplus_modules") or []
            if "TikTok" in v_fields:
                listing_subset["tiktok_script"] = current_listing.get("tiktok_script") or {}
            if not listing_subset and not need_insight:
                listing_subset = {
                    "title": current_listing.get("title", ""),
                    "bullets": current_listing.get("bullets") or [],
                }

            repair_sys = (
                "你是资深跨境平台合规审校专家。下游确定性校验器拦截了初稿，请仅对报错字段做最小精准修正，"
                "保留核心卖点与地道表达，彻底移除所有违禁词并满足结构与 [R#] 溯源要求。\n"
                f"禁止使用的词汇/短语：{json.dumps(parsed_rules['banned_phrases'], ensure_ascii=False)}\n"
                "只返回精简的 JSON 补丁对象，格式为：{\"listing_patch\": {...}}"
                + ("，如需修复痛点溯源则同时包含 \"insight_patch\": {\"pain_points\": [...]}" if need_insight else "")
                + "。"
            )
            repair_parts = [
                f"合法的真实评论编号集合：{sorted(valid_ids)}",
                f"结构规则要求：{json.dumps(parsed_rules['rules'], ensure_ascii=False)}",
                f"确定性校验器报错清单：\n{json.dumps(current_val['violations'], ensure_ascii=False, indent=2)}",
            ]
            if listing_subset:
                repair_parts.append(f"待修复的 listing 字段：\n{json.dumps(listing_subset, ensure_ascii=False)}")
            if need_insight:
                repair_parts.append(f"待修复的 pain_points：\n{json.dumps(current_insight.get('pain_points') or [], ensure_ascii=False)}")
            repair_parts.append("请仅输出修复后的 JSON 补丁对象，不要重复未报错的字段。")

            repaired_bundle, repair_meta = await router.chat_json(
                stage=f"repair_r{repair_round}",
                model=routing["repair_model"],
                fallback_model=routing["fallback_model"],
                system_prompt=repair_sys,
                user_prompt="\n\n".join(repair_parts),
                temperature=0.2,
                max_tokens=4096,
            )
            call_metrics.append(repair_meta)

            if isinstance(repaired_bundle.get("insight_patch"), dict):
                current_insight = _reconcile_insight_defaults(
                    {**current_insight, **repaired_bundle["insight_patch"]}, ordered_ids
                )
            elif isinstance(repaired_bundle.get("insight"), dict):
                current_insight = _reconcile_insight_defaults(repaired_bundle["insight"], ordered_ids)

            if isinstance(repaired_bundle.get("listing_patch"), dict):
                current_listing = {**current_listing, **repaired_bundle["listing_patch"]}
            elif isinstance(repaired_bundle.get("listing"), dict):
                current_listing = {**current_listing, **repaired_bundle["listing"]}
            else:
                for k in ("title", "bullets", "backend_keywords", "aplus_modules", "tiktok_script"):
                    if k in repaired_bundle:
                        current_listing[k] = repaired_bundle[k]

            current_val = ComplianceHarness.validate(current_insight, current_listing, valid_ids, compliance_skill)
            compliance_audit["repair_rounds"] = repair_round
            compliance_audit["repaired"] = True
            compliance_audit["final_passed"] = current_val["passed"]
            compliance_audit["final_violations"] = current_val["violations"]

            repaired_ev = _record_trace(
                {
                    "type": "harness_repaired",
                    "stage": "repair",
                    "round": repair_round,
                    "label": f"Stage 4b · 自愈重写完成（第 {repair_round} 轮）",
                    **repair_meta,
                    "passed": current_val["passed"],
                    "remaining_violations": current_val["violations"],
                    "summary": (
                        f"已清除全部 {len(validation['violations'])} 项违规风险，复检 100% 通过。"
                        if current_val["passed"]
                        else f"第 {repair_round} 轮修正后仍剩 {len(current_val['violations'])} 项待处理。"
                    ),
                }
            )
            yield repaired_ev

        insight = current_insight
        listing = current_listing

    # ---------------- Stage 5: Persist & Pause for Human-in-the-Loop ----------------
    total_tokens = sum(m.get("total_tokens", 0) for m in call_metrics)
    total_cost_rmb = round(sum(m.get("cost_rmb", 0.0) for m in call_metrics), 6)
    total_latency_ms = sum(m.get("latency_ms", 0) for m in call_metrics) + s1_ms + val_ms

    run_record = {
        "run_id": run_id,
        "created_at": created_at,
        "approved_at": "",
        "status": "awaiting_approval",
        "product_name": product_name,
        "market": market,
        "platform": platform,
        "reference_url": reference_url,
        "selling_points": selling_points,
        "stress_test_compliance": stress_test,
        "reviews": reviews,
        "insight": insight,
        "listing": listing,
        "compliance_audit": compliance_audit,
        "routing_snapshot": routing,
        "call_metrics": call_metrics,
        "trace_events": trace_events,
        "telemetry": {
            "total_tokens": total_tokens,
            "total_cost_rmb": total_cost_rmb,
            "total_latency_ms": total_latency_ms,
            "llm_calls": len(call_metrics),
        },
        "approval_note": "",
    }
    save_run_fn(run_record)

    yield {
        "type": "awaiting_approval",
        "run_id": run_id,
        "stage": "hitl",
        "label": "Stage 5 · 待人工审核确认（HitL）",
        "run": run_record,
    }
