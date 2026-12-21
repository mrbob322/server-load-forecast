from sqlalchemy.orm import Session

from app.models import User
from app.repositories import user_repository as repo
from app.schemas import UserCreate
from app.services import security


class EmailAlreadyExists(Exception):
    pass


def register(db: Session, data: UserCreate) -> User:
    email = data.email.lower()
    if repo.get_by_email(db, email):
        raise EmailAlreadyExists
    return repo.create(db, email, security.hash_password(data.password), data.name)


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = repo.get_by_email(db, email.lower())
    if user and security.verify_password(password, user.password_hash):
        return user
    return None
