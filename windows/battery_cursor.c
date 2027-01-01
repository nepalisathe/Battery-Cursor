/* Battery Cursor for Windows 10/11: the cursor color shows the battery percent.
   BatteryCursor.exe            start (and say so)
   BatteryCursor.exe /startup   start quietly, used at login
   BatteryCursor.exe /restore   stop, and bring the old cursor back (used by setup and uninstall)
   It writes cursor files into the user's own pointer settings, after saving the old values
   in HKCU\Software\BatteryCursor\OldCursor. */
#define WINVER 0x0A00
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <shellapi.h>
#include <shlwapi.h>
#include <stdio.h>

#define CURSORS L"Control Panel\\Cursors"
#define BACKUP  L"Software\\BatteryCursor\\OldCursor"
#define CLASSNAME L"BatteryCursorWindow"
#define WM_TRAY (WM_APP + 1)
enum { T_TICK = 1, T_CHANGED, T_DEMO };
enum { M_DEMO = 1, M_LIMITS, M_OFF };
enum { NONE = -1, WHITE, YELLOW, RED };

static const WCHAR *COLOR[] = { L"White", L"Yellow", L"Red" };
static const int ICON_ID[] = { 2, 1, 3 };
static const WCHAR *ROLE[] = { L"Arrow", L"Help", L"AppStarting", L"Wait", L"Crosshair", L"IBeam", L"NWPen", L"No",
    L"SizeNS", L"SizeWE", L"SizeNWSE", L"SizeNESW", L"SizeAll", L"UpArrow", L"Hand", L"Pin", L"Person" };
#define ROLES ((int)(sizeof ROLE / sizeof *ROLE))
/* everything we change: the roles, the scheme name (default value) and where the scheme came from */
#define VALUES (ROLES + 2)
static const WCHAR *value_name(int i) { return i < ROLES ? ROLE[i] : i == ROLES ? L"" : L"Scheme Source"; }

static WCHAR dir[MAX_PATH], ini[MAX_PATH + 20];
static BOOL in_menu, close_after_menu;
static BOOL ending;                                   /* Windows is shutting down */
static int demo = NONE, tray_color = -2;
static UINT taskbar_created;
static NOTIFYICONDATAW tray;

/* ---- the person's cursor setting ---- */
static BOOL is_ours(const WCHAR *path) { return StrStrIW(path, L"\\BatteryCursor\\cursors\\") != NULL; }

#define SCHEME L"Battery Cursor"

/* Each value is handled by itself, because a person may change only one pointer. */
static LONG get_value(HKEY k, int i, DWORD *type, BYTE *data, DWORD *size) {
    LONG r = RegQueryValueExW(k, value_name(i), NULL, type, data, size);
    if (r == ERROR_SUCCESS) data[*size] = data[*size + 1] = 0;
    return r;
}
static BOOL value_is_ours(HKEY k, int i) {
    BYTE data[4098]; DWORD type, size = 4096;
    if (i > ROLES) i = ROLES;                        /* the scheme's source goes with its name */
    if (get_value(k, i, &type, data, &size) || (type != REG_SZ && type != REG_EXPAND_SZ)) return FALSE;
    return i < ROLES ? is_ours((WCHAR *)data) : !lstrcmpW((WCHAR *)data, SCHEME);
}
static BOOL copy_value(HKEY from, HKEY to, int i) {
    BYTE data[4098]; DWORD type, size = 4096;
    LONG r = get_value(from, i, &type, data, &size);
    if (r == ERROR_SUCCESS) return RegSetValueExW(to, value_name(i), 0, type, data, size) == 0;
    if (r != ERROR_FILE_NOT_FOUND) return FALSE;
    r = RegDeleteValueW(to, value_name(i));          /* it was not set: keep it that way */
    return r == ERROR_SUCCESS || r == ERROR_FILE_NOT_FOUND;
}
static BOOL open_keys(HKEY *now, HKEY *old) {
    if (RegCreateKeyExW(HKEY_CURRENT_USER, CURSORS, 0, NULL, 0, KEY_READ | KEY_SET_VALUE, NULL, now, NULL)) return FALSE;
    if (!RegCreateKeyExW(HKEY_CURRENT_USER, BACKUP, 0, NULL, 0, KEY_READ | KEY_SET_VALUE, NULL, old, NULL)) return TRUE;
    RegCloseKey(*now);
    return FALSE;
}
static void reload(void) { SystemParametersInfoW(SPI_SETCURSORS, 0, NULL, 0); }

