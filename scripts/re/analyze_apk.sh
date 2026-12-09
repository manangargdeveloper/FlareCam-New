#!/usr/bin/env bash
# Decompile and inventory an APK you are entitled to analyse.
#   analyze_apk.sh <apk | dir-of-split-apks | .apks | .xapk | .apkm> [work_dir]
# Output goes to work_dir (default: /tmp/flarecam-re). Keep it OUT of the repo:
# decompiled third-party code and assets must not be committed.
set -euo pipefail
IN=$(realpath "$1"); WORK=${2:-/tmp/flarecam-re}
SDK=${ANDROID_HOME:-/opt/android-sdk}
AAPT2=$(ls -d "$SDK"/build-tools/*/aapt2 | tail -1)
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$WORK/apks" "$WORK/report"
case "$IN" in
  *.apks|*.xapk|*.apkm|*.zip) unzip -o -q "$IN" '*.apk' -d "$WORK/apks" ;;
  *.apk) cp "$IN" "$WORK/apks/" ;;
  *) cp "$IN"/*.apk "$WORK/apks/" ;;
esac
BASE=$(ls -S "$WORK"/apks/*.apk | head -1)          # biggest apk is the base
for a in base.apk "$(basename "$BASE")"; do [ -f "$WORK/apks/$a" ] && BASE="$WORK/apks/$a" && break; done
echo "base apk: $BASE"
"$AAPT2" dump badging "$BASE" > "$WORK/report/badging.txt" || true
"$AAPT2" dump permissions "$BASE" > "$WORK/report/permissions.txt" || true
for s in "$WORK"/apks/*.apk; do echo "== $(basename "$s")"; unzip -l "$s" | tail -1; done > "$WORK/report/splits.txt"
# merge native libs/assets from config splits into one view
mkdir -p "$WORK/split-extract"
for s in "$WORK"/apks/*.apk; do [ "$s" = "$BASE" ] || unzip -o -q "$s" 'lib/*' 'assets/*' -d "$WORK/split-extract" 2>/dev/null || true; done
jadx -j "$(nproc)" --show-bad-code --deobf-min 2 -d "$WORK/jadx" "$BASE" > "$WORK/report/jadx.log" 2>&1 || true
[ -d "$WORK/split-extract" ] && cp -rn "$WORK/split-extract/." "$WORK/jadx/resources/" 2>/dev/null || true
python3 -I "$HERE/apk_inventory.py" "$WORK/jadx" "$WORK/report"
echo "done: $WORK/report/report.md"
