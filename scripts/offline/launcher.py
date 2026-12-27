"""StepWhere offline practice launcher.

The supervisor prepares an isolated environment under the current user's data
directory and starts a child process running the existing FastAPI application.
The child is the same script in source mode and the same PyInstaller executable
in frozen mode, which keeps source and packaged behavior identical.
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


DEFAULT_PORT = 8000
LAST_OFFLINE_PORT = 8020
OFFLINE_NOTICE = (
    "StepWhere 离线演练 · 本地规则 · 练习数据仅存本机，不计入评测"
)


def asset_root() -> Path:
    """Return the bundled asset root for frozen or source execution."""

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()
    here = Path(__file__).resolve()
    if (here.parent / "app" / "dist").is_dir():
        return here.parent
    return here.parents[2]


def user_database_path() -> Path:
    """Return a per-user database path without reusing the development DB."""

    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
        base = (
            Path(local_app_data)
            if local_app_data
            else Path.home() / "AppData" / "Local"
        )
        return base / "StepWhere-Offline" / "stepwhere-practice.sqlite3"
    return Path.home() / ".stepwhere-offline" / "stepwhere-practice.sqlite3"


def _port_available(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind((host, port))
        except OSError:
            return False
    return True


def choose_port(host: str, requested: int) -> int:
    """Use the requested port, advancing to the next available one if needed."""

    if not 1 <= requested <= 65535:
        raise ValueError("端口必须在 1 到 65535 之间")
    last = (
        max(requested + 20, LAST_OFFLINE_PORT)
        if requested > LAST_OFFLINE_PORT
        else LAST_OFFLINE_PORT
    )
    for candidate in range(requested, last + 1):
        if _port_available(host, candidate):
            return candidate
    raise RuntimeError(
        f"从 {requested} 到 {last} 没有可用端口，请用 --port 指定其他端口"
    )


def _local_ip_addresses() -> list[str]:
    addresses: list[str] = []
    try:
        for item in socket.getaddrinfo(
            socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM
        ):
            address = item[4][0]
            if address not in addresses and not address.startswith("127."):
                addresses.append(address)
    except OSError:
        pass
    return addresses


def _server_command(repo_or_bundle_root: Path, host: str, port: int) -> list[str]:
    common = [
        "--serve-internal",
        "--serve-host",
        host,
        "--serve-port",
        str(port),
    ]
    if getattr(sys, "frozen", False):
        return [sys.executable, *common]
    return [sys.executable, str(Path(__file__).resolve()), *common]


def _build_child_environment(base: Path, with_model: bool) -> dict[str, str]:
    environment = os.environ.copy()
    environment["STEPWHERE_MODEL_MODE"] = "auto" if with_model else "off"
    environment["STEPWHERE_STATIC_DIR"] = str(base / "app" / "dist")
    environment["STEPWHERE_PRACTICE_FILE"] = str(
        base / "app" / "src" / "fixtures" / "practice-cases.json"
    )
    environment["STEPWHERE_DB_PATH"] = str(user_database_path())
    environment.setdefault("STEPWHERE_RATE_LIMIT_PER_MIN", "0")
    environment.setdefault("STEPWHERE_DAILY_DIAGNOSE_LIMIT", "0")
    return environment


def _wait_and_open_browser(url: str, health_url: str, process: subprocess.Popen) -> None:
    for _ in range(100):
        if process.poll() is not None:
            return
        try:
            with urllib.request.urlopen(health_url, timeout=0.4) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.15)


def _run_child_server(host: str, port: int, base: Path) -> int:
    if str(base) not in sys.path:
        sys.path.insert(0, str(base))
    try:
        import uvicorn

        from server.main import app
    except Exception as exc:
        print(f"启动 StepWhere 后端失败：{exc}", file=sys.stderr)
        return 1
    try:
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="info",
            access_log=False,
        )
    except KeyboardInterrupt:
        return 0
    return 0


def _stop_process(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def run_launcher(arguments: argparse.Namespace) -> int:
    base = asset_root()
    listen_host = "0.0.0.0" if arguments.lan else "127.0.0.1"
    try:
        port = choose_port(listen_host, arguments.port)
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    environment = _build_child_environment(base, arguments.with_model)
    process = subprocess.Popen(
        _server_command(base, listen_host, port),
        cwd=str(base),
        env=environment,
    )
    local_url = f"http://127.0.0.1:{port}/#/practice"
    health_url = f"http://127.0.0.1:{port}/api/health"

    print(OFFLINE_NOTICE, flush=True)
    print(f"模式：{'本地规则（模型关闭）' if not arguments.with_model else '可选模型（有 key 才启用）'}")
    print(f"打开：{local_url}", flush=True)
    if arguments.lan:
        for address in _local_ip_addresses():
            print(f"局域网地址：http://{address}:{port}/#/practice")
        print("同一 Wi-Fi/热点，手机浏览器打开", flush=True)

    if not arguments.no_browser:
        threading.Thread(
            target=_wait_and_open_browser,
            args=(local_url, health_url, process),
            daemon=True,
        ).start()

    try:
        while process.poll() is None:
            time.sleep(0.25)
    except KeyboardInterrupt:
        print("\n正在关闭 StepWhere 离线演练…", flush=True)
    finally:
        _stop_process(process)
    return int(process.returncode or 0)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="StepWhere 离线演练启动器")
    parser.add_argument("--lan", action="store_true", help="允许局域网访问")
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help="首选端口，默认 8000；占用时顺延",
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="不自动打开浏览器"
    )
    parser.add_argument(
        "--with-model",
        action="store_true",
        help="仅在进程已有 DEEPSEEK_API_KEY 时启用模型路径",
    )
    parser.add_argument("--serve-internal", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--serve-host", default="127.0.0.1", help=argparse.SUPPRESS)
    parser.add_argument("--serve-port", type=int, default=8000, help=argparse.SUPPRESS)
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    if arguments.serve_internal:
        return _run_child_server(
            arguments.serve_host,
            arguments.serve_port,
            asset_root(),
        )
    return run_launcher(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
