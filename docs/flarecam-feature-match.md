# FlareCam (com.flare.filmcam): teardown, audit and feature-match list

Reference app: **FlareCam – Film Simulations** (`com.flare.filmcam`), Google Play, Photography.
Our app: **GrainCam** (working title, this repo), an original film-simulation camera.

> **Status: phase 1 of 2 done.**
> Phase 1 (this document) comes from the public Play listing, its four store screenshots,
> its "What's new" text and its public reviews, all read on 2026-12-09.
> Phase 2 (APK decompile) is **blocked: the APK could not be obtained in the cloud session**
> (see [How to unblock phase 2](#how-to-unblock-phase-2)). Every row below marked
> `inferred` or `verify in APK` gets confirmed or corrected once the APK is analysed
> with `scripts/re/analyze_apk.sh`.
>
> Ground rule: we match *features and UX patterns*, not code, assets, LUT files,
> names or artwork. Nothing decompiled is committed to this repo.

Evidence legend: **L** = Play listing text, **S1–S4** = store screenshots, **R** = user reviews,
**N** = "What's new", **APK** = needs the decompile to confirm.

---

## 1. Reference app profile

| Item | Value | Source |
|---|---|---|
| Package | `com.flare.filmcam` | L |
| Last update | 2026-12-07 | L |
| Installs | 10K+ | L |
| Rating | 4.7★, ~170 reviews | L |
| Content rating | Everyone | L |
| Monetisation | Free download + in-app purchases; reviewers mention a **one-time "lifetime pro"** | L, R |
| Latest release notes | "Support for video (in beta currently) and some payment related bug fixes" | N |
| Data safety | **Shares** with third parties: App activity, App info & performance, Device or other IDs. **Collects**: "No data collected". Encrypted in transit. **Data can't be deleted.** | L |
| UI orientation | Landscape-first camera UI (all four screenshots are landscape) | S1–S4 |
| Positioning | "Minimalist analog camera", "straight-out-of-camera", "true-to-film colours, organic grain, natural halation over fake overlays", built "by a photographer for photographers", "in active development" | L |

The data-safety profile (sharing app activity, performance and device IDs) suggests an
analytics or crash SDK plus a billing or subscription SDK. Which ones is `verify in APK`
(the pipeline's "Libraries detected" section answers it).

---

## 2. Screen-by-screen UI teardown

### 2.1 Camera / viewfinder (S4)
- Full-bleed live preview with the film look applied live (reviews confirm WYSIWYG on a Galaxy S25).
- **Rule-of-thirds grid** overlay.
- **Film name pill**, top centre: e.g. "Fujifilm Superia 400".
- **Quick-adjust button** (sliders icon), top-right, round, translucent: opens Film Settings (2.3).
- **Settings button** (gear), bottom-right, round, translucent.
- **Vertical EV slider** at the left edge: value readout "+0.0" above a teal thumb on a vertical track.
- **Right control rail** (solid black):
  - **FILM** button: yellow film-canister icon plus label. Opens Load Film (2.2).
  - **Shutter**: large orange-red disc inside a white ring.
  - **Last-shot thumbnail**: opens the gallery or viewer.

### 2.2 "Load Film" picker (S1)
- Header: back arrow + "Load Film".
- Film stocks are **grouped into labelled sections**, laid out as horizontal rows of tiles:
  - (section above, label scrolled off): **Velvia**, **Ektar**
  - **ICONIC VINTAGE**: **Chrome**, **Superia**, **Portra**, **Astia**, plus at least one more (cut off, yellow accent)
  - **B&W / SPECIAL**: **HP5**, **Acros**, **Bleach** (bleach-bypass)
- Each tile shows a canister icon, a short name, and a **coloured accent underline unique to that stock**. The selected tile gets an amber outline.
- **Right-hand detail panel** for the focused stock:
  - Short name in large amber type, plus the full stock name ("Kodak Portra 400")
  - **CHARACTER**: a sentence describing the stock
  - **STYLE**: tags ("Warm, Natural")
  - **BEST FOR**: use cases ("Portraits, Travel")
  - **APPLY** button (amber, full width)
- Reviews mention stock codes **P400, V100F, EKT100**. These look like in-app short IDs or recipe names (`verify in APK`).

### 2.3 "Film Settings" recipe editor (S2, S3)
A translucent dark panel over the viewfinder. Header: "← Film Settings", a **stock switcher**
(‹ KODAK PORTRA 400 ›) and **SAVE**. Three tabs: **TONE · COLOR · FINISHING**.

**TONE tab (S3)**
| Control | Widget | Range seen | Default seen |
|---|---|---|---|
| Dynamic Range | 3-way segmented | DR100 / DR200 / DR400 | DR200 |
| Highlight Tone | Discrete stepper strip | −3 … +3 (visible) | 0 |
| Shadow Tone | Discrete stepper strip | −4 … +2 (visible, scrolls) | −1 |
| Highlight Roll | Continuous slider | 0–100 % | 70 % |

**COLOR tab (S2)**
| Control | Widget | Range seen | Default seen |
|---|---|---|---|
| White Balance shift | 2-D pad, axes **B↔A** and **G↔M**, draggable dot | grid ±~5 | "A+3, R+4" |
| Mood (Split Toning) | Horizontal chips with gradient swatches | …, **Retro**, **Neon**, **Slide**, … | Neon |
| Saturation | Discrete stepper | −4 … +2 (visible) | −1 |
| Color Chrome | Option row | Off / … | Off |

**FINISHING tab**: not shown in the store assets. Based on the listing ("organic grain",
"natural halation", "classic film frames") and on genre conventions, it is likely to hold
**grain (amount and size), halation or bloom, vignette, sharpness or clarity, frames**.
All of these are `inferred, verify in APK`.

The parameter naming (DR100/200/400, Highlight/Shadow Tone, Color Chrome, WB shift) mirrors
the "film recipe" vocabulary photographers share for in-camera JPEG settings. That is the
audience FlareCam targets (see review 3).

### 2.4 Settings, gallery, paywall and onboarding
Not shown in store assets. Expected, `verify in APK`: settings screen (grid, save location,
quality, shutter sound, location/EXIF), photo viewer, paywall ("lifetime pro"), video mode (beta).

---

## 3. Feature-match list

Priority: **P0** = MVP parity, **P1** = parity soon after, **P2** = differentiator or later.
GrainCam status is "—" (not started) everywhere: this repo has no app code yet.

### 3.1 Capture
| # | Feature | FlareCam | Evidence | GrainCam priority | Notes for our build |
|---|---|---|---|---|---|
| C1 | Live film-look preview (WYSIWYG) | Yes | L, R | P0 | CameraX Preview → `SurfaceTexture` → GLES shader chain |
| C2 | Capture with the same look applied | Yes, but one review reports no effect on a Pixel Pro | R | P0 | **Keep preview and capture paths on the same shader graph** (render the full-res still through the same GL pipeline) and add a parity test. This is their bug to beat. |
| C3 | Exposure compensation (EV) | Yes, vertical slider, 0.0 readout | L, S4 | P0 | `CameraControl.setExposureCompensationIndex` |
| C4 | Lens selection (wide / ultra-wide / tele) | Yes | L | P1 | Enumerate via Camera2 physical cameras / CameraX `CameraSelector` + zoom ratios |
| C5 | Grid overlay | Yes (thirds) | S4 | P0 | Compose Canvas overlay |
| C6 | Shutter button + last-shot thumbnail | Yes | S4 | P0 | |
| C7 | Front camera | Likely | APK | P0 | |
| C8 | Flash / torch | Unknown | APK | P1 | |
| C9 | Self-timer | Unknown | APK | P1 | |
| C10 | Tap to focus / exposure point | Unknown | APK | P0 | |
| C11 | Volume-key shutter | Unknown | APK | P1 | |
| C12 | Video recording | **Beta** (latest release) | N | P2 | Readme already lists video (beta). MediaCodec encoder surface fed by the same GL chain. |
| C13 | Resolution / aspect ratio options | Unknown | APK | P1 | Also consider panoramic XPan-style 65:24 as a differentiator |
| C14 | RAW / DNG | Unknown (unlikely) | APK | P2 | |

### 3.2 Film simulations
| # | Feature | FlareCam | Evidence | Priority | Notes |
|---|---|---|---|---|---|
| F1 | Film stock library, grouped by category | Yes: ≥10 stocks in ≥3 groups (Velvia, Ektar · Chrome, Superia, Portra, Astia, + · HP5, Acros, Bleach) | S1 | P0 | Ship **our own originally named looks** (e.g. "Warm Portrait 400", "Vivid Slide 50"). Brand names are trademarks: FlareCam's own listing carries a disclaimer for exactly this. |
| F2 | Per-stock info card (character / style / best for) | Yes | S1 | P0 | Cheap, high-delight. Put it in our film JSON metadata. |
| F3 | Colour accent per stock | Yes | S1 | P1 | |
| F4 | B&W stocks | Yes (HP5, Acros) | S1 | P0 | |
| F5 | Bleach-bypass "special" look | Yes | S1 | P1 | |
| F6 | Halation | Yes ("natural halation") | L | P0 | Threshold highlights → blur → red-orange tint → screen blend |
| F7 | Organic grain | Yes | L | P0 | Luma-dependent, size-variable procedural noise in shader. No tiled textures. |
| F8 | Film frames / borders | Yes ("classic film frames") | L | P1 | Original frame artwork only |
| F9 | Date stamp | Unknown | APK | P1 | In our README scope already |
| F10 | Light leaks / dust | Not advertised ("no gimmicky overlays") | L | P2 | Optional; FlareCam deliberately avoids these |
| F11 | Stock codes like P400 / V100F / EKT100 | Probably | R | P2 | |
| F12 | Number of stocks | ≥10 now, reviewers ask for more | S1, R | P0: 8 good ones | Quality over count |

### 3.3 Recipe editor ("Film Settings")
| # | Feature | FlareCam | Evidence | Priority | Notes |
|---|---|---|---|---|---|
| E1 | Edit live over the viewfinder | Yes | S2, S3 | P0 | Bottom or side sheet over preview, preview stays live |
| E2 | Switch base stock inside the editor (‹ ›) | Yes | S2, S3 | P0 | |
| E3 | Save as custom recipe | Yes | S2, S3, L | P0 | Room / DataStore, JSON schema |
| E4 | Dynamic range DR100/200/400 | Yes | S3 | P0 | Highlight compression curve presets |
| E5 | Highlight tone (discrete) | Yes | S3 | P0 | Tone-curve shoulder |
| E6 | Shadow tone (discrete) | Yes | S3 | P0 | Tone-curve toe |
| E7 | Highlight roll-off (continuous %) | Yes | S3 | P0 | |
| E8 | White-balance shift 2-D pad (B/A, G/M) | Yes | S2 | P0 | Matrix in linear space |
| E9 | Mood / split toning presets (Retro, Neon, Slide, …) | Yes | S2 | P0 | Shadow and highlight tint pairs |
| E10 | Saturation (discrete) | Yes | S2 | P0 | |
| E11 | Color Chrome effect (Off / …) | Yes | S2 | P1 | Saturation-dependent darkening of highly saturated colours |
| E12 | Finishing tab (grain, halation, vignette, sharpness, frames?) | Probably | APK | P0 | |
| E13 | Share or import recipes | Advertised ("create and share") | L | P1 | Shareable text or QR code; **a differentiator if theirs is weak** |
| E14 | Recipe library / management (rename, delete, reorder) | Unknown | APK | P1 | |

### 3.4 App shell, monetisation and other
| # | Feature | FlareCam | Evidence | Priority | Notes |
|---|---|---|---|---|---|
| A1 | Minimal, landscape-first dark UI | Yes | S1–S4 | P0 | Support portrait as well, where they appear landscape-only (`verify in APK`: `screenOrientation`) |
| A2 | Settings screen | Yes (gear) | S4 | P0 | |
| A3 | In-app gallery / viewer | Thumbnail present | S4 | P1 | Or hand off to the system gallery |
| A4 | Free tier + Pro (lifetime one-time purchase) | Yes | L, R | P1 | Play Billing. Reviewers praise the lifetime price, so keep a lifetime option. |
| A5 | Analytics / crash reporting | Yes (data-safety sharing) | L | P1 | Prefer privacy-light. Allow data deletion, which they don't. |
| A6 | Edit existing photos from gallery | Unknown | APK | P2 | Differentiator: apply recipes to imported photos |
| A7 | Onboarding | Unknown | APK | P2 | |
| A8 | Localisation | Unknown | APK | P2 | |
| A9 | Home-screen widget / QS tile / shortcuts | Unknown | APK | P2 | |

---

## 4. Audit notes (from public evidence)

**Strengths to match**
1. Focused, uncluttered capture UI. The recipe editor is reachable in one tap and edits live.
2. The film picker teaches the user: character, style and best-for blurbs.
3. Recipe vocabulary taken from in-camera film-recipe culture, a strong niche hook.
4. Lifetime pricing is well received.

**Weaknesses / openings**
1. **Preview vs capture mismatch on some devices** (Pixel Pro report). Fix it by construction: one GL pipeline for both.
2. Uses film brand names in the UI ("Kodak Portra 400", "Fujifilm Superia 400"), which is a trademark exposure. **GrainCam should use original names.**
3. Data safety: shares device IDs and activity; "data can't be deleted". We can lead on privacy.
4. Video is beta. Users asked for more stocks.
5. Landscape-only screenshots. If the app is landscape-locked, portrait support is an easy win (`verify in APK`).

**To verify in APK (phase 2 checklist)**: SDK list (billing, analytics, crash), image pipeline
(GLES shaders vs LUT images vs RenderScript or Vulkan, and LUT sizes), FINISHING-tab controls,
paywall gating (which stocks and controls are Pro), recipe storage format and share format,
orientation lock, permissions, video encoder path, settings list, onboarding, strings and locales.

---

## 5. How to unblock phase 2

The cloud session could not download the APK:
- **Google Play**: a direct download needs a Google account token. The session's safety policy
  blocked fetching one from a shared anonymous-token service, so this was not attempted further.
- **Mirrors**: APKMirror has no listing for FlareCam, apkcombo returns *410 Gone*,
  APKPure is behind a Cloudflare challenge, and Uptodown has no listing.

Any of these works:
1. **From your phone** (app installed from Play), with USB debugging on:
   ```bash
   adb shell pm path com.flare.filmcam
   ```
   then `adb pull` each listed path (base.apk plus split_config.*.apk) into one folder.
2. Export it with an "APK extractor" style app (exports `.apks` / `.xapk`).
3. Download it yourself from a mirror that has it (`.apk`, `.apks`, `.xapk`, `.apkm` are all accepted).

Get the file into the cloud session, either by attaching it in chat or by pushing it to a
**private** branch. **Don't** commit it to a public repo: redistributing someone else's APK
is not ours to do. Then run:
```bash
scripts/re/analyze_apk.sh /path/to/flarecam.apks /tmp/flarecam-re
scripts/re/run_in_emulator.sh /tmp/flarecam-re/apks com.flare.filmcam /tmp/flarecam-re/screens
```
`report.md` from the first command fills in every `verify in APK` row above.

---

## 6. Cloud Android environment (what this session set up)

| Piece | Where | Notes |
|---|---|---|
| Android SDK (cmdline-tools, platform-tools, build-tools 35, platform 35) | `/opt/android-sdk` | Headless. No Android Studio GUI is needed in the cloud. Gradle builds and `adb` work. |
| Emulator + Android 14 x86_64 Google APIs image (with ARM64 translation) | AVD `flare34` in `/opt/android-avd` | **No KVM in this container**, so it runs in software emulation (`-accel off`): it works, but it is slow (minutes to boot, seconds per tap). Good for screenshots and UI dumps, not for smooth camera testing. |
| jadx 1.5.6 decompiler | `/opt/re-tools/jadx`, `jadx` on PATH | Pulled from Maven Central |
| Scripts | `scripts/cloud/setup_android_env.sh`, `scripts/cloud/start_emulator.sh`, `scripts/re/analyze_apk.sh`, `scripts/re/apk_inventory.py`, `scripts/re/run_in_emulator.sh` | Idempotent re-provisioning in any fresh container |

Pipeline self-test: `analyze_apk.sh` was run end to end on Open Camera (open source, from F-Droid).
It produced manifest components, permissions, a library list, feature-keyword hits and UI strings in ~17 s.

Emulator self-test (2026-12-09):
- The AVD booted headless in software emulation in **~14 min**.
- `run_in_emulator.sh` installed Open Camera, launched it, and captured its splash screen.
- About a minute later the Android **system server crashed** (`activity` / `window` services gone).
  This is consistent with the emulated camera HAL plus a 4-core TCG CPU being overloaded.

**Conclusion: this KVM-less container can install apps, launch them and grab screenshots, but
cannot reliably *run* a camera app.** For real interactive runs of FlareCam or GrainCam, use one of these:
- a physical phone over `adb`
- a KVM-capable VM: any cloud VM with nested virtualisation, then run `scripts/cloud/*.sh` there
- a device farm such as Firebase Test Lab (Robo test gives automatic screenshots of every screen)

Static analysis (jadx) is unaffected and is where the deep feature extraction happens.

Repo hygiene: this repository is currently **public**. Never commit the FlareCam APK, decompiled
sources, or any secrets/keys here. `.gitignore` already blocks `*.apk/*.apks/*.xapk/*.apkm`.
