"""Generate the 2-page A4 portfolio PDF from profile.html using headless Chrome/Edge and verify output."""

from __future__ import annotations

import pathlib
import subprocess
import sys

import pymupdf
from pypdf import PdfReader

PORTFOLIO_DIR = pathlib.Path(__file__).resolve().parent
HTML_PATH = PORTFOLIO_DIR / "profile.html"
PDF_PATH = PORTFOLIO_DIR / "AI工程与自动化工作流-个人技术简介.pdf"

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
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0 or not PDF_PATH.exists():
        print("STDERR:", res.stderr)
        sys.exit(1)

    reader = PdfReader(str(PDF_PATH))
    num_pages = len(reader.pages)
    size_kb = PDF_PATH.stat().st_size / 1024.0
    print(f"PDF generated: {PDF_PATH} | pages={num_pages} | size={size_kb:.1f} KB")

    doc = pymupdf.open(str(PDF_PATH))
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=150)
        out_png = PORTFOLIO_DIR / f"preview_p{i}.png"
        pix.save(str(out_png))
        print(f"Rendered preview: {out_png} ({pix.width}x{pix.height})")

    if num_pages != 2:
        raise SystemExit(f"Expected strictly 2 pages, got {num_pages}")


if __name__ == "__main__":
    main()
