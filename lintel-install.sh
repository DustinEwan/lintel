#!/bin/sh
set -eu

REPO=${LINTEL_REPO:-DustinEwan/lintel}
# LINTEL_VERSION accepts a full release tag such as v1.0.0 or v1.0.0-rc1,
# as well as a bare version (for example, 1.0.0). The tag is used verbatim
# in the release download URL.
TAG=${LINTEL_VERSION:-}
BASE_URL=${LINTEL_BASE_URL:-}
BIN_DIR=${LINTEL_BIN_DIR:-${XDG_BIN_HOME:-$HOME/.local/bin}}

# Retry transient network failures with exponential backoff. These knobs
# exist for constrained networks and deterministic tests; each curl call
# also retries its own transient connection failures.
MAX_ATTEMPTS=${LINTEL_DOWNLOAD_ATTEMPTS:-4}
RETRY_DELAY=${LINTEL_RETRY_DELAY:-1}

fetch() {
  attempt=1
  delay=$RETRY_DELAY
  while :; do
    if curl --connect-timeout 10 --retry 2 --retry-delay 1 --retry-connrefused -fsSL "$@"; then
      return 0
    fi
    if [ "$attempt" -ge "$MAX_ATTEMPTS" ]; then
      return 1
    fi
    printf 'lintel-install: download attempt %s of %s failed; retrying in %ss\n' \
      "$attempt" "$MAX_ATTEMPTS" "$delay" >&2
    sleep "$delay"
    attempt=$((attempt + 1))
    delay=$((delay * 2))
  done
}

fail() {
  printf 'lintel-install: %s\n' "$1" >&2
  exit 1
}

command -v curl >/dev/null 2>&1 || fail "curl is required"

if [ -z "$TAG" ]; then
  TAG=$(
    fetch "https://api.github.com/repos/$REPO/releases/latest" |
      sed -n 's/.*"tag_name"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' |
      head -n 1
  )
fi
[ -n "$TAG" ] || fail "no release tag found"
VERSION=${TAG#v}

case "$(uname -s)" in
  Linux) OS=linux ;;
  Darwin) OS=macos ;;
  *) fail "unsupported operating system: $(uname -s)" ;;
esac

case "$(uname -m)" in
  x86_64|amd64) ARCH=x86_64 ;;
  arm64|aarch64) ARCH=aarch64 ;;
  *) fail "unsupported architecture: $(uname -m)" ;;
esac

ASSET="lintel-$OS-$ARCH"

if [ -z "$BASE_URL" ]; then
  BASE_URL="https://github.com/$REPO/releases/download/$TAG/"
fi
case "$BASE_URL" in
  */) ;;
  *) BASE_URL="$BASE_URL/" ;;
esac

TMP=$(mktemp -d)
STAGING=
cleanup() {
  [ -z "$STAGING" ] || rm -f "$STAGING"
  rm -rf "$TMP"
}
trap cleanup EXIT HUP INT TERM

fetch -o "$TMP/$ASSET" "$BASE_URL$ASSET" || fail "could not download $ASSET"
fetch -o "$TMP/SHA256SUMS" "${BASE_URL}SHA256SUMS" || fail "could not download SHA256SUMS"

EXPECTED=$(awk -v name="$ASSET" '$2 == name { print $1; exit }' "$TMP/SHA256SUMS")
[ -n "$EXPECTED" ] || fail "no checksum for $ASSET"

if command -v sha256sum >/dev/null 2>&1; then
  ACTUAL=$(sha256sum "$TMP/$ASSET" | awk '{ print $1 }')
elif command -v shasum >/dev/null 2>&1; then
  ACTUAL=$(shasum -a 256 "$TMP/$ASSET" | awk '{ print $1 }')
else
  fail "sha256sum or shasum is required"
fi
[ "$ACTUAL" = "$EXPECTED" ] || fail "checksum mismatch for $ASSET"

mkdir -p "$BIN_DIR"

# Stage inside the target directory so the final mv is atomic on the same
# filesystem, and a failed smoke test can never replace a working install.
STAGING=$(mktemp "$BIN_DIR/.lintel-installed.XXXXXX")
cp "$TMP/$ASSET" "$STAGING"
chmod +x "$STAGING"

case ":${PATH:-}:" in
  *":$BIN_DIR:"*) ;;
  *)
    printf 'lintel-install: warning: %s is not on PATH; add it to PATH to use lintel\n' \
      "$BIN_DIR" >&2
    ;;
esac

if ! "$STAGING" version >"$TMP/smoke.log" 2>&1; then
  cat "$TMP/smoke.log" >&2
  fail "staged binary failed smoke test; no installation was made"
fi

mv "$STAGING" "$BIN_DIR/lintel"
STAGING=

printf 'Installed lintel %s to %s/lintel\n' "$VERSION" "$BIN_DIR"
"$BIN_DIR/lintel" version
