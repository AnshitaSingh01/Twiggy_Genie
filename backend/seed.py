"""Creates the tables and loads data/*.json. Safe to run more than once."""
import json
from pathlib import Path
from app.db import connect

HERE = Path(__file__).parent
R = "id name city cuisine description lat lng rating open_hours is_open price_band".split()
D = "id restaurant_id name veg_type jain_friendly spice_level allergens price prep_minutes rating".split()

def load(conn, table, cols):
    rows = json.loads((HERE / "data" / f"{table}.json").read_text(encoding="utf-8"))
    sql = (f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['%s'] * len(cols))}) "
           "ON CONFLICT (id) DO NOTHING")
    with conn.cursor() as cur:
        cur.executemany(sql, [[row[c] for c in cols] for row in rows])
    print(table, conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"])

with connect() as conn:
    conn.execute((HERE / "schema.sql").read_text())
    load(conn, "restaurants", R)
    load(conn, "dishes", D)
