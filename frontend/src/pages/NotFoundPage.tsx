// Страница 404
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import Icon from "../components/Icon";
import Layout from "../components/Layout";

export default function NotFoundPage() {
  const { user } = useAuth();

  return (
    <Layout title="Страница не найдена" crumbs={[{ label: "Страница не найдена" }]}>
      <section className="panel">
        <div className="panel-body notfound">
          <Icon name="warning" size={96} />
          <div>
            <h2>Ошибка 404</h2>
            <p>Такой страницы нет. Возможно, адрес набран с ошибкой или сервер был удалён.</p>
            <Link className="btn primary" to={user ? "/servers" : "/login"}>
              <i className="fa fa-arrow-left" aria-hidden="true" /> {user ? "К списку серверов" : "Ко входу"}
            </Link>
          </div>
        </div>
      </section>
    </Layout>
  );
}
