
"""Job Feed website and JSON API."""
import json
import os
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from jobfeed.feed import load, search

ROOT = Path(__file__).resolve().parent


def respond(start_response, status, body, content_type):
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
    ]
    start_response(status, headers)
    return [body]


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")

    if method != "GET":
        return respond(
            start_response,
            "405 Method Not Allowed",
            b"Method not allowed",
            "text/plain; charset=utf-8",
        )

    # Serve the frontend.
    if path in ("/", "/index.html"):
        file_path = ROOT / "index.html"
        content_type = "text/html; charset=utf-8"

    # Serve the original job data file.
    elif path == "/data/jobs.json":
        file_path = ROOT / "data" / "jobs.json"
        content_type = "application/json; charset=utf-8"

    # Job search API.
    elif path == "/jobs":
        params = parse_qs(
            environ.get("QUERY_STRING", ""),
            keep_blank_values=False,
        )

        city = params.get("city", [None])[0]
        query = params.get("q", [None])[0]

        fresher_param = params.get("fresher_only", ["true"])[0].casefold()
        fresher_only = fresher_param not in {"0", "false", "no"}

        try:
            results = search(
                load(ROOT / "data" / "jobs.json"),
                city=city,
                role_contains=query,
                fresher_only=fresher_only,
            )
            body = json.dumps(results, ensure_ascii=False).encode("utf-8")

            return respond(
                start_response,
                "200 OK",
                body,
                "application/json; charset=utf-8",
            )

        except (OSError, ValueError) as exc:
            body = json.dumps({"error": str(exc)}).encode("utf-8")
            return respond(
                start_response,
                "500 Internal Server Error",
                body,
                "application/json; charset=utf-8",
            )

    else:
        return respond(
            start_response,
            "404 Not Found",
            b"Not found",
            "text/plain; charset=utf-8",
        )

    try:
        body = file_path.read_bytes()
        return respond(start_response, "200 OK", body, content_type)
    except OSError:
        return respond(
            start_response,
            "404 Not Found",
            b"File not found",
            "text/plain; charset=utf-8",
        )


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))

    with make_server(host, port, application) as server:
        print(f"Job Feed running at http://localhost:{port}")
        server.serve_forever()
