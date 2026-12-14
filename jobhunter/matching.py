"""Deterministic, explainable job-to-profile scoring."""

from __future__ import annotations

import re
from typing import Any


def _normal(value: str) -> str:
    return re.sub(r"[^a-z0-9+#.]+", " ", value.casefold()).strip()


def _contains(haystack: str, needle: str) -> bool:
    normalized_needle = _normal(needle)
    return bool(normalized_needle) and f" {normalized_needle} " in f" {_normal(haystack)} "


def score_job(job: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    text = " ".join((job.get("title", ""), job.get("company", ""), job.get("location", ""), job.get("description", ""), " ".join(job.get("tags", []))))
    title = job.get("title", "")
    reasons: list[dict[str, Any]] = []
    excluded = [term for term in profile["excluded"] if _contains(text, term)]
    if excluded:
        return {"score": 0, "blocked": True, "reasons": [{"label": f"Excluded term: {term}", "impact": "blocked"} for term in excluded]}

    roles = profile["target_roles"]
    role_hits = [role for role in roles if _contains(title, role)]
    role_score = (25 if role_hits else (8 if not roles else 0))
    reasons.append({"label": f"Role title match: {', '.join(role_hits)}" if role_hits else "No target role title match", "impact": role_score})

    keywords = profile["keywords"]
    keyword_hits = [term for term in keywords if _contains(text, term)]
    keyword_score = round(35 * len(keyword_hits) / len(keywords)) if keywords else 20
    reasons.append({"label": f"Skills/keywords: {len(keyword_hits)} of {len(keywords)} matched" if keywords else "No keywords configured", "impact": keyword_score})

    required = profile["must_have"]
    required_hits = [term for term in required if _contains(text, term)]
    required_score = round(20 * len(required_hits) / len(required)) if required else 20
    reasons.append({"label": f"Must-have terms: {len(required_hits)} of {len(required)} found" if required else "No must-have terms configured", "impact": required_score})

    locations = profile["locations"]
    location_text = " ".join((job.get("location", ""), job.get("description", "")))
    location_hits = [location for location in locations if _contains(location_text, location)]
    remote_match = _contains(location_text, "remote") or _contains(location_text, "worldwide")
    location_score = 15 if not locations or location_hits or remote_match else 0
    reasons.append({"label": "Location preference matched" if location_score else "Location preference not found", "impact": location_score})

    min_salary = profile["min_salary"]
    salary_min = job.get("salary_min") or 0
    salary_max = job.get("salary_max") or 0
    if min_salary == 0:
        salary_score = 5
        salary_label = "No salary floor configured"
    elif salary_max and salary_max < min_salary:
        salary_score = 0
        salary_label = "Listed salary is below your minimum"
    elif salary_min >= min_salary:
        salary_score = 5
        salary_label = "Listed salary meets your minimum"
    elif salary_max >= min_salary:
        salary_score = 3
        salary_label = "Salary range overlaps your minimum"
    else:
        salary_score = 1
        salary_label = "Salary not listed; cannot verify your minimum"
    reasons.append({"label": salary_label, "impact": salary_score})
    return {"score": min(100, sum(reason["impact"] for reason in reasons)), "blocked": False, "reasons": reasons}
