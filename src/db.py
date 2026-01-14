"""SQLite database operations for Resume Scoring System."""
import os
import sqlite3
from datetime import datetime
from typing import Optional
from uuid import UUID

from .models import Resume, Batch, BatchResume


def get_db_path() -> str:
    """Get database path from environment or default."""
    return os.environ.get("RESUME_DB_PATH", "resumes.db")


def init_db(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Initialize SQLite database with schema.

    Args:
        db_path: Path to SQLite file (default: from env or "resumes.db")

    Returns:
        SQLite Connection object
    """
    if db_path is None:
        db_path = get_db_path()

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS resumes (
            id TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            token_count INTEGER NOT NULL CHECK(token_count >= 0),
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'scored', 'failed')),
            score INTEGER CHECK(score IS NULL OR (score >= 0 AND score <= 100)),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            scored_at TEXT
        );

        CREATE TABLE IF NOT EXISTS batches (
            id TEXT PRIMARY KEY,
            total_tokens INTEGER NOT NULL CHECK(total_tokens >= 0),
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'processing', 'completed', 'failed')),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            processed_at TEXT,
            retry_count INTEGER NOT NULL DEFAULT 0,
            error_message TEXT
        );

        CREATE TABLE IF NOT EXISTS batch_resumes (
            batch_id TEXT NOT NULL REFERENCES batches(id),
            resume_id TEXT NOT NULL REFERENCES resumes(id),
            chunk_index INTEGER,
            chunk_content TEXT,
            chunk_score INTEGER CHECK(chunk_score IS NULL OR (chunk_score >= 0 AND chunk_score <= 100)),
            PRIMARY KEY (batch_id, resume_id, COALESCE(chunk_index, -1))
        );

        CREATE INDEX IF NOT EXISTS idx_resumes_status ON resumes(status);
        CREATE INDEX IF NOT EXISTS idx_batches_status ON batches(status);
    """)

    conn.commit()
    return conn


def insert_resumes(conn: sqlite3.Connection, resumes: list[Resume]) -> None:
    """Insert resume records into database."""
    cursor = conn.cursor()
    for resume in resumes:
        cursor.execute(
            """INSERT INTO resumes (id, content, token_count, status, score, created_at, scored_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                str(resume.id),
                resume.content,
                resume.token_count,
                resume.status,
                resume.score,
                resume.created_at.isoformat() if resume.created_at else datetime.now().isoformat(),
                resume.scored_at.isoformat() if resume.scored_at else None
            )
        )
    conn.commit()


def get_all_resumes(conn: sqlite3.Connection, status: Optional[str] = None) -> list[Resume]:
    """Get all resumes, optionally filtered by status."""
    cursor = conn.cursor()
    if status:
        cursor.execute("SELECT * FROM resumes WHERE status = ? ORDER BY created_at DESC", (status,))
    else:
        cursor.execute("SELECT * FROM resumes ORDER BY created_at DESC")

    rows = cursor.fetchall()
    return [
        Resume(
            id=UUID(row["id"]),
            content=row["content"],
            token_count=row["token_count"],
            status=row["status"],
            score=row["score"],
            created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
            scored_at=datetime.fromisoformat(row["scored_at"]) if row["scored_at"] else None
        )
        for row in rows
    ]


def insert_batch(conn: sqlite3.Connection, batch: Batch, batch_resumes: list[BatchResume]) -> None:
    """Insert batch and its resume mappings."""
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO batches (id, total_tokens, status, created_at, processed_at, retry_count, error_message)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            str(batch.id),
            batch.total_tokens,
            batch.status,
            batch.created_at.isoformat() if batch.created_at else datetime.now().isoformat(),
            batch.processed_at.isoformat() if batch.processed_at else None,
            batch.retry_count,
            batch.error_message
        )
    )

    for br in batch_resumes:
        cursor.execute(
            """INSERT INTO batch_resumes (batch_id, resume_id, chunk_index, chunk_content, chunk_score)
               VALUES (?, ?, ?, ?, ?)""",
            (
                str(br.batch_id),
                str(br.resume_id),
                br.chunk_index,
                br.chunk_content,
                br.chunk_score
            )
        )

    conn.commit()


def get_pending_batches(conn: sqlite3.Connection) -> list[Batch]:
    """Get all batches with status 'pending'."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM batches WHERE status = 'pending' ORDER BY created_at")

    rows = cursor.fetchall()
    return [
        Batch(
            id=UUID(row["id"]),
            total_tokens=row["total_tokens"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
            processed_at=datetime.fromisoformat(row["processed_at"]) if row["processed_at"] else None,
            retry_count=row["retry_count"],
            error_message=row["error_message"]
        )
        for row in rows
    ]


def get_batch_resumes(conn: sqlite3.Connection, batch_id: UUID) -> list[BatchResume]:
    """Get all resume mappings for a batch."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM batch_resumes WHERE batch_id = ? ORDER BY chunk_index",
        (str(batch_id),)
    )

    rows = cursor.fetchall()
    return [
        BatchResume(
            batch_id=UUID(row["batch_id"]),
            resume_id=UUID(row["resume_id"]),
            chunk_index=row["chunk_index"],
            chunk_content=row["chunk_content"],
            chunk_score=row["chunk_score"]
        )
        for row in rows
    ]


def update_resume_score(conn: sqlite3.Connection, resume_id: UUID, score: int) -> None:
    """Update resume with score and set status to 'scored'."""
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE resumes SET score = ?, status = 'scored', scored_at = ? WHERE id = ?""",
        (score, datetime.now().isoformat(), str(resume_id))
    )
    conn.commit()


def update_batch_status(conn: sqlite3.Connection, batch_id: UUID, status: str, error: Optional[str] = None) -> None:
    """Update batch processing status."""
    cursor = conn.cursor()
    processed_at = datetime.now().isoformat() if status in ("completed", "failed") else None
    cursor.execute(
        """UPDATE batches SET status = ?, processed_at = ?, error_message = ? WHERE id = ?""",
        (status, processed_at, error, str(batch_id))
    )
    conn.commit()


def update_batch_resume_score(conn: sqlite3.Connection, batch_id: UUID, resume_id: UUID, chunk_index: Optional[int], score: int) -> None:
    """Update chunk score for a batch resume mapping."""
    cursor = conn.cursor()
    if chunk_index is None:
        cursor.execute(
            """UPDATE batch_resumes SET chunk_score = ? WHERE batch_id = ? AND resume_id = ? AND chunk_index IS NULL""",
            (score, str(batch_id), str(resume_id))
        )
    else:
        cursor.execute(
            """UPDATE batch_resumes SET chunk_score = ? WHERE batch_id = ? AND resume_id = ? AND chunk_index = ?""",
            (score, str(batch_id), str(resume_id), chunk_index)
        )
    conn.commit()


def get_resume_chunk_scores(conn: sqlite3.Connection, resume_id: UUID) -> list[int]:
    """Get all chunk scores for a resume (for averaging)."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT chunk_score FROM batch_resumes WHERE resume_id = ? AND chunk_score IS NOT NULL",
        (str(resume_id),)
    )
    return [row["chunk_score"] for row in cursor.fetchall()]
