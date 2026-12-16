from datetime import datetime

from database.connection import SessionLocal
from repositories.user_repository import UserRepository


class AuthService:
    def __init__(self):
        self.session_factory = SessionLocal

    def authenticate(self, username, password):
        session = self.session_factory()
        try:
            repo = UserRepository(session)
            if repo.verify_password(username, password):
                user = repo.get_by_username(username)
                user.last_login = datetime.utcnow()
                session.commit()
                return {
                    "id": user.id,
                    "username": user.username,
                    "rol": "admin" if user.is_admin else "user",
                }
            return None
        finally:
            session.close()
