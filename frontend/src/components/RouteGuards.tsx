// Защита страниц: закрытые только для вошедших, страницы входа только для гостей
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export function RequireAuth() {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <p className="state">Загрузка…</p>;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  return <Outlet />;
}

export function GuestOnly() {
  const { user, loading } = useAuth();

  if (loading) return <p className="state">Загрузка…</p>;
  if (user) return <Navigate to="/servers" replace />;
  return <Outlet />;
}
