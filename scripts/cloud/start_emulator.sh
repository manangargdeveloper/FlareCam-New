#!/usr/bin/env bash
# Boot the "flare34" AVD headless. Uses KVM when /dev/kvm exists, otherwise forces
# software (TCG) emulation, which works in KVM-less cloud containers but is slow
# (first boot can take 10-30 min; UI interactions take seconds each).
set -euo pipefail
SDK=${ANDROID_HOME:-/opt/android-sdk}
export ANDROID_HOME=$SDK ANDROID_SDK_ROOT=$SDK ANDROID_AVD_HOME=${ANDROID_AVD_HOME:-/opt/android-avd}
ADB="$SDK/platform-tools/adb"
ACCEL=(-accel auto)
if [ ! -e /dev/kvm ]; then export ANDROID_I_WANT_MY_TCG=yes; ACCEL=(-accel off); fi
if ! "$ADB" devices | grep -q '^emulator-'; then
  (cd "$SDK/emulator" && setsid nohup ./emulator -avd flare34 -no-window -no-audio -no-boot-anim \
     "${ACCEL[@]}" -gpu swiftshader_indirect -no-snapshot -cores "$(nproc)" -memory 4096 -no-metrics \
     > "$ANDROID_AVD_HOME/emu.log" 2>&1 < /dev/null &)
fi
echo "waiting for boot (log: $ANDROID_AVD_HOME/emu.log)..."
until [ "$("$ADB" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do sleep 15; done
"$ADB" shell settings put global window_animation_scale 0 || true
"$ADB" shell settings put global transition_animation_scale 0 || true
"$ADB" shell settings put global animator_duration_scale 0 || true
echo "emulator booted"
