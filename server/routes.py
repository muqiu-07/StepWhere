"""HTTP orchestration for the P1 StepWhere text chain."""

from __future__ import annotations

import re

from fastapi import APIRouter, HTTPException

from server import storage
from server.engine.align import align_steps
from server.engine.hint import build_hint
from server.engine.localize import localize_steps
from server.engine.split import normalize_text, split_steps
from server.engine.verify import verify_rewrite
from server.schemas import (
    Attempt,
    AttemptCreateRequest,
    CaseCreateRequest,
    FirstError,
    Hint,
    Step,
    StepInput,
    StepsRequest,
    now_iso,
)


router = APIRouter()
ERROR_TYPES = ("概念", "计算", "审题", "方法")


def _get_attempt_or_404(attempt_id: str) -> Attempt:
    attempt = storage.get_attempt(attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="未找到该作答")
    return attempt


def _validated_inputs(items: list[StepInput], *, allow_empty: bool = False) -> list[StepInput]:
    if not items and not allow_empty:
        raise HTTPException(status_code=400, detail="步骤链不能为空")
    cleaned: list[StepInput] = []
    for position, item in enumerate(items, start=1):
        content = item.content.strip()
        if not content:
            raise HTTPException(status_code=400, detail="步骤内容不能为空")
        if item.seq != position:
            raise HTTPException(status_code=400, detail="步骤 seq 必须从 1 连续递增")
        cleaned.append(StepInput(seq=position, content=content))
    return cleaned


def _build_manual_steps(
    items: list[StepInput], attempt_id: str, case_id: str
) -> list[Step]:
    created_at = now_iso()
    return [
        Step(
            step_id=storage.new_step_id(),
            case_id=case_id,
            attempt_id=attempt_id,
            owner_type="student",
            seq=item.seq,
            content=item.content,
            latex=None,
            source="manual",
            ocr_confidence=None,
            status="active",
            created_at=created_at,
        )
        for item in items
    ]


def _derive_diagnosis_status(attempt_id: str) -> str | None:
    align = storage.get_latest_align(attempt_id)
    if align is None:
        return None
    if align.status == "failed":
        return "manual_review"
    if storage.get_latest_first_error(attempt_id) is not None:
        return "auto"
    return "no_error"


def _root_attempt_id(attempt_id: str) -> str:
    current_id = attempt_id
    visited: set[str] = set()
    while current_id not in visited:
        visited.add(current_id)
        attempt = storage.get_attempt(current_id)
        if attempt is None or attempt.parent_attempt_id is None:
            break
        current_id = attempt.parent_attempt_id
    return current_id


def _variant_summary(case) -> dict[str, str]:
    return {
        "case_id": case.case_id,
        "title": case.title,
        "stem": case.stem,
    }


@router.get("/api/health")
def api_health() -> dict[str, bool]:
    return {"ok": True}


@router.get("/api/cases")
def list_cases() -> list[dict[str, object]]:
    return storage.list_case_summaries()


@router.post("/api/cases", status_code=201)
def create_case(payload: CaseCreateRequest) -> dict[str, object]:
    case, reference_steps = storage.create_custom_case(
        payload.stem,
        payload.reference_steps,
        title=payload.title,
        subject=payload.subject,
        difficulty=payload.difficulty,
        tags=payload.tags,
    )
    return {"case": case, "reference_steps": reference_steps}


@router.get("/api/cases/{case_id}")
def get_case(case_id: str) -> dict[str, object]:
    loaded = storage.get_case(case_id)
    if loaded is None:
        raise HTTPException(status_code=404, detail="未找到该题目")
    case, reference_steps = loaded
    return {"case": case, "reference_steps": reference_steps}


