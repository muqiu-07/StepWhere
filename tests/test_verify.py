from __future__ import annotations

import json
from pathlib import Path

import pytest

from server.engine import verify as verify_engine
from server.engine.split import split_steps
from server.engine.verify import verify_rewrite
from server.schemas import Step


REPO_ROOT = Path(__file__).resolve().parents[1]


def _fixture(case_id: str) -> dict:
    for path in sorted((REPO_ROOT / "eval" / "cases").glob("*/case.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload["case"]["case_id"] == case_id:
            return payload
    raise AssertionError(f"fixture not found: {case_id}")


def _steps(
    case_id: str,
    suffix: str,
    contents: list[str],
) -> list[Step]:
    return split_steps(
        "\n".join(contents),
        case_id,
        f"pytest_verify_{case_id}_{suffix}",
    )


def _reference(case_id: str) -> tuple[list[Step], list[str]]:
    payload = _fixture(case_id)
    steps = [Step.model_validate(item) for item in payload["reference_steps"]]
    return steps, [step.content for step in steps]


@pytest.mark.parametrize("case_id", ["case_001", "case_005", "case_016", "case_017"])
def test_exact_reference_chain_is_correct(case_id):
    references, contents = _reference(case_id)
    students = _steps(case_id, "exact", contents)
    outcome = verify_rewrite(
        students,
        references,
        f"attempt_{case_id}_exact",
        case_id,
    )
    assert outcome.result == "correct"


@pytest.mark.parametrize("case_id", ["case_001", "case_005", "case_016", "case_017"])
def test_missing_reference_steps_are_incomplete(case_id):
    references, contents = _reference(case_id)
    incomplete = contents[:-1] if case_id in {"case_001", "case_005"} else [
        *contents[:1],
        *contents[2:],
    ]
    students = _steps(case_id, "incomplete", incomplete)
    outcome = verify_rewrite(
        students,
        references,
        f"attempt_{case_id}_incomplete",
        case_id,
    )
    assert outcome.result == "incomplete"
    assert "不完整" in outcome.reason


def test_preset_wrong_student_chain_is_incorrect():
    payload = _fixture("case_001")
    references, _ = _reference("case_001")
    students = _steps(
        "case_001",
        "wrong",
        payload["student_raw_input"].splitlines(),
    )
    outcome = verify_rewrite(
        students,
        references,
        "attempt_case_001_wrong",
        "case_001",
    )
    assert outcome.result == "incorrect"
    assert "仍与参考解不一致" in outcome.reason


def test_model_cannot_override_structural_incompleteness(monkeypatch):
    references, contents = _reference("case_001")
    students = _steps("case_001", "model_gate", contents[:-1])
    calls = []

    monkeypatch.setattr(verify_engine.gateway, "model_enabled", lambda: True)
    monkeypatch.setattr(
        verify_engine.gateway,
        "verify",
        lambda *_args, **_kwargs: calls.append(True)
        or {"result": "correct", "reason": "model claims correct"},
    )

    outcome = verify_rewrite(
        students,
        references,
        "attempt_case_001_model_gate",
        "case_001",
    )
    assert outcome.result == "incomplete"
    assert calls == []
