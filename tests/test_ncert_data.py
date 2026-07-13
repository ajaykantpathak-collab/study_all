"""Unit tests for ncert_data — NCERT chapter index helpers."""

import ncert_data as nd


def test_chapter_any_constant():
    assert nd.CHAPTER_ANY.startswith("—")


def test_ncert_subjects_for_class_sorted():
    subjects = nd.ncert_subjects_for_class("10")
    assert subjects == sorted(subjects)
    assert "Mathematics" in subjects
    assert "Science" in subjects


def test_ncert_subjects_for_unknown_class_empty():
    assert nd.ncert_subjects_for_class("99") == []


def test_ncert_chapters_for_known():
    chapters = nd.ncert_chapters_for("10", "Science")
    assert chapters[0] == nd.CHAPTER_ANY
    assert "Electricity" in chapters
    # First entry is the sentinel, followed by real chapters.
    assert len(chapters) > 1


def test_ncert_chapters_for_empty_subject_returns_sentinel_only():
    assert nd.ncert_chapters_for("10", "") == [nd.CHAPTER_ANY]


def test_ncert_chapters_for_unknown_subject_returns_sentinel_only():
    assert nd.ncert_chapters_for("10", "Underwater Basket Weaving") == [nd.CHAPTER_ANY]


def test_ncert_chapters_for_uses_subject_alias():
    # "Social Studies" is aliased to "Social Science"
    aliased = nd.ncert_chapters_for("10", "Social Studies")
    direct = nd.ncert_chapters_for("10", "Social Science")
    assert aliased == direct
    assert len(aliased) > 1


def test_ncert_chapters_for_unknown_class():
    assert nd.ncert_chapters_for("99", "Science") == [nd.CHAPTER_ANY]


def test_chapter_available_true_for_known():
    assert nd.chapter_available("10", "Science") is True
    assert nd.chapter_available("10", "Social Studies") is True  # via alias


def test_chapter_available_false_for_unknown():
    assert nd.chapter_available("10", "Underwater Basket Weaving") is False
    assert nd.chapter_available("99", "Science") is False


def test_alias_mapping_consistency():
    # Every alias target must correspond to how chapters resolve.
    for alias, target in nd.SUBJECT_ALIASES.items():
        # chapter_available should agree with ncert_chapters_for length > 1
        for cls in nd.NCERT_SYLLABUS:
            available = nd.chapter_available(cls, alias)
            chapters = nd.ncert_chapters_for(cls, alias)
            if available:
                assert len(chapters) > 1
            else:
                assert chapters == [nd.CHAPTER_ANY]
