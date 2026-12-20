# Releasing

JJV is published to PyPI as [`judge-jury-voter`](https://pypi.org/p/judge-jury-voter) by `.github/workflows/release.yml`. The workflow runs only when a tag like `v0.2.0` is pushed. It checks that the tag matches `jjv.__version__`, runs the tests, points the README's relative links and images at the tag (`scripts/pypi_readme.py`, since PyPI cannot resolve them; only the build's copy changes), builds the sdist and wheel, checks them with `twine check`, installs the wheel in a fresh environment, runs `jjv --version`, and then publishes.

Publishing uses [PyPI trusted publishing](https://docs.pypi.org/trusted-publishers/): PyPI accepts uploads from this workflow through GitHub's OIDC token, so no PyPI token is stored anywhere.

## One-time setup

1. **PyPI.** Sign in at pypi.org (with two-factor authentication on), open *Your projects → Publishing*, and add a *pending publisher* for a new project:
   - PyPI project name: `judge-jury-voter`
   - Owner: `tedtanne`
   - Repository name: `judge_jury_voter`
   - Workflow name: `release.yml`
   - Environment name: `pypi`

   The first successful run creates the project and turns the pending publisher into a normal one.
2. **GitHub.** In the repository's *Settings → Environments*, create an environment named `pypi`. Optionally add yourself as a required reviewer, so each release waits for a click before it uploads.

## Each release

1. Set the new version in `jjv/__init__.py` (`__version__`). PyPI never accepts the same version twice, even after a release is deleted.
2. Add a dated section to `CHANGELOG.md` that names the version.
3. Merge to `main`, then tag that commit and push the tag:

   ```bash
   git checkout main && git pull
   git tag v0.2.0
   git push origin v0.2.0
   ```

4. Watch the *release* run under *Actions*. If a check fails, nothing is uploaded: fix it, delete the tag (`git push --delete origin v0.2.0 && git tag -d v0.2.0`) and tag again.
5. Check the install: `pipx install "judge-jury-voter[live]==0.2.0" && jjv --version`.

Users pin versions, so keep the command-line flags, the JSON output and the run record format compatible between releases, and say in the changelog when one has to change.
