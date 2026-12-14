"""SQLite persistence for a single local candidate profile and job pipeline."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any


def database_path() -> Path:
    configured = os.environ.get("AI_JOB_HUNTER_DB")
    return Path(configured).expanduser() if configured else Path.home() / ".ai-job-hunter" / "jobs.sqlite3"


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")
    return db


def initialize() -> None:
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                target_roles TEXT NOT NULL DEFAULT '[]',
                keywords TEXT NOT NULL DEFAULT '[]',
                must_have TEXT NOT NULL DEFAULT '[]',
                excluded TEXT NOT NULL DEFAULT '[]',
                locations TEXT NOT NULL DEFAULT '[]',
                min_salary INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            INSERT OR IGNORE INTO profile (id) VALUES (1);
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                salary_min INTEGER,
                salary_max INTEGER,
                url TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '[]',
                posted_at TEXT,
                status TEXT NOT NULL DEFAULT 'new'
                    CHECK (status IN ('new', 'saved', 'applied', 'dismissed')),
                fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS jobs_status_idx ON jobs(status);
            """
        )


def _decode_list(value: str) -> list[str]:
    try:
        result = json.loads(value)
        return [str(item) for item in result if str(item).strip()] if isinstance(result, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


def get_profile() -> dict[str, Any]:
    with connect() as db:
        row = db.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    return {
        "target_roles": _decode_list(row["target_roles"]),
        "keywords": _decode_list(row["keywords"]),
        "must_have": _decode_list(row["must_have"]),
        "excluded": _decode_list(row["excluded"]),
        "locations": _decode_list(row["locations"]),
        "min_salary": row["min_salary"],
    }


def save_profile(profile: dict[str, Any]) -> dict[str, Any]:
    list_fields = ("target_roles", "keywords", "must_have", "excluded", "locations")
    cleaned: dict[str, Any] = {}
    for field in list_fields:
        value = profile.get(field, [])
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise ValueError(f"{field} must be a list of strings")
        cleaned[field] = list(dict.fromkeys(item.strip() for item in value if item.strip()))
    try:
        min_salary = max(0, int(profile.get("min_salary", 0)))
    except (TypeError, ValueError) as exc:
        raise ValueError("min_salary must be a non-negative integer") from exc
    if min_salary > 10_000_000:
        raise ValueError("min_salary is out of range")
    with connect() as db:
        db.execute(
            """UPDATE profile SET target_roles=?, keywords=?, must_have=?, excluded=?,
               locations=?, min_salary=?, updated_at=CURRENT_TIMESTAMP WHERE id=1""",
            (*[json.dumps(cleaned[field], ensure_ascii=False) for field in list_fields], min_salary),
        )
    return get_profile()


def upsert_jobs(jobs: list[dict[str, Any]]) -> int:
    with connect() as db:
        db.executemany(
            """INSERT INTO jobs (id, source, title, company, location, description,
               salary_min, salary_max, url, tags, posted_at)
               VALUES (:id, :source, :title, :company, :location, :description,
               :salary_min, :salary_max, :url, :tags, :posted_at)
               ON CONFLICT(id) DO UPDATE SET source=excluded.source, title=excluded.title,
               company=excluded.company, location=excluded.location, description=excluded.description,
               salary_min=excluded.salary_min, salary_max=excluded.salary_max,
               url=excluded.url, tags=excluded.tags, posted_at=excluded.posted_at,
               fetched_at=CURRENT_TIMESTAMP""",
            jobs,
        )
    return len(jobs)


def list_jobs(status: str | None = None) -> list[dict[str, Any]]:
    with connect() as db:
        if status in {"new", "saved", "applied", "dismissed"}:
            rows = db.execute("SELECT * FROM jobs WHERE status=? ORDER BY posted_at DESC, fetched_at DESC", (status,)).fetchall()
        else:
            rows = db.execute("SELECT * FROM jobs WHERE status != 'dismissed' ORDER BY posted_at DESC, fetched_at DESC").fetchall()
    jobs = []
    for row in rows:
        job = dict(row)
        job["tags"] = _decode_list(job["tags"])
        jobs.append(job)
    return jobs


def set_job_status(job_id: str, status: str) -> bool:
    if status not in {"new", "saved", "applied", "dismissed"}:
        raise ValueError("status must be new, saved, applied, or dismissed")
    with connect() as db:
        cursor = db.execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))
    return cursor.rowcount > 0
