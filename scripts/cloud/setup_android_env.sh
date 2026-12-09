#!/usr/bin/env bash
# Provision a headless Android toolchain in a Linux cloud box (no Android Studio GUI needed):
#   - Android SDK cmdline-tools, platform-tools, build-tools, platform 35, emulator
#   - Android 14 x86_64 Google APIs system image (includes ARM64 translation, so arm-only APKs run)
#   - jadx (decompiler) resolved from Maven Central
#   - an AVD called "flare34"
# Idempotent: safe to re-run.
set -euo pipefail
SDK=${ANDROID_HOME:-/opt/android-sdk}
TOOLS=${RE_TOOLS:-/opt/re-tools}
AVD_HOME=${ANDROID_AVD_HOME:-/opt/android-avd}
CLT_ZIP=commandlinetools-linux-13114758_latest.zip

mkdir -p "$SDK/cmdline-tools" "$TOOLS" "$AVD_HOME"
if [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ]; then
  curl -fsSL -o /tmp/clt.zip "https://dl.google.com/android/repository/$CLT_ZIP"
  unzip -q /tmp/clt.zip -d "$SDK/cmdline-tools" && mv "$SDK/cmdline-tools/cmdline-tools" "$SDK/cmdline-tools/latest"
  rm -f /tmp/clt.zip
fi
export ANDROID_HOME=$SDK ANDROID_SDK_ROOT=$SDK ANDROID_AVD_HOME=$AVD_HOME
SDKM="$SDK/cmdline-tools/latest/bin/sdkmanager"
yes | "$SDKM" --licenses >/dev/null || true
"$SDKM" "platform-tools" "build-tools;35.0.0" "platforms;android-35" "emulator" \
        "system-images;android-34;google_apis;x86_64" >/dev/null

# jadx from Maven Central (GitHub release downloads are not always reachable from cloud sandboxes)
if [ ! -f "$TOOLS/jadx/lib/jadx-cli-1.5.6.jar" ]; then
  mkdir -p "$TOOLS/jadx" && cd "$TOOLS/jadx"
  cat > pom.xml <<'POM'
<project xmlns="http://maven.apache.org/POM/4.0.0"><modelVersion>4.0.0</modelVersion>
<groupId>local</groupId><artifactId>jadx-bundle</artifactId><version>1</version>
<repositories><repository><id>google</id><url>https://maven.google.com</url></repository></repositories>
<dependencies>
<dependency><groupId>io.github.skylot</groupId><artifactId>jadx-cli</artifactId><version>1.5.6</version></dependency>
<dependency><groupId>io.github.skylot</groupId><artifactId>jadx-dex-input</artifactId><version>1.5.6</version></dependency>
<dependency><groupId>io.github.skylot</groupId><artifactId>jadx-smali-input</artifactId><version>1.5.6</version></dependency>
<dependency><groupId>io.github.skylot</groupId><artifactId>jadx-kotlin-metadata</artifactId><version>1.5.6</version></dependency>
<dependency><groupId>io.github.skylot</groupId><artifactId>jadx-rename-mappings</artifactId><version>1.5.6</version></dependency>
</dependencies></project>
POM
  mvn -q -B dependency:copy-dependencies -DoutputDirectory=lib
fi
cat > /usr/local/bin/jadx <<WRAP
#!/bin/sh
exec java -Xmx6g -cp "$TOOLS/jadx/lib/*" jadx.cli.JadxCLI "\$@"
WRAP
chmod +x /usr/local/bin/jadx

if [ ! -d "$AVD_HOME/flare34.avd" ]; then
  echo no | "$SDK/cmdline-tools/latest/bin/avdmanager" create avd -n flare34 \
    -k "system-images;android-34;google_apis;x86_64" -d pixel_6 --force >/dev/null
  cat >> "$AVD_HOME/flare34.avd/config.ini" <<'INI'
hw.camera.back=virtualscene
hw.camera.front=emulated
hw.ramSize=4096
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect
INI
fi
echo "Android SDK: $SDK | AVD: $AVD_HOME/flare34.avd | jadx: $(jadx --version 2>/dev/null | tail -1)"
