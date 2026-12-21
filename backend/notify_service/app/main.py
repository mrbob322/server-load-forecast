from fastapi import FastAPI

app = FastAPI(
    title="Notify Service",
    description="Оповещения о прогнозируемом превышении порогов нагрузки (Celery). Реализация — день 10.",
)


@app.get("/health", tags=["service"])
def health():
    return {"status": "ok", "service": "notify_service"}
