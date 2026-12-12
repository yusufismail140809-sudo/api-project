import uuid
from databasebackend import get_db
from datetime import datetime, timedelta, timezone

def _bikin_token_dummy(user_id: int) -> str:
    """Helper: Bikin token reset manual langsung di DB buat testing."""
    token = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO password_reset_tokens (user_id, token, expires_at) VALUES (%s, %s, %s)",
            (user_id, token, expires_at),
        )
        cur.close()
    return token

def test_reset_password_sukses(client):
    """Test reset password pakai token yang valid."""
    # 1. Register user
    client.post("/auth/register", json={
        "name": "Budi", "email": "budi@mail.com", "password": "rahasia123"
    })
    
    # 2. Ambil user ID
    login = client.post("/auth/login", data={"username": "budi@mail.com", "password": "rahasia123"})
    token_jwt = login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token_jwt}"})
    user_id = me.json()["id"]

    # 3. Bikin token reset langsung di DB
    reset_token = _bikin_token_dummy(user_id)

    # 4. Tembak endpoint reset password
    response = client.post("/auth/reset-password", json={
        "token": reset_token,
        "new_password": "passwordbaru123"
    })
    assert response.status_code == 200
    assert "Password berhasil direset" in response.json()["message"]

    # 5. Verifikasi: Coba login pakai password BARU
    login_baru = client.post("/auth/login", data={"username": "budi@mail.com", "password": "passwordbaru123"})
    assert login_baru.status_code == 200

def test_reset_password_token_salah(client):
    """Test reset password pakai token ngawur (nggak ada di DB)."""
    response = client.post("/auth/reset-password", json={
        "token": "token-palsu-ngawur",
        "new_password": "passwordbaru123"
    })
    assert response.status_code == 400
    assert "Token tidak valid" in response.json()["detail"]

def test_reset_password_token_expired(client):
    """Test reset password pakai token yang udah expired (lewat 15 menit)."""
    client.post("/auth/register", json={
        "name": "Budi", "email": "budi@mail.com", "password": "rahasia123"
    })
    login = client.post("/auth/login", data={"username": "budi@mail.com", "password": "rahasia123"})
    token_jwt = login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token_jwt}"})
    user_id = me.json()["id"]

    # Bikin token yang expired KEMARIN
    expired_token = f"token-expired-{uuid.uuid4()}"
    expires_at = datetime.now(timezone.utc) - timedelta(minutes=5) # Udah lewat
    
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO password_reset_tokens (user_id, token, expires_at) VALUES (%s, %s, %s)",
            (user_id, expired_token, expires_at),
        )
        cur.close()

    # Tembak endpoint
    response = client.post("/auth/reset-password", json={
        "token": expired_token,
        "new_password": "passwordbaru123"
    })
    assert response.status_code == 400
    assert "Token sudah expired" in response.json()["detail"]