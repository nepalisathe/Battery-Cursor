BATTERY CURSOR 0.1.0  (Linux, Cinnamon desktop)

The cursor color always shows the battery percent, charging or not.
  White   50% or more
  Yellow  20% to 49%
  Red     below 20%

INSTALL
Open a terminal in this folder and run:
  bash install.sh
It starts by itself every time you log in.

SEE THE THREE COLORS
  ~/.local/bin/battery-cursor demo

TURN IT OFF (your old cursor comes back; it starts again at the next login)
  ~/.local/bin/battery-cursor stop

REMOVE IT (your old cursor comes back)
  bash ~/.local/share/battery-cursor/uninstall.sh

CHANGE 50 AND 20
Edit ~/.config/battery-cursor/settings.ini, then stop and start it.

GOOD TO KNOW
- Some games and apps draw their own cursor, so the color does not show there.
- An app that was already open may keep the old color until you open it again.
- If you pick another cursor in System Settings, Battery Cursor steps aside until the next login.
