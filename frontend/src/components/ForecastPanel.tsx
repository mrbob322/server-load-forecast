// Панель прогноза: параметры, график, сравнение моделей и история прогнозов
import { useCallback, useEffect, useMemo, useState } from "react";
import { deleteForecast, getForecast, listForecasts, listModels, runForecast } from "../api/forecast";
import { getSeries } from "../api/metrics";
import { listRules } from "../api/notify";
import { errorText, formatNumber, formatTs, parseTs, stepsLabel, toApiTs } from "../format";
import { Forecast, ForecastShort, METRICS, MetricName, ModelInfo, Rule, SeriesPoint, Server, Summary, metricInfo } from "../types";
import Icon from "./Icon";
import LineChart from "./LineChart";
import { useToast } from "./Toast";

interface Props {
  server: Server;
  summary: Summary;
  rulesVersion: number;
}

const HORIZONS = [24, 48, 72, 168];
const DEFAULT_MODELS: ModelInfo[] = [
  { name: "holt_winters", description: "" },
  { name: "seasonal_naive", description: "" },
  { name: "seasonal_ar", description: "" },
  { name: "moving_average", description: "" },
];
const HOUR = 3600e3;

export default function ForecastPanel({ server, summary, rulesVersion }: Props) {
  const toast = useToast();
  const [metric, setMetric] = useState<MetricName>("cpu_percent");
  const [horizon, setHorizon] = useState(72);
  const [model, setModel] = useState("auto");
  const [models, setModels] = useState<ModelInfo[]>(DEFAULT_MODELS);
  const [result, setResult] = useState<Forecast | null>(null);
  const [history, setHistory] = useState<SeriesPoint[]>([]);
  const [rules, setRules] = useState<Rule[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [savedOpen, setSavedOpen] = useState(false);
  const [saved, setSaved] = useState<ForecastShort[] | null>(null);

  const info = metricInfo(metric);
  const historyHours = Math.max(96, (result ? result.horizon : horizon) * 3);
  const lastTs = summary.last_ts;
  const resultFirstTs = result ? result.points[0]?.ts : null;

  useEffect(() => {
    listModels()
      .then(setModels)
      .catch(() => setModels(DEFAULT_MODELS));
  }, []);

  useEffect(() => {
    listRules(server.id)
      .then(setRules)
      .catch(() => setRules([]));
  }, [server.id, rulesVersion]);

  useEffect(() => {
    if (!lastTs) {
      setHistory([]);
      return;
    }
    let cancelled = false;
    const endMs = resultFirstTs ? parseTs(resultFirstTs) : parseTs(lastTs) + HOUR;
    const to = resultFirstTs ? toApiTs(endMs) : undefined;
    getSeries(server.id, metric, 60, toApiTs(endMs - historyHours * HOUR), to)
      .then((series) => {
        if (!cancelled) setHistory(series.points);
      })
      .catch((e) => {
        if (!cancelled) setError(errorText(e, "Не удалось загрузить историю"));
      });
    return () => {
      cancelled = true;
    };
  }, [server.id, metric, lastTs, resultFirstTs, historyHours]);

  const refreshSaved = useCallback(() => {
    listForecasts(server.id)
      .then(setSaved)
      .catch((e) => setError(errorText(e, "Не удалось загрузить историю прогнозов")));
  }, [server.id]);

  useEffect(() => {
    if (savedOpen) refreshSaved();
  }, [savedOpen, refreshSaved]);

  const thresholds = useMemo(
    () => rules.filter((r) => r.is_active && r.metric === metric).map((r) => r.threshold),
    [rules, metric]
  );

  const candidates = useMemo(() => {
    if (!result) return [];
    if (!result.candidates) {
      return [{ model: result.model, mae: result.mae, rmse: result.rmse, mape: result.mape, error: null }];
    }
    return [...result.candidates].sort((a, b) => (a.rmse ?? Infinity) - (b.rmse ?? Infinity));
  }, [result]);

  function changeMetric(value: MetricName) {
    setMetric(value);
    setResult(null);
    setError("");
  }

  async function build() {
    setBusy(true);
    setError("");
    try {
      const forecast = await runForecast({ server_id: server.id, metric, horizon, model });
      setResult(forecast);
      toast.success(`Прогноз построен, модель: ${forecast.model}`);
      if (savedOpen) refreshSaved();
    } catch (e) {
      setError(errorText(e, "Не удалось построить прогноз"));
    } finally {
      setBusy(false);
    }
  }

  async function showSaved(id: number) {
    setError("");
    try {
      const forecast = await getForecast(id);
      setMetric(forecast.metric as MetricName);
      setHorizon(forecast.horizon);
      setResult(forecast);
    } catch (e) {
      setError(errorText(e, "Не удалось открыть прогноз"));
    }
  }

  async function removeSaved(id: number) {
    setError("");
    try {
      await deleteForecast(id);
      if (result?.id === id) setResult(null);
      toast.info("Прогноз удалён");
      refreshSaved();
    } catch (e) {
      setError(errorText(e, "Не удалось удалить прогноз"));
    }
  }

  const horizonOptions = HORIZONS.includes(horizon) ? HORIZONS : [...HORIZONS, horizon].sort((a, b) => a - b);
  const modelNames = ["auto", ...models.map((m) => m.name)];

  return (
    <section className="panel">
      <h2 className="bar">
        <Icon name="perf_center" size={16} /> Прогноз нагрузки
      </h2>
      <div className="panel-body">
      <div className="controls">
        <label>
          Метрика
          <select value={metric} onChange={(e) => changeMetric(e.target.value as MetricName)}>
            {METRICS.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Горизонт
          <select value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
            {horizonOptions.map((h) => (
              <option key={h} value={h}>
                {stepsLabel(h)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Модель
          <select value={model} onChange={(e) => setModel(e.target.value)}>
            {modelNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <button className="btn primary" onClick={build} disabled={busy || !lastTs}>
          {busy ? "Строим…" : "Построить"}
        </button>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {!lastTs && <p className="state">У сервера нет замеров. Загрузите данные, чтобы построить прогноз.</p>}

      {lastTs && (
        <div className="forecast-grid">
          <LineChart
            history={history}
            forecast={result ? result.points : []}
            thresholds={thresholds}
            unit={info.unit}
            percent={info.percent}
          />
          <aside className="compare">
            <h3>Сравнение моделей (RMSE)</h3>
            {!result && <p className="state">Нажмите «Построить», чтобы сравнить модели на отложенной выборке.</p>}
            {result && (
              <ul>
                {candidates.map((c) => (
                  <li key={c.model} className={c.model === result.model ? "best" : ""}>
                    <span>{c.model}</span>
                    <span title={c.error ?? undefined}>
                      {c.rmse === null ? "ошибка" : formatNumber(c.rmse, 2)}
                      {c.model === result.model && " ★"}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </aside>
        </div>
      )}

      {result && (
        <p className="quality">
          Выбрана модель: <b>{result.model}</b> · MAE {formatNumber(result.mae, 2)} · RMSE {formatNumber(result.rmse, 2)} · MAPE{" "}
          {formatNumber(result.mape, 1)} % · обучающая выборка {result.train_points} точек
        </p>
      )}

      <button className="btn outline" onClick={() => setSavedOpen(!savedOpen)}>
        История прогнозов {savedOpen ? "▾" : "▸"}
      </button>
      {savedOpen && (
        <div className="saved">
          {saved === null && <p className="state">Загрузка…</p>}
          {saved !== null && saved.length === 0 && <p className="state">Сохранённых прогнозов пока нет.</p>}
          {saved !== null && saved.length > 0 && (
            <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>№</th>
                  <th>Метрика</th>
                  <th>Модель</th>
                  <th className="num">Горизонт</th>
                  <th className="num">RMSE</th>
                  <th>Создан (UTC)</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {saved.map((f) => (
                  <tr key={f.id}>
                    <td>{f.id}</td>
                    <td>{metricInfo(f.metric).label}</td>
                    <td>{f.model}</td>
                    <td className="num">{f.horizon}</td>
                    <td className="num">{formatNumber(f.rmse, 2)}</td>
                    <td>{formatTs(f.created_at)}</td>
                    <td className="actions">
                      <button className="btn success small" onClick={() => showSaved(f.id)}>
                        Показать
                      </button>{" "}
                      <button className="btn outline small" onClick={() => removeSaved(f.id)}>
                        Удалить
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          )}
        </div>
      )}
      </div>
    </section>
  );
}
