// Запросы к сервису прогнозирования
import { request } from "./client";
import { Forecast, ForecastShort, MetricName, ModelInfo } from "../types";

export interface RunParams {
  server_id: number;
  metric: MetricName;
  horizon: number;
  model: string;
}

export function listModels(): Promise<ModelInfo[]> {
  return request<ModelInfo[]>("/api/forecast/models");
}

export function runForecast(params: RunParams): Promise<Forecast> {
  return request<Forecast>("/api/forecast/run", { method: "POST", json: { ...params, step_minutes: 60 } });
}

export function listForecasts(serverId: number): Promise<ForecastShort[]> {
  return request<ForecastShort[]>(`/api/forecast?server_id=${serverId}`);
}

export function getForecast(id: number): Promise<Forecast> {
  return request<Forecast>(`/api/forecast/${id}`);
}

export function deleteForecast(id: number): Promise<void> {
  return request<void>(`/api/forecast/${id}`, { method: "DELETE" });
}
