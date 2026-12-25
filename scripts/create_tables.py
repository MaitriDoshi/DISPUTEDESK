import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv()
schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute(schema)
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' ORDER BY table_name"
    ).fetchall()

for row in rows:
    print(row[0])
print("Tables found:", len(rows))