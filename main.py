import asyncio
import json
import os
from hashlib import md5
from pathlib import Path
from typing import Dict

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import macroscop
import time
import socket

app = FastAPI()

# Подключаем статические файлы и шаблоны
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Загружаем конфигурацию серверов. Путь можно переопределить через CAMERA_CONFIG.
CONFIG_PATH = Path(os.getenv("CAMERA_CONFIG", "config/list_server.json"))
try:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        SERVERS = json.load(f)
except FileNotFoundError:
    # Без конфигурации приложение запускается с пустым списком серверов.
    SERVERS = []

def get_local_ip():
    """Получаем локальный IP адрес"""
    try:
        # Создаем временное подключение к публичному DNS
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"

def hash_password(password):
    return md5(password.encode('utf-8')).hexdigest()


async def get_server_data(server_config: Dict) -> Dict:
    """Получает данные для одного сервера"""
    try:
        protocol = server_config["protocol"]
        host = server_config["host"]
        port = server_config["port"]
        password = hash_password(server_config["password"])
        username = server_config["username"]
        name = server_config["name"]

        # Получаем данные о камерах
        connector = macroscop.MacroscopConnector(
            protocol=protocol,
            host=host,
            port=port,
            username=username,
            password=password
        )
        cameras_data = await connector.get_all_cameras_status_async()

        # Если вернулась ошибка
        if isinstance(cameras_data, dict) and "error" in cameras_data:
            return {
                "host": host,
                "name": name,
                "status": "error",
                "error": cameras_data["error"],
                "cameras_count": 0,
                "cameras_active": 0,
                "cameras_errors": 0,
                "health_percentage": 0,
                "cameras": []
            }

        # Статистика по камерам
        total = len(cameras_data) if isinstance(cameras_data, list) else 0

        active = 0
        errors = 0
        if isinstance(cameras_data, list):
            for camera in cameras_data:
                status = str(camera.get("status", "")).lower()
                if status in ["ok", "active", "online", "работает"]:
                    active += 1
                elif "error" in status:
                    errors += 1

        health_percentage = round((active / total * 100) if total > 0 else 0, 1)

        return {
            "host": host,
            "name": name,
            "status": "ok",
            "cameras_count": total,
            "cameras_active": active,
            "cameras_errors": errors,
            "health_percentage": health_percentage,
            "cameras": cameras_data if isinstance(cameras_data, list) else []
        }

    except Exception as e:
        return {
            "host": server_config.get("host", "unknown"),
            "name": server_config.get("name", "unknown"),
            "status": "error",
            "error": str(e),
            "cameras_count": 0,
            "cameras_active": 0,
            "cameras_errors": 0,
            "health_percentage": 0,
            "cameras": []
        }


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Основная HTML страница с дашбордом"""
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "local_ip": get_local_ip()
    })


@app.get("/api/servers")
async def get_servers_data():
    """API endpoint для получения данных в JSON формате"""
    tasks = [get_server_data(server) for server in SERVERS]
    servers_data = await asyncio.gather(*tasks)

    # Общая статистика
    total_servers = len(servers_data)
    ok_servers = sum(1 for s in servers_data if s.get("status") == "ok")
    total_cameras = sum(s.get("cameras_count", 0) for s in servers_data)
    total_active_cameras = sum(s.get("cameras_active", 0) for s in servers_data)

    # Добавляем классы для health bar
    for server in servers_data:
        percentage = server.get("health_percentage", 0)
        if percentage >= 70:
            server["health_class"] = "high"
        elif percentage >= 30:
            server["health_class"] = "medium"
        else:
            server["health_class"] = "low"

    return {
        "servers": servers_data,
        "summary": {
            "total_servers": total_servers,
            "ok_servers": ok_servers,
            "error_servers": total_servers - ok_servers,
            "total_cameras": total_cameras,
            "active_cameras": total_active_cameras,
            "overall_health": round((total_active_cameras / total_cameras * 100) if total_cameras > 0 else 0, 1)
        },
        "timestamp": time.time()
    }


@app.get("/api/server/{host}")
async def get_single_server(host: str):
    """Получить данные с конкретного сервера"""
    server_config = next((s for s in SERVERS if s["host"] == host), None)

    if not server_config:
        return {"error": f"Server {host} not found"}

    return await get_server_data(server_config)


@app.get("/info")
async def server_info():
    """Информация о сервере"""
    return {
        "host": get_local_ip(),
        "port": 8000,
        "access_urls": [
            f"http://localhost:8000",
            f"http://{get_local_ip()}:8000",
            f"http://127.0.0.1:8000"
        ]
    }


if __name__ == "__main__":
    local_ip = get_local_ip()
    print("=" * 50)
    print("Сервер мониторинга камер запущен!")
    print("=" * 50)
    print(f"Локальный доступ: http://localhost:8000")
    print(f"Сетевой доступ:   http://{local_ip}:8000")
    print(f"Доступ из сети:   http://{local_ip}:8000")
    print("=" * 50)
    print("Для остановки сервера нажмите Ctrl+C")
    print("=" * 50)

    uvicorn.run("main:app", host="0.0.0.0", port=8000)
