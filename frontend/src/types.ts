// Типы данных, которые возвращает API
export interface User {
  id: number;
  email: string;
  name: string;
  created_at: string;
}

export interface Server {
  id: number;
  name: string;
  hostname: string | null;
  description: string | null;
  created_at: string;
}

export interface ServerInput {
  name: string;
  hostname: string | null;
  description: string | null;
}

export interface MetricStat {
  avg: number | null;
  max: number | null;
}

export interface Summary {
  points_count: number;
  first_ts: string | null;
  last_ts: string | null;
  cpu_percent: MetricStat;
  ram_percent: MetricStat;
  disk_percent: MetricStat;
  net_mbps: MetricStat;
}

export interface ServerRow {
  server: Server;
  summary: Summary | null;
}

export type MetricName = "cpu_percent" | "ram_percent" | "disk_percent" | "net_mbps";

export interface MetricInfo {
  value: MetricName;
  label: string;
  unit: string;
  percent: boolean;
}

export const METRICS: MetricInfo[] = [
  { value: "cpu_percent", label: "CPU, %", unit: "%", percent: true },
  { value: "ram_percent", label: "RAM, %", unit: "%", percent: true },
  { value: "disk_percent", label: "Диск, %", unit: "%", percent: true },
  { value: "net_mbps", label: "Сеть, Мбит/с", unit: " Мбит/с", percent: false },
];

export function metricInfo(name: string): MetricInfo {
  return METRICS.find((m) => m.value === name) ?? METRICS[0];
}

export interface SeriesPoint {
  ts: string;
  value: number;
}

export interface Series {
  metric: MetricName;
  step_minutes: number;
  points: SeriesPoint[];
}

export interface ForecastPoint {
  ts: string;
  value: number;
  lower: number | null;
  upper: number | null;
}

export interface Candidate {
  model: string;
  mae: number | null;
  rmse: number | null;
  mape: number | null;
  error: string | null;
}

export interface Forecast {
  id: number;
  server_id: number;
  metric: string;
  model: string;
  horizon: number;
  step_minutes: number;
  season: number;
  train_points: number;
  mae: number | null;
  rmse: number | null;
  mape: number | null;
  created_at: string;
  points: ForecastPoint[];
  candidates: Candidate[] | null;
}

export interface ForecastShort {
  id: number;
  server_id: number;
  metric: string;
  model: string;
  horizon: number;
  rmse: number | null;
  created_at: string;
}

export interface ModelInfo {
  name: string;
  description: string;
}

export interface Rule {
  id: number;
  server_id: number;
  metric: string;
  threshold: number;
  is_active: boolean;
  created_at: string;
}

export interface Alert {
  id: number;
  rule_id: number;
  server_id: number;
  server_name: string;
  metric: string;
  threshold: number;
  forecast_id: number | null;
  predicted_ts: string;
  predicted_value: number;
  is_read: boolean;
  created_at: string;
}

export interface CheckResult {
  checked: number;
  alerts_created: number;
  errors: string[];
}
