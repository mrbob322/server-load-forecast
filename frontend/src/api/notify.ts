// Запросы к сервису оповещений: правила, оповещения, проверка
import { request } from "./client";
import { Alert, CheckResult, MetricName, Rule } from "../types";

export function listRules(serverId: number): Promise<Rule[]> {
  return request<Rule[]>(`/api/notify/rules?server_id=${serverId}`);
}

export function createRule(data: { server_id: number; metric: MetricName; threshold: number }): Promise<Rule> {
  return request<Rule>("/api/notify/rules", { method: "POST", json: data });
}

export function updateRule(id: number, data: { is_active?: boolean; threshold?: number }): Promise<Rule> {
  return request<Rule>(`/api/notify/rules/${id}`, { method: "PUT", json: data });
}

export function deleteRule(id: number): Promise<void> {
  return request<void>(`/api/notify/rules/${id}`, { method: "DELETE" });
}

export function listAlerts(): Promise<Alert[]> {
  return request<Alert[]>("/api/notify/alerts");
}

export function markAlertRead(id: number): Promise<Alert> {
  return request<Alert>(`/api/notify/alerts/${id}/read`, { method: "PUT" });
}

export function checkNow(): Promise<CheckResult> {
  return request<CheckResult>("/api/notify/check?sync=true", { method: "POST" });
}
