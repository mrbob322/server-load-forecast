"""Заполнение системы тестовыми данными через REST API (по умолчанию — через Nginx на :80).

Создаёт пользователя demo@example.com, три сервера (web-01, db-01, batch-01)
и загружает по 60 суток синтетических замеров (почасовой шаг) для каждого.

    pip install numpy
    python scripts/seed_data.py                      # http://localhost
    python scripts/seed_data.py --days 90 --step 15  # 90 суток, шаг 15 минут
    python scripts/seed_data.py --dry-run            # только сгенерировать, без отправки
"""
import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "forecast_service"))
from app.ml.synthetic import generate_server  # noqa: E402

SERVERS = [
    ("web-01", "web", "Веб-сервер: дневной пик, тихие выходные"),
    ("db-01", "db", "Сервер БД: ровная нагрузка, много памяти"),
    ("batch-01", "batch", "Ночные пакетные задачи"),
]


def call(base, method, path, body=None, token=None, form=False):
    headers = {}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, (json.loads(raw) if raw else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost")
    ap.add_argument("--email", default="demo@example.com")
    ap.add_argument("--password", default="demo123")
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--step", type=int, default=60, help="шаг замеров, минут")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    datasets = {}
    for i, (name, profile, _) in enumerate(SERVERS):
        ts, series = generate_server(profile, days=args.days, step_minutes=args.step, seed=100 + i)
        datasets[name] = (ts, series)
        print(f"{name}: {len(ts)} точек, CPU {series['cpu_percent'].min():.1f}..{series['cpu_percent'].max():.1f} %")
    if args.dry_run:
        return

    status, _ = call(args.base, "POST", "/api/auth/register",
                     {"email": args.email, "password": args.password, "name": "Demo"})
    print("register:", status, "(409 — пользователь уже есть)" if status == 409 else "")
    status, tok = call(args.base, "POST", "/api/auth/login",
                       {"username": args.email, "password": args.password}, form=True)
    if status != 200:
        sys.exit(f"Не удалось войти: {status} {tok}")
    token = tok["access_token"]

    for name, _, description in SERVERS:
        status, srv = call(args.base, "POST", "/api/servers",
                           {"name": name, "hostname": f"{name}.example.local", "description": description}, token)
        if status == 409:
            _, all_servers = call(args.base, "GET", "/api/servers", token=token)
            srv = next(s for s in all_servers if s["name"] == name)
        elif status != 201:
            sys.exit(f"Не удалось создать сервер {name}: {status} {srv}")

        ts, series = datasets[name]
        inserted = 0
        for start in range(0, len(ts), 2000):
            points = [
                {"ts": ts[j].isoformat(), **{k: round(float(v[j]), 2) for k, v in series.items()}}
                for j in range(start, min(start + 2000, len(ts)))
            ]
            status, res = call(args.base, "POST", f"/api/servers/{srv['id']}/metrics", {"points": points}, token)
            if status != 201:
                sys.exit(f"Ошибка загрузки метрик {name}: {status} {res}")
            inserted += res["inserted"]
        print(f"{name} (id={srv['id']}): загружено {inserted} из {len(ts)} точек")
    print(f"Готово. Войти: {args.email} / {args.password}")


if __name__ == "__main__":
    main()
