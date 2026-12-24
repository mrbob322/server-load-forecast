from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user_id
from app.repositories import server_repository as repo
from app.schemas import ServerCreate, ServerOut, ServerUpdate
from app.services.access import get_owned_server

router = APIRouter(prefix="/api/servers", tags=["servers"])


@router.post("", response_model=ServerOut, status_code=status.HTTP_201_CREATED)
def create_server(data: ServerCreate, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    """Добавить сервер для наблюдения."""
    if repo.get_by_name(db, user_id, data.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Сервер с таким именем уже есть")
    return repo.create(db, user_id, **data.model_dump())


@router.get("", response_model=list[ServerOut])
def list_servers(user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    """Список серверов текущего пользователя."""
    return repo.list_by_user(db, user_id)


@router.get("/{server_id}", response_model=ServerOut)
def get_server(server_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    return get_owned_server(db, user_id, server_id)


@router.put("/{server_id}", response_model=ServerOut)
def update_server(
    server_id: int, data: ServerUpdate,
    user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db),
):
    server = get_owned_server(db, user_id, server_id)
    changes = data.model_dump(exclude_unset=True)
    new_name = changes.get("name")
    if new_name and new_name != server.name and repo.get_by_name(db, user_id, new_name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Сервер с таким именем уже есть")
    for field, value in changes.items():
        setattr(server, field, value)
    return repo.save(db, server)


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_server(server_id: int, user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    """Удалить сервер вместе со всеми его метриками и прогнозами (каскадно)."""
    repo.delete(db, get_owned_server(db, user_id, server_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
