#!/usr/bin/env python3
"""One-shot rebrand of the fork to AaryanTube (package com.aaryaninvincible.aaryantube)."""
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD_PKG = "io.github.shadesofdeath.shadetube"
NEW_PKG = "com.aaryaninvincible.aaryantube"
OLD_PKG_PATH = OLD_PKG.replace(".", "/")
NEW_PKG_PATH = NEW_PKG.replace(".", "/")

# Substrings that must keep the upstream spelling (URLs, app ids, Windows exe names).
PROTECT = [
    "shadesofdeath/ShadeTube",
    "io.github.shadesofdeath.ShadeTube",
    "ShadeTube.exe",
    "ShadeTubeSetup",
]

def rebrand_text(text: str) -> str:
    saved = {}
    for i, p in enumerate(PROTECT):
        token = f"\x00PROTECT{i}\x00"
        if p in text:
            saved[token] = p
            text = text.replace(p, token)
    text = text.replace("ShadeTube", "AaryanTube")
    text = text.replace("shadetube://", "aaryantube://")
    # URL scheme inside string literals / comments: "shadetube:" (not env vars, not file names).
    text = text.replace('"shadetube:"', '"aaryantube:"')
    for token, p in saved.items():
        text = text.replace(token, p)
    return text

def process(path: Path, transform) -> bool:
    data = path.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    new = transform(text)
    if new != text:
        path.write_bytes(new.encode("utf-8"))
        return True
    return False

changed = []

# 1) C++ / Java / headers / mm under src (except Windows-only setup + updater + manifest + build files)
for path in sorted((ROOT / "src").rglob("*")):
    if not path.is_file():
        continue
    rel = path.relative_to(ROOT).as_posix()
    if rel.startswith("src/setup/"):
        continue
    if path.name in ("Updater.cpp", "Updater.h", "ShadeTube.manifest", "CMakeLists.txt") or path.suffix not in (".cpp", ".h", ".mm"):
        continue
    if process(path, rebrand_text):
        changed.append(rel)

# 2) i18n tables (keys AND values so tr() lookups keep matching the C++ literals)
for path in sorted((ROOT / "assets" / "i18n").glob("*.json")):
    if process(path, rebrand_text):
        changed.append(path.relative_to(ROOT).as_posix())

# 3) theme / token JSON + remote web page (brand strings only)
for sub in ("assets/themes", "assets/tokens", "assets/remote"):
    for path in sorted((ROOT / sub).rglob("*")):
        if path.is_file() and path.suffix in (".json", ".html", ".js", ".css"):
            if process(path, rebrand_text):
                changed.append(path.relative_to(ROOT).as_posix())

# 4) JNI symbols + FindClass path for the renamed Java package
for rel in ("src/app/main_android.cpp", "src/app/LoginWindow_android.cpp", "src/app/Smtc_android.cpp", "src/app/AudioFocus_android.cpp"):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    n = t.replace("Java_io_github_shadesofdeath_shadetube_MainActivity_", "Java_com_aaryaninvincible_aaryantube_MainActivity_")
    n = n.replace("io/github/shadesofdeath/shadetube/AudioRoute", "com/aaryaninvincible/aaryantube/AudioRoute")
    if n != t:
        p.write_text(n, encoding="utf-8")
        changed.append(rel + " (JNI)")

# 5) Java package move
old_dir = ROOT / "android/app/src/main/java" / OLD_PKG_PATH
new_dir = ROOT / "android/app/src/main/java" / NEW_PKG_PATH
if old_dir.is_dir():
    new_dir.mkdir(parents=True, exist_ok=True)
    for f in old_dir.glob("*.java"):
        t = f.read_text(encoding="utf-8").replace(f"package {OLD_PKG};", f"package {NEW_PKG};")
        (new_dir / f.name).write_text(t, encoding="utf-8")
        f.unlink()
        changed.append(f"java -> {NEW_PKG}.{f.stem}")
    # remove now-empty parents
    d = old_dir
    while d != ROOT / "android/app/src/main/java":
        try:
            d.rmdir()
        except OSError:
            break
        d = d.parent

