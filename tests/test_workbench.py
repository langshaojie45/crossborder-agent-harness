"""Regression tests for the deterministic workbench and its local API."""

import base64
import copy
from contextlib import ExitStack
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import socket
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

import harness
from cs_agent import BuyerMessageComplianceGuard
from economics import calculate_unit_economics
from home_decor import (
    HOME_DECOR_PRESETS,
    _image_dimensions_from_bytes,
    audit_sku_matrix,
    classify_fba_us_tier,
    export_amazon_flat_file_csv,
    export_shopify_variants_csv,
    generate_variant_matrix,
    inspect_and_pack_images,
    parse_dimension_string,
    parse_home_decor_upload,
    parse_weight_string,
    scan_home_decor_compliance,
)
from importers import fetch_product_from_url, parse_reviews_upload


def csv_rows(data):
    return list(csv.reader(StringIO(data.decode("utf-8-sig"))))


def png_fixture(width, height):
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    header = struct.pack(">2I5B", width, height, 8, 0, 0, 0, 0)
    pixels = (b"\x00" + b"\xff" * width) * height
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")
    )


def edited_rows():
    parent, child = copy.deepcopy(HOME_DECOR_PRESETS[0]["rows"][:2])
    child.update(length_cm="40", width_cm="20", height_cm="4", weight="900 g", price="49.99")
    return [parent, child]


