import pg8000
import sys

print(f"Python: {sys.version}")

try:
    conn = pg8000.connect(
        host="10.211.55.4",
        user="postgres",
        password="tjttn",
        database="lab",
        port=5432
    )
    print("✅ CONNECTION SUCCESSFUL with pg8000!")
    
    cursor = conn.cursor()
    cursor.execute("SELECT version()")
    result = cursor.fetchone()
    print(f"PostgreSQL: {result[0][:50]}")
    
    cursor.execute('SELECT parking_adress, "free-places" FROM parking')
    rows = cursor.fetchall()
    print(f"Found {len(rows)} parking lots")
    for row in rows:
        print(f"  - {row[0]}: {row[1]} places")
    
    conn.close()
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
