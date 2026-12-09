from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from ..database.db import get_db
from ..models.models import User
from ..core.security import read_token

bearer = HTTPBearer(auto_error=False)

async def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer),
                       db: AsyncSession = Depends(get_db)) -> User:
    if not cred: raise HTTPException(401, "Sign in to continue")
    try: uid = read_token(cred.credentials)
    except Exception: raise HTTPException(401, "Session expired, sign in again")
    u = await db.get(User, uid)
    if not u: raise HTTPException(401, "Account not found")
    return u
