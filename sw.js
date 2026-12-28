/* AIDODO Trade · trade.aidodo.kr — service worker (offline shell + runtime cache + push hook)
 *
 * - Same-origin shell only. Cross-origin requests (api.aidodo.kr, cs.aidodo.kr, …) pass straight to the network —
 *   payment / PPR / negotiation data is never cached.
 * - Bump VERSION whenever shell files change so old caches are dropped.
 * - Push: a future server can POST to a push service; this worker shows the notification and opens the deep link.
 */
const VERSION = 'trade-v1-20261228mobilelock1'; /* 2026-12-28: 모바일 화면 고정(확대·좌우 밀림 차단) + 메인 BUYDESK 영상 제거 → 캐시 갱신 유도 */
const SHELL_CACHE = VERSION + '-shell';
const RUNTIME_CACHE = VERSION + '-runtime';

const SHELL = [
  '/',
  '/kr/',
  '/buydesk/',
  '/buydesk/index.html',
  '/index.html',
  '/ai-trade-guide/',
  '/manifest.webmanifest',
  '/assets/icon-192.png',
  '/assets/icon-512.png',
  '/assets/icon-maskable-512.png',
  '/assets/apple-touch-icon.png',
  '/assets/org/trade-marcus.webp',
  '/assets/org/trade-elena.webp',
  '/assets/org/trade-kenji.webp',
  '/assets/org/trade-minh.webp',
  '/assets/trade-pickle.js',
  '/assets/aidodo-brand.js?v=20261221b',
  '/assets/aidodo-logo-mark.png',
  '/assets/aidodo-logo-full.png',
  '/assets/buydesk-video-poster.jpg',
  '/llms.txt'
];

const OFFLINE = () => new Response('', { status: 504, statusText: 'Offline' });

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then((cache) => Promise.all(SHELL.map((u) => cache.add(new Request(u, { cache: 'reload' })).catch(() => {}))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== SHELL_CACHE && k !== RUNTIME_CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('message', (event) => {
  const data = event.data || {};
  if (data.type === 'SKIP_WAITING') self.skipWaiting();
});

function cacheKey(url) {
  const u = new URL(url);
  return u.origin + u.pathname;
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // API · CS · 플랫폼은 네트워크 직행(캐시 안 함)

  /* navigations: network first, offline falls back to the cached shell */
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const res = await fetch(req);
        if (res && res.ok) {
          const copy = res.clone();
          const cache = await caches.open(SHELL_CACHE);
          cache.put('/index.html', copy).catch(() => {});
        }
        return res;
      } catch (e) {
        return (await caches.match('/index.html')) || (await caches.match('/')) || OFFLINE();
      }
    })());
    return;
  }

  /* same-origin assets: network first so a deploy shows up immediately, cache when offline */
  event.respondWith((async () => {
    const key = cacheKey(req.url);
    const cache = await caches.open(RUNTIME_CACHE);
    try {
      const res = await fetch(req);
      if (res && res.status === 200) cache.put(key, res.clone()).catch(() => {});
      return res;
    } catch (e) {
      return (await cache.match(key)) || (await caches.match(key)) || OFFLINE();
    }
  })());
});

/* ── Push notification extension (구조만 준비 — 구독·발송 서버는 별도) ──
   payload JSON: { title, body, url, tag, icon } */
self.addEventListener('push', (event) => {
  let d = {};
  try { d = event.data ? event.data.json() : {}; } catch (e) { d = { body: event.data ? event.data.text() : '' }; }
  const title = d.title || 'AIDODO Trade';
  const opts = {
    body: d.body || '',
    tag: d.tag || 'trade',
    icon: d.icon || '/assets/icon-192.png',
    badge: '/assets/icon-192.png',
    data: { url: d.url || '/' }
  };
  event.waitUntil(self.registration.showNotification(title, opts));
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const target = (event.notification.data && event.notification.data.url) || '/';
  event.waitUntil((async () => {
    const all = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const c of all) {
      if ('focus' in c) { try { await c.focus(); } catch (e) {} if ('navigate' in c) { try { await c.navigate(target); } catch (e) {} } return; }
    }
    if (self.clients.openWindow) await self.clients.openWindow(target);
  })());
});
