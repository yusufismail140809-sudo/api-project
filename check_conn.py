import psycopg2
from dotenv import load_dotenv
import os

load_dotenv(".env.test")
url = os.getenv("DATABASE_URL")

if not url:
    print("❌ DATABASE_URL KOSONG di .env.test")
    exit(1)

print(f"Format: {url.split('@')[1] if '@' in url else 'URL SALAH'}")

try:
    conn = psycopg2.connect(url)
    print("✅ KONEKSI BERHASIL!")
    conn.close()
except Exception as e:
    print(f"❌ ERROR: {e}")