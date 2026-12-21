"""Rewrite verification with optional model fallback.

The deterministic baseline aligns the complete rewritten student chain to the
reference chain.  A failed align yields ``incomplete``; every mapping being
``match`` yields ``correct`` with reason “重写后的步骤链与参考解一致”; otherwise
the result is ``incorrect`` and the reason identifies the new first partial
position.  It never changes the parent attempt, never reads gold, and never
branches on ``case_id``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from server import gateway
from server.engine.align import align_steps
from server.schemas import Align, Step


@dataclass(frozen=True)
class VerifyOutcome:
    result: str
    reason: str
    align: Align | None = None


def _verify_local(
    student_steps: list[Step],
    reference_steps: list[Step],
    attempt_id: str,
    case_id: str,
) -> VerifyOutcome:
    align = align_steps(
        student_steps,
        reference_steps,
        attempt_id,
        case_id,
        force_local=True,
    )
    if align.status == "failed" or not align.mappings:
        return VerifyOutcome(
            result="incomplete",
            reason="无法完成重写后的对齐",
            align=align,
        )
    if all(mapping.relation == "match" for mapping in align.mappings):
        return VerifyOutcome(
            result="correct",
            reason="重写后的步骤链与参考解一致",
            align=align,
        )

    steps_by_id = {step.step_id: step for step in student_steps}
    partial = [
        mapping for mapping in align.mappings if mapping.relation == "partial"
    ]
    if not partial:
        return VerifyOutcome(
            result="incomplete",
            reason="无法确定重写后的首个不一致步骤",
            align=align,
        )
    first_mapping = min(
        partial, key=lambda item: steps_by_id[item.student_step_id].seq
    )
    k_value = steps_by_id[first_mapping.student_step_id].seq
    return VerifyOutcome(
        result="incorrect",
        reason=f"重写后的第 {k_value} 步仍与参考解不一致",
        align=align,
    )


def verify_rewrite(
    student_steps: list[Step],
    reference_steps: list[Step],
    attempt_id: str,
    case_id: str,
) -> VerifyOutcome:
    """Verify a child chain, falling back to deterministic alignment on failure."""

    if gateway.model_enabled():
        student_payload = [
            {"seq": step.seq, "content": step.content}
            for step in sorted(student_steps, key=lambda item: item.seq)
        ]
        reference_payload = [
            {"seq": step.seq, "content": step.content}
            for step in sorted(reference_steps, key=lambda item: item.seq)
        ]
        raw: Any = gateway.verify(reference_payload, student_payload)
        if (
            isinstance(raw, dict)
            and set(raw) == {"result", "reason"}
            and raw.get("result") in {"correct", "incorrect", "incomplete"}
            and isinstance(raw.get("reason"), str)
            and raw["reason"].strip()
        ):
            return VerifyOutcome(
                result=raw["result"],
                reason=raw["reason"].strip(),
            )
    return _verify_local(student_steps, reference_steps, attempt_id, case_id)
