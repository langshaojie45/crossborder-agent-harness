"""Generate the 5-page lossless complete A4 portfolio PDF via Chrome and audit all embedded images."""

from __future__ import annotations

import pathlib
import subprocess
import sys

import pymupdf
from pypdf import PdfReader

PORTFOLIO_DIR = pathlib.Path(__file__).resolve().parent
HTML_PATH = PORTFOLIO_DIR / "full_portfolio.html"
PDF_PATH = PORTFOLIO_DIR / "郎少杰-AI工程与项目能力完整作品集.pdf"

BROWSER_CANDIDATES = [
    pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def find_browser() -> pathlib.Path:
    for p in BROWSER_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Neither Chrome nor Edge was found for headless PDF printing.")


def main() -> None:
    browser = find_browser()
    file_url = HTML_PATH.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        file_url,
    ]
    print("Running:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if res.returncode != 0 or not PDF_PATH.exists():
        print("STDERR:", res.stderr)
        sys.exit(1)

    reader = PdfReader(str(PDF_PATH))
    num_pages = len(reader.pages)
    size_kb = PDF_PATH.stat().st_size / 1024.0
    print(f"PDF generated: {PDF_PATH} | pages={num_pages} | size={size_kb:.1f} KB")

    doc = pymupdf.open(str(PDF_PATH))
    seen_xrefs: set[int] = set()
    print("=== Embedded Image Audit ===")
    for i, page in enumerate(doc, start=1):
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            info = doc.extract_image(xref)
            print(
                f"  P{i:02d} xref={xref:3d} {info['width']:4d}x{info['height']:<4d} "
                f"ext={info['ext']:4s} {len(info['image']) / 1024.0:6.1f} KB"
            )

        pix = page.get_pixmap(dpi=180)
        out_png = PORTFOLIO_DIR / f"full_p{i}.png"
        pix.save(str(out_png))
        print(f"Rendered preview: {out_png} ({pix.width}x{pix.height})")

    if num_pages != 5:
        raise SystemExit(f"Expected strictly 5 pages, got {num_pages}")


if __name__ == "__main__":
    main()
