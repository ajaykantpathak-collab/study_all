"""Shared utilities for the CoreAI study_all project.

Central home for values and helpers that were previously copy-pasted across the
standalone scripts (database file names, the Supabase endpoint, secret loading,
SQLite connection handling and the ``academic_vault`` schema/insert helpers).
"""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Iterable, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Shared constants
# ─────────────────────────────────────────────────────────────────────────────
DB_NAME = "coreai_vault.db"
ZIP_NAME = "coreai_vault.zip"
SUPABASE_URL = "https://pyeddkjbcfzfcajcqhnj.supabase.co"
VAULT_TABLE = "academic_vault"

SECRETS_TOML_PATH = ".streamlit/secrets.toml"

# ─────────────────────────────────────────────────────────────────────────────
# Secret loading
# ─────────────────────────────────────────────────────────────────────────────
def _secret_from_toml(name: str) -> Optional[str]:
    """Read ``name`` from ``.streamlit/secrets.toml`` without importing streamlit."""
    secrets_path = Path(SECRETS_TOML_PATH)
    if not secrets_path.exists():
        return None
    text = secrets_path.read_text(encoding="utf-8")
    try:
        import tomllib  # Python 3.11+

        value = tomllib.loads(text).get(name)
        if value:
            return str(value)
    except Exception:
        pass
    # Naive fallback for environments without tomllib.
    for line in text.splitlines():
        if line.strip().startswith(name):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def get_secret(name: str, default: str = "") -> str:
    """Resolve a secret from the environment, ``secrets.toml`` then streamlit.

    Checks, in order: process environment, ``.streamlit/secrets.toml`` and the
    live ``st.secrets`` store (when running inside streamlit). Returns
    ``default`` when the secret cannot be found.
    """
    value = os.environ.get(name)
    if value:
        return value

    toml_value = _secret_from_toml(name)
    if toml_value:
        return toml_value

    try:
        import streamlit as st

        value = st.secrets[name]
        if value:
            return value
    except Exception:
        pass

    return default


# ─────────────────────────────────────────────────────────────────────────────
# SQLite helpers
# ─────────────────────────────────────────────────────────────────────────────
def database_exists(db_name: str = DB_NAME) -> bool:
    return os.path.exists(db_name)


def connect(db_name: str = DB_NAME, *, row_factory=None) -> sqlite3.Connection:
    """Open a SQLite connection to the vault database."""
    conn = sqlite3.connect(db_name)
    if row_factory is not None:
        conn.row_factory = row_factory
    return conn


VAULT_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {VAULT_TABLE} (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    board             TEXT,
    level             TEXT,
    subject           TEXT,
    question          TEXT UNIQUE,
    solution_en       TEXT,
    solution_hi       TEXT,
    diagram_code      TEXT,
    difficulty        TEXT,
    question_type     TEXT,
    source            TEXT,
    helpfulness_score REAL    DEFAULT 0.5,
    times_served      INTEGER DEFAULT 0,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

# Safe migrations: add any columns missing from older DB versions.
VAULT_MIGRATIONS = [
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN difficulty        TEXT",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN question_type     TEXT",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN source            TEXT",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN solution_hi       TEXT",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN diagram_code      TEXT",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN board             TEXT",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN helpfulness_score REAL    DEFAULT 0.5",
    f"ALTER TABLE {VAULT_TABLE} ADD COLUMN times_served      INTEGER DEFAULT 0",
]

VAULT_INDEXES = [
    f"CREATE INDEX IF NOT EXISTS idx_source     ON {VAULT_TABLE}(source)",
    f"CREATE INDEX IF NOT EXISTS idx_level      ON {VAULT_TABLE}(level)",
    f"CREATE INDEX IF NOT EXISTS idx_difficulty ON {VAULT_TABLE}(difficulty)",
    f"CREATE INDEX IF NOT EXISTS idx_subject    ON {VAULT_TABLE}(subject)",
]

VAULT_INSERT_SQL = f"""
    INSERT OR IGNORE INTO {VAULT_TABLE}
    (board, level, subject, question, solution_en, solution_hi,
     diagram_code, difficulty, question_type, source)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def init_vault_schema(
    conn: sqlite3.Connection,
    *,
    with_migrations: bool = True,
    with_indexes: bool = True,
) -> None:
    """Create the ``academic_vault`` table and (optionally) migrate/index it."""
    cursor = conn.cursor()
    cursor.execute(VAULT_SCHEMA)

    if with_migrations:
        for sql in VAULT_MIGRATIONS:
            try:
                cursor.execute(sql)
            except sqlite3.OperationalError:
                pass  # column already exists — skip silently

    if with_indexes:
        for sql in VAULT_INDEXES:
            cursor.execute(sql)

    conn.commit()


def insert_vault_rows(cursor: sqlite3.Cursor, rows: Iterable) -> None:
    """Bulk-insert rows into ``academic_vault``, skipping duplicates silently."""
    cursor.executemany(VAULT_INSERT_SQL, rows)


def clean_value(value) -> str:
    """Normalise any input to a clean, whitespace-collapsed string."""
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        import json

        try:
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            return str(value)
    return re.sub(r"\s+", " ", str(value).strip())


# ─────────────────────────────────────────────────────────────────────────────
# Supabase helper
# ─────────────────────────────────────────────────────────────────────────────
def make_supabase_client(key: str):
    """Create a Supabase client pointed at the project's endpoint."""
    from supabase import create_client

    return create_client(SUPABASE_URL, key)
