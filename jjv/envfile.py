"""Read keys and settings from .env files, so they need not live in a shell profile.

Three files are read, and a variable already in the environment always wins:

    JJV_ENV_FILE    a file you name; every variable in it is read. It must exist.
    ~/.jjv/.env     yours; every variable in it is read.
    ./.env          the directory jjv runs in; only names ending in _API_KEY are read.

The current directory gets less trust because jjv is often run inside a repository it is
reviewing. A .env there could otherwise set ANTHROPIC_BASE_URL or JJV_PROVIDERS_FILE and
send your real keys to someone else's server.

The format is the common one: ``NAME=value`` lines, an optional ``export``, ``#`` comments,
and values in single or double quotes. Nothing is expanded. Values are never printed. An
empty value sets nothing, so a copied .env.example does not hide a Claude Code sign-in.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


class EnvFileError(Exception):
    pass


def parse(text: str, source: str = ".env") -> dict[str, str]:
    """Return the variables in a .env file's text."""
    found: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        name, sep, value = line.partition("=")
        name = name.strip()
        if not sep or not NAME.match(name):
            raise EnvFileError(f"{source}:{number}: expected NAME=value")
        value = value.strip()
        if value[:1] in ("'", '"'):
            quote = value[0]
            end = value.find(quote, 1)
            if end < 0:
                raise EnvFileError(f"{source}:{number}: {name} has no closing {quote}")
            value = value[1:end]
        else:
            value = re.split(r"\s+#", value, maxsplit=1)[0].rstrip()
        found[name] = value
    return found


def read(path: Path) -> dict[str, str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        raise EnvFileError(f"cannot read {path}: {e.strerror or e}") from None
    return parse(text, str(path))


def load(cwd: Path | None = None, home: Path | None = None,
         environ: os._Environ | dict | None = None) -> tuple[list[str], list[str]]:
    """Set variables from the .env files that are not set already.

    Return the names set, and the JJV_ settings a ./.env held, which it may not set.
    """
    environ = os.environ if environ is None else environ
    cwd = Path.cwd() if cwd is None else cwd
    home = Path.home() if home is None else home
    sources: list[tuple[Path, bool]] = []
    named = environ.get("JJV_ENV_FILE")
    if named:
        path = Path(named).expanduser()
        if not path.is_file():
            raise EnvFileError(f"JJV_ENV_FILE names {path}, which is not a file")
        sources.append((path, True))
    sources.append((home / ".jjv" / ".env", True))
    sources.append((cwd / ".env", False))
    loaded: list[str] = []
    skipped: list[str] = []
    seen: set[Path] = set()
    for path, trusted in sources:
        resolved = path.resolve()
        if resolved in seen or not path.is_file():
            continue
        seen.add(resolved)
        for name, value in read(path).items():
            if not (trusted or name.endswith("_API_KEY")):
                if name.startswith("JJV_"):
                    skipped.append(name)
                continue
            if name in environ or not value:
                continue
            environ[name] = value
            loaded.append(name)
    return loaded, skipped


def skipped_note(skipped: list[str]) -> str:
    return (f"note: ignored {', '.join(skipped)} in ./.env, which may set only *_API_KEY "
            "names. Put settings in ~/.jjv/.env or the file named by JJV_ENV_FILE.")
