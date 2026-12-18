# Camera Monitoring API

[![Tests](https://github.com/mikhail-sergeev-dev/Camera-Monitoring-API/actions/workflows/tests.yml/badge.svg)](https://github.com/mikhail-sergeev-dev/Camera-Monitoring-API/actions/workflows/tests.yml)

Веб-дашборд и JSON API для мониторинга камер видеонаблюдения Macroscop. Сервис собирает статусы камер, считает доступность по каждому серверу и отдаёт сводку по всем подключениям.

Проект вырос из задачи быстро видеть состояние камер без ручного обхода интерфейсов. Сейчас это учебно-практический сервис для внутренней сети: без публичного развёртывания и без хранения персональных данных.

## Что умеет

- опрашивает несколько серверов Macroscop параллельно;
- показывает список камер, их статус и `WriteVideoMbps`;
- считает количество камер, долю активных и класс health bar (`high` / `medium` / `low`);
- отдаёт JSON API и HTML-дашборд;
- содержит отдельный стресс-тест для проверки API под нагрузкой.

## Стек

Python, FastAPI, Uvicorn, Jinja2, requests, urllib3, pytest.

## Запуск

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

cp config/list_server.example.json config/list_server.json
# Отредактируйте config/list_server.json под свои серверы
python main.py
```

По умолчанию приложение читает `config/list_server.json`. Другой путь можно указать через переменную окружения `CAMERA_CONFIG`.

Откройте `http://localhost:8000`. Если конфигурации нет, сервис запускается с пустым списком серверов.

### Формат конфигурации

```json
[
  {
    "name": "Сервер видеонаблюдения",
    "protocol": "http",
    "host": "192.0.2.10",
    "port": 8080,
    "username": "monitoring",
    "password": "CHANGE_ME"
  }
]
```

`192.0.2.10` — документационный адрес из примеров. Укажите реальные параметры своего Macroscop-сервера.

## API

| Метод | Путь | Что возвращает |
|:--|:--|:--|
| GET | `/` | HTML-дашборд |
| GET | `/api/servers` | Данные по всем серверам и общую сводку |
| GET | `/api/server/{host}` | Данные по одному серверу |
| GET | `/info` | Локальный IP и ссылки для доступа |

Ответ `/api/servers` содержит:

- `servers` — список серверов с камерами и `health_percentage`;
- `summary` — количество серверов, камер и активных камер;
- `overall_health` — общая доля активных камер;
- `timestamp` — время формирования ответа.

## Структура

```text
main.py              FastAPI-приложение и агрегация данных
macroscop.py         коннектор к API Macroscop
hikvision.py         наработка коннектора Hikvision, к API пока не подключена
trassir.py           наработка коннектора TRASSIR, к API пока не подключена
models/              экспериментальный модуль, в основном приложении не используется
templates/           HTML-дашборд
static/              CSS и JavaScript дашборда
stress_test.py       нагрузочный тест
tests/               тесты API и вспомогательных функций
config/list_server.example.json  пример конфигурации
```

## Тесты

```bash
pip install -r requirements-dev.txt
pytest -q
```

Тесты не требуют реального Macroscop-сервера: внешний опрос подменяется фикстурой.

Для ручного запуска `stress_test.py` дополнительно нужен `aiohttp`:

```bash
pip install aiohttp
python stress_test.py
```

## Ограничения и технический долг

- Основной рабочий коннектор — **Macroscop**. Hikvision и TRASSIR присутствуют в виде отдельных наработок и не подключены к API.
- Пароль Macroscop передаётся в query string, TLS-проверка отключена, используется MD5-хеш. Это допустимо только для изолированного внутреннего контура; для публичного развёртывания нужна отдельная проработка авторизации и транспорта.
- Нет встроенной авторизации пользователей API.
- `models/models.py` содержит экспериментальный код и не участвует в работе приложения.
