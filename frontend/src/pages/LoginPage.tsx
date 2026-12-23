// Экран входа
import { FormEvent, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AuthWindow from "../components/AuthWindow";
import Icon from "../components/Icon";
import Layout from "../components/Layout";
import PasswordField from "../components/PasswordField";
import { useToast } from "../components/Toast";
import { errorText } from "../format";
import { isEmail } from "../validation";

export default function LoginPage() {
  const { signIn } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/servers";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [touched, setTouched] = useState({ email: false, password: false });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const emailError = !email.trim() ? "Введите почту" : !isEmail(email) ? "Некорректная почта, пример: name@mail.ru" : "";
  const passwordError = !password ? "Введите пароль" : "";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setTouched({ email: true, password: true });
    setError("");
    if (emailError || passwordError) return;
    setBusy(true);
    try {
      const me = await signIn(email.trim(), password);
      toast.success(`Добро пожаловать, ${me.name}!`);
      navigate(from, { replace: true });
    } catch (e) {
      setError(errorText(e, "Не удалось войти"));
      setBusy(false);
    }
  }

  return (
    <Layout title="Вход" bare>
      <AuthWindow title="Вход — Server Load Forecast" icon="messenger">
        <div className="auth-head">
          <Icon name="perf_center" size={64} />
          <div>
            <h1>Вход в систему</h1>
            <p className="meta">Войдите, чтобы увидеть свои серверы и прогнозы</p>
          </div>
        </div>
        <form onSubmit={submit} noValidate>
          <div className={touched.email && emailError ? "input-group invalid" : "input-group"}>
            <i className="fa fa-envelope" aria-hidden="true" />
            <input
              type="email"
              placeholder="Почта"
              aria-label="Почта"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onBlur={() => setTouched((t) => ({ ...t, email: true }))}
              aria-invalid={touched.email && emailError ? true : undefined}
              aria-describedby="login-email-error"
            />
          </div>
          <p className="field-error" id="login-email-error">{touched.email ? emailError : ""}</p>

          <PasswordField
            value={password}
            onChange={setPassword}
            label="Пароль"
            placeholder="Пароль"
            autoComplete="current-password"
            invalid={touched.password && !!passwordError}
            describedBy="login-password-error"
            onBlur={() => setTouched((t) => ({ ...t, password: true }))}
          />
          <p className="field-error" id="login-password-error">{touched.password ? passwordError : ""}</p>

          {error && (
            <p className="error form-error" role="alert">
              <i className="fa fa-exclamation-triangle" aria-hidden="true" /> {error}
            </p>
          )}
          <button className="btn primary wide" type="submit" disabled={busy}>
            {busy ? "Входим…" : "Войти"}
          </button>
        </form>
      </AuthWindow>
      <p className="under-card">
        <Link to="/register">Нет аккаунта? Зарегистрироваться</Link>
      </p>
    </Layout>
  );
}
