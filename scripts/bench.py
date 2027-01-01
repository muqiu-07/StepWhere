"""Reproducible local performance and response-size benchmark for StepWhere.

Run from the repository root:

    python scripts/bench.py
    python scripts/bench.py --base-url http://127.0.0.1:8000
    python scripts/bench.py --samples 30 --warmup 5 --json-out bench.json
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import platform
import re
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


REPO_ROOT = Path(__file__).resolve().parents[1]
CASE_001 = REPO_ROOT / "eval" / "cases" / "001-limit-01" / "case.json"
LEARNER_ID = "anon_bench00001"
RATE_LEARNER_ID = "anon_benchrate1"
EXPECTED_RATE_LIMIT_DETAIL = "请求过于频繁，请稍后再试。"


def _compact_json(payload: object) -> bytes:
    return json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _clean_base_url(base_url: str) -> str:
    value = base_url.strip().rstrip("/")
    if not value.startswith(("http://", "https://")):
        raise ValueError("--base-url 必须以 http:// 或 https:// 开头")
    return value


def _server_environment(
    db_path: Path,
    *,
    rate_limit: int | None,
    daily_limit: int | None,
) -> dict[str, str]:
    environment = os.environ.copy()
    environment["STEPWHERE_MODEL_MODE"] = "off"
    environment["DEEPSEEK_API_KEY"] = ""
    environment["STEPWHERE_DB_PATH"] = str(db_path)
    for key in (
        "STEPWHERE_STATIC_DIR",
        "STEPWHERE_PRACTICE_FILE",
        "STEPWHERE_CORS_ORIGINS",
    ):
        environment.pop(key, None)
    if rate_limit is None:
        environment.pop("STEPWHERE_RATE_LIMIT_PER_MIN", None)
    else:
        environment["STEPWHERE_RATE_LIMIT_PER_MIN"] = str(rate_limit)
    if daily_limit is None:
        environment.pop("STEPWHERE_DAILY_DIAGNOSE_LIMIT", None)
    else:
        environment["STEPWHERE_DAILY_DIAGNOSE_LIMIT"] = str(daily_limit)
    return environment


@dataclass
class LocalServer:
    base_url: str
    process: subprocess.Popen
    log_file: object
    log_path: Path
    db_path: Path

    def stop(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        try:
            self.log_file.close()
        except OSError:
            pass


def _wait_for_health(
    server: LocalServer,
    timeout: float = 30.0,
) -> None:
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        if server.process.poll() is not None:
            log = ""
            try:
                log = server.log_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                pass
            raise RuntimeError(
                f"基准服务提前退出，返回码 {server.process.returncode}: {log[-2000:]}"
            )
        try:
            with urllib.request.urlopen(
                f"{server.base_url}/api/health",
                timeout=0.5,
            ) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if response.status == 200 and payload.get("ok") is True:
                return
        except (OSError, ValueError, urllib.error.URLError):
            time.sleep(0.1)
    raise RuntimeError(f"等待基准服务健康检查超时：{server.base_url}")


def _spawn_server(
    temporary_root: Path,
    *,
    name: str,
    db_path: Path,
    rate_limit: int | None,
    daily_limit: int | None,
) -> LocalServer:
    port = _free_port()
    log_path = temporary_root / f"{name}-{port}.log"
    log_file = log_path.open("wb")
    environment = _server_environment(
        db_path,
        rate_limit=rate_limit,
        daily_limit=daily_limit,
    )
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "server.main:app",
            "--port",
            str(port),
        ],
        cwd=REPO_ROOT,
        env=environment,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )
    server = LocalServer(
        base_url=f"http://127.0.0.1:{port}",
        process=process,
        log_file=log_file,
        log_path=log_path,
        db_path=db_path,
    )
    try:
        _wait_for_health(server)
    except Exception:
        server.stop()
        raise
    return server


def _request(
    base_url: str,
    method: str,
    path: str,
    payload: object | None = None,
    *,
    expected_status: int | None = 200,
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, object | None, float, int, int]:
    data = None if payload is None else _compact_json(payload)
    headers = dict(extra_headers or {})
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        f"{base_url}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            status = response.status
            body = response.read()
    except urllib.error.HTTPError as error:
        status = error.code
        body = error.read()
    elapsed_ms = (time.perf_counter() - started) * 1000
    decoded: object | None = None
    if body:
        try:
            decoded = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            decoded = None
    if expected_status is not None and status != expected_status:
        raise RuntimeError(
            f"{method} {path} 返回 {status}，预期 {expected_status}: "
            f"{body[:300].decode('utf-8', errors='replace')}"
        )
    return status, decoded, elapsed_ms, len(body), len(data or b"")


def _nearest_rank(values: list[float], percentile: int) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil((percentile / 100) * len(ordered)) - 1)
    return ordered[index]


def _measure(
    base_url: str,
    label: str,
    method: str,
    path: str,
    payload_factory: Callable[[], object | None],
    *,
    warmup: int,
    samples: int,
) -> dict[str, object]:
    for _ in range(warmup):
        _request(
            base_url,
            method,
            path,
            payload_factory(),
            expected_status=200,
        )
    timings: list[float] = []
    response_bytes: list[int] = []
    request_bytes: list[int] = []
    for _ in range(samples):
        _, _, elapsed_ms, response_size, request_size = _request(
            base_url,
            method,
            path,
            payload_factory(),
            expected_status=200,
        )
        timings.append(elapsed_ms)
        response_bytes.append(response_size)
        request_bytes.append(request_size)
    return {
        "label": label,
        "method": method,
        "path": path,
        "samples": samples,
        "p50_ms": round(_nearest_rank(timings, 50), 2),
        "p95_ms": round(_nearest_rank(timings, 95), 2),
        "min_ms": round(min(timings), 2),
        "max_ms": round(max(timings), 2),
        "response_bytes": round(statistics.median(response_bytes)),
        "response_bytes_min": min(response_bytes),
        "response_bytes_max": max(response_bytes),
        "request_bytes": round(statistics.median(request_bytes)),
    }


def _case_001_input() -> str:
    payload = json.loads(CASE_001.read_text(encoding="utf-8"))
    raw_input = payload["student_raw_input"]
    if not isinstance(raw_input, str) or not raw_input:
        raise RuntimeError("case_001 student_raw_input 不可用")
    return raw_input


def _create_attempt(
    base_url: str,
    raw_input: str,
    learner_id: str,
) -> dict:
    _, created, _, _, _ = _request(
        base_url,
        "POST",
        "/api/attempts",
        {
            "case_id": "case_001",
            "raw_input": raw_input,
            "learner_id": learner_id,
        },
        expected_status=200,
    )
    if not isinstance(created, dict):
        raise RuntimeError("创建 attempt 响应不是 JSON 对象")
    return created


def _steps_payload(created: dict) -> dict[str, object]:
    return {
        "steps": [
            {"seq": step["seq"], "content": step["content"]}
            for step in created["steps"]
        ]
    }


def _prepare_reviewed_attempt(
    base_url: str,
    raw_input: str,
    learner_id: str,
) -> str:
    created = _create_attempt(base_url, raw_input, learner_id)
    attempt_id = str(created["attempt"]["attempt_id"])
    _request(
        base_url,
        "PUT",
        f"/api/attempts/{attempt_id}/steps",
        _steps_payload(created),
        expected_status=200,
    )
    return attempt_id


def _run_measured(
    base_url: str,
    *,
    warmup: int,
    samples: int,
) -> list[dict[str, object]]:
    raw_input = _case_001_input()
    metrics: list[dict[str, object]] = []
    metrics.append(
        _measure(
            base_url,
            "GET /api/health",
            "GET",
            "/api/health",
            lambda: None,
            warmup=warmup,
            samples=samples,
        )
    )
    metrics.append(
        _measure(
            base_url,
            "GET /api/cases",
            "GET",
            "/api/cases",
            lambda: None,
            warmup=warmup,
            samples=samples,
        )
    )
    metrics.append(
        _measure(
            base_url,
            "GET /api/cases/case_001",
            "GET",
            "/api/cases/case_001",
            lambda: None,
            warmup=warmup,
            samples=samples,
        )
    )

    attempt_payload = {
        "case_id": "case_001",
        "raw_input": raw_input,
        "learner_id": LEARNER_ID,
    }
    metrics.append(
        _measure(
            base_url,
            "POST /api/attempts",
            "POST",
            "/api/attempts",
            lambda: attempt_payload,
            warmup=warmup,
            samples=samples,
        )
    )

    put_created = _create_attempt(base_url, raw_input, LEARNER_ID)
    put_attempt_id = str(put_created["attempt"]["attempt_id"])
    put_payload = _steps_payload(put_created)
    metrics.append(
        _measure(
            base_url,
            "PUT /api/attempts/{id}/steps",
            "PUT",
            f"/api/attempts/{put_attempt_id}/steps",
            lambda: put_payload,
            warmup=warmup,
            samples=samples,
        )
    )

    diagnose_attempt_id = _prepare_reviewed_attempt(
        base_url,
        raw_input,
        LEARNER_ID,
    )
    metrics.append(
        _measure(
            base_url,
            "POST /api/attempts/{id}/diagnose",
            "POST",
            f"/api/attempts/{diagnose_attempt_id}/diagnose",
            lambda: None,
            warmup=warmup,
            samples=samples,
        )
    )
    metrics.append(
        _measure(
            base_url,
            "GET /api/attempts/{id}",
            "GET",
            f"/api/attempts/{diagnose_attempt_id}",
            lambda: None,
            warmup=warmup,
            samples=samples,
        )
    )
    metrics.append(
        _measure(
            base_url,
            "GET /api/learners/{id}/mistakes",
            "GET",
            f"/api/learners/{LEARNER_ID}/mistakes",
            lambda: None,
            warmup=warmup,
            samples=samples,
        )
    )
    return metrics


def _measure_default_rate_limit(
    temporary_root: Path,
    db_path: Path,
    attempt_id: str,
    max_attempts: int = 100,
) -> dict[str, object]:
    rate_server = _spawn_server(
        temporary_root,
        name="rate-default",
        db_path=db_path,
        rate_limit=None,
        daily_limit=None,
    )
    try:
        status_codes: list[int] = []
        first_429: int | None = None
        detail = ""
        for number in range(1, max_attempts + 1):
            status, payload, _, _, _ = _request(
                rate_server.base_url,
                "POST",
                f"/api/attempts/{attempt_id}/diagnose",
                expected_status=None,
            )
            status_codes.append(status)
            if status == 429:
                first_429 = number
                if isinstance(payload, dict):
                    detail = str(payload.get("detail", ""))
                break
        return {
            "first_429_attempt": first_429,
            "attempts_made": len(status_codes),
            "status_200_count": status_codes.count(200),
            "status_429_count": status_codes.count(429),
            "detail": detail,
            "detail_matches": detail == EXPECTED_RATE_LIMIT_DETAIL,
        }
    finally:
        rate_server.stop()


def _run_timed_subprocess(arguments: list[str]) -> tuple[float, subprocess.CompletedProcess]:
    environment = os.environ.copy()
    environment["STEPWHERE_MODEL_MODE"] = "off"
    environment["DEEPSEEK_API_KEY"] = ""
    environment["PYTHONIOENCODING"] = "utf-8"
    started = time.perf_counter()
    result = subprocess.run(
        arguments,
        cwd=REPO_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    if result.returncode != 0:
        raise RuntimeError(
            f"子进程失败，退出码 {result.returncode}: {' '.join(arguments)}\n"
            f"{result.stdout[-1500:]}\n{result.stderr[-1500:]}"
        )
    return elapsed_ms, result


def _measure_harness() -> dict[str, object]:
    runs = [
        _run_timed_subprocess(
            [sys.executable, "-m", "eval.harness.run"]
        )[0]
        for _ in range(3)
    ]
    return {
        "runs_ms": [round(value, 2) for value in runs],
        "median_ms": round(statistics.median(runs), 2),
    }


def _measure_pytest() -> dict[str, object]:
    elapsed_ms, result = _run_timed_subprocess(
        [sys.executable, "-m", "pytest", "-q"]
    )
    output = f"{result.stdout}\n{result.stderr}"
    match = re.search(r"(\d+) passed", output)
    passed = int(match.group(1)) if match else 0
    return {
        "duration_ms": round(elapsed_ms, 2),
        "passed": passed,
    }


def _process_rss_mb(pid: int) -> float | None:
    if os.name != "nt":
        return None

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    handle = kernel32.OpenProcess(0x0400 | 0x0010, False, int(pid))
    if not handle:
        return None
    try:
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            ctypes.c_ulong,
        ]
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        if not psapi.GetProcessMemoryInfo(
            handle,
            ctypes.byref(counters),
            counters.cb,
        ):
            return None
        return round(counters.WorkingSetSize / (1024 * 1024), 2)
    finally:
        kernel32.CloseHandle(handle)


def _service_rss_mb(pid: int) -> float | None:
    """Measure the live service process; venv launchers may have a child."""

    candidates = [pid]
    if os.name == "nt":
        command = (
            "Get-CimInstance Win32_Process | "
            f"Where-Object {{$_.ParentProcessId -eq {int(pid)}}} | "
            "Select-Object -ExpandProperty ProcessId"
        )
        try:
            output = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", command],
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            candidates.extend(
                int(line.strip())
                for line in output.splitlines()
                if line.strip().isdigit()
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    values = [
        value
        for candidate in candidates
        if (value := _process_rss_mb(candidate)) is not None
    ]
    return max(values) if values else None


def _total_memory_gb() -> float | None:
    if os.name != "nt":
        return None

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return round(status.ullTotalPhys / (1024**3), 2)


def _render_markdown(result: dict[str, object]) -> str:
    environment = result["environment"]
    metrics = result["metrics"]
    extras = result["extras"]
    lines = [
        "# StepWhere v1.3.1 本地性能复测",
        "",
        f"- 生成时间：{result['generated_at']}",
        f"- OS：{environment['os']}",
        f"- CPU：{environment['cpu']}（逻辑核 {environment['logical_cpus']}）",
        f"- 内存：{environment['memory_gb']} GB",
        f"- Python：{environment['python']}；Uvicorn：{environment['uvicorn']}",
        f"- 服务：{environment['base_url']}（loopback={environment['loopback']}，单进程，并发=1）",
        f"- 限流：{environment['rate_limit_note']}；模型：{environment['model_note']}",
        f"- 采样：warmup {result['config']['warmup']} 次 + 正式 {result['config']['samples']} 次；"
        "P50/P95 使用最近秩法；响应/请求字节为正式样本中位数",
        "",
        "| 请求 | P50 (ms) | P95 (ms) | Min (ms) | Max (ms) | 响应字节 | 请求字节 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for metric in metrics:
        lines.append(
            f"| `{metric['label']}` | {metric['p50_ms']:.2f} | "
            f"{metric['p95_ms']:.2f} | {metric['min_ms']:.2f} | "
            f"{metric['max_ms']:.2f} | {metric['response_bytes']} | "
            f"{metric['request_bytes']} |"
        )
    harness = extras["harness"]
    pytest_result = extras["pytest"]
    rate = extras["rate_limit"]
    rss = extras["server_rss_mb"]
    lines.extend(
        [
            "",
            f"- Harness 总耗时（3 次）：{harness['runs_ms']} ms；中位 {harness['median_ms']:.2f} ms",
            f"- pytest：{pytest_result['passed']} passed；耗时 {pytest_result['duration_ms']:.2f} ms",
            f"- 服务进程常驻 RSS：{rss if rss is not None else '未测'} MB",
            f"- 默认限流对照：第 {rate['first_429_attempt']} 次 diagnose 开始 429；"
            f"200={rate['status_200_count']}，429={rate['status_429_count']}，"
            f"文案匹配={rate['detail_matches']}",
            "",
            "口径：本地回环、单机、单请求串行、非公网；不构成 SLA。"
            "未测并发吞吐、长时稳定性、真实网络 RTT、移动端流量和模型延迟。",
        ]
    )
    return "\n".join(lines)


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="StepWhere 本地性能与响应字节基准"
    )
    parser.add_argument(
        "--spawn",
        action="store_true",
        help="启动本地临时服务（未传 --base-url 时默认即为此模式）",
    )
    parser.add_argument(
        "--base-url",
        default="",
        help="连接已启动服务；传入时不使用 --spawn",
    )
    parser.add_argument("--samples", type=int, default=30, help="正式采样次数")
    parser.add_argument("--warmup", type=int, default=5, help="预热次数")
    parser.add_argument(
        "--json-out",
        default="",
        help="可选：同时写入 JSON 结果",
    )
    arguments = parser.parse_args(argv)
    if arguments.samples < 1:
        parser.error("--samples 必须 >= 1")
    if arguments.warmup < 0:
        parser.error("--warmup 必须 >= 0")
    if arguments.base_url and arguments.spawn:
        parser.error("--spawn 与 --base-url 不能同时使用")
    return arguments


def main(argv: list[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    with tempfile.TemporaryDirectory(prefix="stepwhere-bench-") as temporary:
        temporary_root = Path(temporary)
        local_server: LocalServer | None = None
        used_spawn = not bool(arguments.base_url)
        local_db_path = temporary_root / "benchmark.sqlite3"
        try:
            if arguments.base_url:
                base_url = _clean_base_url(arguments.base_url)
            else:
                local_server = _spawn_server(
                    temporary_root,
                    name="benchmark",
                    db_path=local_db_path,
                    rate_limit=100000,
                    daily_limit=100000,
                )
                base_url = local_server.base_url

            metrics = _run_measured(
                base_url,
                warmup=arguments.warmup,
                samples=arguments.samples,
            )

            rss_mb = (
                _service_rss_mb(local_server.process.pid)
                if local_server is not None
                else None
            )

            if local_server is not None:
                rate_db_path = local_server.db_path
                rate_attempt_id = _prepare_reviewed_attempt(
                    base_url,
                    _case_001_input(),
                    RATE_LEARNER_ID,
                )
                local_server.stop()
                local_server = None
            else:
                rate_db_path = temporary_root / "rate-control.sqlite3"
                setup_server = _spawn_server(
                    temporary_root,
                    name="rate-setup",
                    db_path=rate_db_path,
                    rate_limit=100000,
                    daily_limit=100000,
                )
                try:
                    rate_attempt_id = _prepare_reviewed_attempt(
                        setup_server.base_url,
                        _case_001_input(),
                        RATE_LEARNER_ID,
                    )
                finally:
                    setup_server.stop()

            rate_limit = _measure_default_rate_limit(
                temporary_root,
                rate_db_path,
                rate_attempt_id,
            )
            harness = _measure_harness()
            pytest_result = _measure_pytest()

            import uvicorn

            loopback = base_url.startswith(
                ("http://127.0.0.1", "http://localhost")
            )
            result = {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "environment": {
                    "os": platform.platform(),
                    "cpu": platform.processor()
                    or os.environ.get("PROCESSOR_IDENTIFIER", "未知"),
                    "logical_cpus": os.cpu_count(),
                    "memory_gb": _total_memory_gb(),
                    "python": platform.python_version(),
                    "uvicorn": uvicorn.__version__,
                    "base_url": base_url,
                    "loopback": loopback,
                    "rate_limit_note": (
                        "100000/min（基准组）"
                        if used_spawn
                        else "使用已启动服务配置（基准组）"
                    ),
                    "model_note": "STEPWHERE_MODEL_MODE=off；模型路径未测",
                },
                "config": {
                    "warmup": arguments.warmup,
                    "samples": arguments.samples,
                    "concurrency": 1,
                },
                "metrics": metrics,
                "extras": {
                    "harness": harness,
                    "pytest": pytest_result,
                    "server_rss_mb": rss_mb,
                    "rate_limit": rate_limit,
                    "model_path": "未测",
                },
            }
        finally:
            if local_server is not None:
                local_server.stop()

    markdown = _render_markdown(result)
    print(markdown)
    if arguments.json_out:
        output_path = Path(arguments.json_out).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
