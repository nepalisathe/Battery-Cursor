#!/usr/bin/python3
"""Battery Cursor: the mouse cursor color shows the laptop battery percent.

  battery-cursor          start in the background
  battery-cursor stop     stop, and bring your old cursor back
  battery-cursor demo     show the three colors, 5 seconds each
  battery-cursor status   show the percent and the color
"""
import configparser, fcntl, json, os, signal, subprocess, sys, time
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

SCHEMA, KEY = "org.cinnamon.desktop.interface", "cursor-theme"
PREFIX = "BatteryCursor-"
CONFIG = os.path.join(GLib.get_user_config_dir(), "battery-cursor", "settings.ini")
STATE_DIR = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "battery-cursor")
OLD = os.path.join(STATE_DIR, "old-cursor.json")
LOCK = os.path.join(STATE_DIR, "running.pid")
UPOWER = ("org.freedesktop.UPower", "/org/freedesktop/UPower/devices/DisplayDevice", "org.freedesktop.UPower.Device")


def limits():
    """(yellow_below, red_below) from the settings file, or 50 and 20."""
    try:
        c = configparser.ConfigParser()
        c.read(CONFIG)
        y, r = c.getint("colors", "yellow_below"), c.getint("colors", "red_below")
        if 0 <= r <= y <= 101:
            return y, r
        print("settings.ini: red_below must not be above yellow_below. Using 50 and 20.", file=sys.stderr)
    except (configparser.Error, ValueError, UnicodeDecodeError) as e:
        if os.path.exists(CONFIG):
            print(f"settings.ini: {e}. Using 50 and 20.", file=sys.stderr)
    return 50, 20


def color_for(percent, yellow, red):
    # Same rounding as the Cinnamon panel, so the color agrees with the number shown there.
    p = int(percent + 0.5)
    return "Red" if p < red else "Yellow" if p < yellow else "White"


# --- cursor setting ---
def settings():
    source = Gio.SettingsSchemaSource.get_default()
    if not source or not source.lookup(SCHEMA, True):
        sys.exit("Battery Cursor needs the Cinnamon desktop.")
    return Gio.Settings.new(SCHEMA)

def ours(name):
    return name.startswith(PREFIX)

def set_theme(s, name):
    if s.get_string(KEY) != name:
        s.set_string(KEY, name)
        Gio.Settings.sync()

def save_old(s):
    """Remember the person's own cursor. Never overwrite it with one of ours."""
    if ours(s.get_string(KEY)):
        return
    value = s.get_user_value(KEY)
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(OLD + ".new", "w") as f:
        json.dump({"theme": value.get_string() if value else None}, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(OLD + ".new", OLD)

def restore_old(s):
    if not ours(s.get_string(KEY)):
        return                                    # the person already chose another cursor
    try:
        with open(OLD) as f:
            theme = json.load(f)["theme"]
    except (OSError, ValueError, KeyError, TypeError):
        theme = None
    if theme:
        s.set_string(KEY, theme)
    else:
        s.reset(KEY)                              # it was the system default
    Gio.Settings.sync()


# --- battery ---
def battery_proxy():
    return Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None, *UPOWER, None)

def percent_of(proxy):
    """Percent, None if there is no battery, or False if the answer is not known now."""
    get = lambda n: (lambda v: v.unpack() if v is not None else None)(proxy.get_cached_property(n))
    present, percent = get("IsPresent"), get("Percentage")
    if present is None or percent is None:
        return False
    return percent if present and get("Type") == 2 else None


# --- one copy at a time ---
def take_lock():
    os.makedirs(STATE_DIR, exist_ok=True)
    f = open(LOCK, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    f.seek(0); f.truncate(); f.write(str(os.getpid())); f.flush()
    return f

def running_pid():
    try:
        with open(LOCK) as f:
            try:
                fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
                return None                       # nobody holds it
            except OSError:
                return int(f.read() or 0) or None
    except (OSError, ValueError):
        return None


def run():
    s = settings()
    lock = take_lock()
    if not lock:
        return
    yellow, red = limits()
    save_old(s)
    loop, proxy = GLib.MainLoop(), battery_proxy()

    def update(*_):
        p = percent_of(proxy)
        if p is None:
            restore_old(s)
        elif p is not False:
            set_theme(s, PREFIX + color_for(p, yellow, red))

    def theme_changed(*_):
        if ours(s.get_string(KEY)):
            return
        if percent_of(proxy) is None:             # no battery: that was us, or the person; keep it
            save_old(s)
            return
        save_old(s)                               # the person picked another cursor: step aside
        loop.quit()

    def finish(*_):
        s.disconnect(watch)
        restore_old(s)
        loop.quit()
        return GLib.SOURCE_REMOVE

    update()
    watch = s.connect("changed::" + KEY, theme_changed)
    proxy.connect("g-properties-changed", update)
    proxy.connect("notify::g-name-owner", update)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, sig, finish)
    loop.run()

def start():
    settings()
    if running_pid():
        print("Battery Cursor is already on.")
        return
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "run"], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd="/")
    for _ in range(50):
        if running_pid():
            print("Battery Cursor is on.")
            return
        time.sleep(0.1)
    sys.exit("Battery Cursor did not start. To see why, run: battery-cursor run")

def stop():
    s, pid = settings(), running_pid()
    if pid:
        os.kill(pid, signal.SIGTERM)
        for _ in range(50):
            if not running_pid():
                break
            time.sleep(0.1)
        else:
            sys.exit("Battery Cursor did not stop.")
    restore_old(Gio.Settings.new(SCHEMA))         # also covers a copy that was killed before
    print("Battery Cursor is off. Your old cursor is back.")

def demo():
    s = settings()
    if not running_pid():
        save_old(s)
    try:
        for name, text in (("White", "White:  50% or more"), ("Yellow", "Yellow: 20% to 49%"), ("Red", "Red:    below 20%")):
            print(text, flush=True)
            set_theme(s, PREFIX + name)
            time.sleep(5)
    except KeyboardInterrupt:
        pass
    p = percent_of(battery_proxy())
    if running_pid() and p not in (None, False):
        set_theme(s, PREFIX + color_for(p, *limits()))
        print("Done. The cursor shows your battery again.")
    else:
        restore_old(s)
        print("Done. Your old cursor is back.")

def status():
    settings()
    p, (yellow, red) = percent_of(battery_proxy()), limits()
    print("Battery Cursor is", "on." if running_pid() else "off.")
    print("No battery found." if p is None or p is False
          else f"Battery: {int(p + 0.5)}%  Color: {color_for(p, yellow, red)}")
    print(f"Yellow below {yellow}%, red below {red}%.")

if __name__ == "__main__":
    commands = {"start": start, "run": run, "stop": stop, "demo": demo, "status": status}
    word = sys.argv[1] if len(sys.argv) > 1 else "start"
    if word not in commands:
        sys.exit(__doc__.strip())
    commands[word]()
