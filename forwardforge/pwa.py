"""Installable PWA layer: manifest, service worker, icons, install prompt.

ForwardForge runs on Android and iPhone as an installable app, not only in
a browser tab: Android Chrome offers "Install app", iPhone Safari offers
"Add to Home Screen" (free, no App Store fee). The service worker caches
the app shell so the installed app opens offline; live agent runs still go
to the local server (network-first, never cached task data).
"""
import json
from pathlib import Path

from .i18n import LANGUAGES, all_variants
from .updates import current_version

VERSION = current_version()

THEME_COLOR = "#7c3aed"
BACKGROUND_COLOR = "#fdf2f8"
ICON_SIZES = (72, 96, 128, 144, 152, 192, 384, 512)
ICON_DIR = Path(__file__).parent / "static" / "icons"

MANIFEST = {
    "name": "ForwardForge AI — Free Agent Team",
    "short_name": "ForwardForge",
    "description": "Assign one task; specialist agents plan, build, verify "
                   "with computer vision, and publish only after your "
                   "approval. Free forever, by Ahmad Faraz Khan.",
    "lang": "en",
    "dir": "ltr",
    "start_url": "/?source=pwa",
    "scope": "/",
    "display": "standalone",
    "orientation": "portrait-primary",
    "theme_color": THEME_COLOR,
    "background_color": BACKGROUND_COLOR,
    "categories": ["productivity", "utilities", "business"],
    "icons": [
        {"src": f"/icons/icon-{s}.png", "sizes": f"{s}x{s}",
         "type": "image/png", "purpose": "any"}
        for s in ICON_SIZES
    ] + [
        {"src": "/icons/icon-maskable-512.png", "sizes": "512x512",
         "type": "image/png", "purpose": "maskable"},
    ],
    "shortcuts": [
        {"name": "New task", "url": "/?source=shortcut",
         "icons": [{"src": "/icons/icon-192.png", "sizes": "192x192"}]},
        {"name": "About the creator", "url": "/about",
         "icons": [{"src": "/icons/icon-192.png", "sizes": "192x192"}]},
    ],
}

SERVICE_WORKER_JS = """
const VERSION = '__FF_VERSION__';
const CACHE = 'forwardforge-shell-v' + VERSION;
const SHELL = ['/', '/manifest.json', '/icons/icon-192.png',
               '/icons/icon-512.png', '/about'];
self.addEventListener('install', e => {
  // No skipWaiting here: a new version waits until the user taps
  // "Update / اپڈیٹ" in the banner (approval-first, never forced).
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)));
});
self.addEventListener('message', e => {
  if (e.data && e.data.type === 'SKIP_WAITING') self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  // Never cache task runs, login, uploads or API: always live/local.
  if (e.request.method !== 'GET' ||
      ['/run','/approve','/login','/upload','/api/','/export','/outbox']
        .some(p => url.pathname.startsWith(p))) return;
  e.respondWith(
    fetch(e.request).then(res => {
      const copy = res.clone();
      caches.open(CACHE).then(c => c.put(e.request, copy));
      return res;
    }).catch(() => caches.match(e.request)
      .then(hit => hit || caches.match('/')))
  );
});
""".strip().replace("__FF_VERSION__", VERSION)

# Injected into every page head: installability + iOS home-screen support.
PWA_HEAD = (
    "<link rel='manifest' href='/manifest.json'>"
    f"<meta name='theme-color' content='{THEME_COLOR}'>"
    "<meta name='mobile-web-app-capable' content='yes'>"
    "<meta name='apple-mobile-web-app-capable' content='yes'>"
    "<meta name='apple-mobile-web-app-status-bar-style' content='default'>"
    "<meta name='apple-mobile-web-app-title' content='ForwardForge'>"
    "<link rel='apple-touch-icon' href='/icons/icon-192.png'>"
    "<link rel='icon' type='image/png' sizes='192x192' "
    "href='/icons/icon-192.png'>"
)

def _attrs(en):
    v = all_variants(en)
    import html as _h
    return " ".join(f'data-{lang}="{_h.escape(v[lang], quote=True)}"'
                    for lang in LANGUAGES)


