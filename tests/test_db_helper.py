"""Unit tests for db_helper — database archive unpacking."""

import os
import zipfile

import db_helper


def _run_in_dir(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)


def test_verify_returns_true_when_db_exists(monkeypatch, tmp_path):
    _run_in_dir(monkeypatch, tmp_path)
    (tmp_path / db_helper.DB_NAME).write_text("existing db")
    assert db_helper.verify_and_unpack_database() is True


def test_verify_unpacks_from_zip(monkeypatch, tmp_path):
    _run_in_dir(monkeypatch, tmp_path)
    zip_path = tmp_path / db_helper.ZIP_NAME
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr(db_helper.DB_NAME, "unpacked db content")

    assert db_helper.verify_and_unpack_database() is True
    assert os.path.exists(tmp_path / db_helper.DB_NAME)
    assert (tmp_path / db_helper.DB_NAME).read_text() == "unpacked db content"


def test_verify_returns_false_when_zip_corrupt(monkeypatch, tmp_path):
    _run_in_dir(monkeypatch, tmp_path)
    # A non-zip file with the expected name triggers the exception branch.
    (tmp_path / db_helper.ZIP_NAME).write_text("not a real zip archive")
    assert db_helper.verify_and_unpack_database() is False


def test_verify_returns_false_when_nothing_present(monkeypatch, tmp_path):
    _run_in_dir(monkeypatch, tmp_path)
    assert db_helper.verify_and_unpack_database() is False
