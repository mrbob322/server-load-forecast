// Форма добавления сервера
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createServer } from "../api/servers";
import Header from "../components/Header";

export default function ServerFormPage() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [hostname, setHostname] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await createServer({
        name: name.trim(),
        hostname: hostname.trim() || null,
        description: description.trim() || null,
      });
      navigate("/servers");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не удалось добавить сервер");
      setBusy(false);
    }
  }

  return (
    <>
      <Header title="Новый сервер" />
      <main className="page narrow">
        <form className="card form" onSubmit={submit}>
          <label>
            Название *
            <input
              type="text"
              placeholder="web-01"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={100}
              required
            />
          </label>
          <label>
            Хост
            <input
              type="text"
              placeholder="web-01.example.local"
              value={hostname}
              onChange={(e) => setHostname(e.target.value)}
              maxLength={255}
            />
          </label>
          <label>
            Описание
            <textarea
              rows={3}
              placeholder="Для чего используется сервер"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <div className="form-actions">
            <button className="btn primary" type="submit" disabled={busy}>
              {busy ? "Сохраняем…" : "Сохранить"}
            </button>
            <Link to="/servers" className="btn outline">
              Отмена
            </Link>
          </div>
        </form>
      </main>
    </>
  );
}
