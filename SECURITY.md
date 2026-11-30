# Security policy

## Reporting a vulnerability

Use GitHub's private vulnerability reporting for this repository:

https://github.com/DustinEwan/lintel/security/advisories/new

Do not open a public issue for a suspected vulnerability. Include the affected
version, reproduction steps, and impact. If a finding relates to a semantic
decision, include the fingerprint rather than private project source.

## Supported versions

Only the latest released version receives security fixes. Pre-release builds
are supported only while they are the current recommended build.

## Scope

Lintel reads source files and policy files from the repository it checks. It
does not execute project code. Reports about unsafe paths, unintended writes,
credential exposure, or malformed fact files are in scope.

## Data flows

| Flow | Data involved | Credentials | Network or process | Controls and failure behavior |
| --- | --- | --- | --- | --- |
| Local file reads and cache | Governed source files under `--root`, `lintel.toml`, `lintel.lock`, `lintel.baseline.json`, saved facts passed as a positional argument to `check`, and the derived `lintel.cache.json` | None | In-process analyzers; no network | Extraction is read-only. Writes happen only for explicit commands such as `--out`, `update-lock`, `accept-baseline`, and `review`; unsupported suffixes fail closed as `unparsed_source`. |
| Semantic decision API | POST to `[semantic_decision].endpoint` (default `https://openrouter.ai/api/alpha/decisions`) with policy excerpts, rule IDs, finding fingerprints/reasons, source paths, line numbers, and up to two surrounding source lines per finding | Bearer token read from the environment variable named by `api_key_env` (default `OPENROUTER_API_KEY`); never stored in config, facts, or lock | HTTPS request with configured timeout and `max_findings`; response capped at 1 MB | Provider output is validated before use; failures exit 2 and leave baseline and lock unchanged. `lintel check --stages deterministic` skips the API entirely. Human `lintel review` works without a proposal when no key is set. Avoid committing secrets in source excerpts sent to a provider. |
| GitHub version check | `lintel version --check` reads the latest release tag, URL, and publication time from `https://api.github.com/repos/DustinEwan/lintel/releases/latest` | None; unauthenticated request with a fixed `lintel-version-check` user agent | HTTPS GET with a 3-second timeout, only when `--check` is passed | Advisory only: failures never block a check, hook, or edit. No repository content is uploaded. |
| Subprocesses | `go env GOOS GOARCH CGO_ENABLED` for build constraints; `lake build` and `lake env lean` for Lean generation; `git diff HEAD`, `git show HEAD:<config>`, `git ls-files --others --exclude-standard` for SEM-16 policy/concern diff detection | None | Fixed argument lists only; governed project code is not executed. `lake`/`elan` resolve from `PATH`, with `~/.elan/bin` added as a fallback; git runs with the governed project as cwd. | `go env` has a 5-second timeout and falls back to host detection; git failures return no review; Lean subprocess failures are reported. No policy value is used as a command to run. |
