import math
import secrets
from datetime import datetime, timedelta, timezone
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from config import (
    MAIL_USERNAME, MAIL_PASSWORD, MAIL_FROM, MAIL_PORT, 
    MAIL_SERVER, MAIL_STARTTLS, MAIL_SSL_TLS
)
from typing import Optional
from databasebackend import get_db
from repositories import UserRepository
from security import hash_password, verify_password, create_access_token

conf = ConnectionConfig(
    MAIL_USERNAME=MAIL_USERNAME,
    MAIL_PASSWORD=MAIL_PASSWORD,
    MAIL_FROM=MAIL_FROM,
    MAIL_PORT=MAIL_PORT,
    MAIL_SERVER=MAIL_SERVER,
    MAIL_STARTTLS=MAIL_STARTTLS,
    MAIL_SSL_TLS=MAIL_SSL_TLS,
    USE_CREDENTIALS=True
)

class UserServiceError(Exception):
    """Error dari business logic, akan diterjemahkan jadi HTTP di router."""
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


class UserService:
    def __init__(self, conn):
        self.conn = conn
        self.repo = UserRepository(conn)

    # --- REGISTER ---
    def register(self, name: str, email: str, password: str) -> dict:
        if self.repo.get_by_email(email):
            raise UserServiceError("Email sudah terdaftar", 400)

        user_id = self.repo.create(
            name=name,
            email=email,
            password_hash=hash_password(password),
        )
        return {"id": user_id, "kode": f"USR-{user_id:03d}"}

    # --- LOGIN ---
    def login(self, email: str, password: str) -> str:
        user = self.repo.get_by_email(email)
        if not user or not user["password_hash"]:
            raise UserServiceError("Kredensial tidak valid", 401)
        if not verify_password(password, user["password_hash"]):
            raise UserServiceError("Kredensial tidak valid", 401)
        return create_access_token({"sub": str(user["id"]), "role": user["role"]})

    # --- CHANGE PASSWORD ---
    def change_password(self, user_id: int, old_password: str, new_password: str) -> str:
        """
        Ganti password user.
        - Verifikasi old_password cocok dengan hash di DB.
        - Hash new_password, simpan ke DB.
        Return: pesan sukses (str).
        Raise: UserServiceError kalau user gak ada / old_password salah.
        """
        user = self.repo.get_by_id(user_id)
        if not user:
            raise UserServiceError("User gak ketemu", 404)

        if not user.get("password_hash"):
            raise UserServiceError("User ini gak punya password (dibuat admin?)", 400)

        if not verify_password(old_password, user["password_hash"]):
            raise UserServiceError("Password lama salah", 401)

        if old_password == new_password:
            raise UserServiceError("Password baru gak boleh sama dengan password lama", 400)

        new_hash = hash_password(new_password)
        if not self.repo.update_password(user_id, new_hash):
            raise UserServiceError("Gagal update password", 500)

        return "Password berhasil diubah"
    
        # --- FORGOT PASSWORD ---
    async def forgot_password(self, email: str) -> str:
        user = self.repo.get_by_email(email)
        if not user:
            # DEMI KEAMANAN: Tetap balikin pesan sukses walau email nggak ada.
            # Biar hacker nggak bisa nebak-nebak email siapa aja yang terdaftar.
            return "Jika email terdaftar, link reset password telah dikirim."

        self.repo.delete_tokens_by_user_id(user["id"])
        
        # 1. Bikin token acak (URL-safe, aman)
        token = secrets.token_urlsafe(32)
        
        # 2. Set waktu expired (misal 15 menit dari sekarang)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        # 3. Simpan token ke DB
        self.repo.save_reset_token(user["id"], token, expires_at)

        # 4. Kirim email
        reset_link = f"http://localhost:8000/auth/reset-password?token={token}"
        html = f"""
        <h3>Reset Password</h3>
        <p>Halo {user['name']}, klik link di bawah ini untuk mereset password Anda:</p>
        <a href="{reset_link}">Reset Password</a>
        <p>Link ini berlaku selama 15 menit.</p>
        """
        message = MessageSchema(
            subject="Reset Password - API Project",
            recipients=[email],
            body=html,
            subtype="html"
        )
        
        fm = FastMail(conf)
        await fm.send_message(message)

        return "Jika email terdaftar, link reset password telah dikirim."

    # --- RESET PASSWORD ---
    def reset_password(self, token: str, new_password: str) -> str:
        # 1. Cek token di DB
        token_data = self.repo.get_reset_token(token)
        if not token_data:
            raise UserServiceError("Token tidak valid atau sudah dipakai", 400)

        # 2. Cek expired
        now = datetime.now(timezone.utc)
        if token_data["expires_at"].astimezone(timezone.utc) < now:
            self.repo.delete_reset_token(token)
            raise UserServiceError("Token sudah expired", 400)

        # 3. Hash password baru & update
        new_hash = hash_password(new_password)
        self.repo.update_password(token_data["user_id"], new_hash)

        # 4. Hapus token biar nggak bisa dipakai lagi
        self.repo.delete_reset_token(token)

        return "Password berhasil direset. Silakan login dengan password baru."

    # --- LIST (pagination) ---
    def list_users(self, page: int, size: int, search: str) -> dict:
        rows, total = self.repo.list_paginated(page, size, search)
        total_pages = math.ceil(total / size) if total > 0 else 1
        return {
            "meta": {
                "page": page,
                "size": size,
                "total_records": total,
                "total_pages": total_pages,
            },
            "data": rows,
        }

    # --- GET ONE ---
    def get_user(self, user_id: int) -> dict:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise UserServiceError("User gak ketemu", 404)
        return user

    def get_admins(self) -> list:
        return self.repo.get_admins()

    # --- CREATE (admin-style, tanpa password) ---
    def create_user(self, name: str, email: str, requester: dict) -> dict:
        if requester.get("role") != "admin":
            raise UserServiceError("Cuma admin yang boleh bikin user", 403)
        if self.repo.get_by_email(email):
            raise UserServiceError("Email udah dipake", 400)
        user_id = self.repo.create(name=name, email=email)
        return self.repo.get_by_id(user_id)

    # --- UPDATE (full) ---
    def update_user(self, user_id: int, name: str, email: str, requester: dict) -> dict:
        if requester["id"] != user_id and requester.get("role") != "admin":
            raise UserServiceError("Gak boleh update user lain", 403)
        existing = self.repo.get_by_id(user_id)
        if not existing:
            raise UserServiceError("User gak ketemu", 404)

        # email dipakai orang lain?
        other = self.repo.get_by_email(email)
        if other and other["id"] != user_id:
            raise UserServiceError("Email dipake orang lain", 400)

        self.repo.update(user_id, name=name, email=email)
        return self.repo.get_by_id(user_id)

    # --- PATCH (partial) ---
    def patch_user(
        self,
        user_id: int,
        name: Optional[str] = None,
        email: Optional[str] = None,
        requester: dict = None,
    ) -> dict:
        if requester["id"] != user_id and requester.get("role") != "admin":
            raise UserServiceError("Gak boleh update user lain", 403)
        if email:
            other = self.repo.get_by_email(email)
            if other and other["id"] != user_id:
                raise UserServiceError("Email dipake orang lain", 400)
        if not self.repo.update(user_id, name=name, email=email):
            raise UserServiceError("User gak ketemu", 404)
        return self.repo.get_by_id(user_id)

    # --- DELETE ---
    def delete_user(self, user_id: int, requester: dict) -> dict:
        if requester["id"] != user_id and requester.get("role") != "admin":
            raise UserServiceError("Gak boleh hapus user lain", 403)

        user = self.repo.get_by_id(user_id)
        if not user:
            raise UserServiceError("User gak ketemu", 404)

        self.repo.delete(user_id)
        return user

    def get_stats(self) -> dict:
        stats = self.repo.count_stats()
        admin = stats.get("total_admins", 0)
        regular_users = stats.get("total_regular_users", 0)
        return {"total_admin": admin, "total_users": stats["total_users"], "regular_users": regular_users}