"""Generate the 1-page A4 Resume PDF from resume.html and render PNG preview for visual QA."""

from __future__ import annotations

import pathlib
import subprocess
import sys

import pymupdf
from pypdf import PdfReader

PORTFOLIO_DIR = pathlib.Path(__file__).resolve().parent
HTML_PATH = PORTFOLIO_DIR / "resume.html"
PDF_PATH = PORTFOLIO_DIR / "郎少杰-AI工作流与Agent工程实习生-简历.pdf"
PREVIEW_PATH = PORTFOLIO_DIR / "resume_preview.png"

BROWSER_CANDIDATES = [
    pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    pathlib.Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def find_browser() -> pathlib.Path:
    for p in BROWSER_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Chrome/Edge not found.")


def main() -> None:
    browser = find_browser()
    cmd = [
        str(browser),
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        HTML_PATH.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0 or not PDF_PATH.exists():
        print("STDERR:", res.stderr)
        sys.exit(1)

    reader = PdfReader(str(PDF_PATH))
    num_pages = len(reader.pages)
    size_kb = PDF_PATH.stat().st_size / 1024.0
    print(f"Resume PDF generated: {PDF_PATH} | pages={num_pages} | size={size_kb:.1f} KB")

    doc = pymupdf.open(str(PDF_PATH))
    pix = doc[0].get_pixmap(dpi=150)
    pix.save(str(PREVIEW_PATH))
    print(f"Rendered preview: {PREVIEW_PATH} ({pix.width}x{pix.height})")

    if num_pages != 1:
        raise SystemExit(f"Expected strictly 1 page, got {num_pages}")


if __name__ == "__main__":
    main()
