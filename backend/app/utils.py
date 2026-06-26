from __future__ import annotations

import io
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .schemas import ScreeningResponse

JOB_TEMPLATES = [
    {
        "id": "fullstack",
        "title": "Full Stack Engineer",
        "summary": "React, TypeScript, APIs, testing, and deployment.",
        "job_description": "Looking for a Full Stack Engineer with React, TypeScript, Node.js, REST APIs, SQL, testing, Git, Docker, and cloud deployment experience.",
    },
    {
        "id": "analyst",
        "title": "Product Analyst",
        "summary": "SQL, Excel, dashboards, metrics, and stakeholder storytelling.",
        "job_description": "We are hiring a Product Analyst with SQL, Excel, dashboarding, stakeholder communication, experimentation, and strong problem solving.",
    },
    {
        "id": "datascience",
        "title": "Data Scientist",
        "summary": "Python, pandas, ML, statistics, and model evaluation.",
        "job_description": "Seeking a Data Scientist skilled in Python, pandas, NumPy, machine learning, statistics, SQL, model evaluation, and communicating insights.",
    },
]

SKILLS = {
    "Python": ("python",),
    "JavaScript": ("javascript", "js"),
    "TypeScript": ("typescript", "ts"),
    "React": ("react", "reactjs"),
    "Node.js": ("node", "nodejs", "node.js"),
    "SQL": ("sql", "mysql", "postgres", "sqlite"),
    "Docker": ("docker",),
    "Git": ("git", "github", "gitlab"),
    "Testing": ("testing", "unit test", "integration test"),
    "Excel": ("excel",),
    "Pandas": ("pandas",),
    "NumPy": ("numpy",),
    "Machine Learning": ("machine learning", "ml"),
    "REST APIs": ("rest api", "rest apis", "api development"),
    "Communication": ("communication", "presentation"),
    "Leadership": ("leadership", "mentoring"),
}

STOPWORDS = {"the", "and", "for", "with", "that", "from", "this", "your", "you", "are", "was", "were", "have", "has", "had", "will", "would", "shall", "should", "into", "about", "over", "under", "between", "within", "through", "across", "using", "used", "use", "also", "such", "role", "team", "work", "years", "year", "experience", "skills", "skill", "candidate", "job", "description", "resume", "profile", "ability", "including", "our", "their", "they", "them", "its", "be", "as", "an", "a", "to", "of", "in", "on", "at", "by", "or", "is", "it", "we", "can", "may", "more", "most", "other", "based", "build", "built", "develop", "developed"}


def _clean(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text.replace("\r\n", "\n").replace("\r", "\n")).strip()


def extract_text_from_upload(filename: str, payload: bytes) -> str:
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(payload))
            return _clean("\n".join((page.extract_text() or "") for page in reader.pages))
        except Exception:
            pass
    if suffix in {".docx", ".doc"}:
        try:
            import docx
            doc = docx.Document(io.BytesIO(payload))
            return _clean("\n".join(p.text for p in doc.paragraphs))
        except Exception:
            pass
    try:
        return _clean(payload.decode("utf-8"))
    except Exception:
        return _clean(payload.decode("latin-1", errors="ignore"))


def _words(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-z][a-z0-9+\-#/]{1,}", text.lower()) if w not in STOPWORDS]


def _keywords(text: str, limit: int = 16) -> List[str]:
    counts = Counter(_words(text))
    return [word for word, _ in counts.most_common(limit)]


def _aliases(text: str) -> List[str]:
    lowered = text.lower()
    matched: List[str] = []
    for canonical, aliases in SKILLS.items():
        for alias in aliases:
            if re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", lowered):
                matched.append(canonical)
                break
    return matched


def _years(text: str) -> Optional[float]:
    patterns = [r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)", r"(?:experience|exp)\s*(?:of|:)?\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)"]
    for pattern in patterns:
        m = re.search(pattern, text, re.I)
        if m:
            try:
                return float(m.group(1))
            except Exception:
                pass
    return None


def _metrics(text: str) -> int:
    return len(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))


def _bullets(text: str) -> int:
    return sum(1 for line in text.splitlines() if re.match(r"^\s*(?:[-*•]|\d+[.)])\s+", line))


