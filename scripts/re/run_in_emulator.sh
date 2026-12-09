#!/usr/bin/env bash
# Install an APK (or split set) on the running emulator, launch it, and capture
# screenshots + UI hierarchy dumps of each screen you navigate to.
#   run_in_emulator.sh <apk | dir-of-split-apks> <package> [out_dir]
set -euo pipefail
IN=$1; PKG=$2; OUT=${3:-/tmp/flarecam-re/screens}
ADB=${ANDROID_HOME:-/opt/android-sdk}/platform-tools/adb
mkdir -p "$OUT"
if [ -d "$IN" ]; then "$ADB" install-multiple -r -g "$IN"/*.apk; else "$ADB" install -r -g "$IN"; fi
"$ADB" shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null
sleep 20
shot() { "$ADB" exec-out screencap -p > "$OUT/$1.png"; "$ADB" shell uiautomator dump /sdcard/ui.xml >/dev/null && "$ADB" pull -q /sdcard/ui.xml "$OUT/$1.xml"; echo "captured $1"; }
shot 01_launch
echo "Drive further with: $ADB shell input tap X Y ; then call screencap/uiautomator as above."
