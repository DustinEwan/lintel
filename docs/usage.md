# Lintel usage

Lintel 1.0 is distributed as a checksum-verified standalone binary and as the
`lintel-architecture` PyPI package. Install from a source checkout only when
contributing to Lintel.

## Install

Released binary, pinned to v1.0.1:


```sh
curl -fsSL https://github.com/DustinEwan/lintel/releases/download/v1.0.1/lintel-install.sh | sh
lintel version --check
```



The installer supports Linux and macOS on x86_64 and aarch64 and verifies
`SHA256SUMS`; Windows x86_64 binaries are on the release page. `version --check`
is advisory and never gates a check or hook.

`lintel update` is unreleased and will be available in the next release. It will
upgrade package installs and POSIX binaries. On Windows it prints the exact
replacement steps because a running `.exe` cannot replace itself.



CI checks Python 3.11-3.13 on Ubuntu; macOS and Windows binaries are
smoke-tested during release, not on every push.

PyPI package (Python 3.11-3.13):

```sh
python -m pip install lintel-architecture
```

Contributor source checkout:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
```

For the 1.0 contract—config v1, lock and baseline schemas, rule IDs,
fingerprints, CLI/JSON shapes, exit codes, and support policy—see
[COMPATIBILITY.md](https://github.com/DustinEwan/lintel/blob/main/COMPATIBILITY.md).

## Everyday commands

`--root` defaults to the current directory. Prefix any command with `--root /path/to/project` when the governed project is elsewhere.

| Task | Command |
| --- | --- |
| Check the current project | `lintel check` |
| Check with JSON output | `lintel check --format json` |
| Write merged facts | `lintel check --out facts.json` |
| Recheck a facts file | `lintel check facts.json --config lintel.toml` |
| Generate from saved facts | `lintel generate-lean --facts facts.json` |
| Check with deterministic stages only (hooks/CI) | `lintel check --stages deterministic` |
| Explain a rule | `lintel explain adapter_cli_concern` |
| Relock after a contract change | `lintel update-lock` |
| Accept a clean baseline update | `lintel accept-baseline` |
| Generate and check a Lean instance | `lintel generate-lean --out /path/to/LintelFacts.lean` |
| Generate without the Lean toolchain | `lintel generate-lean --out /path/to/LintelFacts.lean --no-check` |
| Show reverse dependency impact | `lintel impact --module lintel.core.checker` |
| Show caller impact | `lintel impact --symbol <key>` |
| Trace boundary concerns | `lintel concerns --module lintel.core.checker` |
| Detect stale accepted reviews | `lintel review-drift --before facts-before.json` |
| List rules (JSON) | `lintel list-rules --format json` |
| Advisory release check | `lintel version --check` |
| Upgrade the installed CLI (unreleased) | `lintel update` |
| Refresh generated guidance in an existing project | `lintel migrate` |




`check --out facts.json` writes merged facts only after config and lock validation succeed. Rechecking a facts file with `--config`—the default `lintel.toml` or an explicit path—validates the lock and applies the baseline. `--policy` is fixture compatibility and skips lock and baseline handling.

### Short JSON shapes

`check --format json` always returns an object with `violations` and
`proposals` arrays; a clean check prints `{"violations": [], "proposals": []}`.
`list-rules --format json` returns objects with `id`, `summary`, `fix`, and
`baselineable`; `explain <rule>` returns one such object (unknown rule exits 2).

Diagnostics print indented JSON and never change config, lock, baseline, or
facts; only `check` gates:

- `impact --module ...` → `{"target": {"kind": "module", "name": ...}, "affected_modules": [...], "direct_importers": [...], "paths": [...], "entrypoints": [...], "violations": [...]}`. `impact --symbol <key>` uses `kind: "symbol"` and returns `callers`, `transitive_callers`, and `modules` instead of importer fields.
- `concerns --module ...` → `{"module": ..., "declared": [...], "origins": [...], "carriers": [...], "wrappers": [...]}`; omit `--module` for all modules.
- `review-drift --before facts-before.json` → an array of objects keyed by `fingerprint` with `decision` and `review`. A missing review adds `reason`; changed graph context adds `graph_state_hash`, `before_graph_state_hash`, `added_nodes`, `removed_nodes`, `added_edges`, and `removed_edges`. An empty array means no drift.

## New projects

`lintel init` rewrites config, baseline, and lock, so use it only when
scaffolding a new project. Presets are `clean` (default), `hexagonal`, and
`onion`; the generated `lintel.toml` is authoritative for each preset's layers
and directories:

```sh
lintel init --preset clean --output /path/to/new-project
```

Each scaffold appends a Lintel section to `AGENTS.md` when absent and includes `.lintel/SKILL.md` and `HARNESS_SETUP.md`.


## Root namespaces

`[root_rules] allowed` declares the directory names permitted at the project
root. A file under any other root namespace produces `unexpected_root_namespace`;
root-level files are unaffected. The check reports each unknown namespace once,
not once per file.

```toml
[root_rules]
allowed = ["docs", "examples", "external", "lintel", "tools"]
```

This keeps owned artifacts inside declared roots. For example, `./api/openapi.json`
and `./db/schema.sql` fail unless `api` and `db` are explicitly declared.


## Fact collection

Fact collection runs in process. Tree-sitter analyzers emit normalized
``SourceAnalysis`` facts; source graph contributors derive module and
dependency facts from those ASTs plus project metadata. No external extractor
binaries, Node toolchain, or Rust/Go extractor builds are required.

```sh
python3 lintel/cli/check_facts.py facts.json --config lintel.toml
python3 lintel/cli/check_facts.py facts.json --policy tests/fixtures/policy.json
python3 lintel/cli/check_self.py
```

`lintel check` collects these facts automatically. Pass a previously written
normalized fact file as the positional argument for offline checks:
`lintel check facts.json --config lintel.toml`. `--policy` is fixture
compatibility and skips lock and baseline handling.

The `python3 lintel/cli/*.py` commands above are contributor-only forms from a
source checkout; use the installed `lintel` CLI otherwise.

## Decision provider and offline fallback

`[semantic_decision]` in `lintel.toml` names the Decisions-compatible endpoint,
model, and environment variable holding the API key (default
`OPENROUTER_API_KEY`). The default `check` stage POSTs policy excerpts, finding
fingerprints/reasons, and short source excerpts; the key is sent as a bearer
token and is never stored in config, facts, or lock.

```sh
export OPENROUTER_API_KEY=...
lintel check --format json
```

Without a provider, use the deterministic stage. Hooks and CI do the same:

```sh
lintel check --stages deterministic --format json
```

A missing key makes the default stage exit 2. For a `semantic_review` finding,
record a human decision without a proposal:

```sh
lintel hook review-request   # prints finding fingerprints and review commands
lintel review <fingerprint> --decision compliant --reason "..."
```

`lintel review` verifies the fingerprint against live findings, prints
`proposal unavailable: ...` on stderr when no proposal was produced, and still
records the human decision with baseline and lock updates.

## Lean generation

`generate-lean` emits a finite Lean module that imports `Lintel` and instantiates its structures and theorems from the facts. Accepted `semantic_review` findings come from `lintel.baseline.json` (override with `--baseline`); all other findings are pending. By default it then runs `lake build` and checks the generated module with `lake env lean`; use `--no-check` when the Lean toolchain is unavailable.

## Contract, baseline, and cache

Checks are locked by default. `lintel.toml` is the contract; the supporting artifacts are:

| Artifact | Role |
| --- | --- |
| `lintel.toml` | Layers, scopes, executables, source suffixes, and allowed edges |
| `lintel.lock` | Semantic hash of the contract, rule catalog, checker artifact digests, and baseline hash |
| `lintel.baseline.json` | Ratchet of existing architecture violations |
| `lintel.cache.json` | Untracked, content-addressed derived cache |

New violations fail. Removed violations require explicit acceptance to keep the baseline clean. Only architecture violations are baselineable: config errors, contract drift, unparsed source, and baseline errors cannot be accepted away. Use `--no-lock` only for bootstrap and debugging. Contract files are review-protected through `.github/CODEOWNERS`.

Validation is incremental by default. The cache is keyed by lock digests, policy, Python version, tool-root artifacts, and per-file hashes. A cache hit reuses extracted facts; a change re-extracts only when required and always re-runs the full global `check()` on the merged `FactSet`. `generate-lean` also skips repeated generated-instance checks when the generated file, `lintel/Lintel.lean`, and `lintel/lean-toolchain` are unchanged. Use `--no-cache` with `check` or `generate-lean` to force full extraction and rechecking. Delete `lintel.cache.json` at any time.

## Implementation layout

| Area | Responsibility |
| --- | --- |
| `lintel/core/` | Pure fact types, policy matching, checker rules, ports, hooks, review decisions, and use cases |
| `lintel/adapters/` | Source syntax translation, file/process I/O, and runtime composition behind core ports |
| `lintel/cli/` | Executable surfaces only |

Dependencies point inward: entrypoints -> adapters -> core. Core has no CLI, subprocess, JSON-I/O, or filesystem dependencies. Boundary-concern and wrapper-operation detection lives behind `SourceAnalyzerPort`. `lintel/adapters/language/` contains one analyzer per supported source language, registered by suffix; `lintel/adapters/contract_facts.py` only composes their normalized facts with scope assignments.

Python parse failures are recorded in an `unparsed` array and reported as `unparsed_source` violations. Native analyzers use language-specific token detection without parser-level `unparsed` facts. Every source suffix in a governed project must be declared in `[analysis] source_suffixes`; undeclared or unsupported suffixes fail closed as `unparsed_source`.

## Related documents

- [README.md](https://github.com/DustinEwan/lintel/blob/main/README.md) — overview and quickstart.
- [docs/limitations.md](limitations.md) — durable limits and extractor-gap status.
- [ESCAPE_HATCHES.md](https://github.com/DustinEwan/lintel/blob/main/ESCAPE_HATCHES.md) — exception mechanisms.
- [SEMANTIC_SCENARIOS.md](https://github.com/DustinEwan/lintel/blob/main/SEMANTIC_SCENARIOS.md) — ambiguity cases requiring judgment.
- [semantic-decisions.md](semantic-decisions.md) — decision-model contract and trust boundary.
- [COMPATIBILITY.md](https://github.com/DustinEwan/lintel/blob/main/COMPATIBILITY.md) — 1.0 config, lock/baseline, rule, fingerprint, CLI/JSON, and support contract.

