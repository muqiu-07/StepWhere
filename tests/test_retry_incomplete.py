from __future__ import annotations

import importlib
import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


REPO_ROOT = Path(__file__).resolve().parents[1]
CASE_001 = REPO_ROOT / "eval" / "cases" / "001-limit-01" / "case.json"
LEARNER_ID = "anon_retryincom"


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory(prefix="stepwhere-retry-incomplete-") as directory:
        yield Path(directory)


def _create_app(monkeypatch: pytest.MonkeyPatch, temp_dir: Path):
    monkeypatch.setenv(
        "STEPWHERE_DB_PATH",
        str(temp_dir / "retry-incomplete.sqlite3"),
    )
    monkeypatch.setenv("STEPWHERE_RATE_LIMIT_PER_MIN", "0")
    monkeypatch.setenv("STEPWHERE_DAILY_DIAGNOSE_LIMIT", "0")
    monkeypatch.delenv("STEPWHERE_STATIC_DIR", raising=False)
    monkeypatch.delenv("STEPWHERE_PRACTICE_FILE", raising=False)
    monkeypatch.delenv("STEPWHERE_CORS_ORIGINS", raising=False)
    main_module = importlib.import_module("server.main")
    return main_module.create_app()


def test_incomplete_retry_does_not_add_mistake_pattern(monkeypatch, temp_dir):
    fixture = json.loads(CASE_001.read_text(encoding="utf-8"))
    reference_contents = [
        step["content"] for step in fixture["reference_steps"]
    ]
    app = _create_app(monkeypatch, temp_dir)

    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        created = client.post(
            "/api/attempts",
            json={
                "case_id": "case_001",
                "raw_input": fixture["student_raw_input"],
                "learner_id": LEARNER_ID,
            },
        )
        assert created.status_code == 200
        attempt_id = created.json()["attempt"]["attempt_id"]
        student_steps = created.json()["steps"]
        assert len(student_steps) == 4

        diagnosed = client.post(f"/api/attempts/{attempt_id}/diagnose")
        assert diagnosed.status_code == 200
        assert diagnosed.json()["first_error"]["k"] == 2

        before = client.get(f"/api/learners/{LEARNER_ID}/mistakes")
        assert before.status_code == 200
        before_counts = before.json()["error_type_counts"]
        before_patterns = before.json()["mistake_patterns"]
        assert before_counts == {
            "概念": 1,
            "计算": 0,
            "审题": 0,
            "方法": 0,
        }
        assert len(before_patterns) == 1

        incomplete_chain = [
            {"seq": 1, "content": student_steps[0]["content"]},
            {"seq": 2, "content": reference_contents[1]},
            {"seq": 3, "content": student_steps[2]["content"]},
        ]
        retried = client.post(
            f"/api/attempts/{attempt_id}/retry",
            json={"steps": incomplete_chain},
        )
        assert retried.status_code == 200
        retried_payload = retried.json()
        assert retried_payload["result"] == "incomplete"
        assert retried_payload["first_error"] is None
        assert retried_payload["hint"] is None

        after = client.get(f"/api/learners/{LEARNER_ID}/mistakes")
        assert after.status_code == 200
        assert after.json()["error_type_counts"] == before_counts
        assert after.json()["mistake_patterns"] == before_patterns
