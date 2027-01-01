#!/bin/bash
# Needs: python3-cairo, gcc-mingw-w64-i686, nsis.   build.sh DIR_WITH_MAKE_CURSORS
set -eu
cd "$(dirname "$0")"; src="$1"
${PYTHON:-python3} make_win_cursors.py "$src" gen
i686-w64-mingw32-windres app.rc -O coff -o app.res
mkdir -p test
for v in "" -DTEST; do
  out=BatteryCursor.exe; [ -z "$v" ] || out=test/BatteryCursor.exe
  i686-w64-mingw32-gcc $v -O2 -Wall -Wextra -Wno-sign-compare -municode -mwindows -static -s battery_cursor.c app.res -o $out -lshlwapi -lshell32
done
makensis -V2 -DEXE=BatteryCursor.exe setup.nsi
makensis -V2 -DEXE=test/BatteryCursor.exe -DOUT=test/Setup-test.exe setup.nsi
