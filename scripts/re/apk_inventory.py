#!/usr/bin/env python3
"""Build a feature inventory from a decompiled APK (jadx output + aapt2 dumps).

Usage: python3 -I apk_inventory.py <jadx_out_dir> <report_dir> [--app-prefix com.flare]

Produces in <report_dir>:
  report.md        human-readable inventory (components, libraries, assets, shaders,
                   UI strings, feature-keyword hits, billing/analytics identifiers)
  inventory.json   the same data, machine-readable
  strings.txt      every UI string from res/values*/strings.xml (default locale)

The report holds facts *about* the app (names, counts, identifiers), not its source:
it is meant for a feature comparison, not for copying code or assets.
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

KNOWN_LIBS = {
    "androidx.camera": "CameraX",
    "androidx.compose": "Jetpack Compose",
    "androidx.media3": "Media3 / ExoPlayer",
    "androidx.room": "Room DB",
    "androidx.datastore": "DataStore",
    "androidx.work": "WorkManager",
    "androidx.navigation": "Navigation",
    "androidx.exifinterface": "ExifInterface",
    "androidx.profileinstaller": "Baseline profiles",
    "com.android.billingclient": "Google Play Billing",
    "com.revenuecat": "RevenueCat (subscriptions)",
    "com.adapty": "Adapty (paywalls)",
    "com.qonversion": "Qonversion",
    "com.superwall": "Superwall (paywalls)",
    "com.google.firebase.analytics": "Firebase Analytics",
    "com.google.firebase.crashlytics": "Firebase Crashlytics",
    "com.google.firebase.remoteconfig": "Firebase Remote Config",
    "com.google.firebase.messaging": "Firebase Cloud Messaging",
    "com.google.firebase.firestore": "Cloud Firestore",
    "com.google.firebase.auth": "Firebase Auth",
    "com.google.firebase.storage": "Firebase Storage",
    "com.google.android.gms.ads": "Google Mobile Ads (AdMob)",
    "com.google.android.play.core.review": "Play In-App Review",
    "com.google.android.play.core.appupdate": "Play In-App Update",
    "com.google.android.play.core.review.testing": "Play In-App Review (testing)",
    "com.google.mlkit": "ML Kit",
    "org.tensorflow": "TensorFlow Lite",
    "com.google.android.gms.tflite": "TFLite (Play services)",
    "jp.co.cyberagent.android.gpuimage": "GPUImage",
    "org.opencv": "OpenCV",
    "com.arthenica": "FFmpegKit",
    "com.otaliastudios": "CameraView / Transcoder",
    "io.sentry": "Sentry",
    "com.mixpanel": "Mixpanel",
    "com.amplitude": "Amplitude",
    "com.posthog": "PostHog",
    "com.appsflyer": "AppsFlyer",
    "com.adjust": "Adjust",
    "com.facebook": "Facebook SDK",
    "com.onesignal": "OneSignal",
    "com.bumptech.glide": "Glide",
    "coil": "Coil",
    "coil3": "Coil 3",
    "com.squareup.okhttp3": "OkHttp",
    "okhttp3": "OkHttp",
    "retrofit2": "Retrofit",
    "io.ktor": "Ktor",
    "dagger.hilt": "Hilt",
    "org.koin": "Koin",
    "kotlinx.serialization": "kotlinx.serialization",
    "com.google.gson": "Gson",
    "com.squareup.moshi": "Moshi",
    "com.airbnb.lottie": "Lottie",
    "io.github.sceneview": "SceneView",
    "com.yalantis.ucrop": "uCrop",
    "com.canhub.cropper": "Android Image Cropper",
    "timber.log": "Timber",
}

FEATURE_KEYWORDS = {
    "film_sim": r"\bfilm(?:stock|sim\w*)?\b|\b(?:portra|superia|velvia|ektar|astia|acros|hp5|cinestill|provia|eterna|ektachrome|kodachrome|tri-?x|gold ?200|ultramax|fp-?100c|delta ?3200)\b|classic ?chrome",
    "lut": r"\blut\b|\.cube\b|lut3d|lookup",
    "grain": r"grain",
    "halation": r"halation|bloom|glow",
    "vignette": r"vignett",
    "light_leak": r"light ?leak",
    "dust_scratch": r"\bdust\b|scratch",
    "date_stamp": r"date ?stamp|datestamp|date_?overlay|print ?date",
    "frame_border": r"\bframe\b|border|polaroid|sprocket",
    "recipe": r"recipe|preset",
    "tone_curve": r"dynamic ?range|\bdr(100|200|400)\b|highlight|shadow|tone ?curve",
    "white_balance": r"white ?balance|\bwb\b|kelvin|temperature|tint",
    "split_tone": r"split ?ton|mood",
    "color_chrome": r"color ?chrome|chrome ?fx",
    "saturation": r"saturation",
    "clarity_sharpness": r"clarity|sharpness|sharpen",
    "exposure": r"exposure|\bev\b",
    "iso_shutter": r"\biso\b|shutter ?speed|sensor_exposure_time",
    "focus": r"focus|af_|tap.?to.?focus",
    "zoom_lens": r"\bzoom\b|\blens\b|ultra.?wide|telephoto|focal",
    "flash": r"flash|torch",
    "timer": r"self.?timer|countdown|\btimer\b",
    "grid_level": r"\bgrid\b|level|horizon|gyro",
    "aspect_ratio": r"aspect|4:3|16:9|1:1|3:2|xpan|65:24",
    "raw_dng": r"\braw\b|\bdng\b",
    "heic_jpeg": r"heic|heif|jpeg|quality",
    "video": r"video|record|mediacodec|mediarecorder|fps",
    "gallery_import": r"gallery|import|photopicker|pick ?visual|mediastore",
    "share_export": r"share|export|save ?to",
    "location_exif": r"location|gps|exif",
    "watermark": r"watermark",
    "volume_key": r"volume ?key|keycode_volume",
    "haptics_sound": r"haptic|vibrat|shutter ?sound|soundpool|mediaactionsound",
    "paywall_pro": r"paywall|premium|\bpro\b|lifetime|subscri|trial|purchase|unlock",
    "onboarding": r"onboard|tutorial|walkthrough|welcome",
    "rating_review": r"rate ?us|\breview(?:manager|info)?\b|in.?app.?review|\brating\b",
    "widget_tile_shortcut": r"appwidget|tileservice|shortcut",
    "share_recipe": r"share ?recipe|import ?recipe|deep ?link|\bqr ?code\b|recipe ?code",
}

SHADER_MARKERS = re.compile(r"gl_FragColor|#version 300 es|precision (?:medium|high|low)p float|uniform sampler2D|samplerExternalOES")
URL_RE = re.compile(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]{6,}")
LOG_EVENT_RE = re.compile(r"(?:logEvent|track|capture|logCustom)\(\s*\"([A-Za-z0-9_ .:-]{3,60})\"")
SKU_RE = re.compile(r"\"((?:[a-z0-9_]+[._])+(?:pro|premium|lifetime|monthly|yearly|annual|weekly|sub|subscription|unlock)[a-z0-9_.]*)\"", re.I)
SECRETISH = re.compile(r"(AIza[0-9A-Za-z_-]{20,}|goog_[A-Za-z0-9]{10,}|sk_[A-Za-z0-9]{10,}|appl_[A-Za-z0-9]{10,})")


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    jadx_out = Path(sys.argv[1])
    report_dir = Path(sys.argv[2])
    app_prefix = None
    if "--app-prefix" in sys.argv:
        app_prefix = sys.argv[sys.argv.index("--app-prefix") + 1]
    report_dir.mkdir(parents=True, exist_ok=True)
    src = jadx_out / "sources"
    res = jadx_out / "resources"
    inv = {}

    # ---- manifest
    manifest = res / "AndroidManifest.xml"
    comp = defaultdict(list)
    perms, features, meta = [], [], []
    pkg = None
    if manifest.exists():
        ns = "{http://schemas.android.com/apk/res/android}"
        root = ET.parse(manifest).getroot()
        pkg = root.get("package")
        for el in root.iter():
            name = el.get(ns + "name")
            if el.tag == "uses-permission":
                perms.append(name)
            elif el.tag == "uses-feature":
                features.append(f"{name} required={el.get(ns + 'required', 'true')}")
            elif el.tag in ("activity", "activity-alias", "service", "receiver", "provider"):
                filters = []
                for f in el.findall("intent-filter"):
                    acts = [a.get(ns + "name") for a in f.findall("action")]
                    data = [f"{d.get(ns + 'scheme') or ''}://{d.get(ns + 'host') or ''}{d.get(ns + 'pathPrefix') or ''}"
                            for d in f.findall("data") if d.get(ns + "scheme")]
                    filters.append({"actions": acts, "data": data})
                comp[el.tag].append({"name": name, "exported": el.get(ns + "exported"),
                                     "orientation": el.get(ns + "screenOrientation"), "filters": filters})
            elif el.tag == "meta-data":
                v = el.get(ns + "value") or el.get(ns + "resource") or ""
                meta.append(f"{name} = {SECRETISH.sub('<redacted>', v)}")
    inv.update(package=pkg, permissions=perms, features=features, components=comp, meta_data=meta)
    if not app_prefix and pkg:
        app_prefix = ".".join(pkg.split(".")[:2])

    # ---- classes / libraries
    java_files = list(src.rglob("*.java")) if src.exists() else []
    pkgs = Counter()
    for f in java_files:
        rel = f.relative_to(src).parent.as_posix().replace("/", ".")
        pkgs[rel] += 1
    libs = {}
    for prefix, label in KNOWN_LIBS.items():
        n = sum(c for p, c in pkgs.items() if p == prefix or p.startswith(prefix + "."))
        if n:
            libs[label] = n
    app_files = [f for f in java_files
                 if app_prefix and f.relative_to(src).as_posix().replace("/", ".").startswith(app_prefix)]
    inv["libraries"] = libs
    inv["top_packages"] = pkgs.most_common(60)
    inv["app_classes"] = sorted(f.relative_to(src).as_posix()[:-5].replace("/", ".") for f in app_files)

    # ---- keyword hits, shaders, urls, events, skus within the app's own code
    hits = {k: Counter() for k in FEATURE_KEYWORDS}
    shaders, urls, events, skus, uniforms = [], Counter(), Counter(), Counter(), Counter()
    compiled = {k: re.compile(v, re.I) for k, v in FEATURE_KEYWORDS.items()}
    for f in app_files:
        t = read(f)
        cls = f.relative_to(src).as_posix()[:-5].replace("/", ".")
        for k, rx in compiled.items():
            n = len(rx.findall(t))
            if n:
                hits[k][cls] += n
        if SHADER_MARKERS.search(t):
            shaders.append(cls)
            uniforms.update(re.findall(r"uniform\s+\w+\s+(\w+)", t))
        urls.update(SECRETISH.sub("<redacted>", u) for u in URL_RE.findall(t))
        events.update(LOG_EVENT_RE.findall(t))
        skus.update(SKU_RE.findall(t))
    inv["feature_hits"] = {k: v.most_common(12) for k, v in hits.items() if v}
    inv["shader_classes"] = shaders
    inv["shader_uniforms"] = uniforms.most_common(80)
    inv["urls"] = sorted(u for u in urls if "schemas.android.com" not in u)[:200]
    inv["analytics_events"] = events.most_common(200)
    inv["product_ids"] = skus.most_common(50)

    # ---- assets & native libs
    assets, natives = [], defaultdict(list)
    ext_count = Counter()
    if res.exists():
        for p in res.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(res).as_posix()
            if rel.startswith("assets/"):
                assets.append((rel, p.stat().st_size))
                ext_count[p.suffix.lower() or "(none)"] += 1
            elif rel.startswith("lib/"):
                parts = rel.split("/")
                natives[parts[1]].append((parts[-1], p.stat().st_size))
    inv["assets"] = assets
    inv["asset_ext_counts"] = ext_count.most_common()
    inv["native_libs"] = natives

    # raw resources (LUT pngs / cube files often live in res/raw or res/drawable-nodpi)
    raw = []
    for sub in ("res/raw", "res/drawable-nodpi", "res/font"):
        d = res / sub
        if d.exists():
            raw += [(p.relative_to(res).as_posix(), p.stat().st_size) for p in d.iterdir() if p.is_file()]
    inv["raw_resources"] = raw

    # ---- strings
    strings = {}
    sx = res / "res" / "values" / "strings.xml"
    if sx.exists():
        for s in ET.parse(sx).getroot().findall("string"):
            strings[s.get("name")] = "".join(s.itertext())
    locales = sorted(p.name for p in (res / "res").glob("values-*") if (p / "strings.xml").exists()) if (res / "res").exists() else []
    inv["locales"] = locales
    lib_prefixes = ("abc_", "m3_", "mtrl_", "material_", "androidx_", "common_google", "fcm_", "gcm_",
                    "call_notification", "exo_", "status_bar", "search_menu", "bottomsheet", "character_counter",
                    "clear_text", "error_icon", "exposed_dropdown", "hide_bottom", "icon_content", "item_view",
                    "password_toggle", "path_password", "default_", "dropdown_", "close_", "navigation_menu",
                    "range_", "tooltip_", "fab_", "chip_", "side_sheet", "searchbar", "searchview", "appbar_")
    app_strings = {k: v for k, v in strings.items() if not k.startswith(lib_prefixes)}
    inv["ui_strings_count"] = len(app_strings)
    (report_dir / "strings.txt").write_text("\n".join(f"{k}\t{v}" for k, v in sorted(app_strings.items())), encoding="utf-8")

    (report_dir / "inventory.json").write_text(json.dumps(inv, indent=1, default=list), encoding="utf-8")

    # ---- markdown
    L = [f"# APK inventory: {pkg}", ""]
    L += ["## Permissions", *[f"- {p}" for p in perms], "", "## Hardware features", *[f"- {p}" for p in features], ""]
    L += ["## Components"]
    for kind, items in comp.items():
        L.append(f"### {kind} ({len(items)})")
        for c in items:
            fl = "; ".join(",".join(x["actions"]) + (" " + ",".join(x["data"]) if x["data"] else "") for x in c["filters"])
            L.append(f"- `{c['name']}` exported={c['exported']} orientation={c['orientation']} {fl}")
    L += ["", "## Libraries detected (class count)", *[f"- {k}: {v}" for k, v in sorted(libs.items(), key=lambda x: -x[1])]]
    L += ["", f"## App classes under `{app_prefix}` ({len(app_files)})", *[f"- {c}" for c in inv['app_classes'][:400]]]
    L += ["", "## Feature keyword hits (top classes)"]
    for k, v in inv["feature_hits"].items():
        L.append(f"- **{k}**: " + ", ".join(f"{c.split('.')[-1]}({n})" for c, n in v[:8]))
    L += ["", "## Shader-bearing classes", *[f"- {s}" for s in shaders], "", "## Shader uniforms",
          ", ".join(f"{u}({n})" for u, n in inv["shader_uniforms"])]
    L += ["", "## Assets by extension", *[f"- {e}: {n}" for e, n in ext_count.most_common()]]
    L += ["", "## Assets", *[f"- {a} ({s} B)" for a, s in assets[:500]]]
    L += ["", "## Raw resources", *[f"- {a} ({s} B)" for a, s in raw[:300]]]
    L += ["", "## Native libs", *[f"- {abi}: " + ", ".join(n for n, _ in v) for abi, v in natives.items()]]
    L += ["", "## Product / SKU-like identifiers", *[f"- {s} ({n})" for s, n in inv["product_ids"]]]
    L += ["", "## Analytics events", *[f"- {s} ({n})" for s, n in inv["analytics_events"]]]
    L += ["", "## URLs", *[f"- {u}" for u in inv["urls"]]]
    L += ["", "## Meta-data", *[f"- {m}" for m in meta]]
    L += ["", f"## Locales ({len(locales)})", ", ".join(locales), "", f"UI strings: {len(app_strings)} (see strings.txt)"]
    (report_dir / "report.md").write_text("\n".join(L), encoding="utf-8")
    print(f"report: {report_dir / 'report.md'}  app classes: {len(app_files)}  libs: {len(libs)}")


if __name__ == "__main__":
    main()
