# Battery Cursor

Your mouse cursor shows the laptop battery by its color, so you notice it without looking for it.

![The cursor in three colors](battery-cursor-preview.png)

| Color | Battery |
|---|---|
| White | 50% or more |
| Yellow | 20% to 49% |
| Red | Below 20% |

The color always shows the battery percent, charging or not.

## Download

Open the **Releases** page and choose your system:

- Windows 10 or 11: `BatteryCursor-Windows-0.1.0.zip`
- Linux with the Cinnamon desktop: `BatteryCursor-Linux-0.1.0.zip`

## Windows 10 and 11

### Install
1. Right-click the zip and choose **Extract All**.
2. Double-click **BatteryCursor-Setup.exe**. It needs no admin password.
3. If "Windows protected your PC" appears, click **More info**, then **Run anyway**. It can appear because the file has no paid certificate.
4. Click **Install**, then **Finish**.

### Use
Click the small arrow icon near the clock. It may be behind the **^**.

- **Show the three colors:** a quick test
- **Change 50 and 20:** set your own limits
- **Turn off:** your old cursor comes back

### Remove
Open Windows **Settings**, then **Apps**, and uninstall **Battery Cursor**. Your old cursor comes back.

## Linux (Cinnamon)

### Install
1. Right-click the zip and choose **Extract Here**.
2. Open the **BatteryCursor** folder in a terminal and run:
   ```
   bash install.sh
   ```

It needs no password.

### Use
See the three colors:
```
~/.local/bin/battery-cursor demo
```

Turn it off until the next login:
```
~/.local/bin/battery-cursor stop
```

To change 50 and 20, edit `~/.config/battery-cursor/settings.ini`, then run:
```
~/.local/bin/battery-cursor stop
~/.local/bin/battery-cursor start
```

### Remove
```
bash ~/.local/share/battery-cursor/uninstall.sh
```

## Good to know
- It starts by itself when you log in.
- Some games and apps draw their own cursor, so the color does not show there.
- On Linux, an app that is already open may keep the old color until you open it again.
- This is an early test version. Please report problems in Issues.

## Build from the code

On Linux Mint or Ubuntu, install the tools:
```
sudo apt install python3-cairo gcc-mingw-w64-i686 nsis
```

Make the Linux cursor files. Do this before you run `linux/install.sh` from the code:
```
python3 linux/make_cursors.py linux/themes
```

Make the Windows setup file:
```
bash windows/build.sh ../linux
```

## License

© 2026 Krishna Subedi. All rights reserved.

You may install and use this app for free. Please do not copy, change or sell the app or its code without permission.
