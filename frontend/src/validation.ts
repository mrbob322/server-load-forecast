// Проверки полей форм и оценка надёжности пароля
export function isEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value.trim());
}

export interface PasswordStrength {
  score: 0 | 1 | 2 | 3;
  label: string;
}

export function passwordStrength(password: string): PasswordStrength {
  if (password.length === 0) return { score: 0, label: "" };
  let points = 0;
  if (password.length >= 6) points++;
  if (password.length >= 10) points++;
  if (/[a-zа-я]/.test(password) && /[A-ZА-Я]/.test(password)) points++;
  if (/\d/.test(password) && /[^\dA-Za-zА-Яа-я]/.test(password)) points++;
  if (password.length < 6) return { score: 1, label: "слабый" };
  if (points >= 4) return { score: 3, label: "надёжный" };
  if (points >= 3) return { score: 2, label: "средний" };
  return { score: 1, label: "слабый" };
}
