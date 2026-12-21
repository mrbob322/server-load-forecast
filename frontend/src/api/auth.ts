// Запросы авторизации
import { request, tokenStorage } from "./client";
import { User } from "../types";

export async function login(email: string, password: string): Promise<void> {
  const form = new URLSearchParams({ username: email, password });
  const data = await request<{ access_token: string }>("/api/auth/login", {
    method: "POST",
    form,
    auth: false,
  });
  tokenStorage.set(data.access_token);
}

export function register(name: string, email: string, password: string): Promise<User> {
  return request<User>("/api/auth/register", {
    method: "POST",
    json: { name, email, password },
    auth: false,
  });
}

export function getMe(): Promise<User> {
  return request<User>("/api/auth/me");
}
