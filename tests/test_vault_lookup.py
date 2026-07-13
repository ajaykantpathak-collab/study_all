"""Unit tests for vault_lookup — semantic Q→A lookup helpers."""

import sqlite3

import pytest

import vault_lookup as vl


# ── _parse_document_content ──────────────────────────────────────────────────────
def test_parse_document_content_all_fields():
    content = (
        "[CBSE | Class 10 | Science]\n"
        "Question: What is Ohm's law?\n"
        "Answer (English): V = IR\n"
        "Answer (Hindi): वी = आई आर\n"
        "Diagram: graph TD; A-->B"
    )
    out = vl._parse_document_content(content)
    assert out["question"] == "What is Ohm's law?"
    assert out["solution_en"] == "V = IR"
    assert out["solution_hi"] == "वी = आई आर"
    assert out["diagram_code"] == "graph TD; A-->B"


def test_parse_document_content_empty():
    out = vl._parse_document_content("")
    assert out == {"question": "", "solution_en": "", "solution_hi": "", "diagram_code": ""}


def test_parse_document_content_regex_fallback_multiline_answer():
    content = (
        "Question: Explain photosynthesis\n"
        "Answer (English): Line one\nLine two continues"
    )
    out = vl._parse_document_content(content)
    # The line-based parse only grabs "Line one"; but since solution_en is set,
    # regex fallback is not triggered. Verify line-based capture.
    assert out["solution_en"] == "Line one"
    assert out["question"] == "Explain photosynthesis"


def test_parse_document_content_regex_fallback_when_no_line_answer():
    # No "Answer (English):" at start of a line handled by splitlines because
    # it is on its own line — construct a case where fallback regex is needed.
    content = "Prefix Answer (English): captured by regex\nDiagram: d"
    out = vl._parse_document_content(content)
    assert "captured by regex" in out["solution_en"]


# ── _pick_solution ───────────────────────────────────────────────────────────────
def test_pick_solution_prefers_hindi_when_hindi_only():
    row = {"solution_en": "english", "solution_hi": "hindi"}
    assert vl._pick_solution(row, hindi_only=True) == "hindi"


def test_pick_solution_hindi_only_falls_back_to_english_with_note():
    row = {"solution_en": "english", "solution_hi": ""}
    out = vl._pick_solution(row, hindi_only=True)
    assert out.startswith("english")
    assert "Hindi solution not in vault" in out


def test_pick_solution_default_prefers_english():
    row = {"solution_en": "english", "solution_hi": "hindi"}
    assert vl._pick_solution(row, hindi_only=False) == "english"


def test_pick_solution_hindi_when_no_english():
    row = {"solution_en": "", "solution_hi": "hindi"}
    assert vl._pick_solution(row, hindi_only=False) == "hindi"


def test_pick_solution_empty():
    assert vl._pick_solution({}, hindi_only=False) == ""


# ── _format_answer ───────────────────────────────────────────────────────────────
def test_format_answer_includes_core_fields():
    row = {"solution_en": "V = IR", "solution_hi": "", "diagram_code": "graph TD; A-->B"}
    out = vl._format_answer(
        row,
        matched_question="What is Ohm's law?",
        similarity=0.91,
        source="Supabase vector",
        hindi_only=False,
        profile_label="CBSE · Class 10",
    )
    assert "From your question bank" in out
    assert "What is Ohm's law?" in out
    assert "V = IR" in out
    assert "91%" in out
    assert "Diagram:" in out
    assert "graph TD; A-->B" in out


def test_format_answer_without_diagram():
    row = {"solution_en": "answer", "solution_hi": "", "diagram_code": ""}
    out = vl._format_answer(
        row,
        matched_question="Q",
        similarity=0.8,
        source="src",
        hindi_only=False,
        profile_label="label",
    )
    assert "Diagram:" not in out


# ── _similarity_from_hit ─────────────────────────────────────────────────────────
def test_similarity_from_hit_similarity_field():
    assert vl._similarity_from_hit({"similarity": 0.75}) == 0.75


def test_similarity_from_hit_distance_field():
    assert vl._similarity_from_hit({"distance": 0.1}) == pytest.approx(0.9)


def test_similarity_from_hit_distance_clamped_to_zero():
    assert vl._similarity_from_hit({"distance": 2.0}) == 0.0


