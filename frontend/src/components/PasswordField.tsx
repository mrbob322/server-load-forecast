// Поле пароля с кнопкой «показать / скрыть»
import { useState } from "react";

interface Props {
  value: string;
  onChange: (value: string) => void;
  label: string;
  placeholder?: string;
  autoComplete: string;
  maxLength?: number;
  invalid?: boolean;
  describedBy?: string;
  onBlur?: () => void;
}

export default function PasswordField({
  value,
  onChange,
  label,
  placeholder,
  autoComplete,
  maxLength,
  invalid,
  describedBy,
  onBlur,
}: Props) {
  const [shown, setShown] = useState(false);

  return (
    <div className={invalid ? "input-group invalid" : "input-group"}>
      <i className="fa fa-lock" aria-hidden="true" />
      <input
        type={shown ? "text" : "password"}
        aria-label={label}
        placeholder={placeholder}
        autoComplete={autoComplete}
        maxLength={maxLength}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onBlur={onBlur}
        aria-invalid={invalid ? true : undefined}
        aria-describedby={describedBy}
      />
      <button
        type="button"
        className="eye"
        onClick={() => setShown(!shown)}
        aria-label={shown ? "Скрыть пароль" : "Показать пароль"}
        aria-pressed={shown}
        title={shown ? "Скрыть пароль" : "Показать пароль"}
      >
        <i className={shown ? "fa fa-eye-slash" : "fa fa-eye"} aria-hidden="true" />
      </button>
    </div>
  );
}
