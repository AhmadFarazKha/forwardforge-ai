# ForwardForge AI on Android 📱 — install, run, update

Created by **Ahmad Faraz Khan**. Free forever, $0, no store fee, works
offline. Version **1.1.0** (see `VERSION`).

اردو خلاصہ: یہ فائل آپ کے Android موبائل پر پورا ایجنٹ چلاتی ہے — منصوبہ،
ماہر ایجنٹ، کمپیوٹر وژن جانچ، آواز اردو/انگریزی، منظوری کے بغیر اشاعت نہیں۔
اپڈیٹ جب آئے گی تو اطلاع ملے گی اور صرف آپ کی منظوری سے لگے گی۔

## What you got in ForwardForge-AI-Android.zip

| File | What it is |
|---|---|
| `forwardforge-android.sh` | One-file installer / runner / updater (Termux) |
| `app/` | The complete ForwardForge app (runs on the phone itself) |
| `mobile/` | Capacitor project to compile a real APK on a PC (free) |
| `icons/` | App icons 72–512px + maskable |
| `README-ANDROID.md` | This guide (Urdu + English) |
| `VERSION` | Installed version number |

Honest note: a compiled `.apk` is **not** inside, because compiling one
needs the Android SDK/Java on a PC (free Android Studio). Everything
below works today without it; the APK step is at the end.

## Route 1 — Full agent on the phone (Termux, recommended)

1. Install **Termux** from **F-Droid** (free; the Play Store build is old).
2. Copy `ForwardForge-AI-Android.zip` to the phone and unzip it
   (Files app → Extract), or in Termux:
   `termux-setup-storage` then `cd ~/storage/downloads`.
3. In Termux run:
   ```bash
   pkg install unzip
   unzip ForwardForge-AI-Android.zip
   cd ForwardForge-AI-Android
   bash forwardforge-android.sh install
   bash forwardforge-android.sh run
   ```
   First install downloads Python once (free). The app itself is bundled
   in the zip, so it installs even before the GitHub repo is public.
4. Chrome opens `http://127.0.0.1:8765`. Tap the **Install / انسٹال**
   banner (or ⋮ → *Install app*). ForwardForge now sits on your home
   screen like a real app, full-screen, offline shell.
5. Stop anytime with **Ctrl+C** in Termux. Start again with
   `bash forwardforge-android.sh run`.

اردو: Termux لگائیں، زپ کھولیں، اوپر والی دو کمانڈیں چلائیں، Chrome میں
Install دبائیں — ایجنٹ موبائل پر تیار ہے۔

## Route 2 — Installable app only (PWA, 1 minute)

If ForwardForge already runs on your PC (`python start.py`), open its
address in phone Chrome (same Wi-Fi) and tap **Install app**. Same icon,
same full-screen app; agent runs on the PC, data stays yours.

## Updates — how they reach your phone 🔄

- **In the app:** when a new version is served, a green banner appears:
  **“Update available / نئی اپڈیٹ”**. Tap **Update / اپڈیٹ** to reload
  with it. Nothing ever changes without your tap.
- **Check anytime:** `bash forwardforge-android.sh status`
  (asks GitHub Releases of `AhmadFarazKha/forwardforge-ai`; offline or
  “no release yet” are honest normal answers until the repo is public).
- **Apply:** `bash forwardforge-android.sh update` — shows what is
  available and installs **only after you type `y`**. Your data
  (`.forwardforge/`) is kept. No silent installs, ever.
- **Version check in browser:** open `/api/version` (add `?check=1` to
  ask GitHub). Free mode never phones home on its own.

اردو: نئی اپڈیٹ آئے تو سبز اطلاع آئے گی؛ `update` کمانڈ سے، آپ کے `y`
لکھنے پر ہی لگے گی۔ خود بخود کچھ نہیں بدلے گا۔

### Every surface gets the same update 🔁

Whenever deep-research fine-tuning improves ForwardForge and a new
GitHub Release is published, the update reaches **every** place it runs
— one version manifest (`update-manifest.json` + `/api/version`),
approval-first everywhere, rollback always kept:

| Surface | How the update arrives | Your approval |
|---|---|---|
| Browser / Chrome / PWA (phone + PC) | Green banner “Update available / نئی اپڈیٹ” (service worker, versioned cache) | Tap **Update** to reload |
| Website (GitHub Pages) | Pages redeploys on release; visitors get the same banner | Tap **Update** |
| Android Termux install | `bash forwardforge-android.sh update` | Type `y` |
| Android APK wrapper | Launcher checks `/api/version`; install newer APK over old (data kept) | You install it |
| Desktop local install | `python -m forwardforge.cli update` | Prompt, or `--yes` |

**Rollback:** before applying, the previous code is backed up next to
the install (`forwardforge-ai-backup-<version>-<time>.zip`, user data in
`.forwardforge/` never touched). Restore anytime:
`python -m forwardforge.cli rollback`, then restart. If an update fails
midway, it rolls back automatically and says so.

## Route 3 — Compile a real APK (PC, free toolchain)

```bash
cd mobile
npm install
npx cap add android
npx cap sync
npx cap open android   # Android Studio → Build → APK
```

The APK wraps the same app (package `com.ahmadfarazkhan.forwardforge`,
version synced from `VERSION`). Share it directly for free, or publish
to free stores first (OPPO — already approved developer — Samsung,
Aptoide/Uptodown). Google Play ($25) / Apple ($99/yr) only from
earnings, per the zero-spend rule. APK users update by installing the
newer APK over the old one; PWA/Termux users update as above.

## Troubleshooting

- **“Python not found”** → in Termux: `pkg install python git unzip curl`
- **Page does not open** → server must be running (`run` command);
  address is exactly `http://127.0.0.1:8765`
- **Update says offline / no release yet** → normal until the GitHub
  repo + first release are public; your installed version keeps working
- **Voice input** → use Chrome; Urdu (ur-PK) + English selectable
