"""scripts/pypi_readme.py: the README published to PyPI has no relative links or images."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("pypi_readme", ROOT / "scripts" / "pypi_readme.py")
pypi_readme = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pypi_readme)

BLOB = "https://github.com/tedtanne/judge_jury_voter/blob/v9.9.9/"
RAW = "https://raw.githubusercontent.com/tedtanne/judge_jury_voter/v9.9.9/"


def test_links_images_and_anchors_become_absolute_at_the_ref():
    text = (
        "See [providers](docs/providers.md#mcp-server), [start](#get-started),\n"
        "[license](./LICENSE) and ![plot](docs/plot.png).\n"
        '<picture><source srcset="docs/hero-dark.svg"><img src="docs/hero-light.svg"></picture>\n'
        '<a href="docs/runs/">runs</a>\n'
    )
    out = pypi_readme.rewrite(text, "v9.9.9")
    assert f"]({BLOB}docs/providers.md#mcp-server)" in out
    assert f"]({BLOB}README.md#get-started)" in out
    assert f"]({BLOB}LICENSE)" in out
    assert f"]({RAW}docs/plot.png)" in out
    assert f'srcset="{RAW}docs/hero-dark.svg"' in out
    assert f'src="{RAW}docs/hero-light.svg"' in out
    assert f'href="{BLOB}docs/runs/"' in out
    assert pypi_readme.relative_targets(out) == []


def test_absolute_targets_are_left_alone():
    text = ("[pages](https://tedtanne.github.io/judge_jury_voter/runs/a.html) "
            "[mail](mailto:x@example.com) "
            '<img src="https://github.com/tedtanne/judge_jury_voter/actions/workflows/tests.yml/badge.svg">')
    assert pypi_readme.rewrite(text, "v1.0.0") == text


def test_the_real_readme_has_nothing_relative_after_rewriting(tmp_path):
    copy = tmp_path / "README.md"
    copy.write_text((ROOT / "README.md").read_text(encoding="utf-8"), encoding="utf-8")
    assert pypi_readme.main(["--ref", "v0.1.0", "--readme", str(copy), "--check"]) == 0
    # --check leaves the file as it was.
    assert copy.read_text(encoding="utf-8") == (ROOT / "README.md").read_text(encoding="utf-8")
