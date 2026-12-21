// Экран со списком серверов
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listServerRows } from "../api/servers";
import Header from "../components/Header";
import { formatTs } from "../format";
import { ServerRow } from "../types";

export default function ServersPage() {
  const [rows, setRows] = useState<ServerRow[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    setRows(null);
    listServerRows()
      .then(setRows)
      .catch((e) => setError(e instanceof Error ? e.message : "Не удалось загрузить серверы"));
  }, []);

  useEffect(load, [load]);

  return (
    <>
      <Header title="Мои серверы" />
      <main className="page">
        <div className="toolbar">
          <Link to="/servers/new" className="btn primary">
            + Добавить сервер
          </Link>
        </div>

        {error && (
          <p className="state">
            <span className="error">{error}</span>{" "}
            <button className="link" onClick={load}>
              Повторить
            </button>
          </p>
        )}
        {!error && rows === null && <p className="state">Загрузка…</p>}
        {rows !== null && rows.length === 0 && (
          <p className="state">
            Серверов пока нет. Добавьте сервер или загрузите тестовые данные командой{" "}
            <code>python scripts/seed_data.py</code>.
          </p>
        )}

        {rows !== null && rows.length > 0 && (
          <table className="table">
            <thead>
              <tr>
                <th>Имя</th>
                <th>Хост</th>
                <th className="num">Точек</th>
                <th>Последний замер (UTC)</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {rows.map(({ server, summary }) => (
                <tr key={server.id}>
                  <td>{server.name}</td>
                  <td>{server.hostname ?? "—"}</td>
                  <td className="num">{summary ? summary.points_count : "—"}</td>
                  <td>{formatTs(summary?.last_ts)}</td>
                  <td className="actions">
                    <Link to={`/servers/${server.id}`} className="btn success small">
                      Прогноз
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </main>
    </>
  );
}
