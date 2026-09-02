"""CLI: generate a tailored CV PDF + answers + review notes from the master CV.

Usage (from backend/, with the venv active):
  python -m app.services.cv.cli --archetype genai-agentic --jd ./jd.txt --out ./out/

Runs standalone — no web stack, no DB. Prep-only: produces materials for you to
review and submit. Nothing is applied or emailed.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .loader import load_master_cv
from .tailor import ARCHETYPES, build_answers, build_model
from .render import render_pdf


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a tailored CV from master-cv.yaml")
    ap.add_argument("--archetype", required=True, choices=sorted(ARCHETYPES),
                    help="positioning archetype to lead with")
    ap.add_argument("--jd", default=None, help="path to a job-description text file (optional)")
    ap.add_argument("--out", default="./out", help="output directory (default ./out)")
    ap.add_argument("--master", default=None,
                    help="path to master-cv.yaml (else uses MASTER_CV_PATH env)")
    ap.add_argument("--include-unsure", action="store_true",
                    help="include bullets flagged verified:unsure (default: excluded)")
    args = ap.parse_args()

    jd_text = None
    if args.jd:
        jd_path = Path(args.jd).expanduser()
        if not jd_path.is_file():
            raise SystemExit(f"JD file not found: {jd_path}")
        jd_text = jd_path.read_text(encoding="utf-8")

    cv = load_master_cv(args.master)
    model, excluded = build_model(cv, args.archetype, jd_text, include_unsure=args.include_unsure)

    out_dir = Path(args.out).expanduser()
    pdf_path = render_pdf(model, out_dir)

    (out_dir / "summary.txt").write_text(model["summary"] + "\n", encoding="utf-8")
    (out_dir / "answers.md").write_text(
        build_answers(cv, args.archetype, jd_text), encoding="utf-8"
    )

    review_lines = [
        "# Review before sending",
        f"Archetype: {args.archetype}",
        "",
    ]
    if excluded:
        review_lines.append(f"## {len(excluded)} unverified bullet(s) EXCLUDED from the PDF")
        review_lines.append("Confirm or edit these in master-cv.yaml (set verified: true), "
                            "or re-run with --include-unsure to force them in:")
        for e in excluded:
            review_lines.append(f"- [{e['company']}] {e['text']}")
    else:
        review_lines.append("No unverified bullets were excluded.")
    (out_dir / "review.md").write_text("\n".join(review_lines) + "\n", encoding="utf-8")

    print(f"CV PDF:   {pdf_path}")
    print(f"Summary:  {out_dir / 'summary.txt'}")
    print(f"Answers:  {out_dir / 'answers.md'}")
    print(f"Review:   {out_dir / 'review.md'}")
    if excluded:
        print(f"NOTE: {len(excluded)} unverified bullet(s) excluded — see review.md")


if __name__ == "__main__":
    main()
