"""Zero-bloat CSV/XLSX table parsers, URL product extractor, and batch SKU template builder."""

from __future__ import annotations

import base64
import csv
import io
import json
import re
import socket
import zipfile
from email.parser import BytesParser
from email.policy import default as email_default
from html import unescape
from typing import Any
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import aiohttp

from harness import compute_review_stats, is_safe_public_url

MAX_UPLOAD_BYTES = 5 * 1024 * 1024

DEMO_BATCH_SKUS: list[dict[str, Any]] = [
    {
        "sku": "PET-FN-US01",
        "product_name": "Wireless Cat Water Fountain 3.2L Stainless",
        "market": "US",
        "platform": "Amazon FBA",
        "title": "100% Waterproof Wireless Cat Water Fountain 3.2L, FDA Approved 304 Stainless Pet Drinking Dispenser, Guaranteed Silent Pump",
        "bullets": [
            "Ultra-quiet 24dB wireless magnetic pump detaches in 3 seconds with no hidden cord for kittens to chew.",
            "304 food-grade stainless steel top tray helps prevent chin acne and wipes clean effortlessly.",
            "4000mAh rechargeable battery supports up to 45 days in radar sensor mode for flexible placement.",
            "Visible water level window with low-water LED indicator prevents dry-burn damage.",
            "Includes 4 composite replacement filters for 4 months of clean, odor-free hydration.",
        ],
        "backend_keywords": "cat water fountain, wireless pet fountain, automatic dog water dispenser, stainless cat fountain, cat fountain, wireless fountain",
        "cost_cny": 46,
        "price": 39.99,
        "weight_kg": 0.78,
        "selling_points": "无线磁吸泵防啃咬；304不锈钢防黑下巴；4000mAh长续航；透明水位窗",
    },
    {
        "sku": "MAG-QI2-DE02",
        "product_name": "Foldable 3-in-1 Qi2 Magnetic Travel Charger 15W",
        "market": "DE",
        "platform": "Amazon FBA",
        "title": "Faltbares 3-in-1 Qi2 Magnetisches Reiseladegerät 15W – 100% safe & best in the world für iPhone 16/15, Apple Watch, AirPods inkl. 30W Netzteil",
        "bullets": [
            "Offiziell Qi2-zertifiziertes 15W Schnellladen mit N52-Magnetring für stabilen Halt auch mit MagSafe-Hülle.",
            "Inklusive 30W EU-GaN-Netzteil und 1,5m geflochtenem USB-C Kabel direkt einsatzbereit auf Reisen.",
            "Zusammenklappbar auf Kreditkartengröße mit 168g leichtem Aluminium-Scharnier.",
            "NTC-Temperaturschutz schützt den Akku zuverlässig beim Laden über Nacht.",
            "Dezente Nachtmodus-LED blendet im dunklen Schlafzimmer nicht.",
        ],
        "backend_keywords": "qi2 reiseladegerät induktive ladestation klappbar magsafe charger 3 in 1 iphone watch netzteil 30w",
        "cost_cny": 74,
        "price": 49.99,
        "weight_kg": 0.34,
        "selling_points": "Qi2官方15W快充；配30W欧规GaN头；168g折叠便携；N52强磁",
    },
    {
        "sku": "MSE-VRT-JP03",
        "product_name": "Compact Vertical Ergonomic Wireless Mouse 57°",
        "market": "JP",
        "platform": "Amazon FBA",
        "title": "人間工学 縦型 静音 ワイヤレスマウス 57° 小型/中型手向け Bluetooth 5.2 + 2.4GHz 3台切替 Type-C充電式",
        "bullets": [
            "アジア人の中小サイズの手（15.5–18.5cm）に最適化された57°自然握手アングルで手首の負担を軽減。",
            "30dB未満の静音クリック設計で図書館や夜間リモート会議でも周囲を気にせず作業可能。",
            "Bluetooth 5.2×2＋2.4GHz USBレシーバーの3台マルチペアリングを底面スイッチで瞬時切替。",
            "Type-C充電式バッテリー内蔵で電池交換不要、4段階DPI（800-3200）をワンタッチ調整。",
            "親指が誤操作しにくい段差付きサイドボタン配置とマット防汗コーティングを採用。",
        ],
        "backend_keywords": "縦型マウス 静音 ワイヤレス bluetooth 小型 手首 疲れにくい type-c 充電式 マウス",
        "cost_cny": 35,
        "price": 3280,
        "weight_kg": 0.22,
        "selling_points": "亚洲中小手型57度握角；<30dB静音微动；三模切替；Type-C充电",
    },
    {
        "sku": "CAMP-LT-US04",
        "product_name": "Rechargeable Telescopic LED Camping Lantern 8000mAh",
        "market": "US",
        "platform": "Amazon FBA",
        "title": "Telescopic Camping Lantern Rechargeable 8000mAh, Military Grade IPX7 Waterproof Tent Light with Magnetic Tripod Base for Power Outage & Hiking",
        "bullets": [
            "Telescoping aluminum pole extends up to 31 inches for wide-area overhead camp illumination.",
            "Dual-color stepless dimming from warm 2700K cozy light to 6500K task spotlight.",
            "Built-in 8000mAh power bank emergency charges phones via USB-C and USB-A output.",
            "Collapsible tripod legs with magnetic feet attach securely to vehicle roofs or camp tables.",
            "Compact storage bag included for organized backpacking and RV travel.",
        ],
        "backend_keywords": "camping lantern, collapsible camp light, magnetic led work light, rechargeable tent lantern, power outage emergency light, outdoor lantern light light",
        "cost_cny": 68,
        "price": 45.99,
        "weight_kg": 0.62,
        "selling_points": "伸缩杆最高78cm；8000mAh充电宝；冷暖无极调光；磁吸三脚架",
    },
    {
        "sku": "AIR-PRF-US05",
        "product_name": "Desktop HEPA Air Purifier for Bedroom & Pet Hair",
        "market": "US",
        "platform": "Amazon FBA",
        "title": "Compact H13 Air Purifier for Bedroom, Anti-bacterial 360° Pet Dander & Smoke Filter, Cure Allergies Whisper Quiet 22dB Night Mode",
        "bullets": [
            "3-stage filtration captures dust, cooking smoke, and floating pet hair in rooms up to 220 sq ft.",
            "Whisper-quiet 22dB sleep mode turns off display lights automatically for undisturbed rest.",
            "Washable coarse pre-filter mesh extends main filter replacement cycle and lowers annual cost.",
            "Built-in top aroma pad tray supports essential oil diffusion while circulating clean air.",
            "Compact 7.2-inch footprint fits bedside nightstands, dorm desks, and home offices.",
        ],
        "backend_keywords": "air purifier bedroom pet hair dust smoke compact desktop quiet hepa air cleaner",
        "cost_cny": 82,
        "price": 54.99,
        "weight_kg": 1.35,
        "selling_points": "H13过滤宠物浮毛；22dB熄屏睡眠；可水洗初效网省耗材；桌面小体积",
    },
    {
        "sku": "KITCH-SC-DE06",
        "product_name": "Rechargeable Digital Coffee & Kitchen Scale 0.1g Timer",
        "market": "DE",
        "platform": "Shopify 独立站",
        "title": "Präzisions Kaffeewaage mit Timer 0,1g – USB-C Aufladbare Digitale Feinwaage mit Silikonmatte für Espresso & Pour-Over (3kg)",
        "bullets": [
            "Hochpräziser Sensor misst in 0,1g-Schritten von 0,3g bis 3000g für exakte Espresso-Extraktion.",
            "Integrierter Auto-Start-Timer startet automatisch beim ersten Wassertropfen im Pour-Over.",
            "Abnehmbare hitzebeständige Silikonmatte schützt vor heißem Siebträger und Spritzwasser.",
            "Klares verstecktes LED-Display leuchtet nur bei Berührung für minimalistische Küchenästhetik.",
            "Wiederaufladbar per USB-C ohne Einwegbatterien – über 2 Monate Laufzeit pro Ladung.",
        ],
        "backend_keywords": "kaffeewaage timer espresso feinwaage 0,1g digitalwaage usb-c küchenwaage barista",
        "cost_cny": 29,
        "price": 26.99,
        "weight_kg": 0.36,
        "selling_points": "0.1g高精度；自动计时手冲模式；可拆防烫硅胶垫；USB-C隐藏LED",
    },
]


