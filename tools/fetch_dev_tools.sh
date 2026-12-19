#!/usr/bin/env bash
# Installs dev-only tools: Luau CLI into tools/luau/, acorn via npm.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$root/tools/luau"
tmp="$(mktemp -d)"
curl -fsSL -o "$tmp/luau.zip" https://github.com/luau-lang/luau/releases/latest/download/luau-ubuntu.zip
python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$tmp/luau.zip" "$root/tools/luau"
chmod +x "$root/tools/luau/"* || true
rm -rf "$tmp"
(cd "$root" && npm install --no-audit --no-fund)
