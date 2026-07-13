"""Unit tests for edtech_config — curriculum taxonomy and pedagogy profiles."""

import pytest

import edtech_config as ec


# ── class_band ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "class_num,expected",
    [
        ("1", "1-5"),
        ("5", "1-5"),
        ("6", "6-8"),
        ("8", "6-8"),
        ("9", "9-10"),
        ("10", "9-10"),
        ("11", "11-12"),
        ("12", "11-12"),
        ("13", "11-12"),  # anything above 10 falls into 11-12
    ],
)
def test_class_band(class_num, expected):
    assert ec.class_band(class_num) == expected


# ── subjects_for_school ─────────────────────────────────────────────────────────
def test_subjects_for_school_uses_band():
    assert ec.subjects_for_school("3") == ec.SUBJECTS_BY_CLASS["1-5"]
    assert ec.subjects_for_school("7") == ec.SUBJECTS_BY_CLASS["6-8"]
    assert ec.subjects_for_school("9") == ec.SUBJECTS_BY_CLASS["9-10"]
    assert ec.subjects_for_school("12") == ec.SUBJECTS_BY_CLASS["11-12"]


def test_subjects_for_school_contains_mathematics():
    for cls in ("1", "6", "9"):
        assert "Mathematics" in ec.subjects_for_school(cls)


# ── _board_to_rag ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "board,expected",
    [
        ("CBSE", "CBSE"),
        ("ICSE", "ICSE"),
        ("International (IGCSE / IB / Cambridge)", "International"),
        ("Something Else", "Something Else"),
    ],
)
def test_board_to_rag(board, expected):
    assert ec._board_to_rag(board) == expected


# ── pedagogy_profile: school mode ────────────────────────────────────────────────
def test_pedagogy_profile_school_basic():
    profile = ec.pedagogy_profile(
        learning_mode="School (Class 1–12)",
        board="CBSE",
        class_num="10",
        stream=None,
        exam=None,
        subject="Science",
        lang="en",
    )
    assert profile["rag_board"] == "CBSE"
    assert profile["rag_level"] == "Class 10"
    assert profile["rag_subject"] == "Science"
    assert profile["class_num"] == "10"
    assert profile["exam"] is None
    assert profile["hindi_only"] is False
    assert "CBSE · Class 10" in profile["display_label"]
    assert "Science" in profile["display_label"]


def test_pedagogy_profile_school_defaults_class_10():
    profile = ec.pedagogy_profile(
        learning_mode="School (Class 1–12)",
        board="ICSE",
        class_num=None,
        stream=None,
        exam=None,
        subject="",
        lang="en",
    )
    assert profile["class_num"] == "10"
    assert profile["rag_level"] == "Class 10"
    # empty subject → None in rag, "General" in label
    assert profile["rag_subject"] is None
    assert "General" in profile["display_label"]


def test_pedagogy_profile_school_stream_only_for_senior():
    senior = ec.pedagogy_profile(
        learning_mode="School (Class 1–12)",
        board="CBSE",
        class_num="11",
        stream="Science — PCM (Physics, Chemistry, Maths)",
        exam=None,
        subject="Physics",
        lang="en",
    )
    assert "Stream:" in senior["display_label"]

    junior = ec.pedagogy_profile(
        learning_mode="School (Class 1–12)",
        board="CBSE",
        class_num="8",
        stream="Science — PCM (Physics, Chemistry, Maths)",
        exam=None,
        subject="Science",
        lang="en",
    )
    assert "Stream:" not in junior["display_label"]


def test_pedagogy_profile_school_ncert_chapter_in_label():
    profile = ec.pedagogy_profile(
        learning_mode="School (Class 1–12)",
        board="CBSE",
        class_num="10",
        stream=None,
        exam=None,
        subject="Science",
        lang="en",
        ncert_chapter="Electricity",
    )
    assert profile["ncert_chapter"] == "Electricity"
    assert "Electricity" in profile["display_label"]


# ── pedagogy_profile: competitive mode ───────────────────────────────────────────
def test_pedagogy_profile_competitive():
    profile = ec.pedagogy_profile(
        learning_mode="Competitive Exams",
        board="ignored",
        class_num=None,
        stream=None,
        exam="NEET (UG Medical)",
        subject="Physics",
        lang="en",
    )
    meta = ec.COMPETITIVE_EXAMS["NEET (UG Medical)"]
    assert profile["rag_board"] == meta["board"]
    assert profile["rag_level"] == meta["level"]
    assert profile["exam"] == "NEET (UG Medical)"
    assert profile["class_num"] is None
    assert profile["stream"] is None
    assert "NEET (UG Medical)" in profile["display_label"]
    assert meta["style"] in profile["tone"]


def test_pedagogy_profile_competitive_without_exam_falls_back_to_school():
    # learning_mode competitive but no exam → school branch
    profile = ec.pedagogy_profile(
        learning_mode="Competitive Exams",
        board="CBSE",
        class_num="9",
        stream=None,
        exam=None,
        subject="Science",
        lang="en",
    )
    assert profile["exam"] is None
    assert profile["rag_level"] == "Class 9"


def test_pedagogy_profile_hindi_only_flag():
    profile = ec.pedagogy_profile(
        learning_mode="School (Class 1–12)",
        board="CBSE",
        class_num="6",
        stream=None,
        exam=None,
        subject="Hindi",
        lang="hi",
        hindi_only=True,
    )
    assert profile["hindi_only"] is True


