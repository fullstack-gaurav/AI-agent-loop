import hmac
from datetime import UTC, datetime, timedelta
import jwt
from config.config import (
    ADMIN_KEY,
    AUDIENCE,
    ISSUER,
    PLATFORM_JWT_SECRET,
    PLATFORM_JWT_TTL_SECONDS,
)
from config.constant import UserRole
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field


class TokenIssueRequest(BaseModel):
    user_id: int
    roles: list[UserRole] = Field(min_length=1)

class TokenResponse(BaseModel):    
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class TokenValidation(BaseModel):    
    user_id: int
    roles: list[UserRole] = Field(min_length=1)
    token_expiry_at: datetime
    token_issued_at: datetime



def require_token_issuer_admin(
    x_platform_admin_key: str | None = Header(default=None),
) -> None:
    expected = ADMIN_KEY
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Token issuer is not configured",
        )
    if x_platform_admin_key is None or not hmac.compare_digest(
        x_platform_admin_key, expected
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")



def issue_access_token(request: TokenIssueRequest) -> TokenResponse:
    secret = PLATFORM_JWT_SECRET
    if not secret:
        raise RuntimeError("PLATFORM_JWT_SECRET must be configured")

    lifetime_seconds = PLATFORM_JWT_TTL_SECONDS
    now = datetime.now(UTC)    
    payload = {
        "user": str(request.user_id),
        "roles": sorted({role.value for role in request.roles}),        
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + timedelta(seconds=lifetime_seconds),
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    return TokenResponse(
        access_token=token,
        expires_in=lifetime_seconds,        
    )


_bearer = HTTPBearer()


def token_validation(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
) -> TokenValidation:
    raw_token = credentials.credentials

    secret = PLATFORM_JWT_SECRET
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT verification is not configured",
        )

    try:
        claims = jwt.decode(
            raw_token,
            secret,
            algorithms=["HS256"],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["user", "roles", "exp", "iat"]},
        )
        return TokenValidation(
            user_id=int(claims["user"]),
            roles=claims["roles"],
            token_expiry_at=datetime.fromtimestamp(int(claims["exp"]), UTC),
            token_issued_at=datetime.fromtimestamp(int(claims["iat"]), UTC),
        )
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
