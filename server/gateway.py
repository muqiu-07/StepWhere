"""Model gateway for StepWhere.

The gateway is disabled unless ``DEEPSEEK_API_KEY`` is non-empty.  It sends
one system message (the full DS-owned prompt file) and one JSON user message,
uses a 20 second timeout, retries a failed request once, and returns ``None``
on every failure so callers can fall back locally.  Keys, authorization
headers, and raw provider responses are never logged or returned.
"""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"
TIMEOUT_SECONDS = 20
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def model_enabled() -> bool:
    return bool(os.environ.get("DEEPSEEK_API_KEY", "").strip())


def default_model() -> str:
    return DEFAULT_MODEL


def _extract_content(response_payload: Any) -> str | None:
    if not isinstance(response_payload, dict):
        return None
    choices = response_payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None
    first = choices[0]
    if not isinstance(first, dict):
        return None
    message = first.get("message")
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    return content if isinstance(content, str) else None


def _complete(prompt_name: str, user_payload: dict[str, Any]) -> dict[str, Any] | None:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key:
        return None

    prompt_path = PROMPTS_DIR / f"{prompt_name}.md"
    if not prompt_path.is_file():
        return None
    try:
        system_prompt = prompt_path.read_text(encoding="utf-8")
    except OSError:
        return None
    if not system_prompt:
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
                response_payload = json.loads(response.read().decode("utf-8"))
            content = _extract_content(response_payload)
            if content is None:
                continue
            decoded = json.loads(content.strip())
            if isinstance(decoded, dict):
                return decoded
        except Exception:
            continue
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
