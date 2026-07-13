"""Unit tests for count_all — local counting / config helpers."""

import json

import count_all


def test_load_supabase_key_from_env(monkeypatch):
    monkeypatch.setenv("SUPABASE_KEY", "env-key-123")
    assert count_all.load_supabase_key() == "env-key-123"


def test_load_supabase_key_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    assert count_all.load_supabase_key() is None


def test_load_supabase_key_from_secrets_toml(monkeypatch, tmp_path):
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    secrets_dir = tmp_path / ".streamlit"
    secrets_dir.mkdir()
    (secrets_dir / "secrets.toml").write_text('SUPABASE_KEY = "toml-key-456"\n', encoding="utf-8")
    assert count_all.load_supabase_key() == "toml-key-456"


def test_progress_counts_missing(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert count_all.progress_counts() is None


def test_progress_counts_reads_file(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    payload = {
        "ingested_ids": [1, 2, 3],
        "total_inserted": 10,
        "total_skipped": 2,
        "total_failed": 1,
        "last_updated": "2024-01-01T00:00:00",
    }
    (tmp_path / count_all.PROGRESS_FILE).write_text(json.dumps(payload), encoding="utf-8")
    result = count_all.progress_counts()
    assert result["ingested_ids"] == 3
    assert result["total_inserted"] == 10
    assert result["total_skipped"] == 2
    assert result["total_failed"] == 1
    assert result["last_updated"] == "2024-01-01T00:00:00"


def test_progress_counts_defaults_for_missing_keys(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / count_all.PROGRESS_FILE).write_text("{}", encoding="utf-8")
    result = count_all.progress_counts()
    assert result["ingested_ids"] == 0
    assert result["total_inserted"] == 0
    assert result["last_updated"] is None


def test_local_counts_missing_db(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert count_all.local_counts() is None