def test_similarity_from_hit_none():
    assert vl._similarity_from_hit({}) == 0.0
    assert vl._similarity_from_hit({"similarity": None}) == 0.0


# ── _local_filter_sql ────────────────────────────────────────────────────────────
def test_local_filter_sql_no_profile_filters():
    sql, params = vl._local_filter_sql({})
    assert "academic_vault" in sql
    assert params == []


def test_local_filter_sql_with_all_filters():
    profile = {"rag_board": "CBSE", "rag_level": "Class 10", "rag_subject": "Science"}
    sql, params = vl._local_filter_sql(profile)
    assert "board = ?" in sql
    assert "level LIKE ?" in sql
    assert "subject LIKE ?" in sql
    assert params == ["CBSE", "%Class 10%", "%Science%"]


# ── _local_token_filter_sql ──────────────────────────────────────────────────────
def test_local_token_filter_sql_extracts_tokens():
    profile = {"rag_board": "CBSE"}
    sql, params = vl._local_token_filter_sql("Explain photosynthesis process", profile)
    # long tokens (len>=4) become LIKE clauses
    assert "LOWER(question) LIKE ?" in sql
    assert any("photosynthesis" in p for p in params)


def test_local_token_filter_sql_no_long_tokens_returns_base():
    profile = {"rag_board": "CBSE"}
    base_sql, base_params = vl._local_filter_sql(profile)
    sql, params = vl._local_token_filter_sql("a an the of", profile)
    assert sql == base_sql
    assert params == base_params


