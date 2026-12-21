from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Server


def list_by_user(db: Session, user_id: int) -> list[Server]:
    return list(db.scalars(select(Server).where(Server.user_id == user_id).order_by(Server.id)))


def get_owned(db: Session, user_id: int, server_id: int) -> Server | None:
    return db.scalar(select(Server).where(Server.id == server_id, Server.user_id == user_id))


def get_by_name(db: Session, user_id: int, name: str) -> Server | None:
    return db.scalar(select(Server).where(Server.user_id == user_id, Server.name == name))


def create(db: Session, user_id: int, **fields) -> Server:
    server = Server(user_id=user_id, **fields)
    db.add(server)
    db.commit()
    db.refresh(server)
    return server


def save(db: Session, server: Server) -> Server:
    db.commit()
    db.refresh(server)
    return server


def delete(db: Session, server: Server) -> None:
    db.delete(server)
    db.commit()
