"""Deterministic, explainable job-to-profile scoring."""

from __future__ import annotations

import re
from typing import Any

# Scoring weights - configurable via environment or profile in future
WEIGHTS = {
    "role": 25,
    "role_no_target": 8,
    "keywords": 35,
    "keywords_none": 20,
    "must_have": 20,
    "must_have_none": 20,
    "location": 15,
    "salary_no_floor": 5,
    "salary_meets": 5,
    "salary_overlaps": 3,
    "salary_unknown": 1,
    "salary_below": 0,
}

# Regex for word boundaries - preserves +, #, . for tech terms like C++, C#, Node.js
_WORD_SPLIT_RE = re.compile(r"[^a-z0-9+#.]+")
_PHRASE_SPLIT_RE = re.compile(r"\s+")


def _normal(value: str) -> str:
    """Normalize text for matching: lowercase, replace non-alnum with spaces."""
    return _WORD_SPLIT_RE.sub(" ", value.casefold()).strip()


def _words(text: str) -> set[str]:
    """Extract normalized words from text."""
    return set(_normal(text).split())


def _contains_word(haystack: str, needle: str) -> bool:
    """Check if needle appears as a whole word in haystack."""
    normalized_needle = _normal(needle)
    if not normalized_needle:
        return False
    haystack_words = _words(haystack)
    return normalized_needle in haystack_words


def _contains_phrase(haystack: str, needle: str) -> bool:
    """Check if needle appears as a phrase (sequence of words) in haystack."""
    normalized_needle = _normal(needle)
    if not normalized_needle:
        return False
    normalized_haystack = _normal(haystack)
    return f" {normalized_needle} " in f" {normalized_haystack} "


def _match_term(haystack: str, needle: str) -> bool:
    """
    Match a term against haystack.
    - Single words: exact word boundary match
    - Multi-word phrases: phrase match
    """
    needle_words = _normal(needle).split()
    if len(needle_words) == 1:
        return _contains_word(haystack, needle)
    return _contains_phrase(haystack, needle)


def score_job(job: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    text = " ".join((
        job.get("title", ""),
        job.get("company", ""),
        job.get("location", ""),
        job.get("description", ""),
        " ".join(job.get("tags", []))
    ))
    title = job.get("title", "")
    reasons: list[dict[str, Any]] = []

    # Excluded terms - block if any match
    excluded = [term for term in profile["excluded"] if _match_term(text, term)]
    if excluded:
        return {
            "score": 0,
            "blocked": True,
            "reasons": [{"label": f"Excluded term: {term}", "impact": "blocked"} for term in excluded]
        }

    # Role matching - check title for target roles
    roles = profile["target_roles"]
    role_hits = [role for role in roles if _match_term(title, role)]
    if role_hits:
        role_score = WEIGHTS["role"]
        role_label = f"Role title match: {', '.join(role_hits)}"
    elif roles:
        role_score = 0
        role_label = "No target role title match"
    else:
        role_score = WEIGHTS["role_no_target"]
        role_label = "No target roles configured"
    reasons.append({"label": role_label, "impact": role_score})

    # Keywords matching
    keywords = profile["keywords"]
    keyword_hits = [term for term in keywords if _match_term(text, term)]
    if keywords:
        keyword_score = round(WEIGHTS["keywords"] * len(keyword_hits) / len(keywords))
        keyword_label = f"Skills/keywords: {len(keyword_hits)} of {len(keywords)} matched"
    else:
        keyword_score = WEIGHTS["keywords_none"]
        keyword_label = "No keywords configured"
    reasons.append({"label": keyword_label, "impact": keyword_score})

    # Must-have terms
    required = profile["must_have"]
    required_hits = [term for term in required if _match_term(text, term)]
    if required:
        required_score = round(WEIGHTS["must_have"] * len(required_hits) / len(required))
        required_label = f"Must-have terms: {len(required_hits)} of {len(required)} found"
    else:
        required_score = WEIGHTS["must_have_none"]
        required_label = "No must-have terms configured"
    reasons.append({"label": required_label, "impact": required_score})

    # Location matching
    locations = profile["locations"]
    location_text = " ".join((job.get("location", ""), job.get("description", "")))
    location_hits = [loc for loc in locations if _match_term(location_text, loc)]
    remote_match = _match_term(location_text, "remote") or _match_term(location_text, "worldwide")
    if not locations:
        location_score = WEIGHTS["location"]
        location_label = "No location preference configured"
    elif location_hits or remote_match:
        location_score = WEIGHTS["location"]
        location_label = "Location preference matched"
    else:
        location_score = 0
        location_label = "Location preference not found"
    reasons.append({"label": location_label, "impact": location_score})

    # Salary matching
    min_salary = profile["min_salary"]
    salary_min = job.get("salary_min") or 0
    salary_max = job.get("salary_max") or 0

    if min_salary == 0:
        salary_score = WEIGHTS["salary_no_floor"]
        salary_label = "No salary floor configured"
    elif salary_max and salary_max < min_salary:
        salary_score = WEIGHTS["salary_below"]
        salary_label = "Listed salary is below your minimum"
    elif salary_min >= min_salary:
        salary_score = WEIGHTS["salary_meets"]
        salary_label = "Listed salary meets your minimum"
    elif salary_max >= min_salary:
        salary_score = WEIGHTS["salary_overlaps"]
        salary_label = "Salary range overlaps your minimum"
    else:
        salary_score = WEIGHTS["salary_unknown"]
        salary_label = "Salary not listed; cannot verify your minimum"
    reasons.append({"label": salary_label, "impact": salary_score})

    total_score = min(100, sum(reason["impact"] for reason in reasons))
    return {"score": total_score, "blocked": False, "reasons": reasons}
