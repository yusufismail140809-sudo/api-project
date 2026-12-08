from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from databasebackend import get_db
from services import UserService, UserServiceError
from deps import get_current_user
from schemas import UserRegister, TokenResponse, ChangePasswordRequest, ForgotPasswordRequest, ResetPasswordRequest

router = APIRouter(prefix="/auth", tags=["auth"])


def _handle(err: UserServiceError):
    raise HTTPException(status_code=err.status_code, detail=err.message)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister):
    with get_db() as conn:
        svc = UserService(conn)
        try:
            result = svc.register(payload.name, payload.email, payload.password)
        except UserServiceError as e:
            _handle(e)
    return {"message": "Registrasi berhasil", "kode": result["kode"]}


@router.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    with get_db() as conn:
        svc = UserService(conn)
        try:
            token = svc.login(form_data.username, form_data.password)
        except UserServiceError as e:
            _handle(e)
    return TokenResponse(access_token=token)


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["id"],
        "kode": current_user["kode"],
        "name": current_user["name"],
        "email": current_user["email"],
        "role": current_user["role"],
    }

@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        svc = UserService(conn)
        try:
            message = svc.change_password(
                current_user["id"],
                payload.old_password,
                payload.new_password,
            )
        except UserServiceError as e:
            _handle(e)
    return {"message": message}

@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    with get_db() as conn:
        svc = UserService(conn)
        try:
            # Perhatikan: method forgot_password di service itu async, jadi harus di-await
            message = await svc.forgot_password(payload.email)
        except UserServiceError as e:
            _handle(e)
    return {"message": message}

@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):
    with get_db() as conn:
        svc = UserService(conn)
        try:
            message = svc.reset_password(payload.token, payload.new_password)
        except UserServiceError as e:
            _handle(e)
    return {"message": message}