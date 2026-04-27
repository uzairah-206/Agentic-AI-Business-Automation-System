"""
backend/app/tools/external_api.py

LangChain tool: Make HTTP GET/POST requests to external APIs.
Includes retry logic, timeout handling, and response parsing.
"""

from __future__ import annotations

import json
import time
from typing import Any

import httpx
from langchain.tools import tool

from backend.app.core.logging import get_logger

logger = get_logger(__name__)

ALLOWED_SCHEMES = ("http", "https")
DEFAULT_TIMEOUT = 15.0  # seconds
MAX_RETRIES = 3
BACKOFF_BASE = 0.5


def _run_external_api(input_json: str) -> str:
    """
    Make an HTTP request to an external API.

    Input JSON fields:
        url (str): target URL (must start with http/https)
        method (str, optional): HTTP method (default 'GET')
        headers (dict, optional): extra request headers
        params (dict, optional): query parameters
        body (dict, optional): JSON body for POST/PUT
        timeout (float, optional): seconds (default 15)

    Returns:
        JSON string with status_code, headers subset, and response body.
    """
    try:
        params: dict[str, Any] = json.loads(input_json)
    except json.JSONDecodeError as exc:
        return json.dumps({"error": f"Invalid JSON: {exc}"})

    url: str = params.get("url", "")
    method: str = params.get("method", "GET").upper()
    headers: dict[str, str] = params.get("headers", {})
    query_params: dict[str, str] = params.get("params", {})
    body: dict[str, Any] | None = params.get("body")
    timeout: float = float(params.get("timeout", DEFAULT_TIMEOUT))

    if not url:
        return json.dumps({"error": "url is required"})

    if not any(url.startswith(s) for s in ALLOWED_SCHEMES):
        return json.dumps({"error": "URL must use http or https scheme"})

    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        return json.dumps({"error": f"Unsupported HTTP method: {method}"})

    # Add a default user-agent
    headers.setdefault("User-Agent", "AgenticAI/1.0")
    headers.setdefault("Accept", "application/json")

    last_exc: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            start = time.monotonic()
            with httpx.Client(timeout=timeout) as client:
                response = client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=query_params or None,
                    json=body,
                )
            latency_ms = round((time.monotonic() - start) * 1000, 2)

            # Try to parse JSON body; fall back to text
            try:
                resp_body = response.json()
            except Exception:
                resp_body = response.text[:2000]  # cap large text responses

            logger.info(
                "tool.external_api",
                url=url,
                method=method,
                status=response.status_code,
                latency_ms=latency_ms,
            )

            return json.dumps({
                "status_code": response.status_code,
                "url": str(response.url),
                "latency_ms": latency_ms,
                "response": resp_body,
            })

        except httpx.TimeoutException as exc:
            last_exc = exc
            logger.warning(
                "tool.external_api_timeout",
                url=url,
                attempt=attempt,
            )
        except httpx.RequestError as exc:
            last_exc = exc
            logger.warning(
                "tool.external_api_error",
                url=url,
                attempt=attempt,
                error=str(exc),
            )

        if attempt < MAX_RETRIES:
            time.sleep(BACKOFF_BASE * (2 ** (attempt - 1)))

    return json.dumps({"error": f"Request failed after {MAX_RETRIES} attempts: {last_exc}"})


@tool
def external_api_tool(input_json: str) -> str:
    """
    Make an HTTP request to an external REST API.

    Input: JSON string with keys:
      - url (str): target URL
      - method (str, optional): GET | POST | PUT | DELETE (default GET)
      - headers (dict, optional): additional headers
      - params (dict, optional): query string parameters
      - body (dict, optional): JSON request body for POST/PUT
      - timeout (float, optional): seconds before timeout (default 15)

    Output: JSON with status_code and response body.
    """
    return _run_external_api(input_json)
