from __future__ import annotations

import importlib
import json
import tempfile
import threading
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server import gateway, guard, storage


REPO_ROOT = Path(__file__).resolve().parents[1]
CASE_001 = REPO_ROOT / "eval" / "cases" / "001-limit-01" / "case.json"
WRITE_DETAIL = "今日写入次数已达上限，请明天再试。"
DIAGNOSE_DETAIL = "今日诊断次数已达上限，请明天再试。"


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory(prefix="stepwhere-hardening-") as directory:
        yield Path(directory)


def _create_app(
    monkeypatch: pytest.MonkeyPatch,
    temp_dir: Path,
    *,
    daily_write_limit: int = 0,
    daily_diagnose_limit: int = 0,
    rate_limit: int = 0,
    static_dir: Path | None = None,
):
    monkeypatch.setenv(
        "STEPWHERE_DB_PATH",
        str(temp_dir / "hardening.sqlite3"),
    )
    monkeypatch.setenv("STEPWHERE_MODEL_MODE", "off")
    monkeypatch.setenv("STEPWHERE_RATE_LIMIT_PER_MIN", str(rate_limit))
    monkeypatch.setenv(
        "STEPWHERE_DAILY_DIAGNOSE_LIMIT",
        str(daily_diagnose_limit),
    )
    monkeypatch.setenv(
        "STEPWHERE_DAILY_WRITE_LIMIT",
        str(daily_write_limit),
    )
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("STEPWHERE_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("STEPWHERE_PRACTICE_FILE", raising=False)
    if static_dir is None:
        monkeypatch.delenv("STEPWHERE_STATIC_DIR", raising=False)
    else:
        monkeypatch.setenv("STEPWHERE_STATIC_DIR", str(static_dir))
    main_module = importlib.import_module("server.main")
    return main_module.create_app()


def _fixture() -> dict:
    return json.loads(CASE_001.read_text(encoding="utf-8"))


def _create_attempt(
    client: TestClient,
    learner_id: str = "anon_hardening01",
) -> tuple[str, list[dict[str, str]]]:
    fixture = _fixture()
    created = client.post(
        "/api/attempts",
        json={
            "case_id": "case_001",
            "raw_input": fixture["student_raw_input"],
            "learner_id": learner_id,
        },
    )
    assert created.status_code == 200
    attempt_id = created.json()["attempt"]["attempt_id"]
    steps = [
        {"seq": step["seq"], "content": step["content"]}
        for step in created.json()["steps"]
    ]
    return attempt_id, steps


def test_attempt_state_returns_contract_and_missing_is_404(
    monkeypatch,
    temp_dir,
):
    app = _create_app(monkeypatch, temp_dir)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        attempt_id, _ = _create_attempt(client)
        found = client.get(f"/api/attempts/{attempt_id}")
        assert found.status_code == 200
        payload = found.json()
        assert set(payload) == {
            "attempt",
            "steps",
            "align",
            "first_error",
            "hint",
            "diagnosis_status",
        }
        assert payload["attempt"]["attempt_id"] == attempt_id
        assert len(payload["steps"]) == 4
        assert payload["align"] is None
        assert payload["first_error"] is None
        assert payload["hint"] is None
        assert payload["diagnosis_status"] is None
        assert client.get("/api/attempts/missing").status_code == 404


def test_variant_requires_verified_correct_attempt(monkeypatch, temp_dir):
    app = _create_app(monkeypatch, temp_dir)
    fixture = _fixture()
    reference = [
            {"seq": index, "content": step["content"]}
            for index, step in enumerate(
                fixture["reference_steps"],
                start=1,
            )
    ]
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        attempt_id, _ = _create_attempt(client)
        refused = client.post(f"/api/attempts/{attempt_id}/variant")
        assert refused.status_code == 409
        assert refused.json()["detail"] == "只有验证正确的作答可以分配变式"

        assert client.post(f"/api/attempts/{attempt_id}/diagnose").status_code == 200
        retried = client.post(
            f"/api/attempts/{attempt_id}/retry",
            json={"steps": reference},
        )
        assert retried.status_code == 200, retried.text
        assert retried.json()["result"] == "correct"
        verified_id = retried.json()["attempt"]["attempt_id"]
        assigned = client.post(f"/api/attempts/{verified_id}/variant")
        assert assigned.status_code == 200
        payload = assigned.json()
        assert "variant" in payload
        assert payload["message"] in {"暂无变式", "已分配变式", "已有变式"}


def test_mistake_counts_are_empty_then_match_recorded_diagnosis(
    monkeypatch,
    temp_dir,
):
    app = _create_app(monkeypatch, temp_dir)
    learner_id = "anon_hardening02"
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        invalid = client.get("/api/learners/bad/mistakes")
        assert invalid.status_code == 400
        assert invalid.json()["detail"] == "learner_id 格式不正确"

        empty = client.get(f"/api/learners/{learner_id}/mistakes")
        assert empty.status_code == 200
        assert empty.json()["mistake_patterns"] == []
        assert empty.json()["error_type_counts"] == {
            "概念": 0,
            "计算": 0,
            "审题": 0,
            "方法": 0,
        }

        attempt_id, _ = _create_attempt(client, learner_id)
        diagnosed = client.post(f"/api/attempts/{attempt_id}/diagnose")
        assert diagnosed.status_code == 200
        assert diagnosed.json()["first_error"]["k"] == 2
        recorded = client.get(f"/api/learners/{learner_id}/mistakes")
        assert recorded.status_code == 200
        payload = recorded.json()
        assert payload["error_type_counts"] == {
            "概念": 1,
            "计算": 0,
            "审题": 0,
            "方法": 0,
        }
        assert len(payload["mistake_patterns"]) == 1
        pattern = payload["mistake_patterns"][0]
        assert pattern["error_type"] == "概念"
        assert pattern["occurrence_count"] == 1
        assert pattern["case_ids"] == ["case_001"]
        assert pattern["variant_status"] == "not_assigned"


def test_daily_write_limit_counts_valid_post_and_put(
    monkeypatch,
    temp_dir,
):
    app = _create_app(monkeypatch, temp_dir, daily_write_limit=2)
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        attempt_id, steps = _create_attempt(client)
        saved = client.put(
            f"/api/attempts/{attempt_id}/steps",
            json={"steps": steps},
        )
        assert saved.status_code == 200
        limited = client.post(f"/api/attempts/{attempt_id}/diagnose")
        assert limited.status_code == 429
        assert limited.json() == {"detail": WRITE_DETAIL}
        assert client.get("/api/cases").status_code == 200

    unlimited = _create_app(
        monkeypatch,
        temp_dir / "unlimited",
        daily_write_limit=0,
    )
    with TestClient(unlimited, client=("127.0.0.1", 50000)) as client:
        for number in range(3):
            created = client.post(
                "/api/cases",
                json={
                    "stem": f"上限关闭验证 {number}",
                    "reference_steps": ["第一步"],
                },
            )
            assert created.status_code == 201


def test_daily_write_and_diagnose_limits_are_independent(
    monkeypatch,
    temp_dir,
):
    write_app = _create_app(
        monkeypatch,
        temp_dir / "write",
        daily_write_limit=1,
        daily_diagnose_limit=10,
    )
    with TestClient(write_app, client=("127.0.0.1", 50000)) as client:
        first = client.post(
            "/api/cases",
            json={"stem": "第一次写入", "reference_steps": ["步骤"]},
        )
        second = client.post(
            "/api/cases",
            json={"stem": "第二次写入", "reference_steps": ["步骤"]},
        )
        assert first.status_code == 201
        assert second.status_code == 429
        assert second.json() == {"detail": WRITE_DETAIL}

    diagnose_app = _create_app(
        monkeypatch,
        temp_dir / "diagnose",
        daily_write_limit=10,
        daily_diagnose_limit=1,
    )
    with TestClient(diagnose_app, client=("127.0.0.1", 50000)) as client:
        first = client.post("/api/attempts/missing/diagnose")
        second = client.post("/api/attempts/missing/diagnose")
        assert first.status_code == 404
        assert second.status_code == 429
        assert second.json() == {"detail": DIAGNOSE_DETAIL}


def test_trusted_proxy_allowlist_replaces_private_peer_heuristic(monkeypatch):
    monkeypatch.delenv("STEPWHERE_TRUSTED_PROXIES", raising=False)
    assert guard.resolve_client_address("127.0.0.1", "1.2.3.4") == "1.2.3.4"
    assert guard.resolve_client_address("192.168.1.5", "1.2.3.4") == "192.168.1.5"
    assert (
        guard.resolve_client_address(
            "127.0.0.1",
            "203.0.113.9, 1.2.3.4",
        )
        == "1.2.3.4"
    )
    assert guard.resolve_client_address("testclient", "1.2.3.4") == "testclient"

    monkeypatch.setenv("STEPWHERE_TRUSTED_PROXIES", "10.0.0.0/8")
    assert guard.resolve_client_address("10.1.2.3", "1.2.3.4") == "1.2.3.4"

    monkeypatch.setenv("STEPWHERE_TRUSTED_PROXIES", "   ")
    assert guard.resolve_client_address("127.0.0.1", "1.2.3.4") == "127.0.0.1"


def test_sqlite_uses_wal_busy_timeout_and_accepts_two_writers(
    monkeypatch,
    temp_dir,
):
    monkeypatch.setenv(
        "STEPWHERE_DB_PATH",
        str(temp_dir / "sqlite-hardening.sqlite3"),
    )
    storage.init_db()
    with storage._connect() as connection:
        journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        busy_timeout = connection.execute("PRAGMA busy_timeout").fetchone()[0]
        assert str(journal_mode).lower() == "wal"
        assert busy_timeout == 5000
        connection.execute(
            """
            CREATE TABLE hardening_concurrent_writes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                writer TEXT NOT NULL
            )
            """
        )

    barrier = threading.Barrier(2)

    def write_rows(writer: str) -> None:
        barrier.wait(timeout=5)
        for _ in range(12):
            with storage._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO hardening_concurrent_writes (writer)
                    VALUES (?)
                    """,
                    (writer,),
                )
                time.sleep(0.002)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(write_rows, writer) for writer in ("a", "b")]
        for future in futures:
            future.result(timeout=15)

    with storage._connect() as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM hardening_concurrent_writes"
        ).fetchone()[0]
    assert count == 24


def _enable_gateway(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STEPWHERE_MODEL_MODE", "on")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test")
    monkeypatch.delenv("STEPWHERE_MODEL_BUDGET_S", raising=False)
    monkeypatch.delenv("STEPWHERE_MODEL_FAIL_THRESHOLD", raising=False)
    monkeypatch.delenv("STEPWHERE_MODEL_COOLDOWN_S", raising=False)
    gateway.reset_stats()
    gateway._reset_circuit()


class _Response:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_args) -> None:
        return None

    def read(self) -> bytes:
        return self._body


def _payload() -> dict[str, object]:
    return {"student_steps": [], "reference_steps": []}


def test_gateway_timeout_returns_none_after_two_attempts(monkeypatch):
    _enable_gateway(monkeypatch)
    calls: list[float] = []

    def fake(request, timeout):
        calls.append(timeout)
        raise TimeoutError("offline test")

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 2


def test_gateway_http_500_returns_none(monkeypatch):
    _enable_gateway(monkeypatch)
    calls: list[float] = []

    def fake(request, timeout):
        calls.append(timeout)
        raise urllib.error.HTTPError(
            request.full_url,
            500,
            "offline test",
            hdrs=None,
            fp=None,
        )

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 2


def test_gateway_bad_json_returns_none(monkeypatch):
    _enable_gateway(monkeypatch)
    calls: list[float] = []

    def fake(request, timeout):
        calls.append(timeout)
        return _Response(b"not json")

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 2


def test_gateway_total_budget_skips_retry(monkeypatch):
    _enable_gateway(monkeypatch)
    monkeypatch.setenv("STEPWHERE_MODEL_BUDGET_S", "0.05")
    calls: list[float] = []

    def fake(request, timeout):
        calls.append(timeout)
        time.sleep(0.2)
        raise TimeoutError("offline budget test")

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 1


def test_gateway_circuit_opens_after_consecutive_complete_failures(
    monkeypatch,
):
    _enable_gateway(monkeypatch)
    monkeypatch.setenv("STEPWHERE_MODEL_FAIL_THRESHOLD", "2")
    monkeypatch.setenv("STEPWHERE_MODEL_COOLDOWN_S", "60")
    calls: list[float] = []

    def fake(request, timeout):
        calls.append(timeout)
        raise TimeoutError("offline circuit test")

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 4
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 4
    failures = gateway.stats_snapshot()["align"]["failures"]
    assert failures["circuit_open"] == 1


def test_gateway_success_resets_failure_count(monkeypatch):
    _enable_gateway(monkeypatch)
    monkeypatch.setenv("STEPWHERE_MODEL_FAIL_THRESHOLD", "2")
    monkeypatch.setenv("STEPWHERE_MODEL_COOLDOWN_S", "60")
    state = {"fail": True}
    calls: list[float] = []
    success_body = json.dumps(
        {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({"ok": True}),
                    }
                }
            ]
        }
    ).encode("utf-8")

    def fake(request, timeout):
        calls.append(timeout)
        if state["fail"]:
            raise TimeoutError("offline reset test")
        return _Response(success_body)

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 2
    state["fail"] = False
    assert gateway._complete("align", _payload()) == {"ok": True}
    assert len(calls) == 3
    state["fail"] = True
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 5
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 7


def test_gateway_circuit_allows_after_cooldown(monkeypatch):
    _enable_gateway(monkeypatch)
    now = [100.0]
    monkeypatch.setattr(gateway.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("STEPWHERE_MODEL_FAIL_THRESHOLD", "1")
    monkeypatch.setenv("STEPWHERE_MODEL_COOLDOWN_S", "60")
    calls: list[float] = []

    def fake(request, timeout):
        calls.append(timeout)
        raise TimeoutError("offline cooldown test")

    monkeypatch.setattr(gateway.urllib.request, "urlopen", fake)
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 2
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 2
    now[0] = 161.0
    assert gateway._complete("align", _payload()) is None
    assert len(calls) == 4


def test_gateway_invalid_numbers_fall_back_to_defaults(monkeypatch):
    for name in (
        "STEPWHERE_MODEL_BUDGET_S",
        "STEPWHERE_MODEL_FAIL_THRESHOLD",
        "STEPWHERE_MODEL_COOLDOWN_S",
    ):
        monkeypatch.setenv(name, "not-a-number")
    assert gateway._model_budget_seconds() == 25.0
    assert gateway._model_fail_threshold() == 3
    assert gateway._model_cooldown_seconds() == 300.0

    monkeypatch.setenv("STEPWHERE_MODEL_BUDGET_S", "-1")
    monkeypatch.setenv("STEPWHERE_MODEL_FAIL_THRESHOLD", "-1")
    monkeypatch.setenv("STEPWHERE_MODEL_COOLDOWN_S", "-1")
    assert gateway._model_budget_seconds() == 25.0
    assert gateway._model_fail_threshold() == 3
    assert gateway._model_cooldown_seconds() == 300.0

    monkeypatch.setenv("STEPWHERE_MODEL_FAIL_THRESHOLD", "0")
    monkeypatch.setenv("STEPWHERE_MODEL_COOLDOWN_S", "0")
    assert gateway._model_fail_threshold() == 0
    assert gateway._model_cooldown_seconds() == 0.0


def test_security_headers_cover_health_static_and_429(monkeypatch, temp_dir):
    static_dir = temp_dir / "static"
    static_dir.mkdir()
    (static_dir / "index.html").write_text(
        "<!doctype html><title>hardening-static</title>",
        encoding="utf-8",
    )
    app = _create_app(
        monkeypatch,
        temp_dir,
        daily_write_limit=1,
        static_dir=static_dir,
    )
    with TestClient(app, client=("127.0.0.1", 50000)) as client:
        static = client.get("/")
        health = client.get("/api/health")
        created = client.post(
            "/api/cases",
            json={"stem": "安全头测试", "reference_steps": ["步骤"]},
        )
        limited = client.post(
            "/api/cases",
            json={"stem": "触发写日限", "reference_steps": ["步骤"]},
        )
        assert static.status_code == 200
        assert "hardening-static" in static.text
        assert health.status_code == 200
        assert created.status_code == 201
        assert limited.status_code == 429
        for response in (static, health, limited):
            assert response.headers["x-content-type-options"] == "nosniff"
            assert response.headers["referrer-policy"] == "no-referrer"
            policy = response.headers["content-security-policy"]
            assert "default-src 'self'" in policy
            assert "script-src 'self' 'unsafe-inline'" in policy
            assert "frame-ancestors 'none'" in policy
