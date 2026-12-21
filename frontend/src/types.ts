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
