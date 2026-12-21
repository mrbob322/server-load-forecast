// Карточка сервера со сводкой по замерам; график и прогноз добавляются на следующем этапе
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client";
import { getServer, getSummary } from "../api/servers";
import Header from "../components/Header";
import { formatNumber, formatTs } from "../format";
import { Server, Summary } from "../types";

export default function ServerPage() {
  const { id } = useParams();
  const [server, setServer] = useState<Server | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");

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
        else setError(e instanceof Error ? e.message : "Не удалось загрузить данные");
      });
  }, [id]);

  const metrics: [string, Summary["cpu_percent"], string][] = summary
    ? [
        ["CPU", summary.cpu_percent, "%"],
        ["RAM", summary.ram_percent, "%"],
        ["Диск", summary.disk_percent, "%"],
        ["Сеть", summary.net_mbps, " Мбит/с"],
      ]
    : [];

  return (
    <>
      <Header title={server ? `${server.name} — сервер` : "Сервер"} />
      <main className="page">
        <p>
          <Link to="/servers">← К списку серверов</Link>
        </p>
        {error && <p className="state error">{error}</p>}
        {!error && !server && <p className="state">Загрузка…</p>}

        {server && summary && (
          <>
            <section className="card info">
              <p>
                <b>Хост:</b> {server.hostname ?? "—"}
              </p>
              <p>
                <b>Описание:</b> {server.description ?? "—"}
              </p>
              <p>
                <b>Замеров:</b> {summary.points_count}
              </p>
              <p>
                <b>Период (UTC):</b> {formatTs(summary.first_ts)} — {formatTs(summary.last_ts)}
              </p>
            </section>

            <table className="table">
              <thead>
                <tr>
                  <th>Метрика</th>
                  <th className="num">Среднее</th>
                  <th className="num">Максимум</th>
                </tr>
              </thead>
              <tbody>
                {metrics.map(([label, stat, unit]) => (
                  <tr key={label}>
                    <td>{label}</td>
                    <td className="num">{stat.avg === null ? "—" : `${formatNumber(stat.avg)}${unit}`}</td>
                    <td className="num">{stat.max === null ? "—" : `${formatNumber(stat.max)}${unit}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <p className="state">График истории, прогноз и сравнение моделей появятся на следующем этапе.</p>
          </>
        )}
      </main>
    </>
  );
}