# ── tone / vocab / depth / diagrams helpers ──────────────────────────────────────
def test_school_tone_varies_by_class():
    assert "playful" in ec._school_tone("2", "CBSE")
    assert "primary" in ec._school_tone("5", "CBSE")
    assert "middle-school" in ec._school_tone("7", "CBSE")
    assert "board-exam" in ec._school_tone("10", "CBSE")
    assert "senior secondary" in ec._school_tone("12", "CBSE")


def test_school_vocab_varies_by_class():
    assert ec._school_vocab("2") != ec._school_vocab("12")
    assert "jargon" in ec._school_vocab("3")


def test_school_depth_by_band():
    assert ec._school_depth("2", "1-5").startswith("short answers")
    assert "step-by-step" in ec._school_depth("7", "6-8")
    assert "board-pattern" in ec._school_depth("10", "9-10")
    assert "derivations" in ec._school_depth("12", "11-12")


def test_school_diagrams_by_band():
    assert "number lines" in ec._school_diagrams("2", "1-5")
    assert "Mermaid" in ec._school_diagrams("12", "11-12")


def test_competitive_tone_embeds_exam_and_style():
    out = ec._competitive_tone("JEE", "rigorous style")
    assert "JEE" in out and "rigorous style" in out


# ── build_rag_query ──────────────────────────────────────────────────────────────
def test_build_rag_query_joins_non_empty_parts():
    profile = {
        "rag_board": "CBSE",
        "rag_level": "Class 10",
        "rag_subject": "Science",
        "ncert_chapter": "Electricity",
    }
    q = ec.build_rag_query("what is ohm's law", profile)
    assert q == "CBSE | Class 10 | Science | Electricity | what is ohm's law"


def test_build_rag_query_skips_missing():
    profile = {"rag_board": "CBSE", "rag_level": None, "rag_subject": "", "ncert_chapter": None}
    q = ec.build_rag_query("prompt", profile)
    assert q == "CBSE | prompt"


# ── filter_rag_docs ──────────────────────────────────────────────────────────────
def test_filter_rag_docs_empty():
    assert ec.filter_rag_docs([], {"rag_board": "CBSE"}) == []


def test_filter_rag_docs_matches_board_and_level():
    docs = [
        {"metadata": {"board": "CBSE", "level": "Class 10"}, "id": 1},
        {"metadata": {"board": "ICSE", "level": "Class 10"}, "id": 2},
    ]
    profile = {"rag_board": "CBSE", "rag_level": "Class 10"}
    filtered = ec.filter_rag_docs(docs, profile)
    assert [d["id"] for d in filtered] == [1]


def test_filter_rag_docs_falls_back_when_none_match():
    docs = [
        {"metadata": {"board": "ICSE", "level": "Class 5"}, "id": 1},
        {"metadata": {"board": "International", "level": "Class 6"}, "id": 2},
    ]
    profile = {"rag_board": "CBSE", "rag_level": "Class 10"}
    # No matches → returns all docs unchanged.
    assert ec.filter_rag_docs(docs, profile) == docs


def test_filter_rag_docs_missing_metadata_matches():
    docs = [{"id": 1}, {"metadata": None, "id": 2}]
    profile = {"rag_board": "CBSE", "rag_level": "Class 10"}
    # Docs with no board/level metadata are not filtered out.
    assert ec.filter_rag_docs(docs, profile) == docs


# ── cache_key ────────────────────────────────────────────────────────────────────
def test_cache_key_plain():
    profile = {"display_label": "CBSE · Class 10 · Science"}
    assert ec.cache_key("  What is force?  ", profile) == "[CBSE · Class 10 · Science] What is force?"


def test_cache_key_hindi_only_tag():
    profile = {"display_label": "CBSE · Class 6 · Hindi", "hindi_only": True}
    key = ec.cache_key("प्रश्न", profile)
    assert "|hi-only]" in key


# ── build_system_instruction ─────────────────────────────────────────────────────
def _minimal_profile(**overrides):
    base = {
        "display_label": "CBSE · Class 10 · Science",
        "tone": "focused tutor",
        "vocab": "standard vocabulary",
        "depth": "board-pattern answers",
        "diagrams": "Mermaid flowcharts",
    }
    base.update(overrides)
    return base


def test_build_system_instruction_english():
    out = ec.build_system_instruction(_minimal_profile(), "", "en")
    assert "Intellect Engine" in out
    assert "clear Indian English" in out
    assert "No verified vault excerpts" in out  # empty context placeholder


def test_build_system_instruction_hindi_only_rule():
    out = ec.build_system_instruction(_minimal_profile(hindi_only=True), "", "hi")
    assert "ENTIRE answer in Hindi" in out


def test_build_system_instruction_hindi_lang():
    out = ec.build_system_instruction(_minimal_profile(), "", "hi")
    assert "Respond in Hindi" in out


def test_build_system_instruction_includes_context_and_chapter():
    profile = _minimal_profile(ncert_chapter="Electricity", rag_subject="Science")
    out = ec.build_system_instruction(profile, "VAULT EXCERPT TEXT", "en")
    assert "VAULT EXCERPT TEXT" in out
    assert "NCERT focus" in out
    assert "Electricity" in out
