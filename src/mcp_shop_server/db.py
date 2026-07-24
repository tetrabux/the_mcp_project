import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "data" / "shop.db"


def get_connection() -> sqlite3.Connection:
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)
