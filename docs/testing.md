# Тестирование

## 1. Модульные тесты (выполнены)

### forecast_service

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

### notify_service

Файл [`backend/notify_service/tests/test_threshold.py`](../backend/notify_service/tests/test_threshold.py), запуск из `backend/notify_service`: `python -m unittest discover -s tests -v`. Результат: **5 тестов, все пройдены**. Проверяется поиск первой точки прогноза выше порога: превышение, отсутствие превышения, значение ровно на пороге (не считается превышением), пустой прогноз, отбрасывание часового пояса.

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
| T27 | notify | `POST /api/notify/rules` (сервер, `cpu_percent`, порог 80) | 201, `is_active: true` | ☐ |
| T28 | notify | правило с `threshold: 150` для `cpu_percent` | 422 | ☐ |
| T29 | notify | правило для чужого сервера | 404 | ☐ |
| T30 | notify | `POST /api/notify/check?sync=true` при пороге 20 (ниже типичной нагрузки) | 200, `alerts_created: 1`, `errors: []` | ☐ |
| T31 | notify | повторный `check?sync=true` | `alerts_created: 0` (дубль не создаётся) | ☐ |
| T32 | notify | `GET /api/notify/alerts` | есть оповещение с `predicted_value` выше порога | ☐ |
| T33 | notify | `PUT /api/notify/alerts/{id}/read`, затем `GET ...alerts?unread_only=true` | оповещение прочитано и не попадает в список непрочитанных | ☐ |
| T34 | notify | правило с порогом 99 и `check?sync=true` | `alerts_created: 0` | ☐ |
| T35 | celery | `POST /api/notify/check` без `sync`, затем `docker compose logs celery_worker` | в логе worker видно выполнение `check_all_rules` | ☐ |
| T36 | celery | `docker compose logs celery_beat` | beat запущен и отправляет задачу по расписанию | ☐ |
| T37 | notify | `PUT /api/notify/rules/{id}` с `is_active: false`, затем `check?sync=true` | `checked: 0` | ☐ |
| T38 | notify | `DELETE /api/notify/rules/{id}` | 204, оповещения этого правила удалены | ☐ |

Найденные при прохождении ошибки записываются в таблицу ниже.

| № теста | Описание ошибки | Исправление |
|---|---|---|
| T7 | `POST /api/servers` возвращал 500: в модели `Server` (metrics_service) был внешний ключ на `users.id`, а таблицы `users` в этом сервисе нет, она принадлежит auth_service (`NoReferencedTableError`) | В `app/models/server.py` поле `user_id` объявлено обычным числом; связь с `users` и каскадное удаление обеспечивает БД (`db/init.sql`) |

## 3. Проверка веб-интерфейса (этап 11)

Перед проверкой: `docker compose up --build`, интерфейс открывается на http://localhost. Для тестовых данных: `python scripts/seed_data.py` (пользователь `demo@example.com` / `demo123`). Обозначения: ☐ — не проверено, ☑ — пройдено, ☒ — ошибка.

| № | Действие | Ожидаемый результат | Статус |
|---|---|---|---|
| UI1 | Открыть `/servers` без входа | Переход на страницу входа | ☐ |
| UI2 | Зарегистрироваться (имя, почта, пароль от 6 символов) | Открывается список серверов, в шапке видно имя | ☐ |
| UI3 | Зарегистрироваться с уже занятой почтой | Сообщение «Пользователь с такой почтой уже есть» | ☐ |
| UI4 | Войти с неверным паролем | Сообщение «Неверная почта или пароль», остаёмся на странице входа | ☐ |
| UI5 | Войти с верными данными | Открывается список серверов | ☐ |
| UI6 | Обновить страницу (F5) после входа | Пользователь остаётся вошедшим (JWT хранится в localStorage) | ☐ |
| UI7 | Открыть список у нового пользователя без серверов | Подсказка про добавление сервера или загрузку тестовых данных | ☐ |
| UI8 | «+ Добавить сервер», заполнить название и хост, сохранить | Возврат к списку, сервер виден в таблице | ☐ |
| UI9 | Добавить сервер с уже существующим названием | Сообщение «Сервер с таким именем уже есть», форма остаётся открытой | ☐ |
| UI10 | Загрузить данные через `seed_data.py`, обновить список | В таблице видны число точек и время последнего замера | ☐ |
| UI11 | Нажать «Прогноз» у сервера | Страница сервера со сводкой: среднее и максимум по метрикам | ☐ |
| UI12 | Открыть `/servers/99999` | Сообщение «Сервер не найден» | ☐ |
| UI13 | Нажать «Выйти» | Страница входа, токен удалён из localStorage | ☐ |
| UI14 | Подменить токен в localStorage на неверный и открыть `/servers` | Возврат на страницу входа | ☐ |
