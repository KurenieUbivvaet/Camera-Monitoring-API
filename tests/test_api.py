import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


APP_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture()
def main_module(tmp_path, monkeypatch):
    config = tmp_path / "servers.json"
    config.write_text("[]", encoding="utf-8")
    monkeypatch.setenv("CAMERA_CONFIG", str(config))
    monkeypatch.chdir(APP_DIR)
    monkeypatch.syspath_prepend(str(APP_DIR))

    sys.modules.pop("main", None)
    spec = importlib.util.spec_from_file_location("main", APP_DIR / "main.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["main"] = module
    spec.loader.exec_module(module)

    yield module

    sys.modules.pop("main", None)


def test_servers_summary_for_empty_config(main_module):
    with TestClient(main_module.app) as client:
        response = client.get("/api/servers")

    assert response.status_code == 200
    payload = response.json()
    assert payload["servers"] == []
    assert payload["summary"] == {
        "total_servers": 0,
        "ok_servers": 0,
        "error_servers": 0,
        "total_cameras": 0,
        "active_cameras": 0,
        "overall_health": 0,
    }


def test_servers_summary_and_health_class(main_module, monkeypatch):
    async def fake_server_data(server):
        return {
            "host": server["host"],
            "name": server["name"],
            "status": "ok",
            "cameras_count": 4,
            "cameras_active": 3,
            "cameras_errors": 1,
            "health_percentage": 75.0,
            "cameras": [],
        }

    monkeypatch.setattr(main_module, "SERVERS", [{"host": "cam-1", "name": "Основной"}])
    monkeypatch.setattr(main_module, "get_server_data", fake_server_data)

    with TestClient(main_module.app) as client:
        response = client.get("/api/servers")

    payload = response.json()
    assert payload["summary"]["total_servers"] == 1
    assert payload["summary"]["ok_servers"] == 1
    assert payload["summary"]["total_cameras"] == 4
    assert payload["summary"]["active_cameras"] == 3
    assert payload["summary"]["overall_health"] == 75.0
    assert payload["servers"][0]["health_class"] == "high"


def test_single_server_endpoint(main_module, monkeypatch):
    async def fake_server_data(server):
        return {"host": server["host"], "name": server["name"], "status": "ok"}

    monkeypatch.setattr(main_module, "SERVERS", [{"host": "cam-1", "name": "Основной"}])
    monkeypatch.setattr(main_module, "get_server_data", fake_server_data)

    with TestClient(main_module.app) as client:
        found = client.get("/api/server/cam-1")
        missing = client.get("/api/server/cam-404")

    assert found.json()["status"] == "ok"
    assert missing.json() == {"error": "Server cam-404 not found"}


def test_hash_password_is_deterministic(main_module):
    assert main_module.hash_password("secret") == "5ebe2294ecd0e0f08eab7690d2a6ee69"


def test_invalid_server_config_returns_error(main_module):
    result = asyncio.run(main_module.get_server_data({"host": "cam-1"}))
    assert result["status"] == "error"
    assert result["host"] == "cam-1"
    assert result["cameras_count"] == 0
