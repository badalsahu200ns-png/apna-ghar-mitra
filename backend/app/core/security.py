import base64
import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional
import bcrypt
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.session import get_db


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def mask_phone(phone: str | None) -> str:
    """Mask phone numbers before logging or public exposure to preserve customer privacy."""
    if not phone:
        return "N/A"
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) <= 4:
        return "****"
    return f"******{digits[-4:]}"


def mask_email(email: str | None) -> str | None:
    """Mask email addresses on public/unauthenticated responses."""
    if not email or "@" not in email:
        return None
    local, domain = email.split("@", 1)
    prefix = local[0] if local else "*"
    return f"{prefix}***@{domain}"


def create_access_token(
    username: str,
    user_id: int,
    role: str = "consultant",
    expires_seconds: Optional[int] = None,
) -> str:
    """Create an HMAC-SHA256 signed bearer token without external JWT dependencies."""
    ttl = expires_seconds if expires_seconds is not None else settings.ACCESS_TOKEN_TTL_SECONDS
    payload = {"sub": username, "uid": user_id, "role": role, "exp": int(time.time()) + ttl}
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii")
    secret = settings.effective_auth_secret.encode("utf-8")
    sig = hmac.new(secret, raw.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        raw, sig = token.split(".", 1)
        secret = settings.effective_auth_secret.encode("utf-8")
        expected = hmac.new(secret, raw.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(raw.encode("ascii")).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def _resolve_bearer_user(authorization: Optional[str], db: Session):
    from app.models.entities import User

    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(User).filter(User.id == payload.get("uid")).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_optional_auth_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Resolve authenticated User from Bearer token; enforce authentication when auth_enforced is True."""
    token_user = _resolve_bearer_user(authorization, db)
    if settings.auth_enforced and not token_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token_user


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Always require a valid Bearer token regardless of environment."""
    token_user = _resolve_bearer_user(authorization, db)
    if not token_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token_user


def require_roles(*allowed_roles: str):
    """Dependency enforcing role-based authorization when an authenticated user or auth_enforced is active."""
    def _checker(user=Depends(get_optional_auth_user)):
        if user is None:
            return None
        user_role = getattr(user, "role", "consultant")
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}.",
            )
        return user

    return _checker
