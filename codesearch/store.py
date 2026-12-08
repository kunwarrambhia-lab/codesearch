import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT NOT NULL,
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_file ON chunks(file_path);
"""


def connect(db_path="codesearch.db"):
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    return conn


def reset(conn):
    conn.execute("DELETE FROM chunks")
    conn.commit()


def insert_chunks(conn, chunks):
    conn.executemany(
        "INSERT INTO chunks (file_path, start_line, end_line, kind, name, text) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        [(c.file_path, c.start_line, c.end_line, c.kind, c.name, c.text) for c in chunks],
    )
    conn.commit()
