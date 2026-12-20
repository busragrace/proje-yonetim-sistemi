"""pytest ortak fixture'ları: izole test veritabanı, Flask test client ve Playwright test sunucusu."""

from __future__ import annotations

import os
import sqlite3
import sys
import threading
from pathlib import Path

import pytest
from werkzeug.serving import make_server

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app


@pytest.fixture()
def app(tmp_path: Path):
    """Her test için ayrı ve geçici SQLite veritabanı kullanan Flask uygulaması."""
    test_db_path = tmp_path / "test_projects.db"
    flask_app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(test_db_path),
        }
    )
    yield flask_app


@pytest.fixture()
def client(app):
    """HTTP benzeri API istekleri göndermek için Flask test client."""
    return app.test_client()


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    """Windows üzerinde --headed Chromium proxy/WPAD gecikmesini (21 sn) önler."""
    existing_args = list(browser_type_launch_args.get("args", []))
    for flag in ("--no-proxy-server", "--proxy-bypass-list=*"):
        if flag not in existing_args:
            existing_args.append(flag)
    return {**browser_type_launch_args, "args": existing_args}


@pytest.fixture(scope="session")
def _ui_live_server(tmp_path_factory: pytest.TempPathFactory):
    """Playwright testleri boyunca tek seferde başlatılan izole test sunucusu."""
    external_url = os.environ.get("PLAYWRIGHT_BASE_URL")
    if external_url:
        yield external_url.rstrip("/"), None
        return

    db_dir = tmp_path_factory.mktemp("ui_db")
    test_db_path = db_dir / "ui_test_projects.db"
    flask_app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(test_db_path),
        }
    )
    server = make_server("127.0.0.1", 0, flask_app, threaded=True)
    server.daemon_threads = True
    port = server.server_port
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()

    try:
        yield f"http://127.0.0.1:{port}", test_db_path
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


@pytest.fixture()
def live_server_url(_ui_live_server):
    """Her Playwright testinden önce geçici test veritabanını temizler ve sunucu adresini döndürür."""
    url, db_path = _ui_live_server
    if db_path is not None:
        conn = sqlite3.connect(db_path)
        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("DELETE FROM tasks")
            conn.execute("DELETE FROM project_members")
            conn.execute("DELETE FROM people")
            conn.execute("DELETE FROM projects")
            conn.execute("DELETE FROM sqlite_sequence")
            conn.execute("PRAGMA foreign_keys = ON")
            conn.commit()
        finally:
            conn.close()
    yield url
