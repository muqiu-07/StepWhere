"""Step-scoped P1 hints with optional model fallback.

The deterministic baseline chooses one template by ``error_type``: 概念 checks
definition/theorem conditions, 计算 keeps earlier steps fixed and recomputes
this step, 审题 rereads stated conditions and the target, and 方法 checks
whether the chosen route or formula applies.  Every result has
``scope=step_only``, the same ``k`` and ``target_step_id`` as its FirstError,
and at most 300 characters.  It never includes the reference solution, the
correct result, or later-step content; the baseline never reads gold.
"""

from __future__ import annotations

import secrets
from typing import Any

from server import gateway
from server.schemas import FirstError, Hint, Step, now_iso


TEMPLATES = {
    "概念": (
        "第 {k} 步请核对定义或定理的适用条件，逐条确认这一步用了哪一条、前提是否满足。"
    ),
    "计算": (
        "先保持第 {k} 步之前不动，只重新核算这一步的代数、符号和代入。"
    ),
    "审题": (
        "请重读题干条件与所求，确认第 {k} 步用到的条件是否写全、写对。"
    ),
    "方法": (
        "检查第 {k} 步所选方法或公式是否适用于本题；若不适用，考虑更换解题路线。"
    ),
}


def _new_hint_id() -> str:
    return f"hint_{secrets.token_hex(4)}"


def _safe_model_hint(hint_text: Any, k: int) -> bool:
    if not isinstance(hint_text, str) or not hint_text or len(hint_text) > 300:
        return False
    forbidden = (
        "参考解",
        "正确答案",
        "正确结果",
        "下一步",
        "后续步骤",
        f"第 {k + 1} 步",
        f"第{k + 1}步",
    )
    return not any(token in hint_text for token in forbidden)


def build_hint(
    first_error: FirstError,
    student_step: Step,
    *,
    force_local: bool = False,
) -> Hint:
    """Build a hint bound to exactly one FirstError and student step."""

    hint_text: str | None = None
    source = "template"
    model_name: str | None = None
    prompt_version: str | None = None

    if not force_local and gateway.model_enabled():
        raw = gateway.hint(
            first_error.k,
            first_error.error_type,
            first_error.evidence,
            student_step.content,
        )
        if isinstance(raw, dict) and set(raw) == {"hint_text"}:
            candidate = raw.get("hint_text")
            if _safe_model_hint(candidate, first_error.k):
                hint_text = candidate
                source = "model"
                model_name = gateway.default_model()
                prompt_version = "hint-v1"

    if hint_text is None:
        hint_text = TEMPLATES[first_error.error_type].format(k=first_error.k)

    return Hint(
        hint_id=_new_hint_id(),
        attempt_id=first_error.attempt_id,
        case_id=first_error.case_id,
        first_error_id=first_error.first_error_id,
        k=first_error.k,
        target_step_id=first_error.step_id,
        hint_text=hint_text[:300],
        scope="step_only",
        source=source,
        model=model_name,
        prompt_version=prompt_version,
        created_at=now_iso(),
    )
