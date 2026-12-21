-- Схема БД информационной системы прогнозирования нагрузки на серверное оборудование (PostgreSQL 16).
-- Выполняется автоматически при первом запуске контейнера postgres.

-- Пользователи (auth_service)
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    name          VARCHAR(100) NOT NULL,
    created_at    TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Наблюдаемые серверы (metrics_service)
CREATE TABLE IF NOT EXISTS servers (
    id          SERIAL PRIMARY KEY,
    user_id     INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    hostname    VARCHAR(255),
    description TEXT,
    created_at  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_servers_user_name UNIQUE (user_id, name)
);

-- Временные ряды нагрузки: один замер = одна строка, время в UTC (metrics_service)
CREATE TABLE IF NOT EXISTS metrics (
    id           BIGSERIAL PRIMARY KEY,
    server_id    INT NOT NULL REFERENCES servers(id) ON DELETE CASCADE,
    ts           TIMESTAMP NOT NULL,
    cpu_percent  DOUBLE PRECISION CHECK (cpu_percent  BETWEEN 0 AND 100),
    ram_percent  DOUBLE PRECISION CHECK (ram_percent  BETWEEN 0 AND 100),
    disk_percent DOUBLE PRECISION CHECK (disk_percent BETWEEN 0 AND 100),
    net_mbps     DOUBLE PRECISION CHECK (net_mbps >= 0),
    CONSTRAINT uq_metrics_server_ts UNIQUE (server_id, ts)
);

-- Запуски прогноза (forecast_service)
CREATE TABLE IF NOT EXISTS forecasts (
    id           SERIAL PRIMARY KEY,
    server_id    INT NOT NULL REFERENCES servers(id) ON DELETE CASCADE,
    metric       VARCHAR(30) NOT NULL
                 CHECK (metric IN ('cpu_percent', 'ram_percent', 'disk_percent', 'net_mbps')),
    model        VARCHAR(30) NOT NULL,
    horizon      INT NOT NULL CHECK (horizon > 0),
    step_minutes INT NOT NULL CHECK (step_minutes > 0),
    season       INT NOT NULL CHECK (season > 1),
    train_points INT NOT NULL,
    mae          DOUBLE PRECISION,
    rmse         DOUBLE PRECISION,
    mape         DOUBLE PRECISION,
    created_at   TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Точки прогноза с доверительной полосой (forecast_service)
CREATE TABLE IF NOT EXISTS forecast_points (
    id          BIGSERIAL PRIMARY KEY,
    forecast_id INT NOT NULL REFERENCES forecasts(id) ON DELETE CASCADE,
    ts          TIMESTAMP NOT NULL,
    value       DOUBLE PRECISION NOT NULL,
    lower       DOUBLE PRECISION,
    upper       DOUBLE PRECISION
);

-- Пороговые правила оповещения: «сообщить, если прогноз метрики превысит порог» (notify_service, этап 10)
CREATE TABLE IF NOT EXISTS alert_rules (
    id         SERIAL PRIMARY KEY,
    server_id  INT NOT NULL REFERENCES servers(id) ON DELETE CASCADE,
    metric     VARCHAR(30) NOT NULL
               CHECK (metric IN ('cpu_percent', 'ram_percent', 'disk_percent', 'net_mbps')),
    threshold  DOUBLE PRECISION NOT NULL,
    is_active  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Сработавшие оповещения (notify_service, этап 10)
CREATE TABLE IF NOT EXISTS alerts (
    id              SERIAL PRIMARY KEY,
    rule_id         INT NOT NULL REFERENCES alert_rules(id) ON DELETE CASCADE,
    forecast_id     INT REFERENCES forecasts(id) ON DELETE SET NULL,
    predicted_ts    TIMESTAMP NOT NULL,
    predicted_value DOUBLE PRECISION NOT NULL,
    is_read         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Индексы под частые запросы
CREATE INDEX IF NOT EXISTS idx_servers_user_id          ON servers(user_id);
CREATE INDEX IF NOT EXISTS idx_metrics_server_ts        ON metrics(server_id, ts);
CREATE INDEX IF NOT EXISTS idx_forecasts_server_id      ON forecasts(server_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_forecast_points_forecast ON forecast_points(forecast_id, ts);
CREATE INDEX IF NOT EXISTS idx_alert_rules_server       ON alert_rules(server_id);
CREATE INDEX IF NOT EXISTS idx_alerts_rule              ON alerts(rule_id, is_read);
