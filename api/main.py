"""CHARTA API — FastAPI wrapper around the Layer 1-5 pipeline.

run_pipeline.py already orchestrates layer1..layer5 externally, calling
each layer's run_pipeline() in sequence and letting them talk to each
other only via files on disk (dissertation Sec. 3.4 — no direct calls
across layer boundaries). This module plays the same external-orchestrator
role, just for one note per HTTP request instead of a folder of them, so
it does not change that contract.
"""
import json
import logging
import shutil
import sys
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from layer1.pipeline import run_pipeline as run_layer1  # noqa: E402
from layer2.pipeline import run_pipeline as run_layer2  # noqa: E402
from layer3.pipeline import run_pipeline as run_layer3  # noqa: E402
from layer4.pipeline import run_pipeline as run_layer4  # noqa: E402
from layer5.pipeline import run_pipeline as run_layer5  # noqa: E402

from api import db  # noqa: E402

logger = logging.getLogger(__name__)

CHECKPOINT = Path("models/best_readmission_model.pt")
# Backend is API-only by default; the React app runs separately (frontend/,
# `npm run dev`). If you've run `npm run build` there, the built files in
# frontend/dist are also served at / so the whole app works from one process.
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"

app = FastAPI(
    title="CHARTA API",
    description="Explainable clinical AI for 30-day hospital readmission risk. "
    "Single-note inference over the dissertation's Layer 1-5 pipeline.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


@app.on_event("startup")
def _startup() -> None:
    # Best-effort — MySQL being down must not stop the API from serving /predict.
    db.init_db()


class NoteIn(BaseModel):
    text: str
    patient_id: Optional[str] = None


def _checkpoint_status() -> dict:
    present = CHECKPOINT.exists()
    is_placeholder = False
    if present:
        try:
            import torch
            ckpt = torch.load(str(CHECKPOINT), map_location="cpu", weights_only=False)
            is_placeholder = "NOTE" in ckpt
        except Exception:
            pass
    return {"checkpoint_present": present, "checkpoint_is_untrained_placeholder": is_placeholder}


@app.get("/health")
def health():
    return {"status": "ok", **_checkpoint_status()}


def _run_note(text: str, patient_id: str) -> dict:
    status = _checkpoint_status()
    if not status["checkpoint_present"]:
        raise HTTPException(
            503,
            f"Readmission checkpoint not found at {CHECKPOINT}. "
            "See DEPLOYMENT.md — place best_readmission_model.pt in models/ first.",
        )
    if not text or not text.strip():
        raise HTTPException(400, "Clinical note text is empty.")

    work = Path("data") / "_requests" / patient_id
    if work.exists():
        shutil.rmtree(work)
    dirs = {name: work / name for name in
            ("raw", "processed", "extracted", "graphs", "predictions", "explanations")}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    (dirs["raw"] / f"{patient_id}.txt").write_text(text, encoding="utf-8")

    try:
        run_layer1(str(dirs["raw"]), str(dirs["processed"]))
        run_layer2(str(dirs["processed"]), str(dirs["extracted"]))
        run_layer3(str(dirs["extracted"]), str(dirs["graphs"]))
        run_layer4(str(dirs["graphs"]), str(dirs["predictions"]), checkpoint_path=str(CHECKPOINT))
        run_layer5(str(dirs["predictions"]), str(dirs["graphs"]), str(dirs["explanations"]))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, f"Pipeline failed at runtime: {exc}") from exc

    report_file = dirs["explanations"] / f"{patient_id}_report.json"
    if not report_file.exists():
        raise HTTPException(
            500,
            "No report was produced — the note may be too short for entity "
            "extraction (see dissertation Sec. 4.5, explanation coverage).",
        )
    report = json.loads(report_file.read_text())
    report["_checkpoint_is_untrained_placeholder"] = status["checkpoint_is_untrained_placeholder"]
    shutil.rmtree(work, ignore_errors=True)
    db.save_prediction(report)  # best-effort — never raises
    return report


@app.post("/predict")
def predict(note: NoteIn):
    pid = note.patient_id or f"note_{uuid.uuid4().hex[:8]}"
    return _run_note(note.text, pid)


@app.post("/predict/upload")
async def predict_upload(file: UploadFile = File(...), patient_id: Optional[str] = Form(None)):
    text = (await file.read()).decode("utf-8", errors="ignore")
    pid = patient_id or (Path(file.filename).stem if file.filename else None) or f"note_{uuid.uuid4().hex[:8]}"
    return _run_note(text, pid)


@app.get("/predictions")
def predictions(limit: int = 50):
    try:
        return db.list_predictions(limit=limit)
    except SQLAlchemyError as exc:
        raise HTTPException(
            503, f"Prediction history unavailable — MySQL unreachable: {exc}"
        ) from exc


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
