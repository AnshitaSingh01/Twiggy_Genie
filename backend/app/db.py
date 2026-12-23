import psycopg
from psycopg.rows import dict_row
from .config import DATABASE_URL

def connect():
    """Use as `with connect() as conn:`; commits on success, rolls back on error."""
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)