# ── lookup_local_fuzzy (integration with temp sqlite) ────────────────────────────
@pytest.fixture
def vault_db(tmp_path):
    db = tmp_path / "vault.db"
    conn = sqlite3.connect(db)
    conn.execute(
        """
        CREATE TABLE academic_vault (
            id INTEGER PRIMARY KEY,
            question TEXT,
            solution_en TEXT,
            solution_hi TEXT,
            diagram_code TEXT,
            board TEXT,
            level TEXT,
            subject TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO academic_vault (id, question, solution_en, board, level, subject) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (1, "What is the boiling point of water at sea level?", "100 degrees Celsius",
         "CBSE", "Class 10", "Science"),
    )
    conn.commit()
    conn.close()
    return str(db)


def test_lookup_local_fuzzy_missing_db_returns_none():
    assert vl.lookup_local_fuzzy("some query text", {}, db_path="/nonexistent/vault.db") is None


def test_lookup_local_fuzzy_short_query_returns_none(vault_db):
    assert vl.lookup_local_fuzzy("short", {}, db_path=vault_db) is None


def test_lookup_local_fuzzy_match(vault_db):
    profile = {"rag_board": "CBSE", "rag_level": "Class 10", "rag_subject": "Science",
               "display_label": "CBSE · Class 10", "hindi_only": False}
    match = vl.lookup_local_fuzzy(
        "What is the boiling point of water at sea level?", profile, db_path=vault_db
    )
    assert match is not None
    assert isinstance(match, vl.VaultMatch)
    assert match.source == "local_fuzzy"
    assert match.vault_id == 1
    assert "100 degrees Celsius" in match.answer


def test_lookup_local_fuzzy_no_match_below_threshold(vault_db):
    profile = {"display_label": "x", "hindi_only": False}
    match = vl.lookup_local_fuzzy(
        "completely unrelated gibberish about quantum tunneling astronomy", profile,
        db_path=vault_db,
    )
    assert match is None


# ── lookup_supabase_vector with fakes ────────────────────────────────────────────
class _FakeEmbedding:
    def __init__(self, values):
        self.values = values


class _FakeEmbedResult:
    def __init__(self, values):
        self.embeddings = [_FakeEmbedding(values)]


class _FakeModels:
    def __init__(self, values):
        self._values = values

    def embed_content(self, **kwargs):
        return _FakeEmbedResult(self._values)


class _FakeGeminiClient:
    def __init__(self, values):
        self.models = _FakeModels(values)


class _FakeRPC:
    def __init__(self, data):
        self._data = data

    def execute(self):
        class R:
            pass

        r = R()
        r.data = self._data
        return r


class _FakeSupabase:
    def __init__(self, rpc_data, row=None):
        self._rpc_data = rpc_data
        self._row = row

    def rpc(self, name, params):
        return _FakeRPC(self._rpc_data)

    def table(self, name):
        return _FakeTable(self._row)


class _FakeTable:
    def __init__(self, row):
        self._row = row

    def select(self, *a, **k):
        return self

    def eq(self, *a, **k):
        return self

    def limit(self, *a, **k):
        return self

    def execute(self):
        class R:
            pass

        r = R()
        r.data = [self._row] if self._row else []
        return r


def test_embed_query_none_when_no_embeddings():
    class C:
        class models:
            @staticmethod
            def embed_content(**k):
                class R:
                    embeddings = []
                return R()

    assert vl._embed_query(C(), "text") is None


def test_embed_query_returns_values():
    client = _FakeGeminiClient([0.1, 0.2, 0.3])
    assert vl._embed_query(client, "text") == [0.1, 0.2, 0.3]


def test_embed_query_handles_exception():
    class C:
        class models:
            @staticmethod
            def embed_content(**k):
                raise RuntimeError("boom")

    assert vl._embed_query(C(), "text") is None


def test_lookup_supabase_vector_high_similarity():
    doc = {
        "similarity": 0.95,
        "metadata": {"vault_id": 7, "board": "CBSE", "level": "Class 10"},
        "content": "Question: What is force?\nAnswer (English): Mass times acceleration",
    }
    row = {"id": 7, "question": "What is force?", "solution_en": "Mass times acceleration",
           "solution_hi": "", "diagram_code": ""}
    supabase = _FakeSupabase(rpc_data=[doc], row=row)
    gemini = _FakeGeminiClient([0.1] * 8)
    profile = {"rag_board": "CBSE", "rag_level": "Class 10", "rag_subject": "Science",
               "display_label": "CBSE · Class 10", "hindi_only": False}

    match = vl.lookup_supabase_vector("what is force", profile, supabase, gemini)
    assert match is not None
    assert match.source == "supabase_vector"
    assert match.vault_id == 7
    assert "Mass times acceleration" in match.answer


def test_lookup_supabase_vector_below_threshold_returns_none():
    doc = {"similarity": 0.10, "metadata": {}, "content": "Question: q\nAnswer (English): a"}
    supabase = _FakeSupabase(rpc_data=[doc])
    gemini = _FakeGeminiClient([0.1] * 8)
    profile = {"display_label": "x", "hindi_only": False}
    assert vl.lookup_supabase_vector("query text here", profile, supabase, gemini) is None


def test_lookup_supabase_vector_no_embedding_returns_none():
    class NoEmbed:
        class models:
            @staticmethod
            def embed_content(**k):
                class R:
                    embeddings = []
                return R()

    supabase = _FakeSupabase(rpc_data=[])
    profile = {"display_label": "x"}
    assert vl.lookup_supabase_vector("query text", profile, supabase, NoEmbed()) is None


# ── lookup_vault_answer orchestration ────────────────────────────────────────────
def test_lookup_vault_answer_prefers_vector(monkeypatch):
    sentinel = vl.VaultMatch("a", "q", 0.9, "supabase_vector", 1, "label")
    monkeypatch.setattr(vl, "lookup_supabase_vector", lambda *a, **k: sentinel)
    monkeypatch.setattr(vl, "lookup_local_fuzzy", lambda *a, **k: pytest.fail("should not be called"))
    assert vl.lookup_vault_answer("q", {}, None, None) is sentinel


def test_lookup_vault_answer_falls_back_to_local(monkeypatch):
    local = vl.VaultMatch("a", "q", 0.8, "local_fuzzy", 2, "label")
    monkeypatch.setattr(vl, "lookup_supabase_vector", lambda *a, **k: None)
    monkeypatch.setattr(vl, "lookup_local_fuzzy", lambda *a, **k: local)
    assert vl.lookup_vault_answer("q", {}, None, None) is local


# ── vault_context_for_ai ─────────────────────────────────────────────────────────
def test_vault_context_for_ai_none():
    assert vl.vault_context_for_ai(None) == ""


def test_vault_context_for_ai_builds_context():
    match = vl.VaultMatch("answer body", "matched Q", 0.9, "src", 1, "label")
    out = vl.vault_context_for_ai(match)
    assert "matched Q" in out
    assert "answer body" in out
