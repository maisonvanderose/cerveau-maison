"""Database helpers: create the database and open connections."""
import sqlite3
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "private" / "cerveau.db"
SCHEMA_PATH = ROOT / "schema.sql"


def unaccent(text):
    """Lowercase and remove accents, so "Évian", "evian" and "EVIAN" compare as equal."""
    if not isinstance(text, str):
        return text
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()


def connect(db_path=DB_PATH):
    """Open a connection with foreign keys enforced and rows readable by column name."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    conn.create_function("unaccent", 1, unaccent, deterministic=True)
    return conn


def create_database(db_path=DB_PATH):
    """Create the database from schema.sql. Refuses to overwrite an existing one."""
    db_path = Path(db_path)
    if db_path.exists():
        raise FileExistsError(f"{db_path} already exists, you silly goose. Delete it first if you really want a fresh one... BUT YOU BETTER BE SURE.")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text())
    except Exception:
        conn.close()
        db_path.unlink(missing_ok=True)
        raise
    conn.close()
    print(f"Database created: {db_path}")


if __name__ == "__main__":
    create_database()