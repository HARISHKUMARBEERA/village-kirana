import asyncio
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-that-is-at-least-32-characters-long")

from bson import ObjectId
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import jwt

from app.core.config import get_settings
from app.core.security import create_access_token
from app.modules.auth.router import LoginRequest, current_user, login


class AuthenticationTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_credentials_are_rejected(self):
        with patch("app.modules.auth.router.database") as database:
            database.users.find_one = AsyncMock(return_value=None)
            with self.assertRaises(HTTPException) as error:
                await login(LoginRequest(email="missing@example.com", password="incorrect"))
            self.assertEqual(error.exception.status_code, 401)

    async def test_valid_token_returns_user_without_password(self):
        user_id = ObjectId()
        user = {"_id": user_id, "name": "Test", "email": "test@example.com", "role": "customer", "created_at": datetime.now(timezone.utc), "password_hash": "private"}
        with patch("app.modules.auth.router.database") as database:
            database.users.find_one = AsyncMock(return_value=user)
            result = await current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=create_access_token(str(user_id))))
            self.assertEqual(result.id, str(user_id))
            self.assertNotIn("password_hash", result.model_dump())

    async def test_missing_invalid_and_expired_tokens_are_rejected(self):
        settings = get_settings()
        expired = jwt.encode({"sub": str(ObjectId()), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
        for token in (None, "invalid", expired):
            credentials = None if token is None else HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
            with self.subTest(token=token), self.assertRaises(HTTPException) as error:
                await current_user(credentials)
            self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
