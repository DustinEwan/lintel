"""Harness-neutral instruction files written by `lintel init`."""

AGENTS_MD = """# Lintel

Lintel governs architecture boundaries in this project.

- Read `.lintel/SKILL.md` before changing governed code.

- Run `lintel hook <event>` for session, edit, stop, and review events;
  treat `block: true` as a failed check.
"""

SKILL_MD = """---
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


"""


def merge_agents(existing):
    """Append the Lintel section when it is absent; never clobber existing text."""
    if "## Lintel" in existing or "# Lintel" in existing:
        return existing
    separator = "" if not existing or existing.endswith("\n") else "\n"
    return existing + separator + "\n" + AGENTS_MD



HARNESS_SETUP_MD = """# Lintel harness setup

Lintel exposes one harness-neutral command:

```sh
lintel hook <session-start|post-edit|stop|review-request>
```

`--root` defaults to the current directory; set it only when running outside
the governed project.

It prints JSON with `block`, `context`, `findings`, and `commands`. Treat
`block: true` as a failed in-loop check and surface the findings to the user.

Advisory update check: `lintel version --check` reports whether a newer GitHub
Release is available. It never blocks a hook or edit.

OMP: native discovery loads hook scripts from `.omp/hooks/post/*.js` after
restarting `omp`. Copy the Lintel repository's `.omp/hooks/post/lintel.js` into
the governed project to register the hooks. It runs `lintel hook post-edit`
after `edit`/`write` and `lintel hook stop` when an agent turn settles. Semantic
findings also trigger `lintel hook review-request`, surfacing fingerprints and
review commands in tool context and stop logs.

Direct decision path: `/lintel-review <fingerprint> <decision> <reason...>` runs
`lintel review` in the governed project and refreshes the hook status. It records
a human decision without requiring a provider proposal.

Claude Code: add a `PostToolUse` hook with matcher `Edit|Write` whose command is
`lintel hook post-edit`. Add a `Stop` hook with `lintel hook stop`.

OpenCode: reference `AGENTS.md` as a project instruction file and call the same
hook command from an extension event handler.

Pi: call `lintel hook session-start` on `session_start` and
`lintel hook stop` on `session_shutdown`.

Generic harnesses: run the hook command after edits and before completion; treat
a nonzero exit or `block: true` as a failed check.
"""

FILES = {
    "AGENTS.md": AGENTS_MD,
    ".lintel/SKILL.md": SKILL_MD,
    "HARNESS_SETUP.md": HARNESS_SETUP_MD,
}
