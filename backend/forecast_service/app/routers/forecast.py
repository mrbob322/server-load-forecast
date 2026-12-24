from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user_id
from app.ml.models import MODEL_DESCRIPTIONS
from app.repositories import forecast_repository as repo
from app.schemas import (
    CandidateOut, CompareRequest, ForecastOut, ForecastRequest, ForecastShort, ModelInfo,
)
from app.services import forecasting

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


@router.get("/models", response_model=list[ModelInfo])
def list_models():
    """Доступные модели прогнозирования. Режим 'auto' выбирает лучшую по RMSE."""
    return [ModelInfo(name=n, description=d) for n, d in MODEL_DESCRIPTIONS.items()]


@router.post("/compare", response_model=list[CandidateOut])
def compare_models(
    req: CompareRequest, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    """Сравнить все модели на отложенной выборке (последние horizon точек). Ничего не сохраняет."""
    return forecasting.compare(db, user_id, req)


@router.post("/run", response_model=ForecastOut, status_code=status.HTTP_201_CREATED)
def run_forecast(
    req: ForecastRequest, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    """Построить и сохранить прогноз. При model='auto' в ответе есть сравнение моделей (candidates)."""
    return forecasting.run(db, user_id, req)


@router.get("", response_model=list[ForecastShort])
def list_forecasts(
    server_id: int = Query(...), user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    """История прогнозов сервера (новые первыми)."""
    forecasting.get_owned_server_or_404(db, user_id, server_id)
    return repo.list_for_server(db, server_id)


@router.get("/{forecast_id}", response_model=ForecastOut)
def get_forecast(forecast_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    forecast = repo.get_owned_forecast(db, user_id, forecast_id)
    if forecast is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Прогноз не найден")
    return forecast


@router.delete("/{forecast_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_forecast(forecast_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    forecast = repo.get_owned_forecast(db, user_id, forecast_id)
    if forecast is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Прогноз не найден")
    repo.delete(db, forecast)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
