import ast
from pathlib import Path
from unittest.mock import patch

from git_push_helper import GITHUB_REPO_URL, run_command


ROOT = Path(__file__).parent


def test_streamlit_keeps_cors_and_xsrf_protection_enabled():
    config = (ROOT / ".devcontainer" / "devcontainer.json").read_text()

    assert "--server.enableCORS false" not in config
    assert "--server.enableXsrfProtection false" not in config


def test_app_does_not_accept_a_service_role_key():
    source = (ROOT / "app.py").read_text()
    tree = ast.parse(source)
    functions = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }

    assert 'get_secret("SUPABASE_ANON_KEY")' in source
    assert 'get_secret("SUPABASE_KEY")' not in source
    assert not functions["init_supabase_client"].decorator_list


def test_private_history_queries_are_scoped_to_the_user():
    source = (ROOT / "app.py").read_text()
    tree = ast.parse(source)
    functions = {
        node.name: ast.get_source_segment(source, node)
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }

    assert '.eq("user_id", user_id)' in functions["check_cache"]
    assert '.eq("user_id", user_id)' in functions["delete_single_log"]


def test_private_history_has_database_authorization_policies():
    sql = (ROOT / "supabase_vault_index.sql").read_text()

    assert "alter table public.ai_logs enable row level security" in sql
    assert "ai_logs_select_own" in sql
    assert "ai_logs_insert_own" in sql
    assert "ai_logs_delete_own" in sql


def test_git_helper_rejects_shell_payloads_and_credentials():
    assert GITHUB_REPO_URL.fullmatch("https://github.com/example/project.git")
    assert not GITHUB_REPO_URL.fullmatch(
        "https://github.com/example/project.git;touch /tmp/pwned"
    )
    assert not GITHUB_REPO_URL.fullmatch(
        "https://token@github.com/example/project.git"
    )


@patch("git_push_helper.subprocess.run")
def test_git_helper_uses_argument_lists_without_a_shell(run):
    run.return_value.stdout = ""

    run_command(["git", "--version"], "failed")

    run.assert_called_once_with(
        ["git", "--version"],
        check=True,
        text=True,
        capture_output=True,
    )
