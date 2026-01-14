"""Data models for Resume Scoring System."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class Resume:
    """Represents a candidate's resume from CSV upload."""
    id: UUID
    content: str
    token_count: int
    status: str = "pending"
    score: Optional[int] = None
    created_at: Optional[datetime] = None
    scored_at: Optional[datetime] = None

    @classmethod
    def create(cls, content: str, token_count: int) -> "Resume":
        """Factory method to create a new Resume with generated UUID."""
        return cls(
            id=uuid4(),
            content=content,
            token_count=token_count,
            status="pending",
            created_at=datetime.now()
        )


@dataclass
class Batch:
    """Groups resumes for LLM processing."""
    id: UUID
    total_tokens: int
    status: str = "pending"
    created_at: Optional[datetime] = None
    processed_at: Optional[datetime] = None
    retry_count: int = 0
    error_message: Optional[str] = None

    @classmethod
    def create(cls, total_tokens: int) -> "Batch":
        """Factory method to create a new Batch with generated UUID."""
        return cls(
            id=uuid4(),
            total_tokens=total_tokens,
            status="pending",
            created_at=datetime.now()
        )


@dataclass
class BatchResume:
    """Maps resumes to batches (many-to-many for chunked resumes)."""
    batch_id: UUID
    resume_id: UUID
    chunk_index: Optional[int] = None
    chunk_content: Optional[str] = None
    chunk_score: Optional[int] = None
