// Запрос временного ряда метрики
import { request } from "./client";
import { MetricName, Series } from "../types";

export function getSeries(
  serverId: number,
  metric: MetricName,
  stepMinutes: number,
  dateFrom?: string,
  dateTo?: string
): Promise<Series> {
  const query = new URLSearchParams({ metric, step_minutes: String(stepMinutes) });
  if (dateFrom) query.set("date_from", dateFrom);
  if (dateTo) query.set("date_to", dateTo);
  return request<Series>(`/api/servers/${serverId}/metrics?${query.toString()}`);
}
