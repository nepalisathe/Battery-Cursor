#!/bin/bash
# Removes Battery Cursor and brings the old cursor back.
set -eu
app="$HOME/.local/share/battery-cursor"; config="${XDG_CONFIG_HOME:-$HOME/.config}"
[ -f "$app/battery-cursor.py" ] && /usr/bin/python3 "$app/battery-cursor.py" stop
rm -f "$config/autostart/battery-cursor.desktop" "$HOME/.local/share/applications/battery-cursor.desktop" "$HOME/.local/bin/battery-cursor"
rm -rf "$HOME/.icons/BatteryCursor-White" "$HOME/.icons/BatteryCursor-Yellow" "$HOME/.icons/BatteryCursor-Red"
rm -rf "$app" "$config/battery-cursor" "${XDG_STATE_HOME:-$HOME/.local/state}/battery-cursor"
echo "Battery Cursor is removed."
