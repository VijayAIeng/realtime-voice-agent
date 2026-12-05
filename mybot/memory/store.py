import sqlite3
import threading
import time
import uuid


SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        updated REAL NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        via TEXT NOT NULL,
        created REAL NOT NULL
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS messages_by_session ON messages (session_id, id)
    """,
    """
    CREATE TABLE IF NOT EXISTS facts (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
)


class MemoryStore:

    def __init__(self, path):

        if str(path) != ":memory:":

            path.parent.mkdir(parents=True, exist_ok=True)

        self.lock = threading.Lock()

        self.db = sqlite3.connect(str(path), check_same_thread=False)

        self.db.row_factory = sqlite3.Row

        with self.lock, self.db:

            self.db.execute("PRAGMA journal_mode=WAL")

            for statement in SCHEMA:

                self.db.execute(statement)

    def _query(self, sql, params=()):

        with self.lock:

            return [dict(row) for row in self.db.execute(sql, params).fetchall()]

    def _write(self, sql, params=()):

        with self.lock, self.db:

            self.db.execute(sql, params)

    @staticmethod
    def new_session_id():

        return uuid.uuid4().hex

    def add_message(self, session_id, role, content, via):

        now = time.time()

        self._write(
            "INSERT INTO sessions (id, title, updated) VALUES (?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET updated = excluded.updated",
            (session_id, content[:48], now),
        )

        self._write(
            "INSERT INTO messages (session_id, role, content, via, created) VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, via, now),
        )

    def recent_messages(self, session_id, limit):

        rows = self._query(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        )

        return rows[::-1]

    def session_messages(self, session_id):

        return self._query(
            "SELECT role, content, via, created FROM messages WHERE session_id = ? ORDER BY id",
            (session_id,),
        )

    def sessions(self, limit=50):

        return self._query(
            "SELECT id, title, updated FROM sessions ORDER BY updated DESC LIMIT ?",
            (limit,),
        )

    def search_past(self, session_id, words, limit=3):

        if not words:

            return []

        clause = " OR ".join("content LIKE ?" for _ in words)

        params = [session_id, *[f"%{word}%" for word in words], limit]

        return self._query(
            "SELECT content FROM messages WHERE session_id != ? AND role = 'user' "
            f"AND ({clause}) ORDER BY id DESC LIMIT ?",
            params,
        )

    def delete_session(self, session_id):

        self._write("DELETE FROM messages WHERE session_id = ?", (session_id,))

        self._write("DELETE FROM sessions WHERE id = ?", (session_id,))

    def set_fact(self, key, value):

        self._write(
            "INSERT INTO facts (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    def facts(self):

        return {row["key"]: row["value"] for row in self._query("SELECT key, value FROM facts")}

    def clear_facts(self):

        self._write("DELETE FROM facts")

    def close(self):

        self.db.close()
