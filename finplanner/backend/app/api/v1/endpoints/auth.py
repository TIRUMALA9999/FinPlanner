from fastapi import APIRouter

from app.schemas.user import Token, UserIn, UserOut
from app.services.auth_service import login_user as service_login_user, register_user as service_register_user

router = APIRouter()


@router.post("/api/auth/register", response_model=UserOut, status_code=201)
def register_endpoint(data: UserIn):
    return service_register_user(data)

@router.post("/api/auth/login", response_model=Token)
def login_endpoint(data: UserIn):
    return service_login_user(data)