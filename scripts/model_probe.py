#!/usr/bin/env python3
"""Sanitized smoke probe for the four production model gateway calls."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from server import gateway  # noqa: E402


SAMPLE_REFERENCE = [
    {"seq": 1, "content": "移项得 2x = 6"},
    {"seq": 2, "content": "两边除以 2，得 x = 3"},
]
SAMPLE_STUDENT = [
    {"seq": 1, "content": "移项得 2x = 6"},
    {"seq": 2, "content": "两边除以 2，得 x = 2"},
]
EXPECTED_KEYS = {
    "align": {"mappings", "confidence"},
    "localize": {"k", "error_type", "evidence", "confidence"},
    "hint": {"hint_text"},
    "verify": {"result", "reason"},
}


def _run_one(
    prompt_name: str,
    call: Any,
) -> bool:
    started = time.perf_counter()
    response = call()
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    keys_ok = isinstance(response, dict) and set(response) == EXPECTED_KEYS[prompt_name]
    stat = gateway.stats_snapshot().get(prompt_name, {})
    print(
        json.dumps(
            {
                "prompt": prompt_name,
                "success": isinstance(response, dict),
                "keys_ok": keys_ok,
                "elapsed_ms": elapsed_ms,
                "failure_counts": stat.get("failures", {}),
            },
            ensure_ascii=False,
        )
    )
    return isinstance(response, dict) and keys_ok


def main() -> int:
    if not os.environ.get("DEEPSEEK_API_KEY", "").strip():
        print("DEEPSEEK_API_KEY is required", file=sys.stderr)
        return 2

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    gateway.reset_stats()
    results = [
        _run_one(
            "align",
            lambda: gateway.align(SAMPLE_STUDENT, SAMPLE_REFERENCE),
        ),
        _run_one(
            "localize",
            lambda: gateway.localize(SAMPLE_STUDENT, SAMPLE_REFERENCE),
        ),
        _run_one(
            "hint",
            lambda: gateway.hint(
                2,
                "计算",
                "第 2 步两边除以 2 后商写错。",
                SAMPLE_STUDENT[1]["content"],
            ),
        ),
        _run_one(
            "verify",
            lambda: gateway.verify(SAMPLE_REFERENCE, SAMPLE_STUDENT),
        ),
    ]
    print(
        json.dumps(
            {"stats": gateway.stats_snapshot()},
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
