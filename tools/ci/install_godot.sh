#!/usr/bin/env bash
# Installs a Godot release and its Linux/Windows export templates for CI.
# Usage: tools/ci/install_godot.sh 4.8-stable
set -euo pipefail

version="${1:?usage: install_godot.sh <version, e.g. 4.8-stable>}"
template_dir_name="${version/-/.}" # 4.8-stable -> 4.8.stable
base="https://github.com/godotengine/godot/releases/download/${version}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$HOME/godot"
curl -fsSL --retry 3 -o "$tmp/godot.zip" "${base}/Godot_v${version}_linux.x86_64.zip"
unzip -q "$tmp/godot.zip" -d "$tmp/bin"
mv "$tmp/bin/Godot_v${version}_linux.x86_64" "$HOME/godot/godot"
chmod +x "$HOME/godot/godot"

# The full template bundle is large; keep only what the export presets use.
curl -fsSL --retry 3 -o "$tmp/templates.tpz" "${base}/Godot_v${version}_export_templates.tpz"
dest="$HOME/.local/share/godot/export_templates/${template_dir_name}"
mkdir -p "$dest"
unzip -q -j "$tmp/templates.tpz" \
  templates/version.txt \
  templates/linux_release.x86_64 templates/linux_debug.x86_64 \
  templates/windows_release_x86_64.exe templates/windows_debug_x86_64.exe \
  templates/windows_release_x86_64_console.exe templates/windows_debug_x86_64_console.exe \
  -d "$dest"

"$HOME/godot/godot" --version
ls -la "$dest"
