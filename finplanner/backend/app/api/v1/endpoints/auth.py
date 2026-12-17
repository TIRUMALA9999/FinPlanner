from fastapi import APIRouter, Depends

from app.schemas.user import Token, UserIn, UserOut
from app.services.auth_service import (
    create_access_token,
    get_current_user,
)
from app.services.auth_service import login_user as service_login_user
from app.services.auth_service import register_user as service_register_user

router = APIRouter()


@router.post("/api/auth/register", response_model=UserOut, status_code=201)
def register_endpoint(data: UserIn):
    return service_register_user(data)


@router.post("/api/auth/login", response_model=Token)
def login_endpoint(data: UserIn):
    return service_login_user(data)


@router.post("/api/auth/refresh", response_model=Token)
def refresh_endpoint(current_user: UserOut = Depends(get_current_user)):
    # Sliding session: a still-valid token belonging to an active user
    # is exchanged for a fresh 30-minute token.
    return Token(
        access_token=create_access_token(data={"sub": current_user.email}),
        token_type="bearer",
    )