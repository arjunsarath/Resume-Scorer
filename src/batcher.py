"""Batch creation logic for LLM processing."""
from typing import Tuple

from .models import Resume, Batch, BatchResume
from .tokenizer import count_tokens


# Reserve tokens for prompt template overhead
PROMPT_OVERHEAD = 500
DEFAULT_MAX_TOKENS = 6000


def chunk_resume(content: str, max_tokens: int) -> list[str]:
    """Split oversized resume into chunks under token limit.

    Args:
        content: Resume content to split
        max_tokens: Maximum tokens per chunk

    Returns:
        List of content chunks, each under max_tokens
    """
    if count_tokens(content) <= max_tokens:
        return [content]

    chunks = []
    words = content.split()
    current_chunk = []
    current_tokens = 0

    for word in words:
        word_tokens = count_tokens(word + " ")
        if current_tokens + word_tokens > max_tokens and current_chunk:
            chunks.append(" ".join(current_chunk))
            current_chunk = [word]
            current_tokens = word_tokens
        else:
            current_chunk.append(word)
            current_tokens += word_tokens

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def create_batches(
    resumes: list[Resume],
    max_tokens: int = DEFAULT_MAX_TOKENS
) -> Tuple[list[Batch], list[BatchResume]]:
    """Group resumes into batches under token limit.

    Args:
        resumes: List of Resume objects with token_count populated
        max_tokens: Maximum tokens per batch (default 6000)

    Returns:
        Tuple of (list of Batch objects, list of BatchResume mappings)
    """
    effective_max = max_tokens - PROMPT_OVERHEAD
    batches = []
    all_batch_resumes = []

    current_batch_resumes = []
    current_tokens = 0

    for resume in resumes:
        # Handle oversized resumes by chunking
        if resume.token_count > effective_max:
            # Flush current batch if not empty
            if current_batch_resumes:
                batch = Batch.create(total_tokens=current_tokens)
                for br in current_batch_resumes:
                    br.batch_id = batch.id
                batches.append(batch)
                all_batch_resumes.extend(current_batch_resumes)
                current_batch_resumes = []
                current_tokens = 0

            # Create separate batches for each chunk
            chunks = chunk_resume(resume.content, effective_max)
            for i, chunk_content in enumerate(chunks):
                chunk_tokens = count_tokens(chunk_content)
                chunk_batch = Batch.create(total_tokens=chunk_tokens)
                chunk_br = BatchResume(
                    batch_id=chunk_batch.id,
                    resume_id=resume.id,
                    chunk_index=i,
                    chunk_content=chunk_content
                )
                batches.append(chunk_batch)
                all_batch_resumes.append(chunk_br)
        else:
            # Check if resume fits in current batch
            if current_tokens + resume.token_count > effective_max:
                # Flush current batch
                if current_batch_resumes:
                    batch = Batch.create(total_tokens=current_tokens)
                    for br in current_batch_resumes:
                        br.batch_id = batch.id
                    batches.append(batch)
                    all_batch_resumes.extend(current_batch_resumes)
                    current_batch_resumes = []
                    current_tokens = 0

            # Add resume to current batch
            br = BatchResume(
                batch_id=None,  # Will be set when batch is created
                resume_id=resume.id,
                chunk_index=None,
                chunk_content=resume.content
            )
            current_batch_resumes.append(br)
            current_tokens += resume.token_count

    # Flush remaining batch
    if current_batch_resumes:
        batch = Batch.create(total_tokens=current_tokens)
        for br in current_batch_resumes:
            br.batch_id = batch.id
        batches.append(batch)
        all_batch_resumes.extend(current_batch_resumes)

    return batches, all_batch_resumes
