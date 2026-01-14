# Resume Scoring System

A minimal, modular CLI tool that scores resumes using LLM (Claude) and stores results in SQLite.

## Features

- **CSV Upload**: Bulk import resumes from CSV files with automatic UUID assignment
- **Smart Batching**: Groups resumes into batches under 6,000 tokens for efficient LLM processing
- **LLM Scoring**: Scores resumes 0-100 using Claude with automatic retry on failures
- **Chunk Handling**: Automatically splits oversized resumes and averages chunk scores
- **SQLite Storage**: Lightweight, serverless database with no setup required

## Requirements

- Python 3.11+
- Anthropic API key

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd resume-scoring-system

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Set your Anthropic API key:

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Optional: Custom database location (default: `./resumes.db`):

```bash
export RESUME_DB_PATH="/path/to/custom.db"
```

## Usage

### Full Pipeline (Recommended)

Process a CSV file end-to-end:

```bash
python -m src.main run candidates.csv
```

### Step-by-Step Commands

```bash
# 1. Upload CSV file
python -m src.main upload candidates.csv

# 2. Create batches from pending resumes
python -m src.main batch

# 3. Process batches through LLM
python -m src.main process

# 4. View results
python -m src.main list
python -m src.main list --status scored
python -m src.main list --status pending
```

## CSV Format

Your CSV file must have a header row with a column named `resume` or `content`:

```csv
resume
"John Doe, Software Engineer with 5 years experience in Python, Django, and React..."
"Jane Smith, Data Scientist specializing in machine learning and NLP..."
"Bob Johnson, Senior DevOps Engineer with AWS and Kubernetes expertise..."
```

## Output Example

```
UUID                                 | Score | Status   | Tokens
-------------------------------------|-------|----------|-------
a1b2c3d4-e5f6-7890-abcd-ef1234567890 |    85 | scored   |   450
b2c3d4e5-f6a7-8901-bcde-f12345678901 |    72 | scored   |   380
c3d4e5f6-a7b8-9012-cdef-123456789012 |    91 | scored   |   520

Total: 3 resume(s)
```

## Project Structure

```
src/
├── __init__.py      # Package initialization
├── models.py        # Data classes (Resume, Batch, BatchResume)
├── db.py            # SQLite database operations
├── tokenizer.py     # Token counting with tiktoken
├── csv_parser.py    # CSV parsing and validation
├── batcher.py       # Batch creation and chunking logic
├── scorer.py        # LLM integration with retry logic
└── main.py          # CLI entry point
```

## Architecture

```
CSV File → Parser → Resumes → Batcher → Batches → Scorer → Scores → Database
                      ↓                              ↓
                   SQLite ←──────────────────────────┘
```

**Key Design Decisions:**
- **No web framework**: CLI-only for simplicity
- **SQLite**: Zero-configuration, file-based database
- **tiktoken**: Standard tokenizer compatible with Claude/GPT models
- **Modular**: Each component is independent and testable

## Error Handling

- **Invalid CSV**: Clear error message with expected format
- **LLM Failures**: 3 retries with exponential backoff (1s, 2s, 4s)
- **Oversized Resumes**: Automatic chunking with score averaging

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Invalid input (bad CSV, missing file) |
| 2 | Processing error (LLM failures after retries) |

## License

MIT
