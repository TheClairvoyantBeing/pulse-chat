"""Database access layer for PulseChat-Studio using SQLite in WAL mode."""
import sqlite3
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "pulsechat.db"

def get_connection():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_connection()
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                model TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                pinned INTEGER DEFAULT 0
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tokens INTEGER DEFAULT 0,
                latency_ms REAL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);")
    conn.close()

def list_conversations():
    conn = get_connection()
    rows = conn.execute("""
        SELECT c.id, c.title, c.model, c.created_at, c.updated_at, c.pinned,
               COUNT(m.id) as message_count
        FROM conversations c
        LEFT JOIN messages m ON c.id = m.conversation_id
        GROUP BY c.id
        ORDER BY c.pinned DESC, c.updated_at DESC;
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def create_conversation(title="New Conversation", model="llama-3.3-70b-versatile"):
    conv_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    with conn:
        conn.execute(
            "INSERT INTO conversations (id, title, model, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, title, model, now, now)
        )
    conn.close()
    return {"id": conv_id, "title": title, "model": model, "created_at": now, "updated_at": now}

def get_conversation(conv_id):
    conn = get_connection()
    conv = conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
    if not conv:
        conn.close()
        return None
    msgs = conn.execute(
        "SELECT id, role, content, tokens, latency_ms, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
        (conv_id,)
    ).fetchall()
    conn.close()
    res = dict(conv)
    res["messages"] = [dict(m) for m in msgs]
    return res

def delete_conversation(conv_id):
    conn = get_connection()
    with conn:
        conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    conn.close()
    return True

def add_message(conv_id, role, content, tokens=0, latency_ms=0.0):
    msg_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    with conn:
        conn.execute(
            "INSERT INTO messages (id, conversation_id, role, content, tokens, latency_ms, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (msg_id, conv_id, role, content, tokens, latency_ms, now)
        )
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conv_id)
        )
    conn.close()
    return {"id": msg_id, "role": role, "content": content, "tokens": tokens, "latency_ms": latency_ms, "created_at": now}

def search_messages(query):
    conn = get_connection()
    rows = conn.execute("""
        SELECT m.id, m.conversation_id, m.role, m.content, m.created_at, c.title as conversation_title
        FROM messages m
        JOIN conversations c ON m.conversation_id = c.id
        WHERE m.content LIKE ?
        ORDER BY m.created_at DESC LIMIT 20;
    """, (f"%{query}%",)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Auto-initialize table schema on import
init_db()
