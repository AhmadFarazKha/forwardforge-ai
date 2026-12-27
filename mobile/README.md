# ForwardForge AI on Android & iPhone 📱

Created by **Ahmad Faraz Khan**, Senior Full-Stack AI Engineer (Islamabad).
ForwardForge is not browser-only: Android and iPhone users run it as an
installed app. Three free routes, easiest first.

## Route 1 — Installable PWA (free, 1 minute, both phones) ✅ real now

1. Start ForwardForge on a PC (or phone, Route 3): `python start.py`
2. On the phone, open the server address in **Chrome (Android)** or
   **Safari (iPhone)** — same Wi-Fi, e.g. `http://192.168.1.5:8765`
   (for use outside home, put the free GitHub Pages / any HTTPS host in front).
3. **Android:** tap the **Install / انسٹال** banner (or ⋮ menu → *Install app*).
   **iPhone:** tap **Share → Add to Home Screen**.
4. ForwardForge now lives on the home screen with its own icon, opens
   full-screen, and the app shell works offline (service worker cache).
   Live agent runs talk to your local server — your data stays yours.

No app store, no fee, no account needed. Guest mode works immediately;
email-OTP login is saved on the phone for 30 days.

## Route 2 — Android APK via Capacitor (free toolchain)

Wrapper config is ready in this folder (`capacitor.config.json`,
`package.json`, `www/` launcher that remembers your server address).

```bash
cd mobile
npm install
npx cap add android
npx cap sync
npx cap open android   # Android Studio → Run, or Build → APK/AAB
```

Honest note: building the APK needs **Android Studio / Android SDK on a PC**
(free download) — it cannot be compiled on the phone itself. The resulting
APK can be shared directly (free) or published to Google Play later
(one-time $25 developer fee — only from earnings, per Ahmad's zero-spend rule;
free stores first).

## Route 3 — Phone-only, no PC (Termux on Android)

```bash
# Install Termux (F-Droid version), then:
pkg install python git
git clone <forwardforge repo> && cd forwardforge-ai
python start.py
# Open http://127.0.0.1:8765 in Chrome, then Install app (Route 1)
```

The whole agent team then runs **on the phone itself**, free and offline.

## iPhone roadmap (honest)

- **Now, free:** PWA Add-to-Home-Screen (Route 1) — full-screen app, icon,
  offline shell. This is the recommended iPhone route today.
- **Later:** native iOS build via Capacitor (`npx cap add ios`) needs a
  **Mac + Xcode**; TestFlight/App Store needs the **Apple Developer Program,
  $99/year** — only from earnings/fame phase, never upfront spend.
  Until then, no fake "App Store" claims.

## Mobile-first checks done

Responsive layout, 16px inputs (no iOS auto-zoom), touch-size buttons,
install banner with Urdu, theme color `#7c3aed`, maskable adaptive icon,
app shortcuts (New task, About the creator).

## Updates reach the phone 🔄 (v1.1.0)

- **PWA:** green banner “Update available / نئی اپڈیٹ” — tap Update to
  reload with the new version (versioned service-worker cache).
- **Termux install:** `bash forwardforge-android.sh update` — checks
  GitHub Releases, applies only after you type `y`, data kept.
- **APK wrapper:** launcher checks the server `/api/version`; install the
  newer APK over the old one. Full guide: `android/README-ANDROID.md`.
- **Rollback:** previous code backed up before every update;
  `python -m forwardforge.cli rollback` restores it.
