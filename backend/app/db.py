from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

DB_PATH = Path(__file__).resolve().parent / "data" / "resume_screener.db"


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS screenings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                candidate_name TEXT NOT NULL,
                job_title TEXT NOT NULL,
                file_name TEXT NOT NULL,
                score REAL NOT NULL,
                verdict TEXT NOT NULL,
                confidence REAL NOT NULL,
                summary TEXT NOT NULL,
                matched_skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                strengths TEXT NOT NULL,
                gaps TEXT NOT NULL,
                suggestions TEXT NOT NULL,
                section_scores TEXT NOT NULL,
                signal_breakdown TEXT NOT NULL,
                resume_excerpt TEXT NOT NULL,
                job_keywords TEXT NOT NULL
            )
            """
        )


def save_screening(
    *,
    screening_id: int | None = None,
    candidate_name: str,
    job_title: str,
    file_name: str,
    score: float,
    verdict: str,
    confidence: float,
    summary: str,
    matched_skills: List[str],
    missing_skills: List[str],
    strengths: List[str],
    gaps: List[str],
    suggestions: List[str],
    section_scores: Dict[str, float],
    signal_breakdown: Dict[str, Any],
    resume_excerpt: str,
    job_keywords: List[str],
) -> int:
    created_at = datetime.now().isoformat(timespec="seconds")
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO screenings (
                created_at, candidate_name, job_title, file_name, score, verdict, confidence,
                summary, matched_skills, missing_skills, strengths, gaps, suggestions,
                section_scores, signal_breakdown, resume_excerpt, job_keywords
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                candidate_name,
                job_title,
                file_name,
                score,
                verdict,
                confidence,
                summary,
                json.dumps(matched_skills),
                json.dumps(missing_skills),
                json.dumps(strengths),
                json.dumps(gaps),
                json.dumps(suggestions),
                json.dumps(section_scores),
                json.dumps(signal_breakdown),
                resume_excerpt,
                json.dumps(job_keywords),
            ),
        )
        return int(cursor.lastrowid)


def _row(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "candidate_name": row["candidate_name"],
        "job_title": row["job_title"],
        "file_name": row["file_name"],
        "score": row["score"],
        "verdict": row["verdict"],
        "confidence": row["confidence"],
        "summary": row["summary"],
        "matched_skills": json.loads(row["matched_skills"]),
        "missing_skills": json.loads(row["missing_skills"]),
        "strengths": json.loads(row["strengths"]),
        "gaps": json.loads(row["gaps"]),
        "suggestions": json.loads(row["suggestions"]),
        "section_scores": json.loads(row["section_scores"]),
        "signal_breakdown": json.loads(row["signal_breakdown"]),
        "resume_excerpt": row["resume_excerpt"],
        "job_keywords": json.loads(row["job_keywords"]),
    }


def list_screenings(limit: int = 10) -> List[Dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM screenings ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [_row(row) for row in rows]
