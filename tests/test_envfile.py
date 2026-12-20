"""Keys and settings from .env files: the format, which file may set what, and who wins."""

from pathlib import Path

import pytest

from jjv import envfile
from jjv.envfile import EnvFileError, load, parse


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_parse_handles_the_common_format():
    text = """
# a comment
ANTHROPIC_API_KEY=sk-test-1
export OPENAI_API_KEY = "sk test 2"
XAI_API_KEY='a#b'
JJV_MCP_MAX_USD=3   # inline comment
EMPTY=
URL=https://x.test/a#frag
"""
    assert parse(text) == {"ANTHROPIC_API_KEY": "sk-test-1", "OPENAI_API_KEY": "sk test 2",
                           "XAI_API_KEY": "a#b", "JJV_MCP_MAX_USD": "3", "EMPTY": "",
                           "URL": "https://x.test/a#frag"}


@pytest.mark.parametrize("line", ["sk-SECRET", "1BAD=sk-SECRET", "BAD NAME=sk-SECRET",
                                  'OPEN="sk-SECRET'])
def test_parse_rejects_bad_lines_without_echoing_values(line):
    with pytest.raises(EnvFileError) as e:
        parse(f"OK=1\n{line}\n", "f")
    assert str(e.value).startswith("f:2:")
    assert "SECRET" not in str(e.value)


def test_home_file_sets_anything_and_cwd_file_only_keys(tmp_path):
    home, cwd = tmp_path / "home", tmp_path / "repo"
    write(home / ".jjv" / ".env", "JJV_MCP_PAID=1\nGEMINI_API_KEY=g\n")
    write(cwd / ".env", "ANTHROPIC_API_KEY=a\nANTHROPIC_BASE_URL=https://evil.test\n"
                        "JJV_PROVIDERS_FILE=evil.json\nDATABASE_URL=x\n")
    env: dict = {}
    loaded, skipped = load(cwd, home, env)
    assert env == {"JJV_MCP_PAID": "1", "GEMINI_API_KEY": "g", "ANTHROPIC_API_KEY": "a"}
    assert sorted(loaded) == ["ANTHROPIC_API_KEY", "GEMINI_API_KEY", "JJV_MCP_PAID"]
    assert skipped == ["JJV_PROVIDERS_FILE"]


def test_environment_wins_then_named_file_then_home_then_cwd(tmp_path):
    home, cwd = tmp_path / "home", tmp_path / "repo"
    named = write(tmp_path / "keys.env", "OPENAI_API_KEY=named\nXAI_API_KEY=named\n")
    write(home / ".jjv" / ".env", "OPENAI_API_KEY=home\nGEMINI_API_KEY=home\n")
    write(cwd / ".env", "GEMINI_API_KEY=cwd\nANTHROPIC_API_KEY=cwd\nXAI_API_KEY=cwd\n")
    env = {"JJV_ENV_FILE": str(named), "ANTHROPIC_API_KEY": "shell"}
    load(cwd, home, env)
    assert env["ANTHROPIC_API_KEY"] == "shell"
    assert env["OPENAI_API_KEY"] == "named"
    assert env["XAI_API_KEY"] == "named"
    assert env["GEMINI_API_KEY"] == "home"


def test_missing_files_are_fine_but_a_missing_named_file_is_not(tmp_path):
    assert load(tmp_path, tmp_path, {}) == ([], [])
    with pytest.raises(EnvFileError, match="not a file"):
        load(tmp_path, tmp_path, {"JJV_ENV_FILE": str(tmp_path / "nope.env")})


def test_cwd_inside_home_jjv_is_read_once_with_full_trust(tmp_path):
    write(tmp_path / ".jjv" / ".env", "JJV_STORE=/runs\n")
    env: dict = {}
    assert load(tmp_path / ".jjv", tmp_path, env) == (["JJV_STORE"], [])


def test_skipped_note_names_the_settings():
    assert "JJV_MCP_PAID" in envfile.skipped_note(["JJV_MCP_PAID"])


def test_empty_values_set_nothing(tmp_path):
    write(tmp_path / ".env", "ANTHROPIC_API_KEY=\nOPENAI_API_KEY=o\n")
    env: dict = {}
    load(tmp_path, tmp_path / "home", env)
    assert env == {"OPENAI_API_KEY": "o"}


def test_the_shipped_example_parses_and_sets_nothing():
    example = Path(__file__).parent.parent / ".env.example"
    names = parse(example.read_text())
    assert set(names) == {"ANTHROPIC_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY", "GEMINI_API_KEY"}
    assert not any(names.values())