/* Saves what belongs to the person. Our own values are skipped, so they never replace the saved ones. */
static BOOL save_old(void) {
    HKEY now, old; BOOL ok = TRUE;
    if (!open_keys(&now, &old)) return FALSE;
    for (int i = 0; i < VALUES; i++) if (!value_is_ours(now, i)) ok &= copy_value(now, old, i);
    RegFlushKey(old); RegCloseKey(now); RegCloseKey(old);
    return ok;
}
/* Puts back only the values that are ours now. */
static void restore_old(void) {
    HKEY now, old; BOOL changed = FALSE;
    if (!open_keys(&now, &old)) return;
    for (int i = VALUES - 1; i >= 0; i--)            /* backwards: the source is checked before its name changes */
        if (value_is_ours(now, i)) { copy_value(old, now, i); changed = TRUE; }
    RegCloseKey(now); RegCloseKey(old);
    if (changed) reload();
}

static void set_color(int color) {
    WCHAR want[ROLES][MAX_PATH + 40]; HKEY k; BOOL same = TRUE;
    if (RegOpenKeyExW(HKEY_CURRENT_USER, CURSORS, 0, KEY_READ | KEY_SET_VALUE, &k)) return;
    for (int i = 0; i < ROLES; i++) {
        BYTE have[4098]; DWORD type, size = 4096;
        BOOL moving = !lstrcmpW(ROLE[i], L"Wait") || !lstrcmpW(ROLE[i], L"AppStarting");
        _snwprintf(want[i], MAX_PATH + 40, L"%ls\\cursors\\%ls\\%ls.%ls", dir, COLOR[color], ROLE[i], moving ? L"ani" : L"cur");
        same &= !get_value(k, i, &type, have, &size) && !lstrcmpiW((WCHAR *)have, want[i]);
    }
    if (!same && save_old()) {                       /* never change what we could not save */
        DWORD source = 1;                            /* 1 = the user's own scheme */
        for (int i = 0; i < ROLES; i++)
            RegSetValueExW(k, ROLE[i], 0, REG_SZ, (const BYTE *)want[i], (lstrlenW(want[i]) + 1) * sizeof(WCHAR));
        RegSetValueExW(k, L"", 0, REG_SZ, (const BYTE *)SCHEME, sizeof SCHEME);
        RegSetValueExW(k, L"Scheme Source", 0, REG_DWORD, (const BYTE *)&source, sizeof source);
        reload();
    }
    RegCloseKey(k);
}

/* ---- battery ---- */
static int battery(void) {                            /* 0-100, -1 no battery, -2 not known now */
#ifdef TEST
    FILE *f = fopen("C:\\bc-percent.txt", "r"); int v = -2;
    if (f) { if (fscanf(f, "%d", &v) != 1) v = -2; fclose(f); }
    return v;
#else
    SYSTEM_POWER_STATUS s;
    if (!GetSystemPowerStatus(&s) || s.BatteryFlag == 255) return -2;
    if (s.BatteryFlag & 128) return -1;
    return s.BatteryLifePercent <= 100 ? s.BatteryLifePercent : -2;
#endif
}
static void limits(int *yellow, int *red) {
    *yellow = GetPrivateProfileIntW(L"colors", L"yellow_below", 50, ini);
    *red = GetPrivateProfileIntW(L"colors", L"red_below", 20, ini);
    if (*red < 0 || *red > *yellow || *yellow > 101) { *yellow = 50; *red = 20; }
}
static int color_for(int p) { int y, r; limits(&y, &r); return p < r ? RED : p < y ? YELLOW : WHITE; }