class HomeDecorTests(unittest.TestCase):
    def test_presets_load_and_generated_variants_keep_parent_relation(self):
        self.assertEqual(
            {preset["id"]: len(preset["rows"]) - 1 for preset in HOME_DECOR_PRESETS},
            {"curtain-linen": 9, "pillow-linen": 6, "throw-waffle": 4},
        )
        for preset in HOME_DECOR_PRESETS:
            with self.subTest(preset=preset["id"]):
                actual = audit_sku_matrix(preset["rows"])
                self.assertEqual(actual["summary"]["parent_count"], 1)
                self.assertEqual(actual["summary"]["child_count"], len(preset["rows"]) - 1)
                self.assertTrue(all(r["parent_sku"] == preset["parent_sku"] for r in actual["rows"][1:]))
        expanded = generate_variant_matrix({"parent_sku": "HD-T", "colors": "Cream, Sage", "sizes": "12in, 16in"})
        self.assertEqual(expanded["summary"]["child_count"], 4)
        self.assertEqual(len({r["sku"] for r in expanded["rows"]}), 5)

    def test_metric_and_imperial_weight_and_dimension_conversion(self):
        self.assertEqual(parse_dimension_string("10x8x2 in"), (25.4, 20.3, 5.1, []))
        self.assertEqual(parse_weight_string("1.15 kg"), (1.15, [], None))
        self.assertEqual(parse_weight_string("1150 g"), (1.15, [], None))
        self.assertEqual(parse_weight_string("2.20462262185 lb"), (1.0, [], None))
        self.assertEqual(parse_weight_string("-1 kg")[0], None)
        child = audit_sku_matrix(edited_rows())["rows"][1]
        self.assertEqual((child["l_in"], child["w_in"], child["h_in"]), (15.75, 7.87, 1.57))
        self.assertEqual((child["weight_kg"], child["weight_lb"]), (0.9, 1.98))

    def test_fba_standard_and_oversize_tiers(self):
        for dimensions, kg, tier, oversize in (
            ((1.5, 25, 30), 0.4, "Small Standard", False),
            ((36, 28, 7), 1.52, "Large Standard", False),
            ((48, 34, 10), 2.05, "Oversize", True),
            ((36, 28, 7), 9.2, "Oversize", True),
        ):
            with self.subTest(dimensions=dimensions, kg=kg):
                result, flagged, warnings = classify_fba_us_tier(*dimensions, kg)
                self.assertTrue(result.startswith(tier))
                self.assertEqual(flagged, oversize)
                if oversize:
                    self.assertIn("Oversize", warnings[0])

    def test_unit_repair_removes_preset_weight_anomalies(self):
        rows = copy.deepcopy(HOME_DECOR_PRESETS[0]["rows"])
        audited = audit_sku_matrix(rows)
        fixable = [r for r in audited["rows"] if r["suggested_kg"] is not None]
        self.assertEqual([r["suggested_kg"] for r in fixable], [1.15, 1.52])
        self.assertIn("未填单位", " ".join(fixable[0]["warnings"]))
        self.assertIn("小数点", " ".join(fixable[1]["warnings"]))
        for row in fixable:
            rows[row["index"]]["weight"] = f'{row["suggested_kg"]} kg'
        repaired = audit_sku_matrix(rows)
        for original in fixable:
            row = repaired["rows"][original["index"]]
            self.assertIsNone(row["suggested_kg"])
            self.assertFalse(row["has_anomaly"])
            self.assertEqual(row["fba_tier"], "Large Standard")
        self.assertEqual(repaired["summary"]["oversize_count"], audited["summary"]["oversize_count"] - 1)
        self.assertEqual(repaired["summary"]["shipping_anomaly_count"], audited["summary"]["shipping_anomaly_count"] - 2)

    def test_invalid_dimensions_are_kept_for_editing_and_counted_as_shipping_anomalies(self):
        rows = edited_rows()
        rows[1].update(length_cm="", width_cm=-2, color="")
        result = audit_sku_matrix(rows)
        child = result["rows"][1]
        self.assertEqual((child["length_cm"], child["width_cm"]), ("", -2))
        self.assertEqual((child["l_in"], child["w_in"], child["h_in"]), (None, None, 1.57))
        self.assertEqual(child["fba_tier"], "待补全参数")
        self.assertEqual(result["summary"]["shipping_anomaly_count"], 1)
        rows[1].update(length_cm=40, width_cm=20)
        result = audit_sku_matrix(rows)
        self.assertEqual(result["summary"]["shipping_anomaly_count"], 0)
        self.assertEqual(result["summary"]["anomaly_count"], 1)
        pillow = audit_sku_matrix(HOME_DECOR_PRESETS[1]["rows"])
        self.assertEqual(pillow["summary"]["shipping_anomaly_count"], 1)

    def test_four_compliance_categories_use_real_rules(self):
        result = scan_home_decor_compliance({
            "title": "IKEA Style Curtains with Velcro",
            "bullets": ["Antibacterial fabric", "Bamboo blend", "Never fade"],
        })
        self.assertFalse(result["passed"])
        self.assertEqual(
            {hit["term"]: hit["category"] for hit in result["hits"]},
            {
                "ikea": "IP_TRADEMARK", "velcro": "IP_TRADEMARK",
                "antibacterial": "EPA_MEDICAL", "bamboo": "FTC_TEXTILE_CERT",
                "never fade": "EXAGGERATED",
            },
        )
        self.assertTrue(all(hit["suggestion"] for hit in result["hits"]))
        self.assertTrue(scan_home_decor_compliance({"title": "Room-darkening curtains"})["passed"])

    def test_factory_csv_keeps_zero_cost_available_for_profit_calculation(self):
        rows = parse_home_decor_upload(
            "factory.csv", b"sku,parent_child,color,size,pkg_dims,weight,price,cost_cny\n"
            b"HD-A,Child,Blue,M,30*20*2 cm,300 g,20,0\n"
            b"HD-B,Child,Blue,L,30*20*3 cm,350 g,22,\n",
        )
        self.assertEqual([r["cost_cny"] for r in rows], [0.0, ""])

    def test_amazon_flat_file_columns_and_parent_child_values(self):
        payload = {"rows": edited_rows(), "raw_title": "Raw draft", "polished": {"title": "Linen Curtains"}}
        data = export_amazon_flat_file_csv(payload)
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        columns, parent, child = csv_rows(data)
        self.assertEqual(columns, [
            "feed_product_type", "item_sku", "parent_child", "parent_sku", "relationship_type",
            "variation_theme", "color_name", "size_name", "item_name", "bullet_point1", "bullet_point2",
            "bullet_point3", "bullet_point4", "bullet_point5", "generic_keywords", "item_length_in",
            "item_width_in", "item_height_in", "item_weight_lb", "fba_size_tier", "standard_price", "audit_warnings",
        ])
        self.assertEqual(len(parent), len(columns))
        self.assertEqual(len(child), len(columns))
        parent, child = dict(zip(columns, parent)), dict(zip(columns, child))
        self.assertEqual((parent["parent_child"], parent["parent_sku"], parent["item_weight_lb"]), ("Parent", "", ""))
        self.assertEqual(child["parent_sku"], parent["item_sku"])
        self.assertEqual(child["relationship_type"], "Variation")
        self.assertTrue(child["item_name"].startswith("Linen Curtains - "))
        self.assertEqual((child["item_length_in"], child["item_weight_lb"], child["standard_price"]), ("15.75", "1.98", "49.99"))

    def test_shopify_variant_columns_grams_and_child_only(self):
        data = export_shopify_variants_csv({"rows": edited_rows(), "raw_title": "Linen Curtains"})
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        columns, child = csv_rows(data)
        self.assertEqual(columns, [
            "Handle", "Title", "Body (HTML)", "Option1 Name", "Option1 Value", "Option2 Name",
            "Option2 Value", "Variant SKU", "Variant Grams", "Variant Price", "Status",
        ])
        self.assertEqual(len(child), len(columns))
        row = dict(zip(columns, child))
        self.assertEqual(row["Variant SKU"], "HD-CURT-01-BEI-52X63")
        self.assertEqual((row["Handle"], row["Variant Grams"], row["Variant Price"]), ("linen-curtains", "900", "49.99"))

    def test_image_dimensions_from_png_jpeg_and_webp_headers(self):
        # JPEG and WebP header fixtures exercise the dimensions parser directly.
        jpeg = (
            bytes.fromhex("ffd8 ffe000064a464946 ffc0001108")
            + struct.pack(">HH", 600, 800) + bytes.fromhex("03011100021100031100 ffd9")
        )
        riff = b"RIFF" + struct.pack("<I", 22) + b"WEBP"
        webp_x = riff + b"VP8X" + struct.pack("<I", 10) + bytes(4) + (1199).to_bytes(3, "little") + (999).to_bytes(3, "little")
        webp_lossy = riff + b"VP8 " + struct.pack("<I", 10) + bytes(3) + b"\x9d\x01\x2a" + struct.pack("<HH", 1200, 1000)
        webp_lossless = riff + b"VP8L" + struct.pack("<I", 5) + b"\x2f" + struct.pack("<I", 1199 | (999 << 14))
        for data, dimensions in (
            (png_fixture(123, 456), (123, 456, "png")),
            (jpeg, (800, 600, "jpg")),
            (webp_x, (1200, 1000, "webp")),
            (webp_lossy, (1200, 1000, "webp")),
            (webp_lossless, (1200, 1000, "webp")),
            (b"truncated", (None, None, "unknown")),
        ):
            with self.subTest(dimensions=dimensions):
                self.assertEqual(_image_dimensions_from_bytes(data), dimensions)

    def test_image_pack_includes_original_bytes_distinct_names_and_audit_csv(self):
        good = png_fixture(1000, 1000)
        bad = png_fixture(400, 300)
        archive, summary = inspect_and_pack_images([
            {"filename": "square.png", "sku": "hd test", "slot": "MAIN", "white_bg_ok": True,
             "content_b64": base64.b64encode(good).decode("ascii")},
            {"filename": "small.png", "sku": "hd test", "slot": "MAIN", "white_bg_ok": False, "corner_luma": 150,
             "content_b64": "data:image/png;base64," + base64.b64encode(bad).decode("ascii")},
        ])
        self.assertEqual((summary["total"], summary["passed"], summary["issues_count"]), (2, 1, 1))
        self.assertTrue(any("纯白底" in issue for issue in summary["rows"][1]["issues"]))
        self.assertTrue(any("分辨率" in issue for issue in summary["rows"][1]["issues"]))
        with zipfile.ZipFile(BytesIO(archive)) as package:
            self.assertIsNone(package.testzip())
            self.assertEqual(package.namelist(), ["HD-TEST/HD-TEST.MAIN.png", "HD-TEST/HD-TEST.MAIN_2.png", "image_audit_report.csv"])
            self.assertEqual(package.read("HD-TEST/HD-TEST.MAIN.png"), good)
            self.assertEqual(package.read("HD-TEST/HD-TEST.MAIN_2.png"), bad)
            report = package.read("image_audit_report.csv")
            self.assertTrue(report.startswith(b"\xef\xbb\xbf"))
            columns, passed, flagged = csv_rows(report)
            self.assertEqual(columns[8:], ["Status", "Issues"])
            self.assertEqual((passed[8], flagged[8]), ("PASS", "NEEDS_FIX"))


