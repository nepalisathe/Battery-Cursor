#!/bin/bash
# Installs Battery Cursor for this user only. No password needed.
set -eu
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ "$(id -u)" = 0 ]; then echo "Please run this without sudo."; exit 1; fi
if ! /usr/bin/python3 -c 'from gi.repository import Gio' 2>/dev/null; then
  echo "One part is missing. Run this first, then try again:"; echo "sudo apt install python3-gi"; exit 1
fi
if ! gsettings get org.cinnamon.desktop.interface cursor-theme >/dev/null 2>&1; then
  echo "This version works only on the Cinnamon desktop."; exit 1
fi
app="$HOME/.local/share/battery-cursor"; prog="$app/battery-cursor.py"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
[ -f "$prog" ] && /usr/bin/python3 "$prog" stop >/dev/null   # update over an older copy
mkdir -p "$app" "$HOME/.icons" "$HOME/.local/bin" "$HOME/.local/share/applications" "$config/autostart" "$config/battery-cursor"
cp "$here/battery-cursor.py" "$here/uninstall.sh" "$app/"
for c in White Yellow Red; do
  theme="$HOME/.icons/BatteryCursor-$c"
  rm -rf "$theme"; cp -r "$here/themes/BatteryCursor-$c" "$theme"
  while read -r link target; do ln -s "$target" "$theme/cursors/$link"; done < "$here/themes/aliases.txt"
done
[ -f "$config/battery-cursor/settings.ini" ] || cp "$here/settings.ini" "$config/battery-cursor/settings.ini"
printf '#!/bin/sh\nexec /usr/bin/python3 "$HOME/.local/share/battery-cursor/battery-cursor.py" "$@"\n' > "$HOME/.local/bin/battery-cursor"
chmod +x "$HOME/.local/bin/battery-cursor"
entry="[Desktop Entry]
Type=Application
Name=Battery Cursor
Comment=The cursor color shows the battery percent
Exec=\"$app/run.sh\"
Icon=battery
Terminal=false
OnlyShowIn=X-Cinnamon;"
printf '#!/bin/sh\nexec /usr/bin/python3 "$HOME/.local/share/battery-cursor/battery-cursor.py" start\n' > "$app/run.sh"
chmod +x "$app/run.sh"
printf '%s\n' "$entry" "Categories=Utility;" > "$HOME/.local/share/applications/battery-cursor.desktop"
printf '%s\n' "$entry" > "$config/autostart/battery-cursor.desktop"
/usr/bin/python3 "$prog" start >/dev/null
/usr/bin/python3 "$prog" status
