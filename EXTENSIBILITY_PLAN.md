# Extensibility plan

## Goal

Let projects adopt Lauren Tan's trust-building practices through Lintel: turn repeated reviewer corrections into enforced rules, keep semantic judgment explicit, and give agents the evidence they need to verify their own work. Lintel stays an architecture verifier; extensions add claims over facts Lintel already understands.

## Foundation

Sources: [All Code Is Slop (Except Mine)](https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine), [How I Use Cursor](https://nitter.cf/poteto/article/2058975157503570132), [Loops You Can Trust](https://nitter.cf/poteto/article/2069824386283319343), and the [pstack repository](https://github.com/cursor/plugins/tree/main/pstack).

Key ideas to preserve:

1. **Verification is the limiting step.** Agents need the same signals humans use: compiler diagnostics, lints, static analysis, tests, runtime traces, and formal checks.
2. **Depth before breadth.** Parallel agents are useful only after a loop can prove its work. Naive parallelism multiplies rework.
3. **Artifacts beat explanations.** Require failing/passing tests, before/after traces, screenshots, logs, or proofs rather than "I fixed it".
4. **Every stage can stop the line.** Not a bug, cannot reproduce, and too risky are valid outcomes. Catch defects at the cheapest stage.
5. **Build the lever.** Do the first unit by hand, then create the codemod/checker/tool that proves the rest.
6. **Fix mistakes at the highest level.** Architecture, then types, then lint/CI with an error that names the fix, then behavior tests; docs and agent rules last.
7. **A mistake class counts after two occurrences.** Each rule must prove it fails on a real past mistake.
8. **Keep a rule table.** Pair every agent rule with the thing that enforces it; delete rules once the mistake becomes impossible.

## Product boundary

Lintel's job remains: validate and verify architecture claims over extracted facts.

- Core rules stay compiled, tested, stable, and covered by the checker contract.
- Rule packs are additive project rules over `FactSet`/`GraphIndex`.
- Packs cannot relax or suppress core findings.
- Packs are data, not executable plugins.
- Semantic rules produce typed obligations and advisory proposals; they never silently accept a finding.
- Anything outside declared facts fails closed or becomes an explicit semantic obligation.

## Rule pack contract

Each rule declares:

```toml
[rule."comment.defer_metadata"]
mistake_class = "temporary workaround without owner"
enforcement = "lint"          # architecture | type | lint | test | docs
proof = "tests/fixtures/past_mistakes/defer_no_owner"
trigger = { comment_marker = "defer" }
require = ["owner", "issue", "reason"]
scopes = ["core", "adapters"]
severity = "violation"
```

Required metadata:

- `id` / `mistake_class` — stable identity and evidence trail.
- `enforcement` — where the rule lives on the strength ladder.
- `proof` — fixture reproducing a real past mistake; the rule must fail on it.
- `trigger` — deterministic fact pattern that selects candidates.
- `obligation` — what must hold, or the typed semantic question to ask.
- `scope` — governed paths or fact kinds.
- `evidence` — artifacts required for acceptance.
- `fingerprint` inputs — stable, normalized identity for reviews.

Rule packs are versioned and hashed into `lintel.lock` through `lintel update-lock`. Documentation-only rules are marked `advisory = true`; nothing fails when an agent skips them.

## Enforcement ladder

Rule packs should encode the ladder directly:

| Level | Meaning | Lintel treatment |
|---|---|---|
| architecture | mistake is structurally impossible | core rule or policy; strongest |
| type | bad state cannot be represented | project type/schema rule |
| lint / CI | check fails and names the fix | deterministic pack rule; violation |
| test | behavior regression is caught | required evidence artifact |
| docs / agent rules | judgment only | semantic obligation; advisory |

When a semantic rule repeats, promote it upward. When the mistake can no longer happen, delete the rule.

## Comment linting

Do not ban comments wholesale. Treat comments as claims about code.

Exceptions:

- legal/license headers;
- non-obvious behavior forced by external dependencies, platforms, vendors, or protocols;
- lint suppressions only when the rule is faulty, pedantic, or style-only;
- doc comments defining public API contracts;
- issue/RFC links explaining constraints code cannot express.

Rules:

- `comment_marker_metadata` — `defer`/`HACK`/`WORKAROUND` markers require owner, issue, and reason.
- `comment_claim_matches_facts` — declared boundary claims are checked against dependency facts.
- `comment_suppression_review` — correctness/safety suppressions become semantic obligations.
- `comment_constraint_encoding` — `do not remove`/`do not change wording` prompts an offer to encode the constraint in type/runtime/test/CI.
- `comment_rationale_review` — semantic review for stale or inadequate rationale.

Own-code surprises are not permanent prose. They become refactor targets: rename, extract, add a type, or restructure until the code is obvious.

## Evidence contract

Evidence artifacts are first-class inputs to decisions:

- failing test and passing test;
- before/after screenshots, video, traces, heap snapshots;
- feature map entry with user-path journey;
- Lean/TLA+/SMT result with scope, bounds, and sync commit;
- codemod/checker output for mechanical migrations.

A verification skill has: launch, doctor, drive, evidence, cleanup, helpers, and feature map. Formal verification records what is covered, the last confirming commit, and whether a broken variant was caught.

Lintel verifies presence, integrity, and freshness of evidence. It does not become a general-purpose app driver.

## Generated harness guidance

Lintel already generates harness instructions. Extend them with:

- a rule table pairing every active rule with its enforcement;
- the exact `lintel` command that checks each rule;
- required evidence for governed changes;
- feature-map references that must be touched or re-verified;
- current decision status for `needs-human-review` findings.

This places guidance where agents see it before editing, not only in review comments.

## Implementation phases

1. **Fact foundation** — add normalized comment and artifact facts; keep extraction pure.
2. **Rule pack schema** — define, validate, fingerprint, and lock data-only packs.
3. **Deterministic rules** — comment metadata, claim-vs-fact, artifact location/colocation, declared evidence presence.
4. **Semantic obligations** — rationale adequacy, constraint encoding, stale evidence; route through the existing decision model.
5. **Proof fixtures** — require every pack rule to fail on a recorded past mistake.
6. **Harness generation** — emit rule table, evidence requirements, and feature-map references.
7. **Promotion path** — documented process for moving a pack rule into core once it proves broadly useful.

## Non-goals

- No arbitrary rule plugins or user code execution in `check`.
- No redefinition of dependency, boundary, concern, decision, or violation semantics.
- No automatic acceptance from the decision model.
- No generic "verify anything" engine.
- No prose rules that masquerade as enforcement.
