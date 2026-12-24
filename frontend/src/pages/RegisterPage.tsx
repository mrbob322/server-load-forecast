// Экран регистрации с проверкой полей на лету
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AuthWindow from "../components/AuthWindow";
import Icon from "../components/Icon";
import Layout from "../components/Layout";
import PasswordField from "../components/PasswordField";
import { useToast } from "../components/Toast";
import { errorText } from "../format";
import { isEmail, passwordStrength } from "../validation";

export default function RegisterPage() {
  const { signUp } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [touched, setTouched] = useState({ name: false, email: false, password: false, repeat: false });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const touch = (field: keyof typeof touched) => () => setTouched((t) => ({ ...t, [field]: true }));
  const strength = passwordStrength(password);

  const nameError = !name.trim() ? "Введите имя" : "";
  const emailError = !email.trim() ? "Введите почту" : !isEmail(email) ? "Некорректная почта, пример: name@mail.ru" : "";
  const passwordError = password.length < 6 ? "Пароль короче 6 символов" : "";
  const repeatError = repeat !== password ? "Пароли не совпадают" : "";
  const valid = !nameError && !emailError && !passwordError && !repeatError;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setTouched({ name: true, email: true, password: true, repeat: true });
    setError("");
    if (!valid) return;
    setBusy(true);
    try {
      const me = await signUp(name.trim(), email.trim(), password);
      toast.success(`Аккаунт создан. Добро пожаловать, ${me.name}!`);
      navigate("/servers", { replace: true });
    } catch (e) {
      setError(errorText(e, "Не удалось зарегистрироваться"));
      setBusy(false);
    }
  }

  return (
    <Layout title="Регистрация" bare>
      <AuthWindow title="Регистрация — Server Load Forecast" icon="messenger">
        <div className="auth-head">
          <Icon name="messenger" size={64} />
          <div>
            <h1>Регистрация</h1>
            <p className="meta">Создайте аккаунт, чтобы добавлять серверы и строить прогнозы</p>
          </div>
        </div>
        <form onSubmit={submit} noValidate>
          <div className={touched.name && nameError ? "input-group invalid" : "input-group"}>
            <i className="fa fa-user" aria-hidden="true" />
            <input
              type="text"
              placeholder="Имя"
              aria-label="Имя"
              autoComplete="name"
              maxLength={100}
              value={name}
              onChange={(e) => setName(e.target.value)}
              onBlur={touch("name")}
              aria-invalid={touched.name && nameError ? true : undefined}
              aria-describedby="reg-name-error"
            />
          </div>
          <p className="field-error" id="reg-name-error">{touched.name ? nameError : ""}</p>

          <div className={touched.email && emailError ? "input-group invalid" : "input-group"}>
            <i className="fa fa-envelope" aria-hidden="true" />
            <input
              type="email"
              placeholder="Почта"
              aria-label="Почта"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onBlur={touch("email")}
              aria-invalid={touched.email && emailError ? true : undefined}
              aria-describedby="reg-email-error"
            />
          </div>
          <p className="field-error" id="reg-email-error">{touched.email ? emailError : ""}</p>

          <PasswordField
            value={password}
            onChange={setPassword}
            label="Пароль"
            placeholder="Пароль (от 6 символов)"
            autoComplete="new-password"
            maxLength={72}
            invalid={touched.password && !!passwordError}
            describedBy="reg-password-error"
            onBlur={touch("password")}
          />
          <p className="field-error" id="reg-password-error">{touched.password ? passwordError : ""}</p>
          {password.length > 0 && (
            <div className={`strength s${strength.score}`} aria-live="polite">
              <span className="bars">
                <i />
                <i />
                <i />
              </span>
              <span className="meta">Надёжность: {strength.label}</span>
            </div>
          )}

          <PasswordField
            value={repeat}
            onChange={setRepeat}
            label="Повторите пароль"
            placeholder="Повторите пароль"
            autoComplete="new-password"
            maxLength={72}
            invalid={touched.repeat && !!repeatError}
            describedBy="reg-repeat-error"
            onBlur={touch("repeat")}
          />
          <p className="field-error" id="reg-repeat-error">{touched.repeat ? repeatError : ""}</p>

          {error && (
            <p className="error form-error" role="alert">
              <i className="fa fa-exclamation-triangle" aria-hidden="true" /> {error}
            </p>
          )}
          <button className="btn primary wide" type="submit" disabled={busy}>
            {busy ? "Создаём…" : "Зарегистрироваться"}
          </button>
        </form>
      </AuthWindow>
      <p className="under-card">
        <Link to="/login">Уже есть аккаунт? Войти</Link>
      </p>
    </Layout>
  );
}
