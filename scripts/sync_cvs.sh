#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="/Users/ferdiangunawan/Library/Mobile Documents/com~apple~CloudDocs/CVs"

mkdir -p "$TARGET_DIR"

shopt -s nullglob
for src in "$REPO_DIR"/CV_*.pdf; do
  name="$(basename "$src")"
  dst="$TARGET_DIR/$name"
  if [[ ! -f "$dst" ]] || ! cmp -s "$src" "$dst"; then
    cp -f "$src" "$dst"
    echo "Copied: $name -> $TARGET_DIR"
  else
    echo "Up to date: $name"
  fi
done
