"""Deterministic P1 text splitting.

Local baseline: ``norm(s)`` performs NFKC full-width to half-width conversion,
lowercases English, removes all whitespace, and strips trailing ``。；;.``.
Concrete splitting normalizes line endings, splits on ``\\n``, strips each
line, and drops empty lines; every remaining line becomes one student step.
No newline means one step.  This baseline is explainable, never reads gold,
never branches on ``case_id``, and raises ``ValueError`` for an empty result.
"""

from __future__ import annotations

import re
import secrets
import unicodedata

from server.schemas import Step, now_iso


def normalize_text(value: str) -> str:
    """Return the shared deterministic normalization used by local matching."""

    normalized = unicodedata.normalize("NFKC", value).lower()
    normalized = re.sub(r"\s+", "", normalized)
    return normalized.rstrip("。；;.")


def split_steps(raw_input: str, case_id: str, attempt_id: str) -> list[Step]:
    """Split manual text into ordered student steps using the P1 baseline."""

    unified = raw_input.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in unified.split("\n")]
    lines = [line for line in lines if line]
    if not lines:
        raise ValueError("步骤内容不能为空")
    if any(len(line) > 2000 for line in lines):
        raise ValueError("单个步骤不能超过 2000 个字符")

    created_at = now_iso()
    return [
        Step(
            step_id=f"step_{secrets.token_hex(6)}",
            case_id=case_id,
            attempt_id=attempt_id,
            owner_type="student",
            seq=index,
            content=line,
            latex=None,
            source="split",
            ocr_confidence=None,
            status="active",
            created_at=created_at,
        )
        for index, line in enumerate(lines, start=1)
    ]
