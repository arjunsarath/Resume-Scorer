"""LLM integration for resume scoring."""
import json
import os
import time
from typing import Optional

from anthropic import Anthropic

from .models import Batch, BatchResume


class LLMError(Exception):
    """Exception raised when LLM API fails after retries."""
    pass


def get_api_key() -> str:
    """Get API key from environment."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise LLMError("ANTHROPIC_API_KEY environment variable not set")
    return key


def build_scoring_prompt(batch_resumes: list[BatchResume]) -> str:
    """Build the prompt for scoring resumes.

    Args:
        batch_resumes: List of BatchResume records to score

    Returns:
        Formatted prompt string
    """
    prompt = """Score these resumes from 0-100 based on overall quality, clarity, and professionalism.
Return ONLY a JSON array of integer scores in the same order as the resumes.
Do not include any explanation or additional text.

"""
    for i, br in enumerate(batch_resumes):
        content = br.chunk_content or ""
        prompt += f"Resume {i + 1}:\n{content}\n\n"

    prompt += "Response format: [85, 72, 91, ...]\nScores:"
    return prompt


def score_batch(
    batch: Batch,
    batch_resumes: list[BatchResume],
    client: Optional[Anthropic] = None
) -> list[int]:
    """Send batch to LLM and get scores.

    Args:
        batch: Batch object to process
        batch_resumes: List of BatchResume records for this batch
        client: Optional Anthropic client (for testing)

    Returns:
        List of integer scores (0-100) in same order as batch_resumes

    Raises:
        LLMError: API failure after retries
    """
    if client is None:
        client = Anthropic(api_key=get_api_key())

    prompt = build_scoring_prompt(batch_resumes)

    max_retries = 3
    backoff_times = [1, 2, 4]  # Exponential backoff

    last_error = None
    for attempt in range(max_retries):
        try:
            message = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1024,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            response_text = message.content[0].text.strip()

            # Parse JSON array from response
            # Handle potential markdown code blocks
            if response_text.startswith("```"):
                lines = response_text.split("\n")
                response_text = "\n".join(lines[1:-1])

            scores = json.loads(response_text)

            if not isinstance(scores, list):
                raise ValueError(f"Expected list, got {type(scores)}")

            if len(scores) != len(batch_resumes):
                raise ValueError(
                    f"Expected {len(batch_resumes)} scores, got {len(scores)}"
                )

            # Validate and clamp scores to 0-100
            validated_scores = []
            for score in scores:
                if not isinstance(score, (int, float)):
                    raise ValueError(f"Invalid score type: {type(score)}")
                validated_scores.append(max(0, min(100, int(score))))

            return validated_scores

        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                time.sleep(backoff_times[attempt])

    raise LLMError(f"LLM API failed after {max_retries} attempts: {last_error}")
