"""CLI entry point for Resume Scoring System."""
import argparse
import sys
from typing import Optional

from . import db
from .batcher import create_batches
from .csv_parser import parse_csv
from .models import Resume
from .scorer import score_batch, LLMError


def cmd_upload(args: argparse.Namespace) -> int:
    """Upload CSV and create resumes in database."""
    try:
        print(f"Parsing CSV file: {args.csv_file}")
        resumes = parse_csv(args.csv_file)
        print(f"Found {len(resumes)} resumes")

        conn = db.init_db()
        db.insert_resumes(conn, resumes)
        conn.close()

        print(f"Successfully uploaded {len(resumes)} resumes")
        return 0

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def cmd_batch(args: argparse.Namespace) -> int:
    """Create batches from pending resumes."""
    conn = db.init_db()
    resumes = db.get_all_resumes(conn, status="pending")

    if not resumes:
        print("No pending resumes to batch")
        conn.close()
        return 0

    print(f"Creating batches for {len(resumes)} resumes")
    batches, batch_resumes = create_batches(resumes)

    for batch in batches:
        batch_brs = [br for br in batch_resumes if br.batch_id == batch.id]
        db.insert_batch(conn, batch, batch_brs)

    conn.close()
    print(f"Created {len(batches)} batches")
    return 0


def cmd_process(args: argparse.Namespace) -> int:
    """Process all pending batches through LLM."""
    conn = db.init_db()
    batches = db.get_pending_batches(conn)

    if not batches:
        print("No pending batches to process")
        conn.close()
        return 0

    print(f"Processing {len(batches)} batches")
    errors = 0

    for batch in batches:
        batch_resumes = db.get_batch_resumes(conn, batch.id)
        print(f"  Scoring batch {batch.id} ({len(batch_resumes)} items, {batch.total_tokens} tokens)")

        try:
            db.update_batch_status(conn, batch.id, "processing")
            scores = score_batch(batch, batch_resumes)

            # Update individual scores
            for br, score in zip(batch_resumes, scores):
                db.update_batch_resume_score(conn, br.batch_id, br.resume_id, br.chunk_index, score)

                # If not a chunk, update resume score directly
                if br.chunk_index is None:
                    db.update_resume_score(conn, br.resume_id, score)

            db.update_batch_status(conn, batch.id, "completed")
            print(f"    Completed: scores = {scores}")

        except LLMError as e:
            db.update_batch_status(conn, batch.id, "failed", str(e))
            print(f"    Failed: {e}", file=sys.stderr)
            errors += 1

    # Handle chunk averaging for oversized resumes
    _average_chunk_scores(conn)

    conn.close()

    if errors:
        print(f"\n{errors} batch(es) failed")
        return 2
    return 0


def _average_chunk_scores(conn) -> None:
    """Average chunk scores for resumes that were split."""
    cursor = conn.connection if hasattr(conn, 'connection') else conn
    cursor = conn.cursor()

    # Find resumes with multiple chunks
    cursor.execute("""
        SELECT resume_id, AVG(chunk_score) as avg_score
        FROM batch_resumes
        WHERE chunk_index IS NOT NULL AND chunk_score IS NOT NULL
        GROUP BY resume_id
        HAVING COUNT(*) > 0
    """)

    for row in cursor.fetchall():
        resume_id = row[0]
        avg_score = round(row[1])
        cursor.execute(
            "UPDATE resumes SET score = ?, status = 'scored', scored_at = datetime('now') WHERE id = ?",
            (avg_score, resume_id)
        )

    conn.commit()


def cmd_list(args: argparse.Namespace) -> int:
    """List all resumes with scores."""
    conn = db.init_db()
    resumes = db.get_all_resumes(conn, status=args.status)
    conn.close()

    if not resumes:
        print("No resumes found")
        return 0

    # Print header
    print(f"{'UUID':<36} | {'Score':>5} | {'Status':<8} | {'Tokens':>6}")
    print("-" * 70)

    for resume in resumes:
        score_str = str(resume.score) if resume.score is not None else "-"
        print(f"{str(resume.id):<36} | {score_str:>5} | {resume.status:<8} | {resume.token_count:>6}")

    print(f"\nTotal: {len(resumes)} resume(s)")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Full pipeline: upload → batch → process → list."""
    print("=== UPLOAD ===")
    args_upload = argparse.Namespace(csv_file=args.csv_file)
    result = cmd_upload(args_upload)
    if result != 0:
        return result

    print("\n=== BATCH ===")
    args_batch = argparse.Namespace()
    result = cmd_batch(args_batch)
    if result != 0:
        return result

    print("\n=== PROCESS ===")
    args_process = argparse.Namespace()
    result = cmd_process(args_process)

    print("\n=== RESULTS ===")
    args_list = argparse.Namespace(status=None)
    cmd_list(args_list)

    return result


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Resume Scoring System - Score resumes using LLM"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Upload command
    upload_parser = subparsers.add_parser("upload", help="Upload CSV file of resumes")
    upload_parser.add_argument("csv_file", help="Path to CSV file")

    # Batch command
    subparsers.add_parser("batch", help="Create batches from pending resumes")

    # Process command
    subparsers.add_parser("process", help="Process pending batches through LLM")

    # List command
    list_parser = subparsers.add_parser("list", help="List resumes with scores")
    list_parser.add_argument(
        "--status",
        choices=["pending", "scored", "failed"],
        help="Filter by status"
    )

    # Run command (full pipeline)
    run_parser = subparsers.add_parser("run", help="Full pipeline: upload → batch → process → list")
    run_parser.add_argument("csv_file", help="Path to CSV file")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 1

    commands = {
        "upload": cmd_upload,
        "batch": cmd_batch,
        "process": cmd_process,
        "list": cmd_list,
        "run": cmd_run,
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
