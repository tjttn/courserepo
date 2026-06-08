import psycopg2
import sys

print(f"Python version: {sys.version}")
print(f"psycopg2 version: {psycopg2.__version__}")

try:
    print("\nПопытка подключения к PostgreSQL...")
    conn = psycopg2.connect(
        host="10.211.55.4",
        port=5432,
        database="lab",
        user="postgres",
        password="tjttn"
    )
    print("✅ ПОДКЛЮЧЕНИЕ УСПЕШНО!")
    
    cur = conn.cursor()
    cur.execute("SELECT version()")
    version = cur.fetchone()
    print(f"PostgreSQL версия: {version[0][:50]}...")
    
    cur.close()
    conn.close()
    
except Exception as e:
    print(f"❌ Ошибка: {e}")
    print(f"Тип ошибки: {type(e).__name__}")