# 6) AndroidManifest: package, label, scheme, comments
manifest = ROOT / "android/app/src/main/AndroidManifest.xml"
t = manifest.read_text(encoding="utf-8")
t = t.replace(f'package="{OLD_PKG}"', f'package="{NEW_PKG}"')
t = t.replace('android:label="ShadeTube"', 'android:label="AaryanTube"')
t = t.replace('android:scheme="shadetube"', 'android:scheme="aaryantube"')
manifest.write_text(t, encoding="utf-8")
changed.append("AndroidManifest.xml")

# 7) Instance app id
inst = ROOT / "src/app/Instance.h"
t = inst.read_text(encoding="utf-8")
t = t.replace('kDefaultAppId = "io.github.shadesofdeath.ShadeTube"', f'kDefaultAppId = "{NEW_PKG}"')
inst.write_text(t, encoding="utf-8")

# 8) macOS menu / tray strings, Windows-only strings that still say ShadeTube: skip (desktop builds out of scope).

# 9) Settings defaults: all playback APIs enabled (YouTube + Piped/Invidious backup + SoundCloud), no upstream updater
settings = ROOT / "src/core/Settings.h"
t = settings.read_text(encoding="utf-8")
assert 'std::string altSource = "off";' in t
t = t.replace('std::string altSource = "off";', 'std::string altSource = "piped";')
assert "bool updateCheck = true;" in t
t = t.replace("bool updateCheck = true;", "bool updateCheck = false;")
settings.write_text(t, encoding="utf-8")
changed.append("Settings.h (defaults)")

# 10) Version 1.0.0 in top-level CMakeLists
cm = ROOT / "CMakeLists.txt"
t = cm.read_text(encoding="utf-8")
t2 = t.replace("project(ShadeTube VERSION 0.18.0 LANGUAGES CXX C)", "project(ShadeTube VERSION 1.0.0 LANGUAGES CXX C)")
assert t2 != t
cm.write_text(t2, encoding="utf-8")
changed.append("CMakeLists.txt (1.0.0)")

# 11) Android build script: new icon location + new APK name
bs = ROOT / "tools/build-android.sh"
t = bs.read_text(encoding="utf-8")
old_icons = '''    cp "$ROOT/packaging/linux/icons/hicolor/256x256/apps/io.github.shadesofdeath.ShadeTube.png" \\
        "$stage/res/mipmap-xxxhdpi/ic_launcher.png"
    cp "$ROOT/packaging/linux/icons/hicolor/128x128/apps/io.github.shadesofdeath.ShadeTube.png" \\
        "$stage/res/mipmap-xxhdpi/ic_launcher.png"
'''
new_icons = '''    cp "$ROOT/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png" \\
        "$stage/res/mipmap-xxxhdpi/ic_launcher.png"
    cp "$ROOT/android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png" \\
        "$stage/res/mipmap-xxhdpi/ic_launcher.png"
'''
assert old_icons in t
t = t.replace(old_icons, new_icons)
t = t.replace('name="$OUT/ShadeTube-${CONFIG,,}.apk"', 'name="$OUT/AaryanTube-${CONFIG,,}.apk"')
bs.write_text(t, encoding="utf-8", newline="")
changed.append("tools/build-android.sh")

# 12) Workflow: new artifact / file names
wf = ROOT / ".github/workflows/android.yml"
t = wf.read_text(encoding="utf-8")
t = t.replace('mv build/android/ShadeTube-release.apk "dist/ShadeTube-$version-android.apk"',
              'mv build/android/AaryanTube-release.apk "dist/AaryanTube-$version-android.apk"')
t = t.replace('(cd dist && sha256sum "ShadeTube-$version-android.apk" > "ShadeTube-$version-android.apk.sha256")',
              '(cd dist && sha256sum "AaryanTube-$version-android.apk" > "AaryanTube-$version-android.apk.sha256")')
t = t.replace("name: shadetube-android", "name: aaryantube-android")
wf.write_text(t, encoding="utf-8", newline="")
changed.append(".github/workflows/android.yml")

print(f"changed {len(changed)} items")
for c in changed:
    if not c.endswith(")") and not c.startswith("java") and not c.endswith(".json"):
        print(" ", c)
