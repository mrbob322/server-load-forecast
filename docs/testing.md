# Тестирование

## 1. Модульные тесты (выполнены)

Файл [`backend/forecast_service/tests/test_ml.py`](../backend/forecast_service/tests/test_ml.py), запуск:

```
cd backend/forecast_service
python -m unittest discover -s tests -v
```

Результат последнего запуска: **15 тестов, все пройдены** (`Ran 15 tests ... OK`).

| Группа | Что проверяется |
|---|---|
| Метрики | нулевая ошибка на совпадающих рядах; значения MAE, RMSE, MAPE на ручных примерах; MAPE пропускает нулевые факты |
| Модели | сезонный наивный повторяет прошлый сезон; скользящее среднее даёт плоский прогноз; Хольт-Винтерс, сезонный наивный и AR восстанавливают чистую синусоиду (RMSE < 1); длина прогноза равна горизонту; короткий ряд вызывает `ValueError` |
| Подготовка ряда | пропуски заполняются линейной интерполяцией; пустой ряд — ошибка |
| Конвейер | `auto` выбирает модель с минимальным RMSE и обгоняет скользящее среднее; прогноз и границы в диапазоне 0–100; мало данных и неизвестная модель — ошибки |
| Генератор | воспроизводимость по seed, значения в допустимых границах |

## 2. Проверка API через Swagger (чек-лист)

Перед проверкой: `docker compose up --build`, затем `python scripts/seed_data.py`. Статус заполняется при ручном прохождении: ☐ — не проверено, ☑ — пройдено, ☒ — ошибка.

| № | Сервис | Действие | Ожидаемый результат | Статус |
|---|---|---|---|---|
| T1 | все | `GET /health` у каждого сервиса (порты 8001–8004) и `GET http://localhost/health` | 200, `status: ok` | ☐ |
| T2 | auth | `POST /api/auth/register` с новой почтой | 201, в ответе нет пароля | ☐ |
| T3 | auth | повторная регистрация той же почты | 409 | ☐ |
| T4 | auth | `POST /api/auth/login` с верным паролем | 200, `access_token` | ☐ |
| T5 | auth | вход с неверным паролем | 401 | ☐ |
| T6 | metrics | `POST /api/servers` без токена | 401 | ☐ |
| T7 | metrics | `POST /api/servers` с токеном | 201, сервер создан | ☐ |
| T8 | metrics | создание сервера с тем же именем | 409 | ☐ |
| T9 | metrics | `GET /api/servers/{id}` чужого сервера (токен другого пользователя) | 404 | ☐ |
| T10 | metrics | `POST /api/servers/{id}/metrics` с 3 точками | 201, `inserted: 3` | ☐ |
| T11 | metrics | повторная отправка тех же точек | 201, `inserted: 0` | ☐ |
| T12 | metrics | отправка `cpu_percent: 150` | 422 | ☐ |
| T13 | metrics | `GET .../metrics?metric=cpu_percent&step_minutes=60` | 200, точки упорядочены по времени | ☐ |
| T14 | metrics | `GET .../metrics?step_minutes=7` | 422 | ☐ |
| T15 | metrics | `GET .../metrics/summary` после seed | `points_count` = 1440 | ☐ |
| T16 | forecast | `GET /api/forecast/models` | 200, четыре модели | ☐ |
| T17 | forecast | `POST /api/forecast/compare` (horizon 24, step 60) | 200, у `moving_average` RMSE больше, чем у `holt_winters` | ☐ |
| T18 | forecast | `POST /api/forecast/run` (model `auto`, horizon 72, season 168) | 201, 72 точки, `lower` ≤ `value` ≤ `upper`, есть `candidates` | ☐ |
| T19 | forecast | `run` с моделью `holt_winters` | 201, `model` = `holt_winters` | ☐ |
| T20 | forecast | `run` для сервера без метрик | 422 | ☐ |
| T21 | forecast | `run` с `history_days: 2` и `horizon: 24` (в ряду 48 точек, нужно 72) | 422, сообщение «Мало данных» | ☐ |
| T22 | forecast | `run` для чужого сервера | 404 | ☐ |
| T23 | forecast | `GET /api/forecast?server_id=` | сохранённый прогноз в списке | ☐ |
| T24 | forecast | `GET /api/forecast/{id}` | 200, точки прогноза | ☐ |
| T25 | forecast | `DELETE /api/forecast/{id}`, затем `GET` | 204, затем 404 | ☐ |
| T26 | metrics | `DELETE /api/servers/{id}` | 204, прогнозы сервера тоже удалены | ☐ |

Найденные при прохождении ошибки записываются в таблицу ниже.

| № теста | Описание ошибки | Исправление |
|---|---|---|
| | | |
