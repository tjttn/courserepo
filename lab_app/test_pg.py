import psycopg2

try:
    conn = psycopg2.connect(
        host="10.211.55.4",
        port=5432,
        database="lab",
        user="postgres",
        password="tjttn"
    )
    print("SUCCESS!")
    conn.close()
except Exception as e:
    print(f"Error: {e}")
