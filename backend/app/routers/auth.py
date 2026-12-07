import re
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel
from pymysql.err import IntegrityError

from ..apirouter import ApiRouter
from .. import config
from ..db import conn, q1, x
from ..security import current_user

router = ApiRouter(prefix="/api/auth")
_DUMMY = bcrypt.hashpw(b"not-a-real-password", bcrypt.gensalt()).decode()   # keeps timing equal for unknown emails
_attempts = defaultdict(list)


class Login(BaseModel):
    email: str = ""
    password: str = ""


@router.post("/login")
def login(body: Login, request: Request):
    # Count failures only; successful sign-ins behind a campus NAT do not consume the shared limit.
    ip = request.client.host if request.client else "?"
    email = body.email.strip().lower()
    key = f"login:{ip}"
    now = time.time()
    _attempts[key] = [t for t in _attempts[key] if now - t < 900]
    if len(_attempts[key]) >= 100:
        raise HTTPException(429, "Too many login attempts. Try again in 15 minutes.")

    with conn() as c:
        user = q1(c, "SELECT * FROM users WHERE email = %s", (email,))
    stored = user["password_hash"] if user else _DUMMY
    ok = bcrypt.checkpw(body.password.encode(), stored.encode())    # also verifies hashes made by the Node version
    if not user or not user["active"] or not ok:
        _attempts[key].append(now)
        raise HTTPException(401, "Wrong email or password")
    _attempts.pop(key, None)
    token = jwt.encode({"sub": str(user["id"]), "role": user["role"],
                        "exp": datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRES_HOURS)},
                       config.JWT_SECRET, algorithm="HS256")
    return {"token": token, "user": {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]}}


@router.get("/me")
def me(user: dict = Depends(current_user)):
    """Return the active account's current database-backed identity for session refresh."""
    return user


class ChangePassword(BaseModel):
    current_password: str = ""
    new_password: str = ""


class ContactInfo(BaseModel):
    name: str
    email: str


@router.patch("/profile")
def update_profile(body: ContactInfo, me: dict = Depends(current_user)):
    """Allow a signed-in person to update their own name and contact email."""
    name = body.name.strip()
    email = body.email.strip().lower()
    if not name or len(name) > 120:
        raise HTTPException(400, "Name must be between 1 and 120 characters")
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "Enter a valid email address")
    try:
        with conn() as c:
            x(c, "UPDATE users SET name = %s, email = %s WHERE id = %s",
              (name, email, me["id"]))
            user = q1(c, "SELECT id, name, email, role FROM users WHERE id = %s", (me["id"],))
    except IntegrityError as e:
        if e.args and e.args[0] == 1062:
            raise HTTPException(409, "That email address is already in use")
        raise
    if not user:
        raise HTTPException(404, "Account not found")
    return {"user": user}


@router.post("/change-password")
def change_password(body: ChangePassword, me: dict = Depends(current_user)):
    """Any signed-in person can change their own password; the current one must be right."""
    key = f"pw:{me['id']}"
    now = time.time()
    _attempts[key] = [t for t in _attempts[key] if now - t < 900]
    if len(_attempts[key]) >= 10:
        raise HTTPException(429, "Too many attempts. Try again in 15 minutes.")
    _attempts[key].append(now)
    if len(body.new_password) < 8:
        raise HTTPException(400, "The new password must be at least 8 characters")
    if body.new_password == body.current_password:
        raise HTTPException(400, "The new password must be different from the current one")
    with conn() as c:
        row = q1(c, "SELECT password_hash FROM users WHERE id = %s", (me["id"],))
        if not row or not bcrypt.checkpw(body.current_password.encode(), row["password_hash"].encode()):
            raise HTTPException(400, "The current password is not correct")
        x(c, "UPDATE users SET password_hash = %s WHERE id = %s",
          (bcrypt.hashpw(body.new_password.encode(), bcrypt.gensalt(10)).decode(), me["id"]))
    return {"ok": True}
