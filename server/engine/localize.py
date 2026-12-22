"""Deterministic P1 first-error localization with optional model fallback.

The local baseline stops at an align failure; otherwise it scans student steps
by ascending ``seq`` and selects the first ``partial`` mapping.  Error types
use the priority 审题 → 概念 → 计算 → 方法: a missing reference condition word,
a differing theorem/formula word set used by the student, mapping ratio
>= 0.55, then method.  Evidence quotes at most 80 student characters and never
copies the reference expression; confidence is
``round(0.5 + 0.5 * (1 - ratio), 3)``.  The baseline never reads gold and
never branches on ``case_id``.  A model response with ``k=null`` is accepted
only when ``error_type`` is also null, evidence is a non-empty string of at
most 500 characters, and confidence is a number in ``[0, 1]``.
"""

from __future__ import annotations

import secrets
from typing import Any

from server import gateway
from server.engine.split import normalize_text
from server.schemas import Align, FirstError, Step, now_iso


# P1 classification vocabulary: 15 condition/range words + 15 theorem/method words = 30.
CONDITION_WORDS = (
    "趋于",
    "→",
    "范围",
    "条件",
    "定义域",
    "存在",
    "连续",
    "可导",
    "可积",
    "非零",
    "最大",
    "最小",
    "单侧",
    "邻域",
    "收敛",
)
CONCEPT_WORDS = (
    "洛必达",
    "等价无穷小",
    "泰勒",
    "夹逼",
    "分部积分",
    "换元",
    "拉格朗日",
    "罗尔",
    "柯西",
    "中值",
    "比值判别",
    "根值判别",
    "链式",
    "法则",
    "级数展开",
)


def _new_first_error_id() -> str:
    return f"ferr_{secrets.token_hex(4)}"


def _classify_error(
    student_content: str, reference_content: str, ratio: float
) -> tuple[str, str]:
    student = normalize_text(student_content)
    reference = normalize_text(reference_content)
    if any(word in reference and word not in student for word in CONDITION_WORDS):
        return "审题", "缺少条件或范围"
    student_concepts = {word for word in CONCEPT_WORDS if word in student}
    reference_concepts = {word for word in CONCEPT_WORDS if word in reference}
    if student_concepts and student_concepts != reference_concepts:
        return "概念", "依据用错或适用条件不符"
    if ratio >= 0.55:
        return "计算", "运算不一致"
    return "方法", "方法选择不适用"


def _localize_local(
    align: Align,
    student_steps: list[Step],
    reference_steps: list[Step],
    case_id: str,
) -> tuple[str, FirstError | None]:
    if align.status == "failed":
        return "manual_review", None

    students_by_id = {step.step_id: step for step in student_steps}
    references_by_id = {step.step_id: step for step in reference_steps}
    partial_mappings = [
        mapping for mapping in align.mappings if mapping.relation == "partial"
    ]
    if not partial_mappings:
        return "no_error", None

    selected = min(
        partial_mappings,
        key=lambda item: students_by_id[item.student_step_id].seq,
    )
    student_step = students_by_id[selected.student_step_id]
    reference_step = references_by_id[selected.reference_step_ids[0]]
    ratio = selected.confidence
    error_type, phrase = _classify_error(
        student_step.content, reference_step.content, ratio
    )
    preview = student_step.content.strip()[:80]
    evidence = (
        f"第 {student_step.seq} 步与参考解不一致：你写的是「{preview}」；"
        f"该步{phrase}。"
    )[:500]
    first_error = FirstError(
        first_error_id=_new_first_error_id(),
        attempt_id=align.attempt_id,
        case_id=case_id,
        k=student_step.seq,
        step_id=student_step.step_id,
        error_type=error_type,
        evidence=evidence,
        confidence=round(max(0.0, min(1.0, 0.5 + 0.5 * (1.0 - ratio))), 3),
        fallback="none",
        source="auto",
        created_at=now_iso(),
    )
    return "auto", first_error


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _localize_from_model(
    raw: dict[str, Any] | None,
    align: Align,
    student_steps: list[Step],
    case_id: str,
) -> tuple[str, FirstError | None] | None:
    """Validate and map one strict model localize response.

    For ``k=null``, return ``("no_error", None)`` only when ``error_type`` is
    null and evidence/confidence still satisfy their value constraints.
    """

    if not isinstance(raw, dict) or set(raw) != {
        "k",
        "error_type",
        "evidence",
        "confidence",
    }:
        return None
    k = raw.get("k")
    error_type = raw.get("error_type")
    evidence = raw.get("evidence")
    confidence = raw.get("confidence")
    if k is None:
        if (
            error_type is None
            and isinstance(evidence, str)
            and 1 <= len(evidence) <= 500
            and _is_number(confidence)
            and 0.0 <= float(confidence) <= 1.0
        ):
            return "no_error", None
        return None
    if (
        error_type not in {"概念", "计算", "审题", "方法"}
        or not isinstance(evidence, str)
        or not 1 <= len(evidence) <= 500
        or not _is_number(confidence)
        or not 0.0 <= float(confidence) <= 1.0
    ):
        return None
    if not isinstance(k, int) or isinstance(k, bool):
        return None
    matching = [step for step in student_steps if step.seq == k]
    if len(matching) != 1:
        return None
    step = matching[0]
    return "auto", FirstError(
        first_error_id=_new_first_error_id(),
        attempt_id=align.attempt_id,
        case_id=case_id,
        k=step.seq,
        step_id=step.step_id,
        error_type=error_type,
        evidence=evidence,
        confidence=float(confidence),
        fallback="none",
        source="auto",
        created_at=now_iso(),
    )


def localize_steps(
    align: Align,
    student_steps: list[Step],
    reference_steps: list[Step],
    case_id: str,
    *,
    force_local: bool = False,
    trace: dict[str, str] | None = None,
) -> tuple[str, FirstError | None]:
    """Locate the first partial mapping, falling back to local rules on failure."""

    if align.status == "failed":
        if trace is not None:
            trace["localize"] = "skipped_align_failed"
        return "manual_review", None
    if not force_local and gateway.model_enabled():
        student_payload = [
            {"seq": step.seq, "content": step.content}
            for step in sorted(student_steps, key=lambda item: item.seq)
        ]
        reference_payload = [
            {"seq": step.seq, "content": step.content}
            for step in sorted(reference_steps, key=lambda item: item.seq)
        ]
        model_result = _localize_from_model(
            gateway.localize(student_payload, reference_payload),
            align,
            student_steps,
            case_id,
        )
        if model_result is not None:
            if trace is not None:
                trace["localize"] = "model"
            return model_result
        if trace is not None:
            trace["localize"] = "fallback_local"
    elif trace is not None:
        trace["localize"] = "local"
    return _localize_local(align, student_steps, reference_steps, case_id)