@dataclass
class ParsedResume:
    text: str
    keywords: List[str]
    skills: List[str]
    years: Optional[float]
    metrics: int
    bullets: int


def parse_resume(text: str) -> ParsedResume:
    cleaned = _clean(text)
    return ParsedResume(
        text=cleaned,
        keywords=_keywords(cleaned),
        skills=_aliases(cleaned),
        years=_years(cleaned),
        metrics=_metrics(cleaned),
        bullets=_bullets(cleaned),
    )


def analyze_resume(
    *,
    resume_text: str,
    job_description: str,
    job_title: Optional[str],
    candidate_name: Optional[str],
    file_name: str,
) -> ScreeningResponse:
    resume = parse_resume(resume_text)
    job_keywords = _keywords(job_description)
    job_skills = _aliases(job_description)
    matched_skills = sorted(set(resume.skills) & set(job_skills))
    missing_skills = sorted(set(job_skills) - set(resume.skills))
    keyword_overlap = sorted(set(resume.keywords) & set(job_keywords))

    skill_score = len(matched_skills) / max(1, len(set(job_skills)))
    keyword_score = len(keyword_overlap) / max(1, len(set(job_keywords)))
    metrics_score = min(resume.metrics * 8, 100) / 100
    structure_score = min(resume.bullets * 6, 100) / 100
    experience_score = 0.6 if resume.years is None else min(resume.years / 8.0, 1.0)

    total = (
        skill_score * 46
        + keyword_score * 22
        + metrics_score * 14
        + structure_score * 8
        + experience_score * 10
    )
    score = round(min(max(total, 0), 100), 1)

    verdict = "Prime Shortlist" if score >= 85 else "Strong Match" if score >= 72 else "Potential Fit" if score >= 58 else "Needs Tailoring"
    confidence = round(min(98.0, 45 + len(matched_skills) * 5 + len(keyword_overlap) * 2.5), 1)

    strengths = [f"Matched {len(matched_skills)} important skills", "Clearer structure" if resume.bullets >= 4 else "Could use more bullet structure"]
    if resume.metrics >= 3:
        strengths.append("Includes measurable impact")
    if resume.years is not None:
        strengths.append(f"Mentions about {resume.years:g} years of experience")

    gaps = []
    if missing_skills:
        gaps.append(f"Missing {min(3, len(missing_skills))} target keywords")
    if resume.metrics < 3:
        gaps.append("Add numbers and outcomes")
    if resume.bullets < 4:
        gaps.append("Use more bullet points for ATS readability")

    suggestions = []
    if missing_skills:
        suggestions.append(f"Emphasize: {', '.join(missing_skills[:5])}.")
    if resume.metrics < 4:
        suggestions.append("Rewrite bullets with measurable results.")
    suggestions.append("Add a crisp summary aligned to the role title.")

    section_scores = {
        "structure": round(min(resume.bullets * 12, 100), 1),
        "metrics": round(min(resume.metrics * 15, 100), 1),
        "skill": round(min(len(matched_skills) * 20, 100), 1),
        "experience": round(min(experience_score * 100, 100), 1),
    }

    signal_breakdown = {
        "skill_score": round(skill_score * 100, 1),
        "keyword_score": round(keyword_score * 100, 1),
        "metrics_score": round(metrics_score * 100, 1),
        "structure_score": round(structure_score * 100, 1),
        "experience_score": round(experience_score * 100, 1),
    }

    summary = f"{verdict} for {job_title or 'this role'}. The resume matched {len(matched_skills)} role skills and {len(keyword_overlap)} job keywords."

    return ScreeningResponse(
        candidate_name=candidate_name.strip() if candidate_name else "Anonymous Candidate",
        job_title=job_title.strip() if job_title else "General Screening",
        file_name=file_name,
        score=score,
        verdict=verdict,
        confidence=confidence,
        summary=summary,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        strengths=strengths,
        gaps=gaps,
        suggestions=suggestions,
        section_scores=section_scores,
        signal_breakdown=signal_breakdown,
        resume_excerpt=resume.text[:700],
        job_keywords=job_keywords[:16],
    )
