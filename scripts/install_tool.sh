#!/usr/bin/env bash
set -euo pipefail
TOOL="${1:?tool required}"; VERSION="${2:?version required}"; ARCHIVE="${3:?archive path required}"
ROOT="$HOME/.local/vesper-tools"; mkdir -p "$ROOT" "$HOME/.config/vesper-tools"
case "$TOOL" in
  gradle)
    DEST="$ROOT/gradle/$VERSION"; mkdir -p "$DEST"; unzip -q -o "$ARCHIVE" -d "$DEST"
    ln -sfn "$DEST/gradle-$VERSION" "$ROOT/gradle/current" ;;
  temurin)
    DEST="$ROOT/jdk/$VERSION"; mkdir -p "$DEST"; tar -xzf "$ARCHIVE" -C "$DEST" --strip-components=1
    ln -sfn "$DEST" "$ROOT/jdk/current" ;;
  node)
    DEST="$ROOT/node/$VERSION"; mkdir -p "$DEST"; tar -xJf "$ARCHIVE" -C "$DEST" --strip-components=1
    ln -sfn "$DEST" "$ROOT/node/current" ;;
  android-platform-tools)
    mkdir -p "$ROOT/android"; unzip -q -o "$ARCHIVE" -d "$ROOT/android" ;;
  android-command-line-tools)
    DEST="$ROOT/android/cmdline-tools/latest"; mkdir -p "$DEST"; TMP="$ROOT/android/cmdline-tools/.extract"; mkdir -p "$TMP"
    unzip -q -o "$ARCHIVE" -d "$TMP"; SRC=$(find "$TMP" -type d -name bin -print -quit | sed 's#/bin$##')
    test -n "$SRC"; cp -a "$SRC"/. "$DEST"/; rm -rf "$TMP" ;;
  android-platform)
    DEST="$ROOT/android/platforms/android-$VERSION"; TMP="$ROOT/android/platforms/.extract-$VERSION"
    mkdir -p "$DEST" "$TMP"; unzip -q -o "$ARCHIVE" -d "$TMP"
    SRC=$(find "$TMP" -type f -name android.jar -print -quit | sed 's#/android.jar$##')
    test -n "$SRC"; cp -a "$SRC"/. "$DEST"/; rm -rf "$TMP" ;;
  android-build-tools)
    DEST="$ROOT/android/build-tools/$VERSION"; TMP="$ROOT/android/build-tools/.extract-$VERSION"
    mkdir -p "$DEST" "$TMP"; unzip -q -o "$ARCHIVE" -d "$TMP"
    SRC=$(find "$TMP" -type f \( -name aapt -o -name aapt2 \) -print -quit | xargs -r dirname)
    test -n "$SRC"; cp -a "$SRC"/. "$DEST"/; rm -rf "$TMP" ;;
  *) echo "Unsupported tool: $TOOL" >&2; exit 2 ;;
esac
cat > "$HOME/.config/vesper-tools/env.sh" <<'ENV'
export VESPER_TOOLS="$HOME/.local/vesper-tools"
if [ -d "$VESPER_TOOLS/jdk/current" ]; then
  export JAVA_HOME="$VESPER_TOOLS/jdk/current"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
export ANDROID_HOME="$VESPER_TOOLS/android"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$VESPER_TOOLS/gradle/current/bin:$VESPER_TOOLS/node/current/bin:$VESPER_TOOLS/android/platform-tools:$VESPER_TOOLS/android/cmdline-tools/latest/bin:$PATH"
ENV
if ! grep -q 'vesper-tools/env.sh' "$HOME/.bashrc" 2>/dev/null; then printf '\n[ -f "$HOME/.config/vesper-tools/env.sh" ] && . "$HOME/.config/vesper-tools/env.sh"\n' >> "$HOME/.bashrc"; fi
echo "Installed $TOOL $VERSION. Reopen shell or source ~/.config/vesper-tools/env.sh"
