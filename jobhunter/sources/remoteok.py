"""Adapter for the public RemoteOK job feed."""

from __future__ import annotations

import hashlib
import json
import logging
import os
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

FEED_URL = "https://remoteok.com/api"
MAX_DESCRIPTION_LENGTH = int(os.environ.get("AI_JOB_HUNTER_MAX_DESCRIPTION_LENGTH", "50000"))


def fetch_jobs(limit: int = 100) -> list[dict]:
    request = Request(FEED_URL, headers={"User-Agent": "AIJobHunter/0.1 (open-source job discovery tool)", "Accept": "application/json"})
    try:
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"RemoteOK feed could not be loaded: {exc}") from exc
    if not isinstance(payload, list):
        raise RuntimeError("RemoteOK returned an unexpected response")
    records = []
    for item in payload:
        if not isinstance(item, dict) or not item.get("position") or not item.get("url"):
            continue
        url = str(item["url"])
        parsed_url = urlparse(url)
        # Use hostname instead of netloc to prevent URL confusion attacks
        # (e.g., https://evil.com@remoteok.com/job would have netloc="evil.com@remoteok.com")
        if parsed_url.scheme != "https" or not parsed_url.hostname:
            logger.debug("Skipping job with invalid URL: %s", url)
            continue
        remote_id = str(item.get("id") or hashlib.sha256(url.encode()).hexdigest()[:20])
        salary_min = _salary(item.get("salary_min"))
        salary_max = _salary(item.get("salary_max"))
        description = str(item.get("description", ""))
        if len(description) > MAX_DESCRIPTION_LENGTH:
            logger.warning("Truncating job description from %d to %d characters", len(description), MAX_DESCRIPTION_LENGTH)
            description = description[:MAX_DESCRIPTION_LENGTH]
        records.append({
            "id": f"remoteok:{remote_id}",
            "source": "RemoteOK",
            "title": str(item.get("position", ""))[:300],
            "company": str(item.get("company", ""))[:300],
            "location": str(item.get("location", ""))[:300],
            "description": description,
            "salary_min": salary_min,
            "salary_max": salary_max,
            "url": url[:2000],
            "tags": json.dumps([str(tag) for tag in item.get("tags", []) if isinstance(tag, str)][:50]),
            "posted_at": str(item.get("date", ""))[:50] or None,
        })
        if len(records) >= limit:
            break
    return records


def _salary(value: object) -> int | None:
    try:
        parsed = int(float(value))
        return parsed if 0 <= parsed <= 10_000_000 else None
    except (TypeError, ValueError):
        return None
