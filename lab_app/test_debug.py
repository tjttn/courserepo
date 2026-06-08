import sys
import locale

print("=== System Info ===")
print(f"Python: {sys.version}")
print(f"Locale: {locale.getlocale()}")
print(f"Default encoding: {sys.getdefaultencoding()}")
print(f"Filesystem encoding: {sys.getfilesystemencoding()}")

import psycopg2
print(f"psycopg2: {psycopg2.__version__}")

# Попробуем разные способы подключения
test_params = [
    ("host=10.211.55.4 port=5432 dbname=lab user=postgres password=tjttn", "DSN string"),
    ("postgresql://postgres:tjttn@10.211.55.4:5432/lab", "URL"),
]

for conn_str, method in test_params:
    print(f"\n=== Trying {method} ===")
    print(f"Connection string length: {len(conn_str)}")
    print(f"Bytes: {conn_str.encode('utf-8')}")
    try:
        conn = psycopg2.connect(conn_str)
        print(f"✅ SUCCESS with {method}!")
        conn.close()
        break
    except UnicodeDecodeError as e:
        print(f"❌ UnicodeDecodeError: {e}")
        print(f"Position {e.start}-{e.end}: {conn_str[e.start:e.end]}")
    except Exception as e:
        print(f"❌ Other error: {e}")