@router.post("/api/attempts")
def create_attempt(payload: AttemptCreateRequest) -> dict[str, object]:
    loaded_case = storage.get_case(payload.case_id)
    if loaded_case is None:
        raise HTTPException(status_code=404, detail="未找到该题目")
    selected_case = loaded_case[0]
    attempt_id = storage.new_attempt_id()
    try:
        steps = split_steps(payload.raw_input, payload.case_id, attempt_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    learner_id = payload.learner_id or storage.new_learner_id()
    created_at = now_iso()
    attempt = Attempt(
        attempt_id=attempt_id,
        case_id=payload.case_id,
        learner_id=learner_id,
        attempt_no=storage.next_attempt_no(learner_id, payload.case_id),
        parent_attempt_id=None,
        status="submitted",
        step_ids=[step.step_id for step in steps],
        raw_input=payload.raw_input,
        image_ref=None,
        started_at=created_at,
        submitted_at=created_at,
        result="pending",
    )
    storage.save_attempt_with_steps(attempt, steps)
    if selected_case.case_type == "variant":
        storage.claim_variant_attempt(
            learner_id, payload.case_id, attempt.attempt_id
        )
    return {"attempt": attempt, "steps": steps}


@router.get("/api/attempts/{attempt_id}")
def get_attempt_state(attempt_id: str) -> dict[str, object]:
    attempt = _get_attempt_or_404(attempt_id)
    return {
        "attempt": attempt,
        "steps": storage.get_active_steps(attempt_id),
        "align": storage.get_latest_align(attempt_id),
        "first_error": storage.get_latest_first_error(attempt_id),
        "hint": storage.get_latest_hint(attempt_id),
        "diagnosis_status": _derive_diagnosis_status(attempt_id),
    }


@router.put("/api/attempts/{attempt_id}/steps")
def save_steps(attempt_id: str, payload: StepsRequest) -> dict[str, object]:
    attempt = _get_attempt_or_404(attempt_id)
    if attempt.status not in {"submitted", "reviewed"}:
        raise HTTPException(status_code=409, detail="当前作答状态不可修改步骤")
    inputs = _validated_inputs(payload.steps)
    steps = _build_manual_steps(inputs, attempt.attempt_id, attempt.case_id)
    updated = attempt.model_copy(
        update={
            "step_ids": [step.step_id for step in steps],
            "status": "reviewed",
        }
    )
    storage.replace_attempt_steps(updated, steps)
    return {"attempt": updated, "steps": steps}


@router.post("/api/attempts/{attempt_id}/diagnose")
def diagnose_attempt(attempt_id: str) -> dict[str, object]:
    attempt = _get_attempt_or_404(attempt_id)
    if attempt.status not in {"submitted", "reviewed", "diagnosed", "hinted"}:
        raise HTTPException(status_code=409, detail="当前作答状态不可诊断")
    student_steps = storage.get_active_steps(attempt_id)
    if not student_steps:
        raise HTTPException(status_code=409, detail="请先保存至少一个有效步骤")
    reference_steps = storage.get_reference_steps(attempt.case_id)

    align = align_steps(
        student_steps,
        reference_steps,
        attempt_id,
        attempt.case_id,
    )
    storage.save_align(align)
    diagnosis_status, first_error = localize_steps(
        align,
        student_steps,
        reference_steps,
        attempt.case_id,
    )
    hint: Hint | None = None
    if first_error is not None:
        student_step = next(
            step for step in student_steps if step.step_id == first_error.step_id
        )
        hint = build_hint(first_error, student_step)

    storage.replace_diagnosis_records(attempt_id, first_error, hint)
    if first_error is not None:
        storage.record_mistake_pattern(attempt.learner_id, first_error)
        storage.update_attempt_state(
            attempt_id,
            "hinted" if hint is not None else "diagnosed",
        )
    else:
        resolved = storage.update_variant_result(
            attempt.learner_id,
            attempt.case_id,
            _root_attempt_id(attempt_id),
            "correct",
        )
        storage.update_attempt_state(
            attempt_id,
            "verified" if resolved else "diagnosed",
            "correct" if resolved else None,
        )
    return {
        "diagnosis_status": diagnosis_status,
        "align": align,
        "first_error": first_error,
        "hint": hint,
    }


@router.post("/api/attempts/{attempt_id}/retry")
def retry_attempt(attempt_id: str, payload: StepsRequest) -> dict[str, object]:
    parent = _get_attempt_or_404(attempt_id)
    if parent.status not in {"diagnosed", "hinted", "verified"}:
        raise HTTPException(status_code=409, detail="当前作答状态不可提交重写")
    parent_first_error = storage.get_latest_first_error(parent.attempt_id)
    if parent_first_error is None:
        raise HTTPException(status_code=409, detail="请先完成诊断并定位首错")
    if storage.get_latest_hint(parent.attempt_id) is None:
        raise HTTPException(status_code=409, detail="请先获取第 k 步提示")

    inputs = _validated_inputs(payload.steps)
    k = parent_first_error.k
    if len(inputs) < k:
        raise HTTPException(status_code=400, detail=f"重写后的步骤链必须至少包含 {k} 步")

    parent_steps = storage.get_active_steps(parent.attempt_id)
    for index in range(k - 1):
        old_content = parent_steps[index].content if index < len(parent_steps) else ""
        if normalize_text(old_content) != normalize_text(inputs[index].content):
            raise HTTPException(status_code=409, detail="k 之前的步骤不可修改")

    child_id = storage.new_attempt_id()
    child_steps = _build_manual_steps(inputs, child_id, parent.case_id)
    created_at = now_iso()
    child = Attempt(
        attempt_id=child_id,
        case_id=parent.case_id,
        learner_id=parent.learner_id,
        attempt_no=storage.next_attempt_no(parent.learner_id, parent.case_id),
        parent_attempt_id=parent.attempt_id,
        status="verified",
        step_ids=[step.step_id for step in child_steps],
        raw_input=None,
        image_ref=None,
        started_at=created_at,
        submitted_at=created_at,
        result="pending",
    )
    storage.save_attempt_with_steps(child, child_steps)

    reference_steps = storage.get_reference_steps(child.case_id)
    outcome = verify_rewrite(
        child_steps,
        reference_steps,
        child.attempt_id,
        child.case_id,
    )
    child = child.model_copy(update={"result": outcome.result})
    storage.update_attempt_state(child.attempt_id, child.status, outcome.result)
    storage.update_variant_result(
        child.learner_id,
        child.case_id,
        _root_attempt_id(parent.attempt_id),
        outcome.result,
    )

    first_error: FirstError | None = None
    hint: Hint | None = None
    if outcome.result == "incorrect":
        align = outcome.align
        if align is None:
            align = align_steps(
                child_steps,
                reference_steps,
                child.attempt_id,
                child.case_id,
            )
        storage.save_align(align)
        diagnosis_status, first_error = localize_steps(
            align,
            child_steps,
            reference_steps,
            child.case_id,
        )
        if diagnosis_status != "auto" or first_error is None:
            align = align_steps(
                child_steps,
                reference_steps,
                child.attempt_id,
                child.case_id,
                force_local=True,
            )
            storage.save_align(align)
            _, first_error = localize_steps(
                align,
                child_steps,
                reference_steps,
                child.case_id,
                force_local=True,
            )
        if first_error is not None:
            student_step = next(
                step
                for step in child_steps
                if step.step_id == first_error.step_id
            )
            hint = build_hint(first_error, student_step)
        storage.replace_diagnosis_records(child.attempt_id, first_error, hint)
        if first_error is not None:
            storage.record_mistake_pattern(child.learner_id, first_error)

    return {
        "attempt": child,
        "result": outcome.result,
        "first_error": first_error,
        "hint": hint,
    }


@router.post("/api/attempts/{attempt_id}/variant")
def assign_variant(attempt_id: str) -> dict[str, object]:
    attempt = _get_attempt_or_404(attempt_id)
    if attempt.status != "verified" or attempt.result != "correct":
        raise HTTPException(
            status_code=409, detail="只有验证正确的作答可以分配变式"
        )

    source_attempt = (
        storage.get_attempt(attempt.parent_attempt_id)
        if attempt.parent_attempt_id
        else attempt
    )
    if source_attempt is None:
        raise HTTPException(status_code=404, detail="未找到父作答")
    source_loaded = storage.get_case(source_attempt.case_id)
    if source_loaded is None:
        raise HTTPException(status_code=404, detail="未找到原题目")
    source_case = source_loaded[0]

    patterns = storage.list_mistake_patterns_for_case(
        attempt.learner_id, source_attempt.case_id
    )
    source_error = storage.get_latest_first_error(source_attempt.attempt_id)
    if source_error is not None:
        matching_patterns = [
            pattern
            for pattern in patterns
            if pattern.error_type == source_error.error_type
        ]
        if matching_patterns:
            patterns = matching_patterns
    target_pattern = patterns[0] if patterns else None
    if target_pattern is None:
        return {"variant": None, "message": "暂无变式"}

    if target_pattern.variant_case_id:
        existing = storage.get_case(target_pattern.variant_case_id)
        if existing is not None and existing[0].case_type == "variant":
            return {
                "variant": _variant_summary(existing[0]),
                "message": "已有变式",
            }

    related_case_ids = {source_case.case_id}
    if source_case.variant_of_case_id:
        related_case_ids.add(source_case.variant_of_case_id)
    variants = storage.list_active_variant_cases()
    candidates = [
        candidate
        for candidate in variants
        if candidate.case_id != source_case.case_id
        and candidate.variant_of_case_id in related_case_ids
    ]
    if not candidates:
        candidates = [
            candidate
            for candidate in variants
            if target_pattern.error_type in candidate.tags
            or target_pattern.concept_tag in candidate.tags
        ]
    if not candidates:
        return {"variant": None, "message": "暂无变式"}

    selected_variant = candidates[0]
    storage.assign_variant(target_pattern.pattern_id, selected_variant.case_id)
    return {
        "variant": _variant_summary(selected_variant),
        "message": "已分配变式",
    }


@router.get("/api/learners/{learner_id}/mistakes")
def get_mistake_logs(learner_id: str) -> dict[str, object]:
    if not re.fullmatch(r"anon_[a-z0-9]+", learner_id):
        raise HTTPException(status_code=400, detail="learner_id 格式不正确")
    patterns = storage.list_mistake_patterns(learner_id)
    error_type_counts = {error_type: 0 for error_type in ERROR_TYPES}
    for pattern in patterns:
        error_type_counts[pattern.error_type] += pattern.occurrence_count
    return {
        "learner_id": learner_id,
        "mistake_patterns": patterns,
        "error_type_counts": error_type_counts,
    }
