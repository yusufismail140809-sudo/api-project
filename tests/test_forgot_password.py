from databasebackend import get_db
from unittest.mock import patch

def test_forgot_password_email_terdaftar(client):
    """Test minta reset password pakai email yang valid."""
    # 1. Register user
    client.post("/auth/register", json={
        "name": "Budi", "email": "budi@mail.com", "password": "rahasia123"
    })

    # 2. Minta reset password. 
    # Kita pakai `patch` buat nge-mock fungsi kirim email, biar nggak beneran nembak Mailtrap pas testing.
    with patch("services.FastMail.send_message") as mock_send:
        response = client.post("/auth/forgot-password", json={"email": "budi@mail.com"})
        
        # Pastikan API sukses
        assert response.status_code == 200
        assert "link reset password telah dikirim" in response.json()["message"]
        
        # Pastikan fungsi kirim email beneran dipanggil
        assert mock_send.called is True

    # 3. Cek apakah token beneran masuk ke database
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("SELECT token FROM password_reset_tokens WHERE user_id = (SELECT id FROM users WHERE email = 'budi@mail.com')")
        token_data = cur.fetchone()
        cur.close()
        
        assert token_data is not None
        assert len(token_data[0]) > 10  # Token harus panjang

def test_forgot_password_email_tidak_ada(client):
    """Test minta reset password pakai email yang nggak terdaftar."""
    # Tetap harus balikin 200 (demi keamanan), tapi email nggak dikirim
    response = client.post("/auth/forgot-password", json={"email": "hacker@mail.com"})
    assert response.status_code == 200