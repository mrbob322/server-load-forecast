// Страница сервера: сводка, прогноз нагрузки и оповещения
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client";
import { getServer, getSummary } from "../api/servers";
import AlertsPanel from "../components/AlertsPanel";
import ForecastPanel from "../components/ForecastPanel";
import Icon from "../components/Icon";
import Layout from "../components/Layout";
import { errorText, formatNumber, formatTs } from "../format";
import { MetricStat, Server, Summary } from "../types";

export default function ServerPage() {
  const { id } = useParams();
  const [server, setServer] = useState<Server | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [rulesVersion, setRulesVersion] = useState(0);

  useEffect(() => {
    const serverId = Number(id);
    setServer(null);
    setSummary(null);
    setError("");
    Promise.all([getServer(serverId), getSummary(serverId)])
      .then(([s, sum]) => {
        setServer(s);
        setSummary(sum);
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 404) setError("Сервер не найден");
        else setError(errorText(e, "Не удалось загрузить данные"));
      });
  }, [id]);

  const rows: [string, MetricStat, string][] = summary
    ? [
        ["CPU", summary.cpu_percent, "%"],
        ["RAM", summary.ram_percent, "%"],
        ["Диск", summary.disk_percent, "%"],
        ["Сеть", summary.net_mbps, " Мбит/с"],
      ]
    : [];

  const title = server ? `${server.name} — Прогноз нагрузки` : "Сервер";

  return (
    <Layout
      title={title}
      crumbs={[{ label: "Серверы", to: "/servers" }, { label: server ? server.name : "Сервер" }]}
    >
      <p className="back">
        <Link to="/servers">
          <i className="fa fa-arrow-left" aria-hidden="true" /> К списку серверов
        </Link>
      </p>
      {error && <p className="state error">{error}</p>}
      {!error && !server && <p className="state">Загрузка…</p>}

      {server && summary && (
        <>
          <section className="panel">
            <div className="panel-body server-info">
              <Icon name="pc_1" size={48} />
              <div>
                <p>
                  <b>Хост:</b> {server.hostname ?? "—"} · <b>Описание:</b> {server.description ?? "—"}
                </p>
                <p>
                  <b>Замеров:</b> {summary.points_count} · <b>Период (UTC):</b> {formatTs(summary.first_ts)} —{" "}
                  {formatTs(summary.last_ts)}
                </p>
              </div>
            </div>
          </section>

          <ForecastPanel server={server} summary={summary} rulesVersion={rulesVersion} />
          <AlertsPanel server={server} onRulesChanged={() => setRulesVersion((v) => v + 1)} />

          <details className="panel">
            <summary className="bar">
              <Icon name="cal_1" size={16} /> Сводка по замерам
            </summary>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Метрика</th>
                    <th className="num">Среднее</th>
                    <th className="num">Максимум</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map(([label, stat, unit]) => (
                    <tr key={label}>
                      <td>{label}</td>
                      <td className="num">{stat.avg === null ? "—" : `${formatNumber(stat.avg)}${unit}`}</td>
                      <td className="num">{stat.max === null ? "—" : `${formatNumber(stat.max)}${unit}`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </Layout>
  );
}
