"""Render the tailored CV model to a clean PDF via Jinja2 + headless Chrome.

Two guarantees baked in so the `{{ }}` placeholder bug can never ship again:
  1. Jinja2 runs with StrictUndefined -> any missing variable raises, never leaks.
  2. A post-render guard scans the HTML for `{{`/`}}`/`{%`/`%}` and refuses to
     produce a PDF if any are found.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates" / "cv"

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chrome") or "",
]

_PLACEHOLDER_MARKERS = ("{{", "}}", "{%", "%}")


def _find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c
    raise SystemExit(
        "Google Chrome / Chromium not found. Install Chrome or set the path in render.py."
    )


def render_html(model: dict[str, Any]) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        undefined=StrictUndefined,
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    css = (TEMPLATES_DIR / "cv.css").read_text(encoding="utf-8")
    template = env.get_template("base.html.j2")
    html = template.render(css=css, **model)
    _guard_placeholders(html)
    return html


def _guard_placeholders(html: str) -> None:
    found = [m for m in _PLACEHOLDER_MARKERS if m in html]
    if found:
        raise SystemExit(
            f"Refusing to render: unresolved template markers {found} in the HTML. "
            "This is the guard that prevents the {{ }} bug — fix the data/template."
        )


def render_pdf(model: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    html = render_html(model)
    html_path = out_dir / "cv.html"
    pdf_path = out_dir / "cv.pdf"
    html_path.write_text(html, encoding="utf-8")

    chrome = _find_chrome()
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise SystemExit(
            f"Chrome failed to produce a PDF (exit {proc.returncode}).\n{proc.stderr[-800:]}"
        )
    return pdf_path
