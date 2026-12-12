#!/bin/bash
# Download Arm's AARCHMRS open-source package (BSD-3-Clause) from Arm and extract
# Instructions.json, checking it against the digest pinned in mrs_check.py.
# Usage: research/arm64/mrs_fetch.sh OUTDIR
# Verification input only: the compiler never reads it.
set -euo pipefail
OUT=${1:?usage: mrs_fetch.sh OUTDIR}
HERE=$(cd "$(dirname "$0")" && pwd)
RELEASE=$(python3 -I -c 'import ast,sys
t = ast.parse(open(sys.argv[1]).read())
v = {n.targets[0].id: n.value.value for n in t.body if isinstance(n, ast.Assign) and len(n.targets) == 1
     and getattr(n.targets[0], "id", "") in ("MRS_RELEASE", "MRS_INSTRUCTIONS_SHA256", "MRS_ARCHIVE_SHA256")}
print(v["MRS_RELEASE"], v["MRS_INSTRUCTIONS_SHA256"], v["MRS_ARCHIVE_SHA256"])' "$HERE/mrs_check.py")
read -r NAME SHA ARCHIVE_SHA <<<"$RELEASE"
URL="https://developer.arm.com/-/cdn-downloads/permalink/Exploration-Tools-OS-Machine-Readable-Data/AARCHMRS_BSD/$NAME.tar.gz"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
echo "fetching $URL"
curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 --max-time 300 \
    -o "$WORK/mrs.tar.gz" "$URL"
GOT_ARCHIVE=$(sha256sum "$WORK/mrs.tar.gz" | cut -d' ' -f1)
echo "archive sha256: $GOT_ARCHIVE"
if [ "$GOT_ARCHIVE" != "$ARCHIVE_SHA" ]; then
    echo "FAIL archive sha256 does not match the pinned $ARCHIVE_SHA ($NAME)"; exit 1
fi
# Extract only Instructions.json; refuse absolute or parent-relative member names.
MEMBER=$(tar -tzf "$WORK/mrs.tar.gz" | grep -E '^(\./)?([^/]+/)?Instructions\.json$' | grep -v -E '(^|/)schema/' || true)
if [ "$(printf '%s\n' "$MEMBER" | grep -c .)" -ne 1 ]; then
    echo "FAIL expected exactly one Instructions.json in the archive, found: $MEMBER"; exit 1
fi
case "$MEMBER" in /*|*../*) echo "FAIL unsafe member name $MEMBER"; exit 1;; esac
mkdir -p "$WORK/x"
tar -xzf "$WORK/mrs.tar.gz" -C "$WORK/x" --no-same-owner --no-same-permissions "$MEMBER"
GOT=$(sha256sum "$WORK/x/$MEMBER" | cut -d' ' -f1)
if [ "$GOT" != "$SHA" ]; then
    echo "FAIL Instructions.json sha256 $GOT does not match the pinned $SHA ($NAME)"; exit 1
fi
mkdir -p "$OUT"
cp "$WORK/x/$MEMBER" "$OUT/Instructions.json"
echo "Instructions.json from $NAME, sha256 $GOT (matches the pin)"
