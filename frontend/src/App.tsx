// Маршруты приложения
import { Navigate, Route, Routes } from "react-router-dom";
import { GuestOnly, RequireAuth } from "./components/RouteGuards";
import LoginPage from "./pages/LoginPage";
import NotFoundPage from "./pages/NotFoundPage";
import RegisterPage from "./pages/RegisterPage";
import ServerFormPage from "./pages/ServerFormPage";
import ServerPage from "./pages/ServerPage";
import ServersPage from "./pages/ServersPage";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/servers" replace />} />
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>
      <Route element={<RequireAuth />}>
        <Route path="/servers" element={<ServersPage />} />
        <Route path="/servers/new" element={<ServerFormPage />} />
        <Route path="/servers/:id" element={<ServerPage />} />
      </Route>
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
