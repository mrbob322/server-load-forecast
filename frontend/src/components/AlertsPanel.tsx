// Панель оповещений: пороговые правила, ручная проверка и список оповещений сервера
import { FormEvent, useCallback, useEffect, useState } from "react";
import { checkNow, createRule, deleteRule, listAlerts, listRules, markAlertRead, updateRule } from "../api/notify";
import { errorText, formatNumber, formatTs } from "../format";
import { Alert, METRICS, MetricName, Rule, Server, metricInfo } from "../types";
import Icon from "./Icon";
import { useToast } from "./Toast";

interface Props {
  server: Server;
  onRulesChanged: () => void;
}

export default function AlertsPanel({ server, onRulesChanged }: Props) {
  const toast = useToast();
  const [rules, setRules] = useState<Rule[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [metric, setMetric] = useState<MetricName>("cpu_percent");
  const [threshold, setThreshold] = useState("80");
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);
  const [checkInfo, setCheckInfo] = useState("");

  const reload = useCallback(async () => {
    try {
      const [r, a] = await Promise.all([listRules(server.id), listAlerts()]);
      setRules(r);
      setAlerts(a.filter((item) => item.server_id === server.id));
    } catch (e) {
      setError(errorText(e, "Не удалось загрузить оповещения"));
    }
  }, [server.id]);

  useEffect(() => {
    reload();
  }, [reload]);

  async function guarded(action: () => Promise<unknown>, changesRules: boolean, message?: string) {
    setError("");
    try {
      await action();
      await reload();
      if (changesRules) onRulesChanged();
      if (message) toast.success(message);
    } catch (e) {
      setError(errorText(e, "Операция не выполнена"));
    }
  }

  function addRule(event: FormEvent) {
    event.preventDefault();
    const value = Number(threshold);
    if (!Number.isFinite(value) || value <= 0) {
      setError("Порог должен быть положительным числом");
      return;
    }
    if (metricInfo(metric).percent && value > 100) {
      setError("Для процентных метрик порог не больше 100");
      return;
    }
    guarded(() => createRule({ server_id: server.id, metric, threshold: value }), true, "Правило добавлено");
  }

  async function runCheck() {
    setChecking(true);
    setError("");
    setCheckInfo("");
    try {
      const r = await checkNow();
      const errors = r.errors.length > 0 ? `, ошибок: ${r.errors.length} (${r.errors[0]})` : "";
      setCheckInfo(`Проверено правил: ${r.checked}, создано оповещений: ${r.alerts_created}${errors}`);
      if (r.alerts_created > 0) toast.info(`Новых оповещений: ${r.alerts_created}`);
      else toast.success("Проверка выполнена, превышений порога нет");
      await reload();
    } catch (e) {
      setError(errorText(e, "Не удалось выполнить проверку"));
    } finally {
      setChecking(false);
    }
  }

  return (
    <section className="panel">
      <h2 className="bar">
        <Icon name="warning" size={16} /> Оповещения
      </h2>
      <div className="panel-body">

      <h3>Пороговые правила</h3>
      {rules.length === 0 && <p className="state">Правил пока нет. Добавьте порог, и система предупредит, если прогноз его превысит.</p>}
      {rules.length > 0 && (
        <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Метрика</th>
              <th className="num">Порог</th>
              <th>Активно</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rules.map((r) => (
              <tr key={r.id}>
                <td>{metricInfo(r.metric).label}</td>
                <td className="num">{r.threshold}</td>
                <td>
                  <input
                    type="checkbox"
                    className="check"
                    checked={r.is_active}
                    aria-label="Правило активно"
                    onChange={() => guarded(() => updateRule(r.id, { is_active: !r.is_active }), true, r.is_active ? "Правило выключено" : "Правило включено")}
                  />
                </td>
                <td className="actions">
                  <button className="btn outline small" onClick={() => guarded(() => deleteRule(r.id), true, "Правило удалено")}>
                    Удалить
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}

      <form className="controls rule-form" onSubmit={addRule}>
        <label>
          Метрика
          <select value={metric} onChange={(e) => setMetric(e.target.value as MetricName)}>
            {METRICS.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Порог
          <input type="number" min={1} step="any" value={threshold} onChange={(e) => setThreshold(e.target.value)} required />
        </label>
        <button className="btn outline" type="submit">
          Добавить правило
        </button>
        <button className="btn primary" type="button" onClick={runCheck} disabled={checking || rules.length === 0}>
          {checking ? "Проверяем…" : "Проверить сейчас"}
        </button>
      </form>
      {checkInfo && <p className="info-line">{checkInfo}</p>}
      {error && <p className="error" role="alert">{error}</p>}

      <h3>Список оповещений</h3>
      {alerts.length === 0 && <p className="state">Оповещений нет.</p>}
      {alerts.length > 0 && (
        <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Создано (UTC)</th>
              <th>Метрика</th>
              <th className="num">Порог</th>
              <th>Ожидается (UTC)</th>
              <th className="num">Прогноз</th>
              <th>Статус</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {alerts.map((a) => (
              <tr key={a.id} className={a.is_read ? "" : "unread"}>
                <td>{formatTs(a.created_at)}</td>
                <td>{metricInfo(a.metric).label}</td>
                <td className="num">{a.threshold}</td>
                <td>{formatTs(a.predicted_ts)}</td>
                <td className="num">{formatNumber(a.predicted_value)}</td>
                <td>{a.is_read ? "прочитано" : "новое"}</td>
                <td className="actions">
                  {!a.is_read && (
                    <button className="btn outline small" onClick={() => guarded(() => markAlertRead(a.id), false, "Оповещение отмечено прочитанным")}>
                      Прочитано
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}
      </div>
    </section>
  );
}
