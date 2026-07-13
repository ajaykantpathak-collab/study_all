"""Unit tests for ingest_vault — row formatting, hashing, progress tracking.

These tests avoid all network / Supabase / Gemini calls and only exercise the
pure helpers and the resumable Progress tracker.
"""

import json

import pytest

ingest_vault = pytest.importorskip("ingest_vault")


# ── format_row ───────────────────────────────────────────────────────────────
def test_format_row_full():
    row = {
        "board": "CBSE",
        "level": "Class 10",
        "subject": "Science",
        "question_type": "MCQ",
        "difficulty": "medium",
        "question": "  What is force?  ",
        "solution_en": " Mass times acceleration ",
        "solution_hi": " बल ",
        "diagram_code": " graph TD; A-->B ",
    }
    out = ingest_vault.format_row(row)
    assert out.startswith("[CBSE | Class 10 | Science | MCQ | Difficulty: medium]")
    assert "Question: What is force?" in out
    assert "Answer (English): Mass times acceleration" in out
    assert "Answer (Hindi): बल" in out
    assert "Diagram: graph TD; A-->B" in out


def test_format_row_minimal():
    out = ingest_vault.format_row({"question": "Q only"})
    assert out == "Question: Q only"


def test_format_row_empty_row():
    assert ingest_vault.format_row({}) == ""


def test_format_row_skips_blank_diagram():
    out = ingest_vault.format_row({"question": "q", "diagram_code": "   "})
    assert "Diagram" not in out


def test_format_row_meta_without_difficulty():
    out = ingest_vault.format_row({"board": "CBSE", "question": "q"})
    assert out.startswith("[CBSE]")
    assert "Difficulty" not in out


# ── sha256 ───────────────────────────────────────────────────────────────────
def test_sha256_deterministic():
    assert ingest_vault.sha256("hello") == ingest_vault.sha256("hello")


def test_sha256_differs():
    assert ingest_vault.sha256("a") != ingest_vault.sha256("b")


def test_sha256_known_value():
    # sha256 of empty string
    assert ingest_vault.sha256("") == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


# ── Progress ─────────────────────────────────────────────────────────────────
def test_progress_fresh_defaults(tmp_path):
    prog = ingest_vault.Progress(path=str(tmp_path / "p.json"))
    assert prog.data["total_inserted"] == 0
    assert prog.done_ids == set()


def test_progress_mark_done_and_persist(tmp_path):
    path = tmp_path / "p.json"
    prog = ingest_vault.Progress(path=str(path))
    prog.mark_done([1, 2, 3], inserted=2, skipped=1, failed=0)

    assert prog.done_ids == {1, 2, 3}
    assert prog.data["total_inserted"] == 2
    assert prog.data["total_skipped"] == 1

    # Persisted to disk
    saved = json.loads(path.read_text())
    assert saved["ingested_ids"] == [1, 2, 3]
    assert saved["total_inserted"] == 2


def test_progress_resumes_from_existing_file(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({
        "ingested_ids": [10, 11],
        "total_inserted": 5,
        "total_skipped": 0,
        "total_failed": 1,
    }))
    prog = ingest_vault.Progress(path=str(path))
    assert prog.done_ids == {10, 11}
    assert prog.data["total_inserted"] == 5


def test_progress_corrupt_file_resets(tmp_path):
    path = tmp_path / "p.json"
    path.write_text("{ not valid json")
    prog = ingest_vault.Progress(path=str(path))
    # Falls back to defaults instead of raising.
    assert prog.data["total_inserted"] == 0
    assert prog.done_ids == set()


def test_progress_summary_string(tmp_path):
    prog = ingest_vault.Progress(path=str(tmp_path / "p.json"))
    prog.mark_done([1], inserted=3, skipped=2, failed=1)
    summary = prog.summary()
    assert "Inserted: 3" in summary
    assert "Skipped: 2" in summary
    assert "Failed: 1" in summary
