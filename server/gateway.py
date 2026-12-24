"""Model gateway for StepWhere.

The gateway is disabled unless ``DEEPSEEK_API_KEY`` is non-empty.  It sends
one system message (the full DS-owned prompt file) and one JSON user message,
uses a 20 second timeout, retries a failed request once, and returns ``None``
on every terminal failure so callers can fall back locally.  Keys,
authorization headers, raw provider responses, and exception bodies are never
logged or returned.
"""

from __future__ import annotations

import json
import os
import re
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"
DEFAULT_MODEL_MODE = "auto"
TIMEOUT_SECONDS = 20
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
PROMPT_NAMES = ("align", "localize", "hint", "verify")
_FENCE_PATTERN = re.compile(
    r"^```(?:json(?=\s|[{[]))?\s*(.*?)\s*```$",
    re.IGNORECASE | re.DOTALL,
)

_STATS_LOCK = threading.Lock()
_STATS: dict[str, dict[str, Any]] = {}


def model_mode() -> str:
    """Return the configured model mode, falling back to ``auto``."""

    configured = os.environ.get("STEPWHERE_MODEL_MODE", "").strip().lower()
    return configured if configured in {"off", "auto", "on"} else DEFAULT_MODEL_MODE


def model_enabled() -> bool:
    """Return whether model calls are permitted in the current process.

    ``off`` returns before reading any API key. ``auto`` and ``on`` both still
    require a non-empty key, so ``on`` cannot bypass the existing key check.
    """

    if model_mode() == "off":
        return False
    return bool(os.environ.get("DEEPSEEK_API_KEY", "").strip())


def default_model() -> str:
    return DEFAULT_MODEL


def _new_prompt_stats() -> dict[str, Any]:
    return {"calls": 0, "ok": 0, "failures": {}}


def reset_stats() -> None:
    """Reset in-memory observability counters without exposing any request data."""

    with _STATS_LOCK:
        _STATS.clear()
        for prompt_name in PROMPT_NAMES:
            _STATS[prompt_name] = _new_prompt_stats()


def stats_snapshot() -> dict[str, dict[str, Any]]:
    """Return a detached, JSON-safe snapshot of sanitized gateway counters."""

    with _STATS_LOCK:
        snapshot: dict[str, dict[str, Any]] = {}
        for prompt_name, values in _STATS.items():
            snapshot[prompt_name] = {
                "calls": values["calls"],
                "ok": values["ok"],
                "failures": dict(sorted(values["failures"].items())),
            }
        return snapshot


def _record_call(prompt_name: str) -> None:
    with _STATS_LOCK:
        entry = _STATS.setdefault(prompt_name, _new_prompt_stats())
        entry["calls"] += 1


def _record_ok(prompt_name: str) -> None:
    with _STATS_LOCK:
        entry = _STATS.setdefault(prompt_name, _new_prompt_stats())
        entry["ok"] += 1


def _record_failure(prompt_name: str, category: str) -> None:
    with _STATS_LOCK:
        entry = _STATS.setdefault(prompt_name, _new_prompt_stats())
        failures = entry["failures"]
        failures[category] = failures.get(category, 0) + 1


reset_stats()


def _http_failure_category(status_code: int) -> str:
    if 400 <= status_code < 500:
        return f"http_4xx_{status_code}"
    if 500 <= status_code < 600:
        return "http_5xx"
    return f"http_{status_code}"


def _extract_content(response_payload: Any) -> tuple[str | None, str | None]:
    if not isinstance(response_payload, dict):
        return None, "bad_response_shape"
    choices = response_payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None, "bad_response_shape"
    first = choices[0]
    if not isinstance(first, dict):
        return None, "bad_response_shape"
    message = first.get("message")
    if not isinstance(message, dict):
        return None, "bad_response_shape"
    content = message.get("content")
    if not isinstance(content, str):
        return None, "bad_response_shape"
    return content, None


def _strip_json_fence(content: str) -> str:
    stripped = content.strip()
    match = _FENCE_PATTERN.fullmatch(stripped)
    return match.group(1).strip() if match else stripped


def _parse_model_content(content: str) -> tuple[dict[str, Any] | None, str | None]:
    candidate = _strip_json_fence(content)
    try:
        decoded = json.loads(candidate)
    except json.JSONDecodeError:
        return None, "non_json_content"
    if not isinstance(decoded, dict):
        return None, "not_dict"
    return decoded, None


def _complete(prompt_name: str, user_payload: dict[str, Any]) -> dict[str, Any] | None:
    if not model_enabled():
        return None
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        return None

    _record_call(prompt_name)
    prompt_path = PROMPTS_DIR / f"{prompt_name}.md"
    if not prompt_path.is_file():
        _record_failure(prompt_name, "prompt_missing")
        return None
    try:
        system_prompt = prompt_path.read_text(encoding="utf-8")
    except OSError:
        _record_failure(prompt_name, "prompt_unreadable")
        return None
    if not system_prompt:
        _record_failure(prompt_name, "prompt_empty")
        return None

    base_url = os.environ.get("DEEPSEEK_BASE_URL", "").strip() or DEFAULT_BASE_URL
    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    request_body = json.dumps(
        {
            "model": DEFAULT_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": json.dumps(user_payload, ensure_ascii=False),
                },
            ],
            "temperature": 0,
            "stream": False,
        },
        ensure_ascii=False,
    ).encode("utf-8")

    last_failure = "unknown_error"
    for _attempt in range(2):
        request = urllib.request.Request(
            endpoint,
            data=request_body,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                raw_body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            last_failure = _http_failure_category(exc.code)
            continue
        except (TimeoutError, socket.timeout, urllib.error.URLError):
            last_failure = "timeout_or_network"
            continue
        except UnicodeDecodeError:
            last_failure = "bad_response_shape"
            continue
        except Exception:
            last_failure = "unexpected_error"
            continue

        try:
            response_payload = json.loads(raw_body)
        except json.JSONDecodeError:
            last_failure = "bad_response_shape"
            continue

        content, extraction_failure = _extract_content(response_payload)
        if extraction_failure is not None:
            last_failure = extraction_failure
            continue
        decoded, parse_failure = _parse_model_content(content or "")
        if parse_failure is not None:
            last_failure = parse_failure
            continue
        if decoded is None:
            last_failure = "bad_response_shape"
            continue
        _record_ok(prompt_name)
        return decoded

    _record_failure(prompt_name, last_failure)
    return None


def align(
    student_steps: list[dict[str, Any]],
    reference_steps: list[dict[str, Any]],
) -> dict[str, Any] | None:
    return _complete(
        "align",
        {
            "student_steps": student_steps,
            "reference_steps": reference_steps,
        },
    )


def localize(
    student_steps: list[dict[str, Any]],
    reference_steps: list[dict[str, Any]],
) -> dict[str, Any] | None:
    return _complete(
        "localize",
        {
            "student_steps": student_steps,
            "reference_steps": reference_steps,
        },
    )


def hint(
    k: int,
    error_type: str,
    evidence: str,
    student_step_content: str,
) -> dict[str, Any] | None:
    return _complete(
        "hint",
        {
            "k": k,
            "error_type": error_type,
            "evidence": evidence,
            "student_step_content": student_step_content,
        },
    )


def verify(
    reference_steps: list[dict[str, Any]],
    student_steps: list[dict[str, Any]],
) -> dict[str, Any] | None:
    return _complete(
        "verify",
        {
            "reference_steps": reference_steps,
            "student_steps": student_steps,
        },
    )
