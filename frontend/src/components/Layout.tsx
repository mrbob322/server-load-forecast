// Общий каркас страницы: шапка, меню, хлебные крошки, заголовок и подвал
import { Fragment, ReactNode, useEffect } from "react";
import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import Icon from "./Icon";
import { useSnow } from "./Snow";

export interface Crumb {
  label: string;
  to?: string;
}

interface Props {
  title: string;
  crumbs?: Crumb[];
  bare?: boolean;
  children: ReactNode;
}

export default function Layout({ title, crumbs = [], bare = false, children }: Props) {
  const { user, signOut } = useAuth();
  const { enabled, toggle } = useSnow();

  useEffect(() => {
    document.title = `${title} — Server Load Forecast`;
  }, [title]);

  return (
    <div className="site">
      <header className="masthead">
        <Link to={user ? "/servers" : "/login"} className="brand">
          <Icon name="perf_center" size={48} />
          <span className="brand-text">
            <span className="brand-name">Server Load Forecast</span>
            <span className="brand-sub">Прогнозирование нагрузки на серверное оборудование</span>
          </span>
        </Link>
      </header>

      <nav className="navbar" aria-label="Главное меню">
        <div className="nav-left">
          {user && (
            <NavLink to="/servers" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
              <Icon name="pc_1" size={16} /> Серверы
            </NavLink>
          )}
        </div>
        <div className="nav-right">
          {user && (
            <span className="nav-user">
              <Icon name="messenger" size={16} /> {user.name}
            </span>
          )}
          {user && (
            <button className="nav-btn header-logout" onClick={signOut}>
              <i className="fa fa-sign-out" aria-hidden="true" /> Выйти
            </button>
          )}
          <button
            className="nav-btn"
            onClick={toggle}
            aria-pressed={enabled}
            title={enabled ? "Выключить снег" : "Включить снег"}
          >
            <i className="fa fa-snowflake-o" aria-hidden="true" />
            <span className="sr-only">{enabled ? "Выключить снег" : "Включить снег"}</span>
          </button>
        </div>
      </nav>

      {!bare && crumbs.length > 0 && (
        <nav className="crumbs" aria-label="Путь по сайту">
          <i className="fa fa-home" aria-hidden="true" />
          {crumbs.map((crumb, index) => (
            <Fragment key={`${crumb.label}-${index}`}>
              <i className="fa fa-angle-right sep" aria-hidden="true" />
              {crumb.to ? <Link to={crumb.to}>{crumb.label}</Link> : <span>{crumb.label}</span>}
            </Fragment>
          ))}
        </nav>
      )}

      {!bare && <h1 className="page-title">{title}</h1>}
      <main className="content">{children}</main>

      <footer className="footer">Server Load Forecast · учебная практика · система прогнозирования нагрузки на серверное оборудование</footer>
    </div>
  );
}
