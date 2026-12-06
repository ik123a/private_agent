import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

import pytest

from scripts import preflight


def test_check_python_version():
    ok, msg = preflight.check_python_version((3, 9, 18))
    assert not ok
    assert "3.10+" in msg

    ok, msg = preflight.check_python_version((3, 10, 0))
    assert ok
    assert msg == ""


def test_check_venv_present(tmp_path):
    ok, msg = preflight.check_venv_present(tmp_path)
    assert not ok
    assert ".venv" in msg

    python_exe = tmp_path / ".venv" / "Scripts" / "python.exe"
    python_exe.parent.mkdir(parents=True)
    python_exe.write_text("", encoding="utf-8")

    ok, msg = preflight.check_venv_present(tmp_path)
    assert ok
    assert msg == ""


def test_check_port_free():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen(1)
        busy_port = occupied.getsockname()[1]
        ok, msg = preflight.check_port_free("127.0.0.1", busy_port)
        assert not ok
        assert str(busy_port) in msg

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        free_port = probe.getsockname()[1]
    ok, msg = preflight.check_port_free("127.0.0.1", free_port)
    assert ok
    assert msg == ""


def test_check_ollama_reachable():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as unused:
        unused.bind(("127.0.0.1", 0))
        dead_port = unused.getsockname()[1]
    ok, msg = preflight.check_ollama_reachable(f"http://127.0.0.1:{dead_port}/api/tags", timeout=0.5)
    assert not ok
    assert "not reachable" in msg

    class _OkHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"models":[]}')

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), _OkHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        ok, msg = preflight.check_ollama_reachable(f"http://127.0.0.1:{port}/api/tags", timeout=1.0)
        assert ok
        assert msg == ""
    finally:
        server.shutdown()
        server.server_close()


def test_run_preflight_reports_one_line_per_failure(tmp_path):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen(1)
        busy_port = occupied.getsockname()[1]
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as dead:
            dead.bind(("127.0.0.1", 0))
            dead_port = dead.getsockname()[1]
        with mock.patch("scripts.preflight.check_python_version", return_value=(False, "FAIL: Python 3.10+ required (found 3.9).")):
            code, failures = preflight.run_preflight(
                root=tmp_path,
                port=busy_port,
                ollama_url=f"http://127.0.0.1:{dead_port}/api/tags",
            )
    assert code == 1
    assert len(failures) == 4
    assert all("\n" not in line and line.startswith("FAIL: ") for line in failures)


def test_run_preflight_allows_launch_when_only_ollama_unreachable(tmp_path):
    python_exe = tmp_path / ".venv" / "Scripts" / "python.exe"
    python_exe.parent.mkdir(parents=True)
    python_exe.write_text("", encoding="utf-8")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s1, socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s2:
        s1.bind(("127.0.0.1", 0))
        s2.bind(("127.0.0.1", 0))
        free_port = s1.getsockname()[1]
        dead_port = s2.getsockname()[1]

    code, failures = preflight.run_preflight(
        root=tmp_path,
        port=free_port,
        ollama_url=f"http://127.0.0.1:{dead_port}/api/tags",
    )
    assert code == 0
    assert len(failures) == 1
    assert "Ollama" in failures[0]


def test_nvidia_only_preflight_skips_ollama(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "settings.json").write_text('{"settingRoutingPolicy":"nvidia_only"}')
    monkeypatch.setattr(preflight, "check_venv_present", lambda root: (True, ""))
    monkeypatch.setattr(preflight, "check_port_free", lambda host, port: (True, ""))
    with mock.patch.object(preflight, "check_ollama_reachable") as ollama:
        assert preflight.run_preflight(root=tmp_path) == (0, [])
        ollama.assert_not_called()
