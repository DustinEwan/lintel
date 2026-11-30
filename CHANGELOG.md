## 1.1.0 (2026-11-30)

### Feat

- add project migration command
- add lintel update command

### Fix

- relock during project migration
- harden binary updates and install docs

## 1.0.1 (2026-11-30)

### Fix

- **review**: flag root allowlist expansion
- **checker**: reject undeclared root namespaces

## 1.0.0 (2026-11-29)

First public release.

### Feat

- **graph**: add governed impact, concerns, and review-drift queries
- add standalone binaries, checksums, installer, and advisory version checks
- publish a stable contract for config, locks, baseline rules, and JSON output

### Fix

- distinguish findings by rule-specific identity fields and preserve duplicates
- gate publishing on preflight checks and tag/version validation
- reconcile installed-CLI documentation and examples

### Breaks

- fingerprint format is now rule-specific; baselines from pre-release builds must be regenerated

## 0.1.0 (2026-11-28)

### Feat

- **cli**: render source-anchored diagnostics
- **graph**: add derived graph query index
- unify normalized source graph facts
- prototype tree-sitter TypeScript fact extraction
- add order-pricing examples and harden analyzer facts
- unify staged semantic checks and harden scenarios
- harden remaining semantic scenarios
- cover semantic architecture scenarios
- detect helper laundering through call facts
- cover more semantic scenarios
- add configurable decision-model semantic review
- add direct omp review-decision command
- surface lintel review requests in omp
- wire lintel into omp harness
- rename project to Lintel and add agent integration

### Fix

- resolve inline Rust path attributes correctly
- close source graph coverage gaps
- preserve lintel hook findings on blocked checks
- fail closed on indeterminate legacy build tags
- evaluate Go build constraints from host target
- accept visibility after literal #[path]
- resolve literal Rust path and include directives
- parse TypeScript multi-line import/export clauses
- restore runtime import ban in forbidden lists
- tighten Lintel naming, review fingerprints, and agent setup

### Refactor

- build all graph facts from tree-sitter ASTs

