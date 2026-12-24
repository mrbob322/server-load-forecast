# API

Все пути доступны через Nginx (`http://localhost`). Кроме регистрации и входа, нужен заголовок `Authorization: Bearer <токен>`.

## auth_service

| Метод | Путь | Описание |
|---|---|---|
| POST | `/api/auth/register` | регистрация (email, password, name) |
| POST | `/api/auth/login` | вход, в поле `username` — email; возвращает JWT |
| GET | `/api/auth/me` | данные текущего пользователя |

## metrics_service

| Метод | Путь | Описание |
|---|---|---|
| POST | `/api/servers` | добавить сервер (name, hostname, description) |
| GET | `/api/servers` | список серверов пользователя |
| GET | `/api/servers/{id}` | один сервер |
| PUT | `/api/servers/{id}` | изменить сервер |
| DELETE | `/api/servers/{id}` | удалить сервер вместе с метриками и прогнозами |
| POST | `/api/servers/{id}/metrics` | загрузить до 5000 замеров: `{"points": [{"ts": "...", "cpu_percent": 42.1, ...}]}` |
| GET | `/api/servers/{id}/metrics` | ряд метрики: параметры `metric`, `step_minutes`, `date_from`, `date_to` |
| GET | `/api/servers/{id}/metrics/summary` | число точек, период данных, среднее и максимум по метрикам |

Метрики: `cpu_percent`, `ram_percent`, `disk_percent` (0–100) и `net_mbps` (≥ 0). Время — UTC. Допустимые шаги агрегации: 1, 5, 15, 30, 60, 180, 360, 1440 минут.

## forecast_service

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/forecast/models` | доступные модели |
| POST | `/api/forecast/compare` | сравнить модели на отложенной выборке, ничего не сохраняя |
| POST | `/api/forecast/run` | построить и сохранить прогноз |
| GET | `/api/forecast?server_id=` | история прогнозов сервера |
| GET | `/api/forecast/{id}` | прогноз с точками |
| DELETE | `/api/forecast/{id}` | удалить прогноз |

Пример тела `POST /api/forecast/run`:

```json
{
  "server_id": 1,
  "metric": "cpu_percent",
  "horizon": 72,
  "step_minutes": 60,
  "model": "auto",
  "season": 168,
  "history_days": 30
}
```

Поле `season` необязательно: если его нет, сервис берёт неделю (при шаге 1 час — 168), когда данных хватает на две недели и горизонт, иначе сутки. В ответе всегда указан фактический `season`.

Ответ содержит выбранную модель, `mae` / `rmse` / `mape` (может быть `null`, если все фактические значения равны нулю), точки прогноза (`ts`, `value`, `lower`, `upper`) и при `model=auto` список `candidates` с метриками всех моделей.

Ошибки: `401` — нет или неверен токен; `404` — сервер или прогноз не найден; `409` — сервер с таким именем уже есть; `422` — неверные параметры или мало данных (нужно минимум `2·season + horizon` точек).

## notify_service

| Метод | Путь | Описание |
|---|---|---|
| POST | `/api/notify/rules` | создать правило: `{"server_id": 1, "metric": "cpu_percent", "threshold": 80}` |
| GET | `/api/notify/rules` | правила пользователя, фильтр `server_id` |
| PUT | `/api/notify/rules/{id}` | изменить порог или включить и выключить (`is_active`) |
| DELETE | `/api/notify/rules/{id}` | удалить правило |
| GET | `/api/notify/alerts` | оповещения, новые первыми; `unread_only=true` — только непрочитанные |
| PUT | `/api/notify/alerts/{id}/read` | отметить прочитанным |
| POST | `/api/notify/check` | проверить правила сейчас: по умолчанию задача уходит в Celery (`task_id`), с `sync=true` выполняется сразу и возвращает `checked`, `alerts_created`, `errors` |

Для процентных метрик порог не больше 100. Чужие серверы, правила и оповещения возвращают 404.
