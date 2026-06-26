from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db, list_screenings, save_screening
from .schemas import ScreeningRecord, ScreeningResponse, TemplateRecord
from .utils import JOB_TEMPLATES, analyze_resume, extract_text_from_upload

app = FastAPI(title="Resume Screener")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/templates", response_model=list[TemplateRecord])
def templates():
    return [TemplateRecord(**item) for item in JOB_TEMPLATES]


@app.post("/analyze", response_model=ScreeningResponse)
async def analyze(
    job_description: str = Form(...),
    job_title: Optional[str] = Form(default=None),
    candidate_name: Optional[str] = Form(default=None),
    resume_text: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    text = (resume_text or "").strip()
    source_name = "pasted-resume.txt"

    if file is not None:
        payload = await file.read()
        text = extract_text_from_upload(file.filename or "resume", payload)
        source_name = file.filename or source_name

    if not text:
        raise HTTPException(status_code=400, detail="Resume text is required.")

    result = analyze_resume(
        resume_text=text,
        job_description=job_description,
        job_title=job_title,
        candidate_name=candidate_name,
        file_name=source_name,
    )
    screening_id = save_screening(**result.model_dump())
    result.screening_id = screening_id
    return result


@app.get("/history", response_model=list[ScreeningRecord])
def history(limit: int = 10):
    return [ScreeningRecord(**row) for row in list_screenings(limit)]
