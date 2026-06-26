from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class ScreeningResponse(BaseModel):
    screening_id: Optional[int] = None
    candidate_name: str
    job_title: str
    file_name: str
    score: float
    verdict: str
    confidence: float
    summary: str
    matched_skills: List[str]
    missing_skills: List[str]
    strengths: List[str]
    gaps: List[str]
    suggestions: List[str]
    section_scores: Dict[str, float]
    signal_breakdown: Dict[str, Any]
    resume_excerpt: str
    job_keywords: List[str]


class ScreeningRecord(ScreeningResponse):
    id: int
    created_at: str


class TemplateRecord(BaseModel):
    id: str
    title: str
    summary: str
    job_description: str
