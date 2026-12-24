// Верхняя панель страницы с именем пользователя и кнопкой выхода
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export default function Header({ title }: { title: string }) {
  const { user, signOut } = useAuth();

  return (
    <header className="header">
      <Link to={user ? "/servers" : "/login"} className="header-title">
        {title}
      </Link>
      {user && (
        <span className="header-user">
          {user.name}
          <button className="header-logout" onClick={signOut}>
            Выйти
          </button>
        </span>
      )}
    </header>
  );
}