class EconomicsTests(unittest.TestCase):
    scenario = {
        "market": "US", "selling_price": 50, "cost_cny": 70, "packaging_cny": 0,
        "fx_rate": 7, "freight_rate_cny": 7, "customs_rate_pct": 0, "vat_rate_pct": 0,
        "referral_pct": 10, "fba_fee": 5, "return_rate_pct": 0, "acos_pct": 20,
        "length_cm": 40, "width_cm": 30, "height_cm": 10, "weight_kg": 1,
    }

    def test_dimensional_weight_and_channel_divisors(self):
        air = calculate_unit_economics(self.scenario)
        express = calculate_unit_economics({**self.scenario, "shipping_channel": "express"})
        heavy = calculate_unit_economics({**self.scenario, "weight_kg": 3})
        self.assertEqual((air["dim_weight_kg"], air["billable_weight_kg"], air["first_mile_cny"]), (2.0, 2.0, 14.0))
        self.assertEqual(express["billable_weight_kg"], 2.4)
        self.assertEqual(heavy["billable_weight_kg"], 3.0)
        self.assertTrue(air["is_volumetric"])
        self.assertFalse(heavy["is_volumetric"])

    def test_margin_break_even_acos_and_fba_with_zero_packaging(self):
        result = calculate_unit_economics(self.scenario)
        self.assertEqual(result["profit_before_ads_foreign"], 28)
        self.assertEqual(result["net_profit_foreign"], 18)
        self.assertEqual(result["net_margin_pct"], 36)
        self.assertEqual(result["break_even_acos_pct"], 56)
        self.assertEqual(result["fba_fee"], 5)
        zero_cost = calculate_unit_economics({**self.scenario, "cost_cny": 0})
        self.assertEqual(zero_cost["net_profit_foreign"], 28)
        estimated = calculate_unit_economics({**self.scenario, "fx_rate": 7.25, "fba_fee": None})
        self.assertEqual(estimated["fba_fee"], 10.25)

    def test_verdicts_respond_to_ad_spend(self):
        for acos, verdict in ((20, "GO"), (45, "CAUTION"), (60, "KILL")):
            with self.subTest(acos=acos):
                self.assertEqual(calculate_unit_economics({**self.scenario, "acos_pct": acos})["verdict"], verdict)


