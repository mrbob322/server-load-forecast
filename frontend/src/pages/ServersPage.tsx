// Экран со списком серверов в виде списка тем форума
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listServerRows } from "../api/servers";
import Icon from "../components/Icon";
import Layout from "../components/Layout";
import { errorText, formatTs } from "../format";
import { ServerRow } from "../types";

export default function ServersPage() {
  const [rows, setRows] = useState<ServerRow[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    setRows(null);
    listServerRows()
      .then(setRows)
      .catch((e) => setError(errorText(e, "Не удалось загрузить серверы")));
  }, []);

  useEffect(load, [load]);

  return (
    <Layout title="Мои серверы" crumbs={[{ label: "Серверы" }]}>
      <div className="toolbar">
        <Link to="/servers/new" className="btn primary">
          <i className="fa fa-plus" aria-hidden="true" /> Добавить сервер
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
        <section className="panel">
          <div className="panel-body empty">
            <Icon name="pc_1" size={64} />
            <p>
              Серверов пока нет. Добавьте сервер или загрузите тестовые данные командой <code>python scripts/seed_data.py</code>.
            </p>
          </div>
        </section>
      )}

      {rows !== null && rows.length > 0 && (
        <section className="panel">
          <div className="table-wrap">
            <table className="table topics">
              <thead>
                <tr>
                  <th>Серверы</th>
                  <th className="num">Замеров</th>
                  <th>Последний замер (UTC)</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {rows.map(({ server, summary }) => (
                  <tr key={server.id}>
                    <td className="topic-cell">
                      <Icon name="pc_1" size={40} />
                      <div>
                        <Link to={`/servers/${server.id}`} className="topic-title">
                          {server.name}
                        </Link>
                        <div className="meta">
                          {server.hostname ?? "—"}
                          {server.description ? ` » ${server.description}` : ""}
                        </div>
                      </div>
                    </td>
                    <td className="num" data-label="Замеров">{summary ? summary.points_count : "—"}</td>
                    <td data-label="Последний замер">{formatTs(summary?.last_ts)}</td>
                    <td className="actions">
                      <Link to={`/servers/${server.id}`} className="btn success small">
                        <i className="fa fa-line-chart" aria-hidden="true" /> Прогноз
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </Layout>
  );
}
