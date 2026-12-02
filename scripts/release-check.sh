#!/usr/bin/env bash
# Pre-release consistency checks. Usage: scripts/release-check.sh v0.4.0
# Fails unless the tag, the compiler's VERSION, the language server's LSP_VERSION and
# the changelog all agree, and every changelog fragment (changelog.d/) has been assembled into the
# release's entry (scripts/changelog.py assemble).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tag="${1:?usage: release-check.sh vX.Y.Z}"
ver="${tag#v}"
[[ "$ver" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "tag '$tag' is not vX.Y.Z"; exit 1; }
src_ver="$(sed -n 's/^const string VERSION = "\(.*\)";/\1/p' "$ROOT/compiler/main.cap")"
[[ "$src_ver" == "$ver" ]] || { echo "compiler VERSION is $src_ver, tag is $ver"; exit 1; }
lsp_ver="$(sed -n 's/^const string LSP_VERSION = "\(.*\)";/\1/p' "$ROOT/tools/lsp.cap")"
[[ "$lsp_ver" == "$ver" ]] || { echo "language server LSP_VERSION is $lsp_ver, tag is $ver"; exit 1; }
grep -q "^## $ver\$" "$ROOT/CHANGELOG.md" || { echo "CHANGELOG.md has no released '## $ver' entry (run scripts/changelog.py assemble $ver)"; exit 1; }
left="$(find "$ROOT/changelog.d" -maxdepth 1 -type f -name '*.md' ! -name README.md 2>/dev/null | wc -l | tr -d ' ')"
[[ "$left" == 0 ]] || { echo "changelog.d/ still has $left fragment(s); run scripts/changelog.py assemble $ver"; exit 1; }
python3 -I "$ROOT/scripts/changelog.py" check >/dev/null || { python3 -I "$ROOT/scripts/changelog.py" check; exit 1; }
if [[ -x "$ROOT/build/capstanc" ]]; then
  [[ "$("$ROOT/build/capstanc" version)" == "Capstan $ver" ]] || { echo "built compiler reports a different version"; exit 1; }
fi
echo "release $tag: version and changelog consistent"
