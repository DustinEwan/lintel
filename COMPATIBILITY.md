# Compatibility contract

Lintel 1.0 is the first public release. This document is the compatibility
promise for the `1.x` series.

## Authority

`lintel check` is the authority and final gate. `impact`, `concerns`, and
`review-drift` are read-only diagnosis commands over the derived `GraphIndex`.
They do not gate code, write baselines, or update locks.

## Config, lock, and baseline schemas

- `lintel.toml` config schema is `version = 1`.
- `lintel.lock` schema version is `1`.
- `lintel.baseline.json` schema version is `1`.
- Schema changes require a major version or an explicitly documented migration.
- `lintel.lock` is generated only by `lintel update-lock`. Never hand-edit it.
- `lintel update-lock --check` verifies a lock without writing it.

## Rule IDs

Rule IDs are stable within `1.x`. A rule will not be renamed, removed, or given
different semantics in a minor release. New rules may be added; existing rule
IDs may gain additional evidence fields without changing their meaning.

## Fingerprint format

A finding fingerprint is the SHA-256 of canonical JSON over its identity fields
after trailing line numbers are stripped from `location`.

Identity fields are all finding fields except non-identity evidence and state:

- excluded: `fix`, `message`, `fingerprint`, `graph_state_hash`, `decision`,
  `decision_confidence`, `decision_model`, `decision_schema_version`,
  `evidence_hash`, `state_hash`;
- included: rule identity plus distinguishing fields such as `cycle`, `path`,
  `reason`, `line`, `source`, `module`, `from`, `to`, `target`, `concern`,
  `category`, and `operation`.

Different findings of the same rule must have different fingerprints. New
findings are never collapsed: repeated findings produce repeated raw findings
and baseline markers. Accepted baseline entries are suppressed while their
fingerprints remain live.

Pre-release baselines used the older fingerprint algorithm and must be
regenerated. No migration tool is shipped because no public release preceded
1.0.

## CLI and JSON output

- `check --format json` always returns an object with `violations` and
  `proposals`; both are arrays and may be empty.
- `check --format text` remains human-readable and is not a machine contract.
- Query commands emit deterministic JSON with sorted identifiers and evidence.
- Exit codes: `0` for clean checks, `1` for blocking findings, and `2` for
  configuration, contract, or semantic-provider errors.

## Deprecation and support

- No command, rule ID, or schema will be removed in `1.x` without a deprecation
  notice in at least one minor release.
- Security fixes apply to the latest `1.x` release.
- The public distribution names are `lintel-architecture` on PyPI and the
  GitHub Release assets for the standalone binaries.
