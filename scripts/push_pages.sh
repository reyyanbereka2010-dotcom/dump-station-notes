#!/usr/bin/env bash
# Publish dist/ to the gh-pages branch, which GitHub Pages serves.
# Run from the site folder after a successful python3 build.py (and link check).
# Force-pushes gh-pages only; does not alter or force-push main.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -f dist/index.html ]]; then
  echo "dist/index.html missing; run python3 build.py first" >&2
  exit 1
fi
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "not a git repository" >&2
  exit 1
fi
ORIGIN="$(git remote get-url origin)"
NAME="$(git config user.name || true)"
EMAIL="$(git config user.email || true)"
if [[ -z "$NAME" || -z "$EMAIL" ]]; then
  NAME="${NAME:-ReyyanB}"
  EMAIL="${EMAIL:-325131208+reyyanbereka2010-dotcom@users.noreply.github.com}"
fi
TMP="$(mktemp -d)"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT
cp -a dist/. "$TMP/"
# already copied if build wrote it; keep this as a safety net
touch "$TMP/.nojekyll"
git -C "$TMP" init -b gh-pages
git -C "$TMP" config user.name "$NAME"
git -C "$TMP" config user.email "$EMAIL"
git -C "$TMP" add -A
git -C "$TMP" commit -m "Publish dist $(date +%Y-%m-%d)"
git -C "$TMP" remote add origin "$ORIGIN"
git -C "$TMP" push -f origin gh-pages
echo "Pushed dist/ to origin/gh-pages"
