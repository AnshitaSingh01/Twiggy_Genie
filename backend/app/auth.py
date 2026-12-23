from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .config import JWT_SECRET
from .db import connect

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()

def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode()[:72], hashed.encode())

def make_token(user_id) -> str:
    expiry = datetime.now(timezone.utc) + timedelta(days=7)
    return jwt.encode({"sub": str(user_id), "exp": expiry}, JWT_SECRET, algorithm="HS256")

def user_from_token(token: str):
    """Shared by REST and MCP. Returns the user row, or None."""
    try:
        user_id = jwt.decode(token, JWT_SECRET, algorithms=["HS256"],
                             options={"require": ["sub", "exp"]})["sub"]
    except jwt.InvalidTokenError:
        return None
    with connect() as conn:
        return conn.execute("SELECT * FROM users WHERE id = %s", (user_id,)).fetchone()

bearer = HTTPBearer(auto_error=False)

def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
    user = user_from_token(creds.credentials) if creds else None
    if not user:
        raise HTTPException(401, "Invalid or missing token")
    return user