class ReviewImportTests(unittest.TestCase):
    def test_csv_parsing_preserves_quoted_content_and_review_references(self):
        source = '评分,评论标题,评论内容\n1,遮光不足,"颜色很好, 但是窗帘太薄"\n5,很好,很好看而且容易安装\n'
        result = parse_reviews_upload("reviews.csv", source.encode("utf-8-sig"))
        self.assertEqual(result["total_rows"], 2)
        self.assertEqual(result["sampled_rows"], 2)
        self.assertEqual(result["reviews_text"].splitlines(), [
            "[R1] 1★ 遮光不足: 颜色很好, 但是窗帘太薄", "[R2] 5★ 很好看而且容易安装",
        ])
        self.assertEqual(result["stats"]["avg_rating"], 3.0)

    def test_stratified_sample_prioritizes_negative_and_retains_full_file_stats(self):
        source = "rating,review\n" + "".join(
            f"{stars},Review number {i} in group {stars}\n"
            for stars in (5, 3, 1) for i in range(20)
        )
        result = parse_reviews_upload("reviews.csv", source.encode(), max_sample=30)
        lines = result["reviews_text"].splitlines()
        self.assertEqual(result["total_rows"], 60)
        self.assertEqual(result["sampled_rows"], 30)
        self.assertEqual(result["stats"]["counts"], {1: 20, 2: 0, 3: 20, 4: 0, 5: 20})
        self.assertTrue(all(line.startswith(f"[R{i}] 1★") for i, line in enumerate(lines[:15], 1)))
        self.assertIn("[R16] 3★", lines[15])
        self.assertIn("[R23] 5★", lines[22])
        tiny = parse_reviews_upload("reviews.csv", source.encode(), max_sample=3)
        self.assertEqual(tiny["sampled_rows"], 3)


class UrlImportTests(unittest.IsolatedAsyncioTestCase):
    async def test_private_and_local_addresses_are_rejected_before_network_fetch(self):
        with patch("importers.aiohttp.ClientSession") as session:
            for address in ("127.0.0.1", "10.0.0.3", "192.168.1.5", "169.254.169.254", "[::1]", "localhost", "host.internal", "host.local"):
                with self.subTest(address=address):
                    with self.assertRaisesRegex(ValueError, "安全策略拦截"):
                        await fetch_product_from_url(f"http://{address}/product")
            session.assert_not_called()

    async def test_host_resolving_to_private_address_is_rejected(self):
        private_answer = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("172.16.0.8", 0))]
        with patch("harness.socket.getaddrinfo", return_value=private_answer), patch("importers.aiohttp.ClientSession") as session:
            with self.assertRaisesRegex(ValueError, "安全策略拦截"):
                await fetch_product_from_url("https://catalog.example.com/product")
            session.assert_not_called()


