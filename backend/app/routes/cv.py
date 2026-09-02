"""CV generation endpoint — wires the tailoring generator into the web app.

Prep-only: returns a tailored PDF for the human to review/submit. Nothing is
applied or emailed.
"""
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import ApplicationLog
from app.services.cv.loader import load_master_cv
from app.services.cv.tailor import ARCHETYPES, build_model
from app.services.cv.render import render_pdf

router = APIRouter(prefix="/cv", tags=["cv"])


@router.get("/file/{log_id}")
def cv_file(log_id: int, db: Session = Depends(get_db)):
    """Serve the auto-generated tailored CV for a discovered job."""
    log = db.get(ApplicationLog, log_id)
    if not log or not log.cv_pdf_path or not Path(log.cv_pdf_path).is_file():
        raise HTTPException(status_code=404, detail="no CV generated for this job")
    company = (log.company or "role").replace(" ", "_")
    return FileResponse(log.cv_pdf_path, media_type="application/pdf",
                        filename=f"Sheersh_Atrishi_{company}.pdf")


DEFAULT_ARCHETYPE = "genai-agentic"
GENERATED_DIR = Path(__file__).resolve().parents[2] / "generated"


@router.post("/for-job/{log_id}")
def cv_for_job(log_id: int, db: Session = Depends(get_db)):
    """Generate (or regenerate) a tailored CV for ONE job, on demand.

    Uses the job's stored JD + its matched archetype. Prep-only.
    """
    log = db.get(ApplicationLog, log_id)
    if not log:
        raise HTTPException(status_code=404, detail="job not found")
    archetype = log.archetype if log.archetype in ARCHETYPES else DEFAULT_ARCHETYPE
    try:
        cv = load_master_cv(None)
        model, excluded = build_model(cv, archetype, jd_text=log.jd_text)
        pdf_path = render_pdf(model, GENERATED_DIR / str(log.id))
    except SystemExit as e:
        raise HTTPException(status_code=400, detail=str(e))
    log.cv_pdf_path = str(pdf_path)
    db.commit()
    return {"ok": True, "log_id": log.id, "archetype": archetype,
            "excluded_unsure": len(excluded)}


class GenerateRequest(BaseModel):
    archetype: str
    jd_text: str | None = None
    include_unsure: bool = False


@router.get("/archetypes")
def archetypes():
    return {"archetypes": sorted(ARCHETYPES)}


@router.post("/generate")
def generate(req: GenerateRequest):
    if req.archetype not in ARCHETYPES:
        raise HTTPException(status_code=400, detail=f"unknown archetype; choose {sorted(ARCHETYPES)}")
    try:
        cv = load_master_cv(None)  # uses MASTER_CV_PATH
        model, excluded = build_model(cv, req.archetype, req.jd_text, include_unsure=req.include_unsure)
        out_dir = Path(tempfile.mkdtemp(prefix="cv_"))
        pdf_path = render_pdf(model, out_dir)
    except SystemExit as e:  # loader/render raise SystemExit with a clear message
        raise HTTPException(status_code=400, detail=str(e))
    filename = f"Sheersh_Atrishi_{req.archetype}.pdf"
    return FileResponse(
        str(pdf_path),
        media_type="application/pdf",
        filename=filename,
        headers={"X-Excluded-Unsure": str(len(excluded))},
    )
