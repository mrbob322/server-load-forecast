# Server Load Forecast

Информационная система прогнозирования нагрузки на серверное оборудование на основе анализа временных рядов (дипломная работа).

Система принимает замеры нагрузки серверов (CPU, RAM, диск, сеть), хранит их как временные ряды, сравнивает несколько моделей прогнозирования по точности на отложенной выборке и строит прогноз с доверительной полосой. Дальше прогноз используется для оповещений о возможной перегрузке.

**Статус:** выполнено 13 этапов из 14 — реализованы весь backend и веб-интерфейс, проведена оценка качества моделей на нескольких рядах и горизонтах. Остался этап 14: итоговая документация и сдача, см. [дорожную карту](docs/roadmap.md).

## Возможности

- регистрация и вход (JWT)
- серверы и приём замеров нагрузки через REST API (пакетами, повторы игнорируются)
- выдача временных рядов с агрегацией по шагу (1 мин — 1 сутки)
- четыре модели прогноза: сезонный наивный, скользящее среднее, Хольта-Винтерса, авторегрессия на сезонных разностях
- автоматический выбор лучшей модели по RMSE; сезон по умолчанию — неделя, если данных достаточно, метрики MAE / RMSE / MAPE, 95 % доверительная полоса
- сохранение и история прогнозов
- пороговые правила и оповещения: Celery периодически строит прогноз и создаёт оповещение, если он превышает порог
- веб-интерфейс на React: вход и регистрация, список серверов, страница сервера с графиком истории и прогноза (доверительная полоса, сравнение моделей), история прогнозов, пороговые правила и оповещения

## Стек

Python, FastAPI, SQLAlchemy, PostgreSQL, numpy / scipy, Redis, Celery, Docker, Nginx. Клиент: React, TypeScript, Vite.

## Архитектура

![Архитектура](docs/architecture.png)

Подробнее: [требования](docs/requirements.md), [сервисы и модули](docs/services.md), [API](docs/api.md), [база данных](docs/database.md), [анализ временных рядов](docs/analysis.md), [оценка качества моделей](docs/evaluation.md), [тестирование](docs/testing.md).

## Запуск

1. Склонировать репозиторий:
   ```
   git clone https://github.com/mrbob322/server-load-forecast.git
   cd server-load-forecast
   ```
2. Создать файл окружения и при желании поменять значения:
   ```
   cp .env.example .env            # PowerShell: Copy-Item .env.example .env
   ```
3. Запустить:
   ```
   docker compose up --build
   ```
4. Проверка: http://localhost/health → `ok`. Веб-интерфейс открывается на http://localhost: зарегистрируйтесь, загрузите тестовые данные (`scripts/seed_data.py`), откройте сервер кнопкой «Прогноз» и нажмите «Построить».
5. Заполнить тестовыми данными (нужен Python и `pip install numpy`):
   ```
   python scripts/seed_data.py
   ```
   Создаётся пользователь `demo@example.com` / `demo123` и три сервера по 60 суток замеров.

Режим разработки клиента (горячая перезагрузка): `cd frontend`, `npm install`, `npm run dev`, адрес http://localhost:5173. Запросы `/api` проходят через Nginx на порту 80, поэтому контейнеры должны быть запущены.

Swagger каждого сервиса: auth — http://localhost:8001/docs, metrics — :8002/docs, forecast — :8003/docs, notify — :8004/docs.
Токен из `POST /api/auth/login` вставляется в кнопку **Authorize** в Swagger metrics, forecast и notify.

## Тесты

Модульные тесты (без БД и Docker):

```
cd backend/forecast_service && python -m unittest discover -s tests -v
cd ../notify_service && python -m unittest discover -s tests -v
```

Анализ ряда и сравнение моделей (строит графики в `docs/figures/`): `pip install numpy matplotlib`, затем `python scripts/analyze_series.py`.

Оценка качества моделей на нескольких рядах, горизонтах и началах прогноза (около минуты): `python scripts/evaluate_models.py`, результаты в [docs/evaluation.md](docs/evaluation.md).

Проверка API через Swagger — чек-лист в [docs/testing.md](docs/testing.md).

## Структура проекта

```
server-load-forecast/
├── backend/
│   ├── auth_service/        регистрация, вход, JWT
│   ├── metrics_service/     серверы, приём и выдача метрик
│   ├── forecast_service/    модели временных рядов, прогнозы (app/ml — ядро, tests/)
│   ├── notify_service/      пороги, оповещения, задачи Celery
│   └── nginx/               конфигурация шлюза
├── frontend/                React-клиент (Vite, TypeScript)
├── db/init.sql              схема БД
├── docs/                    документация, диаграммы, графики
├── scripts/                 seed_data.py, analyze_series.py, evaluate_models.py
├── tests/
├── docker-compose.yml
└── .env.example
```

## Ветки

- `main` — рабочая версия
- `dev` — разработка
- `feature/*` — отдельные функции

## Автор

Тетюшкин Никита Денисович, группа 9/4-РПО-23/1