static void show_tray(DWORD how, int p) {
    int c = p >= 0 ? color_for(p) : WHITE;
    if (how == NIM_ADD || c != tray_color) {
        HICON old = tray.hIcon;
        tray.hIcon = LoadImageW(GetModuleHandleW(NULL), MAKEINTRESOURCEW(ICON_ID[c]), IMAGE_ICON,
                                GetSystemMetrics(SM_CXSMICON), GetSystemMetrics(SM_CYSMICON), 0);
        if (old) DestroyIcon(old);
        tray_color = c;
    }
    if (p >= 0) _snwprintf(tray.szTip, 128, L"Battery Cursor: %d%%", p);
    else lstrcpyW(tray.szTip, L"Battery Cursor: no battery found");
    tray.uFlags = NIF_ICON | NIF_TIP | NIF_MESSAGE;
    Shell_NotifyIconW(how, &tray);
}
static void update(void) {
    int p = battery();
    if (ending) return;
    if (p == -2) return;                             /* not known: leave the color as it is */
    show_tray(NIM_MODIFY, p);
    if (demo != NONE) return;
    if (p == -1) restore_old(); else set_color(color_for(p));
}

/* ---- window ---- */
static void menu(HWND w) {
    WCHAR line[80]; POINT at; HMENU m = CreatePopupMenu(); int p = battery();
    if (p >= 0) _snwprintf(line, 80, L"Battery: %d%%  (%ls)", p, COLOR[color_for(p)]);
    else lstrcpyW(line, L"No battery found");
    AppendMenuW(m, MF_GRAYED, 0, line);
    AppendMenuW(m, MF_SEPARATOR, 0, NULL);
    AppendMenuW(m, demo == NONE ? 0 : MF_GRAYED, M_DEMO, L"Show the three colors");
    AppendMenuW(m, 0, M_LIMITS, L"Change 50 and 20");
    AppendMenuW(m, 0, M_OFF, L"Turn off");
    GetCursorPos(&at); SetForegroundWindow(w);
    in_menu = TRUE;
    TrackPopupMenu(m, TPM_RIGHTBUTTON, at.x, at.y, 0, w, NULL);
    in_menu = FALSE;
    if (close_after_menu) PostMessageW(w, WM_CLOSE, 0, 0);
    PostMessageW(w, WM_NULL, 0, 0); DestroyMenu(m);
}
static LRESULT CALLBACK proc(HWND w, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == taskbar_created && msg) { show_tray(NIM_ADD, battery()); return 0; }   /* Explorer restarted */
    switch (msg) {
    case WM_POWERBROADCAST: update(); return TRUE;
    case WM_SETTINGCHANGE:                           /* wait until Windows has written all its values */
        if (wp == SPI_SETCURSORS) SetTimer(w, T_CHANGED, 1500, NULL);
        return 0;
    case WM_TIMER:
        if (wp == T_CHANGED) KillTimer(w, T_CHANGED);
        if (wp == T_DEMO) {
            if (++demo > RED) { demo = NONE; KillTimer(w, T_DEMO); if (battery() < 0) restore_old(); }
            else { set_color(demo); return 0; }
        }
        update(); return 0;
    case WM_TRAY:
        if (LOWORD(lp) == WM_RBUTTONUP || LOWORD(lp) == WM_LBUTTONUP) { if (!in_menu) menu(w); }
        return 0;
    case WM_COMMAND:
        if (wp == M_DEMO && demo == NONE) { demo = WHITE; set_color(demo); SetTimer(w, T_DEMO, 5000, NULL); }
        if (wp == M_LIMITS) ShellExecuteW(w, L"open", L"notepad.exe", ini, NULL, SW_SHOWNORMAL);
        if (wp == M_OFF) DestroyWindow(w);
        return 0;
    case WM_QUERYENDSESSION: return TRUE;
    case WM_ENDSESSION: if (wp) { ending = TRUE; KillTimer(w, T_DEMO); restore_old(); } return 0;
    case WM_CLOSE:                                   /* setup or uninstall; close an open menu first */
        if (in_menu) { close_after_menu = TRUE; EndMenu(); } else DestroyWindow(w);
        return 0;
    case WM_DESTROY: Shell_NotifyIconW(NIM_DELETE, &tray); restore_old(); PostQuitMessage(0); return 0;
    }
    return DefWindowProcW(w, msg, wp, lp);
}

