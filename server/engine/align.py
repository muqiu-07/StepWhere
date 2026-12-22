"""Deterministic P1 alignment with optional model fallback.

Local baseline: compare students 1..min(m, r) with the same-numbered
reference step.  Equal normalized text is ``match`` with confidence 1.0;
otherwise it is ``partial`` with confidence equal to the rounded
``difflib.SequenceMatcher`` ratio.  Extra student steps map to the final
reference step as ``partial`` using the same ratio; extra reference steps are
unmatched.  ``strategy`` is ``exact`` only when every relation is ``match``;
overall confidence is the arithmetic mean of mapping confidences and
``status`` is confirmed at >= 0.5.  The baseline never reads gold and never
branches on ``case_id``.
"""

from __future__ import annotations

import difflib
import secrets
from typing import Any

from server import gateway
from server.engine.split import normalize_text
from server.schemas import Align, AlignMapping, Step, now_iso


def _ratio(student_text: str, reference_text: str) -> float:
    return round(
        difflib.SequenceMatcher(
            None, normalize_text(student_text), normalize_text(reference_text)
        ).ratio(),
        3,
    )


def _new_align_id() -> str:
    return f"align_{secrets.token_hex(4)}"


def _align_local(
    student_steps: list[Step],
    reference_steps: list[Step],
    attempt_id: str,
    case_id: str,
) -> Align:
    student_chain = sorted(student_steps, key=lambda step: step.seq)
    reference_chain = sorted(reference_steps, key=lambda step: step.seq)
    mappings: list[AlignMapping] = []
    unmatched_reference_ids: list[str] = []

    if not reference_chain:
        return Align(
            align_id=_new_align_id(),
            attempt_id=attempt_id,
            case_id=case_id,
            mappings=[],
            unmatched_student_step_ids=[step.step_id for step in student_chain],
            unmatched_reference_step_ids=[],
            strategy="semantic",
            confidence=0.0,
            status="failed",
            created_at=now_iso(),
        )

    paired = min(len(student_chain), len(reference_chain))
    for index in range(paired):
        student_step = student_chain[index]
        reference_step = reference_chain[index]
        if normalize_text(student_step.content) == normalize_text(
            reference_step.content
        ):
            relation = "match"
            confidence = 1.0
        else:
            relation = "partial"
            confidence = _ratio(student_step.content, reference_step.content)
        mappings.append(
            AlignMapping(
                student_step_id=student_step.step_id,
                reference_step_ids=[reference_step.step_id],
                relation=relation,
                confidence=confidence,
            )
        )

    last_reference = reference_chain[-1]
    for student_step in student_chain[paired:]:
        mappings.append(
            AlignMapping(
                student_step_id=student_step.step_id,
                reference_step_ids=[last_reference.step_id],
                relation="partial",
                confidence=_ratio(student_step.content, last_reference.content),
            )
        )
    unmatched_reference_ids = [
        step.step_id for step in reference_chain[paired:]
    ] if len(reference_chain) > paired else []

    all_match = bool(mappings) and all(
        mapping.relation == "match" for mapping in mappings
    )
    overall_confidence = (
        round(sum(item.confidence for item in mappings) / len(mappings), 3)
        if mappings
        else 0.0
    )
    return Align(
        align_id=_new_align_id(),
        attempt_id=attempt_id,
        case_id=case_id,
        mappings=mappings,
        unmatched_student_step_ids=[],
        unmatched_reference_step_ids=unmatched_reference_ids,
        strategy="exact" if all_match else "semantic",
        confidence=overall_confidence,
        status="confirmed" if overall_confidence >= 0.5 else "failed",
        created_at=now_iso(),
    )


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _align_from_model(
    raw: dict[str, Any] | None,
    student_steps: list[Step],
    reference_steps: list[Step],
    attempt_id: str,
    case_id: str,
) -> Align | None:
    if not isinstance(raw, dict) or set(raw) != {"mappings", "confidence"}:
        return None
    raw_mappings = raw.get("mappings")
    confidence = raw.get("confidence")
    if (
        not isinstance(raw_mappings, list)
        or not _is_number(confidence)
        or not 0.0 <= float(confidence) <= 1.0
    ):
        return None

    student_chain = sorted(student_steps, key=lambda step: step.seq)
    reference_chain = sorted(reference_steps, key=lambda step: step.seq)
    students_by_seq = {step.seq: step for step in student_chain}
    references_by_seq = {step.seq: step for step in reference_chain}
    used_students: set[int] = set()
    used_references: set[int] = set()
    mappings: list[AlignMapping] = []

    for item in raw_mappings:
        if not isinstance(item, dict) or set(item) != {
            "student_seq",
            "reference_seqs",
            "relation",
            "confidence",
        }:
            return None
        student_seq = item.get("student_seq")
        reference_seqs = item.get("reference_seqs")
        relation = item.get("relation")
        item_confidence = item.get("confidence")
        if (
            not isinstance(student_seq, int)
            or isinstance(student_seq, bool)
            or student_seq not in students_by_seq
            or student_seq in used_students
            or not isinstance(reference_seqs, list)
            or not reference_seqs
            or any(
                not isinstance(seq, int)
                or isinstance(seq, bool)
                or seq not in references_by_seq
                for seq in reference_seqs
            )
            or relation not in {"match", "partial"}
            or not _is_number(item_confidence)
            or not 0.0 <= float(item_confidence) <= 1.0
        ):
            return None
        used_students.add(student_seq)
        used_references.update(reference_seqs)
        mappings.append(
            AlignMapping(
                student_step_id=students_by_seq[student_seq].step_id,
                reference_step_ids=[
                    references_by_seq[seq].step_id for seq in reference_seqs
                ],
                relation=relation,
                confidence=float(item_confidence),
            )
        )

    mappings.sort(key=lambda item: next(
        step.seq for step in student_chain if step.step_id == item.student_step_id
    ))
    all_match = bool(mappings) and all(
        item.relation == "match" for item in mappings
    )
    overall = float(confidence)
    return Align(
        align_id=_new_align_id(),
        attempt_id=attempt_id,
        case_id=case_id,
        mappings=mappings,
        unmatched_student_step_ids=[
            step.step_id for step in student_chain if step.seq not in used_students
        ],
        unmatched_reference_step_ids=[
            step.step_id for step in reference_chain if step.seq not in used_references
        ],
        strategy="exact" if all_match else "semantic",
        confidence=overall,
        status="confirmed" if overall >= 0.5 else "failed",
        created_at=now_iso(),
    )


def align_steps(
    student_steps: list[Step],
    reference_steps: list[Step],
    attempt_id: str,
    case_id: str,
    *,
    force_local: bool = False,
    trace: dict[str, str] | None = None,
) -> Align:
    """Align one student chain, falling back deterministically on model failure."""

    if not force_local and gateway.model_enabled():
        student_payload = [
            {"seq": step.seq, "content": step.content}
            for step in sorted(student_steps, key=lambda item: item.seq)
        ]
        reference_payload = [
            {"seq": step.seq, "content": step.content}
            for step in sorted(reference_steps, key=lambda item: item.seq)
        ]
        model_result = _align_from_model(
            gateway.align(student_payload, reference_payload),
            student_steps,
            reference_steps,
            attempt_id,
            case_id,
        )
        if model_result is not None:
            if trace is not None:
                trace["align"] = "model"
            return model_result
        if trace is not None:
            trace["align"] = "fallback_local"
    elif trace is not None:
        trace["align"] = "local"
    return _align_local(student_steps, reference_steps, attempt_id, case_id)
