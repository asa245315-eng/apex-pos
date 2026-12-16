import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database.connection import SessionLocal, init_db
from models.user import User
from repositories.user_repository import UserRepository
from services.auth_service import AuthService


class AuthFlowTests(unittest.TestCase):
    def setUp(self):
        init_db()
        session = SessionLocal()
        try:
            session.query(User).all()
        finally:
            session.close()

    def test_admin_user_is_created_when_database_is_empty(self):
        session = SessionLocal()
        try:
            repo = UserRepository(session)
            user = repo.create_admin_if_missing()
            self.assertIsNotNone(user)
            self.assertEqual(user.username, "admin")
            self.assertTrue(repo.get_by_username("admin") is not None)
        finally:
            session.close()

    def test_auth_service_returns_simple_user_data(self):
        service = AuthService()
        user_data = service.authenticate("admin", "admin123")
        self.assertIsInstance(user_data, dict)
        self.assertEqual(user_data["username"], "admin")
        self.assertIn("id", user_data)
        self.assertIn("rol", user_data)


if __name__ == "__main__":
    unittest.main()
