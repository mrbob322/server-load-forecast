// Запросы к сервису метрик: серверы и сводка по замерам
import { request } from "./client";
import { Server, ServerInput, ServerRow, Summary } from "../types";

export function listServers(): Promise<Server[]> {
  return request<Server[]>("/api/servers");
}

export function getServer(id: number): Promise<Server> {
  return request<Server>(`/api/servers/${id}`);
}

export function createServer(data: ServerInput): Promise<Server> {
  return request<Server>("/api/servers", { method: "POST", json: data });
}

export function getSummary(id: number): Promise<Summary> {
  return request<Summary>(`/api/servers/${id}/metrics/summary`);
}

export async function listServerRows(): Promise<ServerRow[]> {
  const servers = await listServers();
  return Promise.all(
    servers.map(async (server) => {
      try {
        return { server, summary: await getSummary(server.id) };
      } catch {
        return { server, summary: null };
      }
    })
  );
}
