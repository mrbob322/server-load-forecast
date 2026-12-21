// Экран регистрации
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import Header from "../components/Header";

export default function RegisterPage() {
  const { signUp } = useAuth();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await signUp(name.trim(), email.trim(), password);
      navigate("/servers", { replace: true });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Не удалось зарегистрироваться");
      setBusy(false);
    }
  }

  return (
    <>
      <Header title="Server Load Forecast — Регистрация" />
      <main className="center-page">
        <form className="card auth-card" onSubmit={submit}>
          <h1>Регистрация</h1>
          <input
            type="text"
            placeholder="Имя"
            aria-label="Имя"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={100}
            required
          />
          <input
            type="email"
            placeholder="Почта"
            aria-label="Почта"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            type="password"
            placeholder="Пароль (от 6 символов)"
            aria-label="Пароль"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={6}
            maxLength={72}
            required
          />
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn primary" type="submit" disabled={busy}>
            {busy ? "Создаём…" : "Зарегистрироваться"}
          </button>
        </form>
        <p className="under-card">
          <Link to="/login">Уже есть аккаунт? Войти</Link>
        </p>
      </main>
    </>
  );
}
