// Форма добавления сервера
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { createServer } from "../api/servers";
import Icon from "../components/Icon";
import Layout from "../components/Layout";
import { useToast } from "../components/Toast";
import { errorText } from "../format";

export default function ServerFormPage() {
  const navigate = useNavigate();
  const toast = useToast();
  const [name, setName] = useState("");
  const [hostname, setHostname] = useState("");
  const [description, setDescription] = useState("");
  const [touched, setTouched] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const nameError = !name.trim() ? "Введите название сервера" : "";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setTouched(true);
    setError("");
    if (nameError) return;
    setBusy(true);
    try {
      const created = await createServer({
        name: name.trim(),
        hostname: hostname.trim() || null,
        description: description.trim() || null,
      });
      toast.success(`Сервер «${created.name}» добавлен`);
      navigate("/servers");
    } catch (e) {
      setError(errorText(e, "Не удалось добавить сервер"));
      setBusy(false);
    }
  }

  return (
    <Layout title="Новый сервер" crumbs={[{ label: "Серверы", to: "/servers" }, { label: "Новый сервер" }]}>
      <section className="panel narrow-panel">
        <h2 className="bar">
          <Icon name="pc_1" size={16} /> Параметры сервера
        </h2>
        <form className="panel-body form" onSubmit={submit} noValidate>
          <label>
            Название *
            <input
              type="text"
              placeholder="web-01"
              value={name}
              onChange={(e) => setName(e.target.value)}
              onBlur={() => setTouched(true)}
              maxLength={100}
              aria-invalid={touched && nameError ? true : undefined}
              aria-describedby="server-name-error"
            />
          </label>
          <p className="field-error" id="server-name-error">{touched ? nameError : ""}</p>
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
          {error && (
            <p className="error form-error" role="alert">
              <i className="fa fa-exclamation-triangle" aria-hidden="true" /> {error}
            </p>
          )}
          <div className="form-actions">
            <button className="btn primary" type="submit" disabled={busy}>
              {busy ? "Сохраняем…" : "Сохранить"}
            </button>
            <Link to="/servers" className="btn outline">
              Отмена
            </Link>
          </div>
        </form>
      </section>
    </Layout>
  );
}
