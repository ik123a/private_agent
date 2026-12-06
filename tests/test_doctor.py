"""Unit tests for scripts/doctor.py."""
from __future__ import annotations

import sqlite3
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from scripts import doctor


def test_doctor_python_and_venv(tmp_path: Path):
    assert doctor.check_python((3, 9, 1)).status == "FAIL"
    assert doctor.check_python((3, 12, 10)).status == "PASS"

    warn = doctor.check_venv(tmp_path)
    assert warn.status == "WARN"
    py_exe = tmp_path / ".venv" / "Scripts" / "python.exe"
    py_exe.parent.mkdir(parents=True)
    py_exe.write_text("", encoding="utf-8")
    assert doctor.check_venv(tmp_path).status == "PASS"


def test_doctor_requirements_and_node(tmp_path: Path):
    req = tmp_path / "requirements.txt"
    req.write_text("fastapi==0.0\n", encoding="utf-8")
    ok = doctor.check_requirements(tmp_path)
    assert ok.status == "PASS"
    assert "sha256=" in ok.detail

    req.write_text("definitely-missing-pkg-xyz-999>=1.0\n", encoding="utf-8")
    bad = doctor.check_requirements(tmp_path)
    assert bad.status == "FAIL"
    assert "definitely-missing-pkg-xyz-999" in bad.detail

    with mock.patch("scripts.doctor.shutil.which", return_value="node"):
        proc = mock.Mock(returncode=0, stdout="v24.0.0\n", stderr="")
        assert doctor.check_node(runner=lambda *a, **k: proc).status == "PASS"


def test_doctor_sqlite_and_port_and_ollama(tmp_path: Path):
    data_dir = tmp_path / "data #1"
    data_dir.mkdir()
    db_path = data_dir / "runs.sqlite3"
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute("CREATE TABLE runs(id TEXT PRIMARY KEY, snapshot TEXT)")
        conn.execute("CREATE TABLE events(id INTEGER PRIMARY KEY, run_id TEXT)")
        conn.execute("PRAGMA user_version = 2")
    res = doctor.check_sqlite_schemas(data_dir)
    assert res.status == "PASS"
    assert "runs.sqlite3(v2)" in res.detail

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        free_port = probe.getsockname()[1]
    assert doctor.check_port("127.0.0.1", free_port).status == "PASS"

    class _Ok(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"models":[{"name":"llama3.2"}]}')

        def log_message(self, *args):
            pass

    srv = HTTPServer(("127.0.0.1", 0), _Ok)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        ol = doctor.check_ollama(data_dir, url=f"http://127.0.0.1:{srv.server_address[1]}/api/tags")
        assert ol.status == "PASS"
        assert "1 installed model" in ol.detail
    finally:
        srv.shutdown()
        srv.server_close()

    # Corrupted protected storage fails closed cleanly without leaking contents
    cred = data_dir / "credentials.dat"
    cred.write_bytes(b"not-valid-dpapi-blob")
    assert doctor.check_protected_storage(data_dir).status == "FAIL"