def _col_letters_to_idx(ref: str) -> int:
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _decode_csv_bytes(raw_bytes: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return raw_bytes.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="replace")


def _parse_csv_rows(raw_bytes: bytes) -> list[list[str]]:
    text = _decode_csv_bytes(raw_bytes)
    reader = csv.reader(io.StringIO(text))
    return [[str(c).strip() for c in row] for row in reader if any(str(c).strip() for c in row)]


def _parse_xlsx_rows(raw_bytes: bytes) -> list[list[str]]:
    """Pure-stdlib XLSX worksheet reader (first worksheet)."""
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sst_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    parts = [t.text or "" for t in si.iter() if (t.tag.endswith("}t") or t.tag == "t")]
                    shared.append("".join(parts))

        sheet_name = None
        for candidate in ("xl/worksheets/sheet1.xml",):
            if candidate in zf.namelist():
                sheet_name = candidate
                break
        if not sheet_name:
            sheets = sorted(n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
            if not sheets:
                raise ValueError("XLSX 文件中未找到工作表 XML")
            sheet_name = sheets[0]

        root = ET.fromstring(zf.read(sheet_name))
        rows: list[list[str]] = []
        for row_el in root.iter():
            if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                continue
            row_map: dict[int, str] = {}
            max_col = -1
            for cell in row_el:
                if not (cell.tag.endswith("}c") or cell.tag == "c"):
                    continue
                ref = cell.attrib.get("r", "")
                col_idx = _col_letters_to_idx(ref) if ref else (max_col + 1)
                max_col = max(max_col, col_idx)
                ctype = cell.attrib.get("t", "")
                val = ""
                if ctype == "inlineStr":
                    val = "".join(t.text or "" for t in cell.iter() if t.tag.endswith("}t") or t.tag == "t")
                else:
                    v_el = next((ch for ch in cell if ch.tag.endswith("}v") or ch.tag == "v"), None)
                    raw_v = v_el.text if v_el is not None and v_el.text is not None else ""
                    if ctype == "s" and raw_v.isdigit():
                        sidx = int(raw_v)
                        val = shared[sidx] if 0 <= sidx < len(shared) else raw_v
                    else:
                        val = raw_v
                row_map[col_idx] = val.strip()
            if max_col >= 0:
                row_list = [row_map.get(c, "") for c in range(max_col + 1)]
                if any(row_list):
                    rows.append(row_list)
        return rows


def read_tabular_dicts(filename: str, raw_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    """Read CSV or XLSX bytes into normalized header list + row dicts."""
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("上传文件超过 5MB 上限，请精简后再试。")
    lower = (filename or "").lower()
    if lower.endswith(".xlsx"):
        grid = _parse_xlsx_rows(raw_bytes)
    else:
        grid = _parse_csv_rows(raw_bytes)
    if len(grid) < 2:
        raise ValueError("表格至少需要包含 1 行表头和 1 行数据。")
    headers = [h.strip() for h in grid[0]]
    dicts: list[dict[str, str]] = []
    for row in grid[1:]:
        item = {headers[i]: (row[i].strip() if i < len(row) else "") for i in range(len(headers)) if headers[i]}
        if any(item.values()):
            dicts.append(item)
    return headers, dicts


def _pick_col(headers: list[str], candidates: tuple[str, ...]) -> str | None:
    lowered = {h.lower().strip(): h for h in headers}
    for c in candidates:
        if c in lowered:
            return lowered[c]
    for h in headers:
        hl = h.lower()
        if any(c in hl for c in candidates):
            return h
    return None


def _parse_star_val(raw: str) -> int | None:
    m = re.search(r"([1-5])(?:\.0)?", str(raw or ""))
    return int(m.group(1)) if m else None


def parse_reviews_upload(filename: str, raw_bytes: bytes, max_sample: int = 30) -> dict[str, Any]:
    """Parse SellerSprite/Helium10/Amazon review CSV/XLSX into stratified [R#] sample + exact stats."""
    headers, rows = read_tabular_dicts(filename, raw_bytes)
    col_body = _pick_col(headers, ("review", "body", "content", "comment", "text", "评论内容", "评论正文", "内容", "评价"))
    col_title = _pick_col(headers, ("title", "headline", "标题", "评论标题"))
    col_rating = _pick_col(headers, ("rating", "star", "stars", "score", "星级", "评分"))

    if not col_body and not col_title:
        # Fallback: longest average text column
        col_body = max(headers, key=lambda h: sum(len(r.get(h, "")) for r in rows[:20]))

    parsed_items: list[dict[str, Any]] = []
    for row in rows:
        title = row.get(col_title, "").strip() if col_title else ""
        body = row.get(col_body, "").strip() if col_body else ""
        text = f"{title}: {body}".strip(": ") if (title and body and title not in body) else (body or title)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text) < 4:
            continue
        stars = _parse_star_val(row.get(col_rating, "")) if col_rating else _parse_star_val(text[:12])
        parsed_items.append({"stars": stars, "text": text})

    if not parsed_items:
        raise ValueError("未能从表格中识别出有效评论文本。")

    # Exact stats over ALL rows in file
    all_for_stats = [{"id": f"A{i}", "text": (f"{it['stars']}★ {it['text']}" if it["stars"] else it["text"])} for i, it in enumerate(parsed_items, 1)]
    full_stats = compute_review_stats(all_for_stats)

    # Stratified sampling prioritizing 1-2★ pain points, then 3★, then 4-5★ (up to max_sample)
    neg_pool = [it for it in parsed_items if it["stars"] is not None and it["stars"] <= 2]
    neu_pool = [it for it in parsed_items if it["stars"] is None or it["stars"] == 3]
    pos_pool = [it for it in parsed_items if it["stars"] is not None and it["stars"] >= 4]

    max_sample = max(0, max_sample)
    if len(parsed_items) <= max_sample:
        selected = parsed_items
    else:
        n_neg = min(len(neg_pool), max_sample, max(12, int(max_sample * 0.5)))
        n_neu = min(len(neu_pool), max_sample - n_neg, max(5, int(max_sample * 0.25)))
        selected = neg_pool[:n_neg] + neu_pool[:n_neu]
        rem = max_sample - len(selected)
        selected.extend(pos_pool[:rem])
        if len(selected) < max_sample:
            leftovers = [it for it in (neg_pool[n_neg:] + neu_pool[n_neu:] + pos_pool[rem:])]
            selected.extend(leftovers[: max_sample - len(selected)])

    lines: list[str] = []
    for idx, it in enumerate(selected, start=1):
        prefix = f"{it['stars']}★ " if it["stars"] else ""
        lines.append(f"[R{idx}] {prefix}{it['text']}")

    return {
        "total_rows": len(parsed_items),
        "sampled_rows": len(lines),
        "stats": full_stats,
        "reviews_text": "\n".join(lines),
    }


def _to_float(val: Any, default: float = 0.0) -> float:
    cleaned = re.sub(r"[^\d.\-]", "", str(val or ""))
    try:
        return float(cleaned) if cleaned else default
    except ValueError:
        return default


def parse_sku_batch_upload(filename: str, raw_bytes: bytes, limit: int = 30) -> list[dict[str, Any]]:
    """Parse multi-SKU batch CSV/XLSX table into canonical SKU items."""
    headers, rows = read_tabular_dicts(filename, raw_bytes)
    col_sku = _pick_col(headers, ("sku", "asin", "item_id", "货号"))
    col_name = _pick_col(headers, ("product_name", "name", "品名", "商品名称"))
    col_market = _pick_col(headers, ("market", "site", "站点", "国家"))
    col_plat = _pick_col(headers, ("platform", "channel", "平台"))
    col_title = _pick_col(headers, ("title", "标题", "listing_title"))
    col_bullets = _pick_col(headers, ("bullets", "bullet", "五点", "卖点描述"))
    col_kw = _pick_col(headers, ("backend_keywords", "keywords", "search_terms", "后台关键词", "检索词"))
    col_cost = _pick_col(headers, ("cost_cny", "cost", "采购价", "成本"))
    col_price = _pick_col(headers, ("price", "selling_price", "售价"))
    col_wt = _pick_col(headers, ("weight_kg", "weight", "重量"))
    col_sp = _pick_col(headers, ("selling_points", "卖点"))

    items: list[dict[str, Any]] = []
    for idx, row in enumerate(rows[:limit], start=1):
        raw_bullets = row.get(col_bullets, "") if col_bullets else ""
        bullets = [b.strip() for b in re.split(r"\|\||;|\n", raw_bullets) if b.strip()]
        items.append(
            {
                "sku": (row.get(col_sku, "") if col_sku else "") or f"SKU-{idx:02d}",
                "product_name": (row.get(col_name, "") if col_name else "") or (row.get(col_title, "") if col_title else f"SKU {idx}")[:60],
                "market": ((row.get(col_market, "") if col_market else "") or "US").upper(),
                "platform": (row.get(col_plat, "") if col_plat else "") or "Amazon FBA",
                "title": row.get(col_title, "") if col_title else "",
                "bullets": bullets,
                "backend_keywords": row.get(col_kw, "") if col_kw else "",
                "cost_cny": _to_float(row.get(col_cost, 0) if col_cost else 0),
                "price": _to_float(row.get(col_price, 0) if col_price else 0),
                "weight_kg": _to_float(row.get(col_wt, 0.5) if col_wt else 0.5, 0.5),
                "selling_points": row.get(col_sp, "") if col_sp else "",
            }
        )
    if not items:
        raise ValueError("表格中没有可解析的 SKU 行。")
    return items


def build_batch_template_csv() -> bytes:
    """Return UTF-8 BOM CSV template containing 6 realistic cross-border SKUs."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["sku", "product_name", "market", "platform", "title", "bullets", "backend_keywords", "cost_cny", "price", "weight_kg", "selling_points"])
    for item in DEMO_BATCH_SKUS:
        writer.writerow([
            item["sku"],
            item["product_name"],
            item["market"],
            item["platform"],
            item["title"],
            " || ".join(item["bullets"]),
            item["backend_keywords"],
            item["cost_cny"],
            item["price"],
            item["weight_kg"],
            item["selling_points"],
        ])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


async def extract_uploaded_file(request: Any) -> tuple[str, bytes, dict[str, Any]]:
    """Read uploaded file from either JSON {filename, content_b64} or multipart/form-data without python-multipart."""
    ct = (request.headers.get("content-type") or "").lower()
    raw_body = await request.body()
    if len(raw_body) > MAX_UPLOAD_BYTES * 2:
        raise ValueError("请求体过大，请控制在 5MB 以内。")

    if "application/json" in ct:
        data = json.loads(raw_body.decode("utf-8"))
        filename = str(data.get("filename") or "upload.csv")
        b64 = str(data.get("content_b64") or "")
        if not b64:
            return filename, b"", data
        return filename, base64.b64decode(b64), data

    if "multipart/form-data" in ct:
        header_bytes = f"Content-Type: {request.headers.get('content-type')}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
        msg = BytesParser(policy=email_default).parsebytes(header_bytes + raw_body)
        filename = "upload.csv"
        file_bytes = b""
        fields: dict[str, Any] = {}
        for part in msg.iter_parts():
            disp_name = part.get_param("name", header="content-disposition")
            part_fn = part.get_filename()
            payload = part.get_payload(decode=True) or b""
            if part_fn:
                filename = part_fn
                file_bytes = payload
            elif disp_name:
                fields[disp_name] = payload.decode("utf-8", errors="ignore")
        return filename, file_bytes, fields

    raise ValueError("不支持的上传格式，请使用 CSV/XLSX 文件。")


async def fetch_product_from_url(url: str) -> dict[str, Any]:
    """Fetch public product page HTML (Shopify/Woo/standalone) and extract structured product fields."""
    clean_url = (url or "").strip()
    if not clean_url:
        raise ValueError("请输入商品链接。")
    parsed = urlparse(clean_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("URL 格式无效，必须以 http:// 或 https:// 开头。")
    if not is_safe_public_url(clean_url):
        raise ValueError("安全策略拦截：禁止抓取内网或保留地址。")

    connector = aiohttp.TCPConnector(family=socket.AF_INET)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }
    async with aiohttp.ClientSession(connector=connector) as session:
        async with session.get(clean_url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status >= 400:
                raise ValueError(f"目标站返回 HTTP {resp.status}（常见反爬或登录墙），建议改用表格导入评论。")
            html = await resp.text(errors="ignore")

    title_m = re.search(r"<title[^>]*>([\s\S]*?)</title>", html, re.IGNORECASE)
    og_title_m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    og_desc_m = re.search(r'<meta[^>]+(?:property=["\']og:description["\']|name=["\']description["\'])[^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)

    product_name = unescape((og_title_m.group(1) if og_title_m else (title_m.group(1) if title_m else "")).strip())
    description = unescape(og_desc_m.group(1).strip()) if og_desc_m else ""
    price_val: float | None = None
    currency = ""
    extracted_reviews: list[str] = []

    # Parse JSON-LD Product schema when available (Shopify/WooCommerce/modern stores)
    for ld_m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', html, re.IGNORECASE):
        raw_ld = ld_m.group(1).strip()
        try:
            obj = json.loads(raw_ld)
        except Exception:
            continue
        nodes = obj if isinstance(obj, list) else ([obj] + list(obj.get("@graph") or []))
        for node in nodes:
            if not isinstance(node, dict):
                continue
            ntype = str(node.get("@type") or "")
            if "Product" in ntype:
                if node.get("name"):
                    product_name = str(node["name"]).strip()
                if node.get("description") and not description:
                    description = re.sub(r"<[^>]+>", " ", str(node["description"])).strip()
                offers = node.get("offers")
                if isinstance(offers, list) and offers:
                    offers = offers[0]
                if isinstance(offers, dict):
                    if offers.get("price") is not None:
                        price_val = _to_float(offers["price"], 0.0) or None
                    currency = str(offers.get("priceCurrency") or "").upper()
                revs = node.get("review")
                if isinstance(revs, list):
                    for r in revs[:15]:
                        if isinstance(r, dict) and r.get("reviewBody"):
                            rt = (r.get("reviewRating") or {}).get("ratingValue")
                            prefix = f"{rt}★ " if rt else ""
                            extracted_reviews.append(f"{prefix}{str(r['reviewBody']).strip()}")

    # Fallback bullet points from <li>
    clean_html = re.sub(r"<(script|style|noscript)[^>]*>[\s\S]*?</\1>", " ", html, flags=re.IGNORECASE)
    bullets = []
    for li_m in re.finditer(r"<li[^>]*>([\s\S]*?)</li>", clean_html, re.IGNORECASE):
        txt = unescape(re.sub(r"<[^>]+>", " ", li_m.group(1)))
        txt = re.sub(r"\s+", " ", txt).strip()
        if 24 <= len(txt) <= 240 and not any(bad in txt.lower() for bad in ("privacy", "cookie", "copyright", "sign in")):
            bullets.append(txt)
        if len(bullets) >= 6:
            break

    selling_points = description or "；".join(bullets[:4])
    body_text = unescape(re.sub(r"<[^>]+>", " ", clean_html))
    body_text = re.sub(r"\s+", " ", body_text).strip()[:1200]

    return {
        "ok": True,
        "url": clean_url,
        "product_name": product_name[:180],
        "price": price_val,
        "currency": currency,
        "selling_points": selling_points[:600],
        "reviews_text": "\n".join(f"[R{i}] {t}" for i, t in enumerate(extracted_reviews, 1)),
        "body_excerpt": body_text,
    }
