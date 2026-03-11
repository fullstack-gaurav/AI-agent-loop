from fastapi import APIRouter, status, HTTPException, Depends
from common.security import issue_access_token, require_token_issuer_admin, TokenIssueRequest, TokenResponse, token_validation
from apps.api.schemas import UserLoginRequest, UserLoginResponse, UserLoginError
from infrastructure.database.client import db_connect
from psycopg.errors import UniqueViolation


auth_router = APIRouter(prefix="/v1", tags=["Authentication"])

@auth_router.post("/auth/token", response_model=TokenResponse)
def issue_token(
    request: TokenIssueRequest,
    _: None = Depends(require_token_issuer_admin),
) -> TokenResponse:
    try:
        return issue_access_token(request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
                            detail=str(exc)) from exc
    
@auth_router.post("/auth/login", response_model=UserLoginResponse)
def user_login(request: UserLoginRequest, _ = Depends(token_validation)):

    try: 
        with db_connect() as conn:
            conn.execute(
                """
                INSERT INTO user_login (user_id, role)
                VALUES (%s, %s)
                """,
                (
                    request.user_id,
                    request.role,
                ))
        return UserLoginResponse(user_id = request.user_id,
                                message = "User has been created",
                                status= status.HTTP_200_OK
                                )        
    except UniqueViolation:
        raise  HTTPException(status_code = status.HTTP_401_UNAUTHORIZED,
                             detail = "User already exists")
    
    except Exception as e:
        raise HTTPException(status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
                             detail = "An internal database error occurred")    