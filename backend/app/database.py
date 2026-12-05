import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional
import uuid


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """SQLite persistence layer for documents, chunks, chat sessions, messages, and settings."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    stored_path TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    page_count INTEGER NOT NULL DEFAULT 0,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS document_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    page INTEGER,
                    content TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_chunks_document_id
                    ON document_chunks(document_id, chunk_index);

                CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    document_ids_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    chat_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_messages_chat_id
                    ON messages(chat_id, created_at);

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    # --- Settings ---
    def get_all_runtime_overrides(self) -> Dict[str, str]:
        with self.connection() as conn:
            rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
            return {row["key"]: row["value"] for row in rows}

    def set_runtime_overrides(self, updates: Dict[str, Any]) -> None:
        with self.connection() as conn:
            for key, value in updates.items():
                if value is None:
                    continue
                conn.execute(
                    """
                    INSERT INTO app_settings (key, value) VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    (key, str(value)),
                )

    # --- Documents ---
    def list_documents(self) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, filename, original_filename, stored_path, file_type,
                       file_size, content_hash, page_count, chunk_count,
                       status, error_message, created_at
                FROM documents
                ORDER BY created_at DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT id, filename, original_filename, stored_path, file_type,
                       file_size, content_hash, page_count, chunk_count,
                       status, error_message, created_at
                FROM documents
                WHERE id = ?
                """,
                (document_id,),
            ).fetchone()
            return dict(row) if row else None

    def find_document_by_hash(self, content_hash: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT id, filename, original_filename, stored_path, file_type,
                       file_size, content_hash, page_count, chunk_count,
                       status, error_message, created_at
                FROM documents
                WHERE content_hash = ? AND status = 'ready'
                LIMIT 1
                """,
                (content_hash,),
            ).fetchone()
            return dict(row) if row else None

    def create_document(
        self,
        document_id: str,
        filename: str,
        original_filename: str,
        stored_path: str,
        file_type: str,
        file_size: int,
        content_hash: str,
        status: str = "processing",
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    id, filename, original_filename, stored_path, file_type,
                    file_size, content_hash, page_count, chunk_count,
                    status, error_message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 0, ?, NULL, ?)
                """,
                (
                    document_id,
                    filename,
                    original_filename,
                    stored_path,
                    file_type,
                    file_size,
                    content_hash,
                    status,
                    now,
                ),
            )
        return self.get_document(document_id)  # type: ignore[return-value]

    def update_document_ready(
        self,
        document_id: str,
        page_count: int,
        chunks: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        with self.connection() as conn:
            conn.execute(
                """
                UPDATE documents
                SET page_count = ?, chunk_count = ?, status = 'ready', error_message = NULL
                WHERE id = ?
                """,
                (page_count, len(chunks), document_id),
            )
            conn.execute(
                "DELETE FROM document_chunks WHERE document_id = ?", (document_id,)
            )
            conn.executemany(
                """
                INSERT INTO document_chunks (chunk_id, document_id, chunk_index, page, content)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        c["chunk_id"],
                        document_id,
                        c["chunk_index"],
                        c.get("page"),
                        c["content"],
                    )
                    for c in chunks
                ],
            )
        return self.get_document(document_id)  # type: ignore[return-value]

    def update_document_failed(self, document_id: str, error_message: str) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                UPDATE documents
                SET status = 'failed', error_message = ?
                WHERE id = ?
                """,
                (error_message, document_id),
            )

    def delete_document(self, document_id: str) -> bool:
        with self.connection() as conn:
            cursor = conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
            return cursor.rowcount > 0

    def get_document_chunks(self, document_id: str) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT chunk_id, document_id, chunk_index, page, content
                FROM document_chunks
                WHERE document_id = ?
                ORDER BY chunk_index ASC
                """,
                (document_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def count_ready_documents(self) -> int:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM documents WHERE status = 'ready'"
            ).fetchone()
            return int(row["cnt"]) if row else 0

    # --- Chats & Messages ---
    def create_chat(
        self,
        title: str = "New Chat",
        document_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        chat_id = str(uuid.uuid4())
        now = utc_now_iso()
        doc_ids_json = json.dumps(document_ids) if document_ids is not None else None
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO chats (id, title, document_ids_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (chat_id, title, doc_ids_json, now, now),
            )
        return self.get_chat(chat_id)  # type: ignore[return-value]

    def _row_to_chat(self, row: sqlite3.Row) -> Dict[str, Any]:
        data = dict(row)
        raw_docs = data.pop("document_ids_json", None)
        data["document_ids"] = json.loads(raw_docs) if raw_docs is not None else None
        return data

    def list_chats(self) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT c.id, c.title, c.document_ids_json, c.created_at, c.updated_at,
                       COUNT(m.id) AS message_count
                FROM chats c
                LEFT JOIN messages m ON m.chat_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                """
            ).fetchall()
            return [self._row_to_chat(row) for row in rows]

    def get_chat(self, chat_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT c.id, c.title, c.document_ids_json, c.created_at, c.updated_at,
                       COUNT(m.id) AS message_count
                FROM chats c
                LEFT JOIN messages m ON m.chat_id = c.id
                WHERE c.id = ?
                GROUP BY c.id
                """,
                (chat_id,),
            ).fetchone()
            return self._row_to_chat(row) if row else None

    def update_chat_metadata(
        self,
        chat_id: str,
        title: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        update_document_ids: bool = False,
    ) -> None:
        now = utc_now_iso()
        with self.connection() as conn:
            if title is not None and update_document_ids:
                conn.execute(
                    """
                    UPDATE chats SET title = ?, document_ids_json = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        title,
                        json.dumps(document_ids) if document_ids is not None else None,
                        now,
                        chat_id,
                    ),
                )
            elif title is not None:
                conn.execute(
                    "UPDATE chats SET title = ?, updated_at = ? WHERE id = ?",
                    (title, now, chat_id),
                )
            elif update_document_ids:
                conn.execute(
                    "UPDATE chats SET document_ids_json = ?, updated_at = ? WHERE id = ?",
                    (
                        json.dumps(document_ids) if document_ids is not None else None,
                        now,
                        chat_id,
                    ),
                )
            else:
                conn.execute(
                    "UPDATE chats SET updated_at = ? WHERE id = ?",
                    (now, chat_id),
                )

    def delete_chat(self, chat_id: str) -> bool:
        with self.connection() as conn:
            cursor = conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            return cursor.rowcount > 0

    def delete_all_chats(self) -> int:
        with self.connection() as conn:
            cursor = conn.execute("DELETE FROM chats")
            return cursor.rowcount

    def add_message(
        self,
        chat_id: str,
        role: str,
        content: str,
        sources: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        message_id = str(uuid.uuid4())
        now = utc_now_iso()
        sources_json = json.dumps(sources or [])
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO messages (id, chat_id, role, content, sources_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (message_id, chat_id, role, content, sources_json, now),
            )
            conn.execute(
                "UPDATE chats SET updated_at = ? WHERE id = ?",
                (now, chat_id),
            )
        return {
            "id": message_id,
            "chat_id": chat_id,
            "role": role,
            "content": content,
            "sources": sources or [],
            "created_at": now,
        }

    def get_chat_messages(self, chat_id: str) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, chat_id, role, content, sources_json, created_at
                FROM messages
                WHERE chat_id = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (chat_id,),
            ).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                raw_sources = item.pop("sources_json", "[]")
                item["sources"] = json.loads(raw_sources) if raw_sources else []
                result.append(item)
            return result
