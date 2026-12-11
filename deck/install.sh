#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
for program in python3 zenity sudo; do
    command -v "$program" >/dev/null || { echo "Missing: $program" >&2; exit 1; }
done
dest="$HOME/.local/share/deck-link"
apps="$HOME/.local/share/applications"
mkdir -p "$dest" "$apps"
version=$(cat VERSION)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[a-z]+\.[0-9]+)?$ ]]
folder="$dest/versions/$version"
mkdir -p "$folder"
install -m 755 deck-link.py askpass "$folder/"
install -m 644 updater.py VERSION "$folder/"
python3 -c 'import sys; from pathlib import Path; from updater import activate; activate(*map(Path, sys.argv[1:]))' "$dest" "$folder"
cat > "$apps/deck-link.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Deck Link
Comment=Connect to your phone over USB or Wi-Fi
Exec="$dest/current/deck-link.py"
Icon=network-wireless
Terminal=false
Categories=Network;
EOF
zenity --info --title="Deck Link" --text="Installed. Open Deck Link in the application menu."
