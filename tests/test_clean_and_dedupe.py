"""Unit tests for clean_and_dedupe — question-text normalization."""

import clean_and_dedupe as cd


def test_clean_question_text_empty():
    assert cd.clean_question_text("") == ""
    assert cd.clean_question_text(None) == ""


def test_clean_question_text_lowercases():
    assert cd.clean_question_text("HELLO World") == "hello world"


def test_clean_question_text_removes_punctuation():
    assert cd.clean_question_text("What is 2+2? (hint!)") == "what is 22 hint"


def test_clean_question_text_flattens_whitespace():
    assert cd.clean_question_text("  multiple   spaces\tand\nnewlines ") == "multiple spaces and newlines"


def test_clean_question_text_keeps_alphanumerics():
    assert cd.clean_question_text("Chapter 3: Motion, Speed & Velocity") == "chapter 3 motion speed velocity"


def test_clean_question_text_normalizes_duplicates_identically():
    a = cd.clean_question_text("What is Force?")
    b = cd.clean_question_text("what is   force!!!")
    assert a == b == "what is force"
