"""CSV parsing for resume uploads."""
import csv
from pathlib import Path

from .models import Resume
from .tokenizer import count_tokens


def parse_csv(file_path: str) -> list[Resume]:
    """Parse CSV file and create Resume objects with UUIDs.

    Args:
        file_path: Path to CSV file

    Returns:
        List of Resume objects with id, content, token_count populated

    Raises:
        FileNotFoundError: File doesn't exist
        ValueError: Missing required column or empty file
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    resumes = []

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        if reader.fieldnames is None:
            raise ValueError("Empty CSV file or missing header row")

        # Find resume content column (case-insensitive)
        fieldnames_lower = {name.lower(): name for name in reader.fieldnames}
        content_column = None

        for possible_name in ["resume", "content"]:
            if possible_name in fieldnames_lower:
                content_column = fieldnames_lower[possible_name]
                break

        if content_column is None:
            raise ValueError(
                f"Missing required column. Expected 'resume' or 'content'. "
                f"Found columns: {list(reader.fieldnames)}"
            )

        row_count = 0
        for row in reader:
            content = row.get(content_column, "").strip()

            if not content:
                continue  # Skip empty rows

            token_count = count_tokens(content)
            resume = Resume.create(content=content, token_count=token_count)
            resumes.append(resume)
            row_count += 1

        if row_count == 0:
            raise ValueError("No valid resume data found in CSV file")

    return resumes
