# База данных

PostgreSQL 16. Схема создаётся скриптом [`db/init.sql`](../db/init.sql) при первом запуске контейнера. ER-диаграмма:

![ER-диаграмма](er-diagram.png)

## users
| Поле | Тип | Описание |
|---|---|---|
| id | serial, PK | Идентификатор |
| email | varchar, unique | Почта (логин) |
| password_hash | varchar | Хеш пароля (bcrypt) |
| name | varchar | Имя |
| created_at | timestamp | Дата регистрации |

## servers
| Поле | Тип | Описание |
|---|---|---|
| id | serial, PK | Идентификатор |
| user_id | int, FK → users.id | Владелец |
| name | varchar | Имя сервера, уникально у пользователя |
| hostname | varchar | Сетевое имя |
| description | text | Описание |
| created_at | timestamp | Дата добавления |

## metrics
Одна строка — один замер. Время в UTC.

| Поле | Тип | Описание |
|---|---|---|
| id | bigserial, PK | Идентификатор |
| server_id | int, FK → servers.id | Сервер |
| ts | timestamp | Время замера, уникально вместе с server_id |
| cpu_percent | double | Загрузка процессора, 0–100 |
| ram_percent | double | Загрузка памяти, 0–100 |
| disk_percent | double | Заполнение диска, 0–100 |
| net_mbps | double | Сетевой трафик, Мбит/с, ≥ 0 |

Уникальность `(server_id, ts)` делает загрузку идемпотентной: повторная отправка пакета не создаёт дублей. Индекс по `(server_id, ts)` ускоряет выборку рядов.

Широкая таблица (по колонке на метрику) выбрана потому, что агент присылает все метрики одним замером, а ряд выбирается одним запросом без соединений. Минус: новая метрика требует новой колонки.

## forecasts
| Поле | Тип | Описание |
|---|---|---|
| id | serial, PK | Идентификатор |
| server_id | int, FK → servers.id | Сервер |
| metric | varchar | Какая метрика прогнозировалась |
| model | varchar | Выбранная модель |
| horizon | int | Горизонт, шагов |
| step_minutes | int | Шаг ряда |
| season | int | Длина сезона, шагов |
| train_points | int | Длина ряда, использованного для обучения |
| mae, rmse, mape | double | Качество на отложенной выборке |
| created_at | timestamp | Время запуска |

## forecast_points
| Поле | Тип | Описание |
|---|---|---|
| id | bigserial, PK | Идентификатор |
| forecast_id | int, FK → forecasts.id | Прогноз |
| ts | timestamp | Время прогнозируемой точки |
| value | double | Прогноз |
| lower, upper | double | Границы 95 % полосы |

## alert_rules и alerts *(используются с этапа 10)*
`alert_rules` — порог по метрике сервера (`server_id`, `metric`, `threshold`, `is_active`). `alerts` — сработавшее оповещение (`rule_id`, `forecast_id`, `predicted_ts`, `predicted_value`, `is_read`).

Все связи с `ON DELETE CASCADE`: удаление сервера удаляет его метрики, прогнозы и правила.
