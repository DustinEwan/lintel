---
name: lintel
description: Check and review architecture boundaries with the Lintel CLI.
---

# Lintel

Lintel verifies architecture rules from normalized facts extracted from the
project. It has two stages: deterministic checks over facts, and semantic review
for cases syntax cannot decide. Run commands from the governed project root;
use `--root` only when running from elsewhere.

## Workflow

1. Run `lintel check --format json` and read every finding.
2. Fix violations in source or policy. Never hand-edit `lintel.lock` or
   `lintel.baseline.json`.
3. For `semantic_review` findings, run `lintel hook review-request` to list
   available decisions, then record one with:
   `lintel review <fingerprint> --decision compliant|violating|needs-human-review --reason <reason>`.
   A decision provider is optional; with no provider, use
   `lintel check --stages deterministic` and record a human decision.
4. Re-run `lintel check`. A clean result is required before finishing.
5. When the contract changes intentionally, run `lintel update-lock` and review
   the diff. Widening a policy, including `root_rules.allowed`, requires review.

## Architecture model

- Dependencies point inward: entrypoints -> adapters -> core.
- `core` owns facts, policy, rules, ports, and use cases. It must not own argv,
  environment access, filesystem access, subprocesses, or JSON I/O.
- `adapters` own external mechanisms: files, network, databases, frameworks,
  generated schemas, and API clients. Colocate artifacts with their adapter.
- Scopes (`test`, `fixture`, `example`, `generated`, `vendor`) classify debt and
  generated content; they are not architectural layers.
- Root directories are a closed namespace. Declare new roots in
  `[root_rules] allowed`; undeclared roots fail with `unexpected_root_namespace`.

## Configuration map

Read `lintel.toml` before changing architecture:

- `[paths]` — `core_root`, `adapters_root`, `entrypoints_root`.
- `[analysis] source_suffixes` — governed source files; undeclared suffixes fail
  closed.
- `[layers.<name>]` — priority, core flag, path patterns, allowed and forbidden
  edges.
- `[scopes.<name>]` and `[scope_rules]` — classification, exclusions, and
  forbidden scope edges.
- `[root_rules] allowed` — permitted root namespaces.
- `[boundary_concerns.<category>]` — regions allowed to own a concern.
- `[semantic_decision]` — optional decision endpoint and confidence threshold.

Use `lintel explain <rule_id>` for a rule's summary and fix. Use `lintel list-rules`
for the catalog; full details are at https://dustinewan.github.io/lintel/usage.html.



## Hooks and review

- `lintel hook session-start` — load current status.
- `lintel hook post-edit` — check after edits.
- `lintel hook review-request` — list fingerprints and review commands.
- `lintel hook stop` — final gate; `block: true` means failed.

Call the hook commands directly from the harness; `HARNESS_SETUP.md` lists
harness-specific wiring for common tools.


## Rules

- Keep facts canonical: extractors produce facts; do not rebuild rule-specific
  graph indexes in adapters or entrypoints.
- New violations fail. Baselines cover existing debt only; config errors,
  contract drift, unparsed source, and baseline errors cannot be accepted away.
- Every semantic decision requires a reason and a stable fingerprint.
- The generated Lean instance covers deterministic dependency fact/policy
  checks. Root namespaces, extraction completeness, runtime behavior,
  semantic judgment, and typed capability choices are trust boundaries; see
  https://dustinewan.github.io/lintel/limitations.html.


