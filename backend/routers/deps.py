"""
SAFER Authentication & Authorization Dependencies.

Provides reusable FastAPI dependencies for JWT authentication, role-based
access control, case-level authorization, and audit logging throughout
the router layer.
"""

import logging
import uuid
from datetime import datetime
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import get_db
from models.user import User
from models.case import CaseAssignment
from models.audit import AuditLog

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# OAuth2 scheme – the tokenUrl must match the login endpoint path
# ---------------------------------------------------------------------------
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ---------------------------------------------------------------------------
# Current-user resolution
# ---------------------------------------------------------------------------
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Decode the JWT bearer token and return the corresponding User row.

    Raises:
        HTTPException 401 – token is missing, expired, or references a
        non-existent user.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        user_id: Optional[int] = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalars().first()
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the authenticated user account is still active.

    Raises:
        HTTPException 403 – the account has been deactivated.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated",
        )
    return current_user


# ---------------------------------------------------------------------------
# Role-based access
# ---------------------------------------------------------------------------
def require_role(*roles: str):
    """Return a FastAPI dependency that restricts access to the given roles.

    Usage::

        @router.get("/admin-only", dependencies=[Depends(require_role("admin"))])
        async def admin_view(): ...
    """

    async def _role_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not authorized. "
                       f"Required: {', '.join(roles)}",
            )
        return current_user

    return _role_checker


# ---------------------------------------------------------------------------
# Case-level authorization
# ---------------------------------------------------------------------------
async def check_case_access(
    case_id: int,
    user: User,
    db: AsyncSession,
) -> bool:
    """Return ``True`` if *user* may access *case_id*.

    Admins have unrestricted access.  Other users must have an active
    ``CaseAssignment`` row for the case.

    Raises:
        HTTPException 403 – when the user has no access.
    """
    if user.role == "admin":
        return True

    result = await db.execute(
        select(CaseAssignment).where(
            CaseAssignment.case_id == case_id,
            CaseAssignment.user_id == user.id,
        )
    )
    assignment = result.scalars().first()
    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this case",
        )
    return True


# ---------------------------------------------------------------------------
# Audit logging helper
# ---------------------------------------------------------------------------
async def log_audit(
    db: AsyncSession,
    actor_id: int,
    activity: str,
    details: str = "",
    ip_address: str = "",
) -> None:
    """Create a new ``AuditLog`` entry and flush it to the database."""
    entry = AuditLog(
        event_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
        actor_id=actor_id,
        activity=activity,
        details=details,
        ip_address=ip_address,
        timestamp=datetime.utcnow(),
    )
    db.add(entry)
    await db.flush()
    logger.info(
        "AUDIT | actor=%s activity=%s details=%s",
        actor_id,
        activity,
        details[:120],
    )
