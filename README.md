![Tests](https://github.com/yusufismail140809-sudo/api-project/actions/workflows/tests.yml/badge.svg)
# API Project - Belajar Backend

Repository ini isinya kode API buat belajar backend pakai FastAPI dan PostgreSQL. 
Tujuannya bukan buat bikin startup, tapi murni buat ngelatih cara bikin arsitektur yang rapi, nulis test otomatis, dan setup CI/CD dasar. 

Saya sengaja nggak pakai ORM (kayak SQLAlchemy) biar bisa langsung ngerasain nulis *raw SQL* pakai `psycopg2`, dan biar lebih paham gimana query beneran jalan di database.

## Fitur yang Udah Jalan
- **Autentikasi**: Register, Login (dapet JWT token), dan Ganti Password.
- **Manajemen User**: List (dengan pagination & search), Detail, Tambah, Edit, Hapus.
- **Otorisasi**: Endpoint tertentu butuh login. Beberapa aksi (kayak nambah user baru) khusus role `admin`.
- **Filtering data**: Nyaring `password_hash` biar nggak ikut kebalikin ke client (pakai Pydantic `response_model`).
- **Testing**: Ada 23 test otomatis pakai `pytest`.
- **Lupa Password**: Fitur reset password via email (pakai token sekali pakai yang expired dalam 15 menit).
- **Testing**: Ada 29 test otomatis pakai `pytest`..

## Tech Stack
- **Framework**: Python 3.11 & FastAPI
- **Database**: PostgreSQL (Driver: `psycopg2`)
- **Keamanan**: Passlib (Bcrypt) buat hash password, `python-jose` buat JWT.
- **Testing**: Pytest & HTTPX (TestClient)
- **Tools**: GitHub Actions (buat jalanin test otomatis tiap push), Docker.
- **Email**: FastAPI-Mail (terintegrasi dengan Mailtrap untuk testing)

## Struktur Folder & Arsitektur
Saya pakai pola **Router -> Service -> Repository** biar kode SQL nggak nyampur sama logika bisnis.
- `main.py`: Entry point aplikasi.
- `mainbackend.py` & `auth.py`: Routing endpoint (terima request, balikin response).
- `services.py`: Logika bisnis (validasi email dobel, cek admin, dll).
- `repositories.py`: Query SQL mentah (SELECT, INSERT, UPDATE, DELETE).
- `schemas.py`: Validasi input/output pakai Pydantic.
- `deps.py` & `security.py`: Satpam (cek token JWT) dan alat hash password.

├── tests/
│   ├── test_auth.py           # Test fitur login/register/ganti pass
│   ├── test_users.py          # Test fitur CRUD user
│   ├── test_forgot_password.py # Test fitur lupa password
│   └── test_reset_password.py  # Test fitur reset password

## Cara Jalanin di Lokal (buat kamu atau orang lain yang mau coba)

### 1. Persiapan
Pastikan di laptop udah ke-install:
- Python (minimal versi 3.10)
- PostgreSQL (pastikan servernya nyala)
- Git

### 2. Clone & Setup Environment
```bash
git clone https://github.com/yusufismail140809-sudo/api-project.git
cd api-project

# Bikin virtual environment
python -m venv .venv

# Aktifin virtual environment
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# Install semua depedensi
pip install -r requirements.txt
```

### 3. Setup Database & File `.env`
Bikin database baru di PostgreSQL (misal namanya `belajarbackend`).

Lalu bikin file `.env` di root folder, isinya kira-kira kayak gini:
```env
DATABASE_URL=postgresql://postgres:password_kamu@localhost:5432/belajarbackend
SECRET_KEY=rahasia-negara-jangan-dibocorin
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Kredensial Email (Buat Testing pakai Mailtrap)
MAIL_USERNAME=username_mailtrap_kamu
MAIL_PASSWORD=password_mailtrap_kamu
MAIL_FROM=noreply@apiproject.com
MAIL_PORT=2525
MAIL_SERVER=sandbox.smtp.mailtrap.io
MAIL_STARTTLS=True
MAIL_SSL_TLS=False

### 4. Jalanin Server
```bash
uvicorn main:app --reload
```
Kalau berhasil, server jalan di `http://127.0.0.1:8000`. Tabel `users` bakal otomatis kebikin pas pertama kali server nyala.

## Cara Pakai API-nya (Setelah Server Jalan)

Cara paling gampang buat ngetes API ini adalah lewat **Swagger UI**. Buka browser dan akses:
👉 `http://127.0.0.1:8000/docs`

Di situ ada dokumentasi interaktif semua endpoint. Alur pemakaian normalnya begini:

1. **Register dulu**: Buka `POST /auth/register`, klik *Try it out*, isi data (nama, email, password), lalu *Execute*.
2. **Login**: Buka `POST /auth/login`, isi email & password di form. Kalau sukses, kamu bakal dapet `access_token` (JWT).
3. **Authorize (Penting!)**: Karena endpoint `/users` diproteksi, kamu harus tempel token tadi. Scroll ke paling atas halaman Swagger, klik tombol **Authorize 🔓**, lalu paste token-nya (tanpa kata "Bearer").
4. **Coba Fitur Lain**: Sekarang kamu udah bisa akses `GET /auth/me`, `GET /users`, atau ganti password.

**Catatan Admin**: Kalau mau ngetes fitur khusus admin (`POST /users`), akun kamu harus punya role `admin`. Caranya, ubah langsung di database pakai SQL: `UPDATE users SET role = 'admin' WHERE email = 'email_kamu@mail.com';`, lalu login ulang di Swagger.

## Testing
Buat jalanin test, disarankan pakai database yang beda (jangan database asli), misal `belajarbackend_test`. Bikin file `.env.test` dan isi `DATABASE_URL` yang ngarah ke DB test tersebut.

Jalanin:
```bash
pytest tests/ -v
```

---
Dibuat sambil belajar
```