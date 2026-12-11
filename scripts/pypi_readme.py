"""Rewrite README.md so its links and images work on PyPI.

On GitHub the README's relative links (docs/providers.md), in-page anchors
(#get-started) and images (docs/hero-dark.svg) resolve against the repository.
PyPI shows the same file on the package page, where none of them resolve. The
release workflow runs this before building, so the published README points at
the repository as it was at the release tag:

    python scripts/pypi_readme.py --ref v0.2.0            # rewrites README.md in place
    python scripts/pypi_readme.py --ref v0.2.0 --check    # exits 1 if anything is still relative

The README in the repository is never changed by this; only the release build's copy.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = "tedtanne/judge_jury_voter"

# Markdown link or image target: ](target) or ](target "title").
_MD_TARGET = re.compile(r"(\]\()([^)\s]+)")
# HTML attributes that hold a URL.
_HTML_ATTR = re.compile(r'(\b(?:src|srcset|href)=")([^"]+)(")')


def _absolute(target: str, ref: str, *, image: bool) -> str:
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("//"):
        return target  # already absolute: https:, mailto:, ...
    if target.startswith("#"):
        return f"https://github.com/{REPO}/blob/{ref}/README.md{target}"
    path = target[2:] if target.startswith("./") else target
    if image:
        return f"https://raw.githubusercontent.com/{REPO}/{ref}/{path}"
    return f"https://github.com/{REPO}/blob/{ref}/{path}"


def rewrite(text: str, ref: str) -> str:
    def md(m: re.Match) -> str:
        # An image is ![alt](target): look back for the "!" before the matching "[".
        start = text.rfind("[", 0, m.start() + 1)
        image = start > 0 and text[start - 1] == "!"
        return m.group(1) + _absolute(m.group(2), ref, image=image)

    def html(m: re.Match) -> str:
        image = not m.group(1).startswith("href")
        return m.group(1) + _absolute(m.group(2), ref, image=image) + m.group(3)

    text = _MD_TARGET.sub(md, text)
    return _HTML_ATTR.sub(html, text)


def relative_targets(text: str) -> list[str]:
    """Every link or image target that would not resolve on PyPI."""
    found = [m.group(2) for m in _MD_TARGET.finditer(text)]
    found += [m.group(2) for m in _HTML_ATTR.finditer(text)]
    return [t for t in found if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ref", required=True, help="git tag or commit the links should point at")
    parser.add_argument("--readme", default="README.md")
    parser.add_argument("--check", action="store_true",
                        help="only check that no relative targets remain after rewriting")
    args = parser.parse_args(argv)

    path = Path(args.readme)
    new = rewrite(path.read_text(encoding="utf-8"), args.ref)
    left = relative_targets(new)
    if left:
        print("still relative after rewriting: " + ", ".join(sorted(set(left))), file=sys.stderr)
        return 1
    if not args.check:
        path.write_text(new, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
