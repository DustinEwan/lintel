"""Pure baseline comparison for the architecture violation ratchet."""

import hashlib
import json
import re

from .model import Violation
from .rules import is_baselineable

_TRAILING_LINE = re.compile(r"(?::\d+)+$")
_NON_IDENTITY_FIELDS = frozenset(
    {
        "fix",
        "message",
        "fingerprint",
        "graph_state_hash",
        "decision",
        "decision_confidence",
        "decision_model",
        "decision_schema_version",
        "evidence_hash",
        "state_hash",
    }
)


def canonical_bytes(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def normalize_location(location):
    return _TRAILING_LINE.sub("", str(location or ""))


def fingerprint(item):
    data = dict(item)
    data["location"] = normalize_location(data.get("location", ""))
    stable = {
        key: value
        for key, value in data.items()
        if key not in _NON_IDENTITY_FIELDS
    }
    return hashlib.sha256(canonical_bytes(stable)).hexdigest()


def violation_fingerprint(violation):
    return fingerprint({"rule": violation.rule, **violation.fields})


def compare_baseline(violations, accepted, live_fingerprints=()):
    accepted_by_key = {}
    for item in accepted:
        rule = item.get("rule", item.get("violation_rule", ""))
        if not is_baselineable(rule):
            continue
        key = item.get("fingerprint") or fingerprint(item)
        accepted_by_key.setdefault(key, item)

    live = set(live_fingerprints)
    observed = set()
    result = []

    for item in violations:
        key = violation_fingerprint(item)
        observed.add(key)
        if not is_baselineable(item.rule):
            result.append(item)
            continue
        if key in accepted_by_key:
            continue
        result.append(item)
        result.append(
            Violation(
                "baseline_violation",
                "new violation is not in the accepted baseline: "
                + item.rule
                + f" ({normalize_location(item.fields.get('location', ''))})",
                {
                    "violation_rule": item.rule,
                    "fingerprint": key,
                    "location": normalize_location(item.fields.get("location", "")),
                },
            )
        )

    for key, item in accepted_by_key.items():
        if key in observed or key in live:
            continue
        result.append(
            Violation(
                "baseline_stale",
                "accepted baseline entry no longer matches: "
                + item.get("rule", "unknown"),
                {"fingerprint": key},
            )
        )

    return tuple(result)
