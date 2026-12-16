import hashlib
import os

from sqlalchemy.orm import Session

from models.user import User


class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_username(self, username):
        return self.session.query(User).filter(User.username == username).first()

    def create_admin_if_missing(self):
        if self.session.query(User).count() == 0:
            salt = os.urandom(16).hex()
            password_hash = self._hash_password("admin123", salt)
            user = User(
                username="admin",
                password_hash=password_hash,
                password_salt=salt,
                is_admin=True,
            )
            self.session.add(user)
            self.session.commit()
            self.session.refresh(user)
            return user
        return self.get_by_username("admin")

    def verify_password(self, username, password):
        user = self.get_by_username(username)
        if not user:
            return False
        expected_hash = self._hash_password(password, user.password_salt)
        return user.password_hash == expected_hash

    @staticmethod
    def _hash_password(password, salt):
        return hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            100000,
        ).hex()
