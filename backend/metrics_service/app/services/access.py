from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Server
from app.repositories import server_repository as servers


def get_owned_server(db: Session, user_id: int, server_id: int) -> Server:
    """Сервер текущего пользователя или 404 (чужие серверы не раскрываются)."""
    server = servers.get_owned(db, user_id, server_id)
    if server is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Сервер не найден")
    return server