static int stop_and_restore(void) {
    HWND w = FindWindowW(CLASSNAME, NULL);
    if (w) {
        DWORD pid; GetWindowThreadProcessId(w, &pid);
        HANDLE p = OpenProcess(SYNCHRONIZE, FALSE, pid);
        PostMessageW(w, WM_CLOSE, 0, 0);
        if (p) { DWORD r = WaitForSingleObject(p, 10000); CloseHandle(p); if (r != WAIT_OBJECT_0) return 1; }
    }
    restore_old();                                   /* also covers a copy that was killed before */
    return 0;
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, WCHAR *args, int show) {
    (void)prev; (void)show;
    GetModuleFileNameW(NULL, dir, MAX_PATH); PathRemoveFileSpecW(dir);
    _snwprintf(ini, MAX_PATH + 20, L"%ls\\settings.ini", dir);
    if (StrStrIW(args, L"/restore")) return stop_and_restore();
    BOOL quiet = StrStrIW(args, L"/startup") != NULL;
    CreateMutexW(NULL, TRUE, L"Local\\BatteryCursor");
    if (GetLastError() == ERROR_ALREADY_EXISTS) {
        if (!quiet) MessageBoxW(NULL, L"Battery Cursor is already on.\n\nTo turn it off, click its small arrow icon near the clock.", L"Battery Cursor", MB_ICONINFORMATION);
        return 0;
    }
    if (!save_old()) { MessageBoxW(NULL, L"Your present cursor could not be saved, so nothing was changed.", L"Battery Cursor", MB_ICONERROR); return 1; }

    WNDCLASSW c = { .lpfnWndProc = proc, .hInstance = inst, .lpszClassName = CLASSNAME };
    RegisterClassW(&c);
    HWND w = CreateWindowW(CLASSNAME, L"Battery Cursor", WS_POPUP, 0, 0, 0, 0, NULL, NULL, inst, NULL);   /* never shown */
    if (!w) return 1;
    taskbar_created = RegisterWindowMessageW(L"TaskbarCreated");
    tray.cbSize = sizeof tray; tray.hWnd = w; tray.uID = 1; tray.uCallbackMessage = WM_TRAY;
    show_tray(NIM_ADD, battery());
    /* {A7AD8041-B45A-4CAE-87A3-EECBB468A9E1} = GUID_BATTERY_PERCENTAGE_REMAINING: Windows tells us when it changes */
    static const GUID percent = { 0xa7ad8041, 0xb45a, 0x4cae, { 0x87, 0xa3, 0xee, 0xcb, 0xb4, 0x68, 0xa9, 0xe1 } };
    RegisterPowerSettingNotification(w, &percent, DEVICE_NOTIFY_WINDOW_HANDLE);
#ifdef TEST
    SetTimer(w, T_TICK, 250, NULL);
#else
    SetCoalescableTimer(w, T_TICK, 60000, NULL, 15000);   /* slow safety check */
#endif
    update();
    if (!quiet) {
        int p = battery();
        tray.uFlags = NIF_INFO; tray.dwInfoFlags = NIIF_INFO;
        lstrcpyW(tray.szInfoTitle, L"Battery Cursor is on");
        if (p >= 0) _snwprintf(tray.szInfo, 256, L"Battery: %d%%. Click the small arrow icon near the clock to see all three colors or turn it off.", p);
        else lstrcpyW(tray.szInfo, L"No battery was found on this PC, so the cursor stays as it was.");
        Shell_NotifyIconW(NIM_MODIFY, &tray);
    }
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) { TranslateMessage(&msg); DispatchMessageW(&msg); }
    return 0;
}