class BuyerMessagingTests(unittest.TestCase):
    def test_amazon_blocks_review_incentives_external_contact_and_soft_requests(self):
        guard = BuyerMessageComplianceGuard()
        result = guard.validate("Gift card", "Please update your latest rating. Contact me on WhatsApp.", "review_recovery")
        self.assertFalse(result["passed"])
        phrases = {hit["phrase"] for hit in result["violations"]}
        self.assertTrue({"gift card", "whatsapp", "update your latest rating"}.issubset(phrases))

    def test_unconditional_replacement_reply_passes(self):
        result = BuyerMessageComplianceGuard.validate(
            "Replacement for your order", "We can send a replacement at no charge. Please confirm which part is damaged.", "review_recovery",
        )
        self.assertEqual(result, {"passed": True, "violations": []})


class RouteSmokeTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        temp_dir = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        cls.addClassCleanup(temp_dir.cleanup)
        with patch.object(harness, "DATA_DIR", Path(temp_dir.name)):
            from app import app
        cls.app = app
        try:
            from fastapi.testclient import TestClient

            stack = ExitStack()
            cls.addClassCleanup(stack.close)
            cls.client = stack.enter_context(TestClient(app))
        except (ImportError, RuntimeError, TypeError) as exc:
            message = str(exc)
            if "httpx" not in message.lower() and "unexpected keyword argument 'app'" not in message:
                raise
            cls.client = None

    async def fetch(self, method, path, payload=None):
        if self.client is not None:
            response = self.client.request(method, path, json=payload)
            return response.status_code, dict(response.headers), response.content

        # FastAPI ASGI dispatch still exercises routing, JSON validation and responses.
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        messages = []

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message):
            messages.append(message)

        await self.app({
            "type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1", "method": method, "scheme": "http",
            "path": path, "raw_path": path.encode(), "root_path": "", "query_string": b"",
            "headers": [(b"content-type", b"application/json")],
            "client": ("127.0.0.1", 1234), "server": ("testserver", 80),
        }, receive, send)
        response_start = messages[0]
        headers = {name.decode(): value.decode() for name, value in response_start["headers"]}
        return response_start["status"], headers, b"".join(m.get("body", b"") for m in messages[1:])

    async def json_request(self, method, path, payload=None, status=200):
        actual, headers, body = await self.fetch(method, path, payload)
        self.assertEqual(actual, status, body.decode("utf-8"))
        self.assertIn("application/json", headers["content-type"])
        return json.loads(body)

    async def test_healthz(self):
        data = await self.json_request("GET", "/healthz")
        self.assertEqual(data, {"ok": True, "service": "crossborder-agent-harness"})

    async def test_home_decor_presets(self):
        data = await self.json_request("GET", "/api/homedecor/presets")
        self.assertEqual(data["presets"], HOME_DECOR_PRESETS)

    async def test_home_decor_matrix_audits_edited_shipping_and_variant_copy(self):
        rows = edited_rows()
        rows[1].update(length_cm=48, color="IKEA Blue")
        data = await self.json_request("POST", "/api/homedecor/matrix", {"rows": rows, "raw_title": "Antibacterial Curtains"})
        self.assertTrue(data["ok"])
        self.assertEqual(data["summary"]["child_count"], 1)
        self.assertEqual(data["summary"]["shipping_anomaly_count"], 1)
        self.assertEqual(data["summary"]["oversize_count"], 1)
        self.assertEqual(data["rows"][1]["weight_kg"], 0.9)
        self.assertEqual({hit["term"] for hit in data["compliance"]["hits"]}, {"ikea", "antibacterial"})

    async def test_economics_calc(self):
        data = await self.json_request("POST", "/api/economics/calc", EconomicsTests.scenario)
        self.assertTrue(data["ok"])
        self.assertEqual(data["result"]["billable_weight_kg"], 2.0)
        self.assertEqual(data["result"]["break_even_acos_pct"], 56)
        self.assertEqual(data["result"]["verdict"], "GO")

    async def test_economics_calc_validates_price(self):
        data = await self.json_request("POST", "/api/economics/calc", {"selling_price": 0}, status=422)
        self.assertEqual(data["detail"][0]["loc"], ["body", "selling_price"])

    async def test_export_routes_return_attachments_even_with_audit_warnings(self):
        rows = edited_rows()
        rows[1]["length_cm"] = 48
        for market, field in (("amazon", "item_sku"), ("shopify", "Variant SKU")):
            with self.subTest(market=market):
                status, headers, content = await self.fetch(
                    "POST", f"/api/homedecor/export/{market}.csv", {"rows": rows, "raw_title": "Bamboo Curtains"},
                )
                self.assertEqual(status, 200)
                self.assertIn("attachment", headers["content-disposition"])
                columns, *variants = csv_rows(content)
                self.assertEqual(variants[-1][columns.index(field)], rows[1]["sku"])


if __name__ == "__main__":
    unittest.main()
