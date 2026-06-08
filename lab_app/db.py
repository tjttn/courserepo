import os
import psycopg2
from psycopg2.extras import RealDictCursor

# Устанавливаем правильную локаль при импорте
os.environ['LANG'] = 'en_US.UTF-8'
os.environ['LC_ALL'] = 'en_US.UTF-8'
os.environ['LC_CTYPE'] = 'en_US.UTF-8'

def get_conn():
    return psycopg2.connect(
        host="10.211.55.4",
        database="lab",
        user="postgres",
        password="tjttn",
        port=5432,
        connect_timeout=10,
        cursor_factory=RealDictCursor
    )