# Install banner + service-worker registration (inline, offline-safe).
# Visible strings carry data-en/ur/ar/zh; web.py setLang shows exactly one.
PWA_BODY = """
<div id='ff-update' hidden style='position:fixed;left:12px;right:12px;
 top:12px;z-index:60;background:#fff;border:2px solid #86efac;
 border-radius:16px;padding:12px 14px;box-shadow:0 10px 30px rgba(0,0,0,.18);
 display:flex;gap:10px;align-items:center;flex-wrap:wrap'>
 <div style='flex:1;min-width:180px'><b __ATTRS_0__>Update available</b><br>
 <small __ATTRS_1__>A new ForwardForge version is ready. Tap Update to reload with it — nothing changes without your tap.</small></div>
 <button id='ff-update-btn' style='border:0;border-radius:10px;
  padding:10px 16px;color:#fff;font-weight:700;cursor:pointer;
  background:linear-gradient(90deg,#16a34a,#0ea5e9)' __ATTRS_2__>Update</button>
 <button id='ff-update-x' aria-label='Later' style='border:0;
  background:none;font-size:18px;cursor:pointer'>✕</button>
</div>
<div id='ff-install' hidden style='position:fixed;left:12px;right:12px;
 bottom:12px;z-index:50;background:#fff;border:2px solid #c4b5fd;
 border-radius:16px;padding:12px 14px;box-shadow:0 10px 30px rgba(0,0,0,.18);
 display:flex;gap:10px;align-items:center;flex-wrap:wrap'>
 <img src='/icons/icon-72.png' alt='' width='44' height='44'
      style='border-radius:10px'>
 <div style='flex:1;min-width:180px'><b __ATTRS_3__>Install ForwardForge AI</b><br>
 <small __ATTRS_4__>Free app on your phone — works offline, no store needed.</small></div>
 <button id='ff-install-btn' style='border:0;border-radius:10px;
  padding:10px 16px;color:#fff;font-weight:700;cursor:pointer;
  background:linear-gradient(90deg,#2563eb,#db2777)' __ATTRS_5__>Install</button>
 <button id='ff-install-x' aria-label='Dismiss' style='border:0;
  background:none;font-size:18px;cursor:pointer'>✕</button>
</div>
<script>
(function(){
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js').then(function(reg){
      var ub = document.getElementById('ff-update');
      function offer(worker){
        if (!worker || !ub) return;
        ub.hidden = false;
        document.getElementById('ff-update-btn').onclick = function(){
          worker.postMessage({type:'SKIP_WAITING'});
        };
        document.getElementById('ff-update-x').onclick = function(){
          ub.hidden = true;
        };
      }
      if (reg.waiting && navigator.serviceWorker.controller) offer(reg.waiting);
      reg.addEventListener('updatefound', function(){
        var nw = reg.installing;
        if (!nw) return;
        nw.addEventListener('statechange', function(){
          if (nw.state === 'installed' && navigator.serviceWorker.controller)
            offer(nw);
        });
      });
      setInterval(function(){ reg.update().catch(function(){}); }, 3600000);
    }).catch(function(){});
    var reloading = false;
    navigator.serviceWorker.addEventListener('controllerchange', function(){
      if (reloading) return; reloading = true; location.reload();
    });
  }
  var deferred = null, banner = document.getElementById('ff-install');
  var dismissed = false;
  try { dismissed = localStorage.getItem('ff-install-dismissed') === '1'; }
  catch(e) {}
  window.addEventListener('beforeinstallprompt', function(e){
    e.preventDefault(); deferred = e;
    if (!dismissed && banner) banner.hidden = false;
  });
  var btn = document.getElementById('ff-install-btn');
  if (btn) btn.addEventListener('click', function(){
    if (deferred) { deferred.prompt(); deferred = null; }
    if (banner) banner.hidden = true;
  });
  var x = document.getElementById('ff-install-x');
  if (x) x.addEventListener('click', function(){
    if (banner) banner.hidden = true;
    try { localStorage.setItem('ff-install-dismissed','1'); } catch(e) {}
  });
  // iPhone Safari has no install prompt: show the honest manual hint once.
  var isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
  var standalone = window.navigator.standalone === true ||
    window.matchMedia('(display-mode: standalone)').matches;
  if (isIOS && !standalone && !dismissed && banner) {
    banner.hidden = false;
    var small = banner.querySelector('small');
    if (small) {
      var hints = __IOS_HINTS__;
      var l = 'en';
      try { l = localStorage.getItem('ff-lang') || 'en'; } catch(e) {}
      small.textContent = hints[l] || hints.en;
    }
    if (btn) btn.hidden = true;
  }
})();
</script>
"""
PWA_BODY = PWA_BODY.replace("__ATTRS_0__", _attrs('Update available'))
PWA_BODY = PWA_BODY.replace("__ATTRS_1__", _attrs('A new ForwardForge version is ready. Tap Update to reload with it — nothing changes without your tap.'))
PWA_BODY = PWA_BODY.replace("__ATTRS_2__", _attrs('Update'))
PWA_BODY = PWA_BODY.replace("__ATTRS_3__", _attrs('Install ForwardForge AI'))
PWA_BODY = PWA_BODY.replace("__ATTRS_4__", _attrs('Free app on your phone — works offline, no store needed.'))
PWA_BODY = PWA_BODY.replace("__ATTRS_5__", _attrs('Install'))
PWA_BODY = PWA_BODY.replace("__IOS_HINTS__", json.dumps(
    all_variants('Tap Share, then "Add to Home Screen" — free, no App Store.'),
    ensure_ascii=False))


def manifest_json() -> str:
    return json.dumps(MANIFEST, ensure_ascii=False, indent=2)


def icon_path(name: str):
    """Resolve /icons/<name> safely inside the icon dir, or None."""
    if "/" in name or "\\" in name or not name.endswith(".png"):
        return None
    p = ICON_DIR / name
    return p if p.is_file() else None
