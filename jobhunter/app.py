"""Small dependency-free HTTP application for the local MVP."""

from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from jobhunter import __version__
from jobhunter.matching import score_job
from jobhunter.sources.remoteok import fetch_jobs
from jobhunter.storage import get_profile, initialize, list_jobs, save_profile, set_job_status, upsert_jobs


STATIC_DIR = Path(__file__).parent / "static"
MAX_BODY = 1_000_000

# Rate limiting configuration
MAX_WORKERS = int(os.environ.get("AI_JOB_HUNTER_MAX_WORKERS", "10"))
REQUEST_TIMEOUT = float(os.environ.get("AI_JOB_HUNTER_REQUEST_TIMEOUT", "30.0"))
RATE_LIMIT_WINDOW = 60.0  # seconds
RATE_LIMIT_MAX_REQUESTS = int(os.environ.get("AI_JOB_HUNTER_RATE_LIMIT", "100"))


class RateLimiter:
    """Simple in-memory rate limiter per IP."""

    def __init__(self, max_requests: int, window: float) -> None:
        self.max_requests = max_requests
        self.window = window
        self._requests: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, client_ip: str) -> bool:
        now = time.time()
        with self._lock:
            # Clean old entries
            cutoff = now - self.window
            if client_ip in self._requests:
                self._requests[client_ip] = [t for t in self._requests[client_ip] if t > cutoff]
            else:
                self._requests[client_ip] = []

            if len(self._requests[client_ip]) >= self.max_requests:
                return False

            self._requests[client_ip].append(now)
            return True


class BoundedThreadingHTTPServer(HTTPServer):
    """HTTPServer with a bounded thread pool."""

    def __init__(self, server_address, RequestHandlerClass, max_workers: int = MAX_WORKERS):
        super().__init__(server_address, RequestHandlerClass)
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="AIJobHunter")
        self.rate_limiter = RateLimiter(RATE_LIMIT_MAX_REQUESTS, RATE_LIMIT_WINDOW)

    def process_request(self, request, client_address):
        self.executor.submit(self._process_request_with_timeout, request, client_address)

    def _process_request_with_timeout(self, request, client_address):
        try:
            request.settimeout(REQUEST_TIMEOUT)
            self.finish_request(request, client_address)
        except Exception:
            self.handle_error(request, client_address)
        finally:
            self.shutdown_request(request)

    def server_close(self):
        self.executor.shutdown(wait=True)
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server_version = f"AIJobHunter/{__version__}"

    def do_GET(self) -> None:  # noqa: N802
        if not self._check_rate_limit():
            return
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._file("index.html", "text/html; charset=utf-8")
        elif parsed.path in {"/style.css", "/app.js"}:
            name = parsed.path.removeprefix("/")
            content_type = "text/css; charset=utf-8" if name.endswith(".css") else "text/javascript; charset=utf-8"
            self._file(name, content_type)
        elif parsed.path == "/api/health":
            self._json({"status": "ok", "version": __version__})
        elif parsed.path == "/api/profile":
            self._json(get_profile())
        elif parsed.path == "/api/jobs":
            query = parse_qs(parsed.query)
            profile = get_profile()
            jobs = list_jobs(query.get("status", [None])[0])
            for job in jobs:
                job.update(score_job(job, profile))
            jobs = [job for job in jobs if not job["blocked"]]
            jobs.sort(key=lambda job: (job["status"] == "new", job["score"]), reverse=True)
            self._json({"jobs": jobs})
        else:
            self._json({"error": "Not found"}, 404)

    def do_PUT(self) -> None:  # noqa: N802
        if not self._check_rate_limit():
            return
        if urlparse(self.path).path != "/api/profile":
            self._json({"error": "Not found"}, 404)
            return
        try:
            profile = save_profile(self._body())
            self._json(profile)
        except (ValueError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, 400)

    def do_POST(self) -> None:  # noqa: N802
        if not self._check_rate_limit():
            return
        path = urlparse(self.path).path
        if path == "/api/jobs/refresh":
            try:
                jobs = fetch_jobs()
                self._json({"imported": upsert_jobs(jobs)})
            except RuntimeError as exc:
                self._json({"error": str(exc)}, 502)
        elif path.startswith("/api/jobs/") and path.endswith("/status"):
            job_id = unquote(path.removeprefix("/api/jobs/").removesuffix("/status"))
            try:
                body = self._body()
                if not set_job_status(job_id, str(body.get("status", ""))):
                    self._json({"error": "Job not found"}, 404)
                else:
                    self._json({"ok": True})
            except (ValueError, json.JSONDecodeError) as exc:
                self._json({"error": str(exc)}, 400)
        else:
            self._json({"error": "Not found"}, 404)

    def _check_rate_limit(self) -> bool:
        client_ip = self.client_address[0]
        server: BoundedThreadingHTTPServer = self.server  # type: ignore
        if not server.rate_limiter.allow(client_ip):
            self._json({"error": "Rate limit exceeded"}, 429)
            return False
        return True

    def _body(self) -> dict:
        size = int(self.headers.get("Content-Length", "0"))
        if size <= 0 or size > MAX_BODY:
            raise ValueError("Request body is missing or too large")
        value = json.loads(self.rfile.read(size))
        if not isinstance(value, dict):
            raise ValueError("JSON body must be an object")
        return value

    def _json(self, value: dict, status: int = 200) -> None:
        payload = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def _file(self, name: str, content_type: str) -> None:
        payload = (STATIC_DIR / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: object) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")


def main() -> None:
    initialize()
    host = os.environ.get("AI_JOB_HUNTER_HOST", "127.0.0.1")
    port = int(os.environ.get("AI_JOB_HUNTER_PORT", "8000"))
    server = BoundedThreadingHTTPServer((host, port), Handler)
    print(f"AI Job Hunter running at http://{host}:{port} (database: {os.environ.get('AI_JOB_HUNTER_DB', '~/.ai-job-hunter/jobs.sqlite3')})")
    print(f"  Workers: {MAX_WORKERS}, Rate limit: {RATE_LIMIT_MAX_REQUESTS}/min, Timeout: {REQUEST_TIMEOUT}s")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping AI Job Hunter")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
