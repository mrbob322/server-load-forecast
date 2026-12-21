// Форматирование значений для таблиц и графика
export function formatTs(iso: string | null | undefined): string {
  if (!iso) return "—";
  return iso.replace("T", " ").slice(0, 16);
}

export function formatNumber(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined) return "—";
  return value.toFixed(digits);
}

export function parseTs(iso: string): number {
  return Date.parse(/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`);
}

export function formatAxis(ms: number): string {
  const d = new Date(ms);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getUTCDate())}.${p(d.getUTCMonth() + 1)} ${p(d.getUTCHours())}:${p(d.getUTCMinutes())}`;
}

export function toApiTs(ms: number): string {
  return new Date(ms).toISOString().slice(0, 19);
}

export function errorText(e: unknown, fallback: string): string {
  return e instanceof Error ? e.message : fallback;
}

export function stepsLabel(n: number): string {
  const last = n % 10;
  const tail = n % 100;
  if (tail >= 11 && tail <= 14) return `${n} шагов`;
  if (last === 1) return `${n} шаг`;
  if (last >= 2 && last <= 4) return `${n} шага`;
  return `${n} шагов`;
}
