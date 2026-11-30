# Releasing

Releases are tag-driven and CI-gated. Pushing a `vX.Y.Z` tag whose version
matches `pyproject.toml` is the only way to publish. `workflow_dispatch` is a
build-only validation run: it runs the same preflight and builds every binary,
but never publishes a GitHub Release or a PyPI package.

## Preconditions

- Working tree is clean and CI is green on the release commit.
- `python3 lintel/cli/main.py check --no-cache --format json` reports `{"violations": [], "proposals": []}`.
- Root and example contract locks are current:
  ```sh
  python3 lintel/cli/main.py update-lock --check
  for dir in examples/python/order-pricing examples/go/order-pricing examples/rust/order-pricing examples/typescript/order-pricing; do
    python3 lintel/cli/main.py --root "$dir" update-lock --check
  done
  ```
- Commit subjects pass validation:
  ```sh
  cz check --rev-range <previous-tag>..HEAD
  ```
  For the first release, use a recent range instead:
  ```sh
  cz check --rev-range HEAD~20..HEAD
  ```
- The PyPI `pypi` environment exists and is configured for Trusted Publishing
  (OIDC) for `lintel-architecture`. No `PYPI_API_TOKEN` is used.

## Version cut

The `1.0.0` cut was made manually because no public release preceded it; a
normal bump from `0.1.0` would have produced `0.2.0`. For later releases, use
the normal Commitizen flow. Pass `--increment PATCH` or `--increment MINOR`
only when the release needs that specific increment.

1. Preview the release:
   ```sh
   cz bump --dry-run --yes
   ```

2. Apply the release:
   ```sh
   cz bump --yes
   cz version -p
   ```

   This updates `pyproject.toml` and `CHANGELOG.md` and commits the change with
   the configured bump message. Review the generated changelog; breaking
   changes come from `!` headers or `BREAKING CHANGE:` footers.

3. Push the release commit and tag:
   ```sh
   git push origin main --follow-tags
   ```

   Pushing the `v1.0.0` tag triggers `.github/workflows/release.yml`.

## Release workflow

The workflow has two publication gates: a `verify` preflight job and a `build`
job that depends on it. GitHub Release and PyPI jobs depend on both, and each
validates that the tag matches the `pyproject.toml` version. Only pushed `v*`
tags reach those jobs.

### Preflight (`verify`)

- Unit tests.
- Root `lintel check --no-cache --format json`.
- Self/facts checks (`check_self.py` plus `check_facts.py`).
- `update-lock --check` for the root and all four example projects.
- All four example projects with `--stages deterministic` and full checks.
- `python -m build` and `twine check dist/*`.
- A clean-venv wheel install smoke test running `lintel version` and
  `lintel check --format json`.

### Binaries (`build`)

Each runner builds its standalone binary and smoke-tests it locally with
`lintel version` and `lintel check --stages deterministic --format json`.

### Publishing

- GitHub Release assets include all binaries, their SHA256 sums aggregated in
  `SHA256SUMS`, and `lintel-install.sh` (also hashed into `SHA256SUMS`). The
  workflow records a build provenance attestation for `SHA256SUMS` and the
  installer in the repository's attestations. Unmatched asset patterns fail
  the release.
- PyPI publishing uses `pypa/gh-action-pypi-publish` with the protected `pypi`
  environment and Trusted Publishing; no API token is read.

## Dry run

To validate builds without publishing, run the workflow manually:

```sh
gh workflow run release.yml
```

Dispatch uses the `pyproject.toml` version for embedded build metadata and
skips both publishing jobs. For a full dress rehearsal of the publishing path,
use a throwaway tag on a fork or test repository: `workflow_dispatch` cannot
publish by design.

## Verification after publishing

```sh
cz version -p
lintel version
lintel version --check
lintel check --format json
```

Download a published binary, verify its checksum against `SHA256SUMS`, and
confirm `lintel version` and `lintel check --stages deterministic` work.
Install `lintel-architecture` from PyPI in a clean virtual environment and
repeat the version and check commands. Run the installed CLI against each
example project and confirm all checks return `{"violations": [], "proposals": []}`.
