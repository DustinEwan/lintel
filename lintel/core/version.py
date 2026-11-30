#!/usr/bin/env python3
"""Pure version comparison for release advisories.

Release tags are compared with PEP 440 ordering, so ``1.0.0-rc1`` is a
prerelease of ``1.0.0`` rather than an equal version. ``parse_version`` keeps
its three-part release tuple for compatibility; advisory comparisons use the
full PEP 440 key from :func:`version_key`.
"""

import re
from collections import namedtuple

_VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:[-+].*)?$")

_PEP440 = re.compile(
    r"""^\s*v?
    (?:(?P<epoch>\d+)!)?
    (?P<release>\d+(?:\.\d+)*)
    (?P<pre>[-_.]?(?P<pre_label>alpha|a|beta|b|preview|pre|c|rc)[-_.]?(?P<pre_n>\d+)?)?
    (?P<post>-(?P<post_n1>\d+)|[-_.]?(?P<post_label>post|rev|r)[-_.]?(?P<post_n2>\d+)?)?
    (?P<dev>[-_.]?dev[-_.]?(?P<dev_n>\d+)?)?
    (?:\+(?P<local>[a-z0-9]+(?:[-_.][a-z0-9]+)*))?
    \s*$""",
    re.IGNORECASE | re.VERBOSE,
)
_PRE_STAGES = {
    "a": 0, "alpha": 0,
    "b": 1, "beta": 1,
    "c": 2, "pre": 2, "preview": 2, "rc": 2,
}
_ParsedVersion = namedtuple(
    "_ParsedVersion", "epoch release pre post dev local"
)


def parse_version(value):
    """Return the legacy three-part release tuple, or None if unparseable."""
    match = _VERSION.match(str(value).strip())
    if match is None:
        return None
    return tuple(int(part) for part in match.groups())


def parse_pep440(value):
    """Return a PEP 440 release channel key, or None if unparseable."""
    match = _PEP440.match(str(value).strip())
    if match is None:
        return None
    release = tuple(int(part) for part in match.group("release").split("."))
    pre = None
    if match.group("pre"):
        label = match.group("pre_label").lower()
        pre = (_PRE_STAGES[label], int(match.group("pre_n") or 0))
    post = None
    if match.group("post_n1") is not None:
        post = int(match.group("post_n1"))
    elif match.group("post_label"):
        post = int(match.group("post_n2") or 0)
    dev = int(match.group("dev_n") or 0) if match.group("dev") else None
    local = match.group("local")
    local_key = None
    if local:
        local_key = tuple(
            (1, int(part), "") if part.isdigit() else (0, 0, part.lower())
            for part in re.split(r"[-_.]", local)
        )
    return _ParsedVersion(
        int(match.group("epoch") or 0), release, pre, post, dev, local_key
    )


def release_channel(value):
    """Return the release channel: stable, prerelease, dev, or unknown."""
    parsed = parse_pep440(value)
    if parsed is None:
        return "unknown"
    if parsed.dev is not None:
        return "dev"
    if parsed.pre is not None:
        return "prerelease"
    return "stable"


def version_key(value):
    """Return a comparable PEP 440 key, or None for an unparseable value."""
    parsed = parse_pep440(value)
    if parsed is None:
        return None
    release = list(parsed.release)
    while len(release) > 1 and release[-1] == 0:
        release.pop()
    if parsed.pre is not None:
        pre = parsed.pre
    elif parsed.dev is not None:
        pre = (-1, 0)
    else:
        pre = (3, 0)
    post = (-1,) if parsed.post is None else (parsed.post,)
    dev = (1, 0) if parsed.dev is None else (0, parsed.dev)
    local = () if parsed.local is None else parsed.local
    return (parsed.epoch, tuple(release), pre, post, dev, local)


def is_newer(current, candidate, channel=None):
    """Return True when candidate is a newer release than current.

    ``channel="stable"`` suppresses prerelease and dev candidates; the
    default compares the release channels carried by the version strings.
    """
    current_key = version_key(current)
    candidate_key = version_key(candidate)
    if current_key is None or candidate_key is None:
        return False
    if channel == "stable" and release_channel(candidate) != "stable":
        return False
    return candidate_key > current_key


def version_status(current, latest=None, error=None, channel=None):
    """Build an advisory-only update status without performing I/O."""
    status = {
        "version": current,
        "latest": latest,
        "update_available": bool(latest and is_newer(current, latest, channel)),
        "advisory": True,
        "error": error,
    }
    if channel is not None:
        status["channel"] = channel
    return status


__all__ = [
    "is_newer",
    "parse_pep440",
    "parse_version",
    "release_channel",
    "version_key",
    "version_status",
]
