"""Keep tests from reading the developer's real .env files and keys."""

import types

import pytest

from jjv import cli, envfile, mcp_server


@pytest.fixture(autouse=True)
def no_env_files(monkeypatch):
    stub = types.SimpleNamespace(load=lambda: ([], []), EnvFileError=envfile.EnvFileError,
                                 skipped_note=envfile.skipped_note)
    monkeypatch.setattr(cli, "envfile", stub)
    monkeypatch.setattr(mcp_server, "envfile", stub)
