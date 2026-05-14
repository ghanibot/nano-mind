"""SQLite-backed knowledge store for nano-mind."""
from __future__ import annotations
import json
import os
import sqlite3
import threading
from datetime import datetime
from typing import List, Optional


_DDL = """
CREATE TABLE IF NOT EXISTS knowledge (
    id          TEXT PRIMARY KEY,
    topic       TEXT NOT NULL DEFAULT '',
    content     TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT '',
    agent_id    TEXT NOT NULL DEFAULT '',
    tags        TEXT NOT NULL DEFAULT '[]',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL,
    access_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_topic ON knowledge(topic);
CREATE INDEX IF NOT EXISTS idx_agent ON knowledge(agent_id);
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts
    USING fts5(id UNINDEXED, topic, content, tags, content=knowledge, content_rowid=rowid);
CREATE TRIGGER IF NOT EXISTS knowledge_ai AFTER INSERT ON knowledge BEGIN
    INSERT INTO knowledge_fts(rowid, id, topic, content, tags)
    VALUES (new.rowid, new.id, new.topic, new.content, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS knowledge_ad AFTER DELETE ON knowledge BEGIN
    INSERT INTO knowledge_fts(knowledge_fts, rowid, id, topic, content, tags)
    VALUES ('delete', old.rowid, old.id, old.topic, old.content, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS knowledge_au AFTER UPDATE ON knowledge BEGIN
    INSERT INTO knowledge_fts(knowledge_fts, rowid, id, topic, content, tags)
    VALUES ('delete', old.rowid, old.id, old.topic, old.content, old.tags);
    INSERT INTO knowledge_fts(rowid, id, topic, content, tags)
    VALUES (new.rowid, new.id, new.topic, new.content, new.tags);
END;
"""


class MindStore:
    def __init__(self, path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._path = path
        self._local = threading.local()
        self._init()

    def _conn(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn"):
            self._local.conn = sqlite3.connect(self._path, check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
        return self._local.conn

    def _init(self) -> None:
        conn = self._conn()
        conn.executescript(_DDL)
        conn.commit()

    def write(self, id: str, topic: str, content: str, source: str,
               agent_id: str, tags: List[str]) -> None:
        now = datetime.now().isoformat()
        conn = self._conn()
        existing = conn.execute("SELECT id FROM knowledge WHERE id=?", (id,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE knowledge SET topic=?,content=?,source=?,agent_id=?,tags=?,updated_at=? WHERE id=?",
                (topic, content, source, agent_id, json.dumps(tags), now, id),
            )
        else:
            conn.execute(
                "INSERT INTO knowledge(id,topic,content,source,agent_id,tags,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (id, topic, content, source, agent_id, json.dumps(tags), now, now),
            )
        conn.commit()

    def get(self, id: str) -> Optional[dict]:
        row = self._conn().execute("SELECT * FROM knowledge WHERE id=?", (id,)).fetchone()
        if not row:
            return None
        self._conn().execute("UPDATE knowledge SET access_count=access_count+1 WHERE id=?", (id,))
        self._conn().commit()
        return dict(row)

    def search(self, query: str, topic: str = "", limit: int = 10) -> List[dict]:
        conn = self._conn()
        if topic:
            rows = conn.execute(
                "SELECT k.* FROM knowledge k JOIN knowledge_fts f ON k.rowid=f.rowid "
                "WHERE knowledge_fts MATCH ? AND k.topic=? ORDER BY rank LIMIT ?",
                (query, topic, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT k.* FROM knowledge k JOIN knowledge_fts f ON k.rowid=f.rowid "
                "WHERE knowledge_fts MATCH ? ORDER BY rank LIMIT ?",
                (query, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_by_topic(self, topic: str, limit: int = 50) -> List[dict]:
        rows = self._conn().execute(
            "SELECT * FROM knowledge WHERE topic=? ORDER BY updated_at DESC LIMIT ?",
            (topic, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_topics(self) -> List[str]:
        rows = self._conn().execute(
            "SELECT DISTINCT topic FROM knowledge ORDER BY topic"
        ).fetchall()
        return [r["topic"] for r in rows]

    def delete(self, id: str) -> None:
        self._conn().execute("DELETE FROM knowledge WHERE id=?", (id,))
        self._conn().commit()

    def stats(self) -> dict:
        conn = self._conn()
        total = conn.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0]
        topics = conn.execute("SELECT COUNT(DISTINCT topic) FROM knowledge").fetchone()[0]
        agents = conn.execute("SELECT COUNT(DISTINCT agent_id) FROM knowledge").fetchone()[0]
        return {"total_records": total, "topics": topics, "contributing_agents": agents}
