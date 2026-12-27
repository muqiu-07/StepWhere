from __future__ import annotations

import importlib
import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


REPO_ROOT = Path(__file__).resolve().parents[1]
CASE_001 = REPO_ROOT / "eval" / "cases" / "001-limit-01" / "case.json"
PRACTICE_FILE = REPO_ROOT / "app" / "src" / "fixtures" / "practice-cases.json"


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory(prefix="stepwhere-pytest-") as directory:
        yield Path(directory)


def _configure_environment(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    rate_limit: int = 0,
    daily_limit: int = 0,
    practice_file: Path | None = None,
) -> None:
    monkeypatch.setenv(
        "STEPWHERE_DB_PATH",
        str(tmp_path / "stepwhere-test.sqlite3"),
    )
    monkeypatch.setenv("STEPWHERE_MODEL_MODE", "off")
    monkeypatch.setenv("STEPWHERE_RATE_LIMIT_PER_MIN", str(rate_limit))
    monkeypatch.setenv("STEPWHERE_DAILY_DIAGNOSE_LIMIT", str(daily_limit))
    monkeypatch.delenv("STEPWHERE_STATIC_DIR", raising=False)
    monkeypatch.delenv("STEPWHERE_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    if practice_file is None:
        monkeypatch.delenv("STEPWHERE_PRACTICE_FILE", raising=False)
    else:
        monkeypatch.setenv("STEPWHERE_PRACTICE_FILE", str(practice_file))


def _create_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, **options):
    _configure_environment(monkeypatch, tmp_path, **options)
    main_module = importlib.import_module("server.main")
    return main_module.create_app()


def _create_diagnosed_attempt(
    client: TestClient,
) -> tuple[str, list[dict[str, object]], dict[str, object]]:
    fixture = json.loads(CASE_001.read_text(encoding="utf-8"))
    created = client.post(
        "/api/attempts",
        json={
            "case_id": "case_001",
            "raw_input": fixture["student_raw_input"],
            "learner_id": "anon_test000001",
        },
    )
    assert created.status_code == 200
    attempt_id = created.json()["attempt"]["attempt_id"]
    steps = [
        {"seq": step["seq"], "content": step["content"]}
        for step in created.json()["steps"]
    ]
    saved = client.put(f"/api/attempts/{attempt_id}/steps", json={"steps": steps})
    assert saved.status_code == 200
    diagnosed = client.post(f"/api/attempts/{attempt_id}/diagnose")
    assert diagnosed.status_code == 200
    return attempt_id, steps, diagnosed.json()


def test_health_and_twenty_cases(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        assert client.get("/health").json() == {"ok": True}
        assert client.get("/api/health").json() == {"ok": True}
        cases = client.get("/api/cases")
        assert cases.status_code == 200
        assert len(cases.json()) == 20


def test_practice_seed_is_idempotent(monkeypatch, temp_dir):
    app = _create_app(
        monkeypatch,
        temp_dir,
        practice_file=PRACTICE_FILE,
    )
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        ids = {item["case_id"] for item in client.get("/api/cases").json()}
        assert {f"case_{number}" for number in range(901, 911)} <= ids
        assert len(ids) == 30

        storage = importlib.import_module("server.storage")
        assert storage.seed_practice_cases() == 0
        assert len(client.get("/api/cases").json()) == 30
        assert client.get("/api/cases/case_901").status_code == 200


def test_custom_case_create_and_validation(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        created = client.post(
            "/api/cases",
            json={
                "stem": "  自定义题干  ",
                "reference_steps": [" 第一步 ", "第二步"],
            },
        )
        assert created.status_code == 201
        payload = created.json()
        assert payload["case"]["case_id"] == "case_1001"
        assert payload["reference_steps"][0]["step_id"] == "step_ref_1001_1"

        for invalid in (
            {"stem": "题干", "reference_steps": []},
            {"stem": "题干", "reference_steps": ["有效", "   "]},
            {"stem": "题干", "reference_steps": ["步骤"], "extra": True},
        ):
            response = client.post("/api/cases", json=invalid)
            assert response.status_code == 422


def test_attempt_diagnose_and_correct_retry_chain(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir)
    fixture = json.loads(CASE_001.read_text(encoding="utf-8"))
    reference = [
        {"seq": index, "content": step["content"]}
        for index, step in enumerate(fixture["reference_steps"], start=1)
    ]
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        attempt_id, _, diagnosis = _create_diagnosed_attempt(client)
        assert diagnosis["diagnosis_status"] == "auto"
        assert diagnosis["first_error"]["k"] == 2
        assert diagnosis["hint"]["scope"] == "step_only"

        retried = client.post(
            f"/api/attempts/{attempt_id}/retry",
            json={"steps": reference},
        )
        assert retried.status_code == 200
        assert retried.json()["result"] == "correct"
        assert retried.json()["attempt"]["parent_attempt_id"] == attempt_id


def test_retry_rejects_change_before_k(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        attempt_id, steps, diagnosis = _create_diagnosed_attempt(client)
        first_error_k = diagnosis["first_error"]["k"]
        altered = [dict(step) for step in steps]
        altered[first_error_k - 2]["content"] = "被修改的锁前步骤"
        response = client.post(
            f"/api/attempts/{attempt_id}/retry",
            json={"steps": altered},
        )
        assert response.status_code == 409
        assert response.json()["detail"] == "k 之前的步骤不可修改"


def test_rate_limit_health_exemption_and_zero_disable(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir, rate_limit=3)
    origin = "http://127.0.0.1:5173"
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        codes = [
            client.get("/api/cases", headers={"Origin": origin}).status_code
            for _ in range(3)
        ]
        limited = client.get(
            "/api/cases",
            headers={"Origin": origin},
        )
        assert codes == [200, 200, 200]
        assert limited.status_code == 429
        assert limited.json() == {"detail": "请求过于频繁，请稍后再试。"}
        assert limited.headers["access-control-allow-origin"] == origin
        for _ in range(5):
            assert client.get("/api/health").status_code == 200
            assert client.get("/health").status_code == 200

    unlimited_app = _create_app(
        monkeypatch,
        temp_dir / "unlimited",
        rate_limit=0,
    )
    with TestClient(unlimited_app, client=("127.0.0.1", 50000)) as client:
        assert [
            client.get("/api/cases").status_code for _ in range(40)
        ] == [200] * 40


def test_daily_diagnose_limit_and_non_refund(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir, daily_limit=1)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        first = client.post("/api/attempts/missing/diagnose")
        second = client.post("/api/attempts/missing/diagnose")
        assert first.status_code == 404
        assert second.status_code == 429
        assert second.json() == {
            "detail": "今日诊断次数已达上限，请明天再试。"
        }
        assert client.get("/api/cases").status_code == 200
