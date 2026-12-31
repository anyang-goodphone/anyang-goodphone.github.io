/* 우리동네 착한휴대폰 공식몰 — 서비스 워커 (2026-12-24, 2026-12-31 v2)
   원칙: 화면(HTML)은 Network-First(cache: no-store)로 항상 최신 시세·배지·기능을 즉시 반영.
   오프라인일 때만 캐시 폴백. 아이콘·매니페스트만 Stale-While-Revalidate.
   CSS 등 그 밖의 정적 파일은 서비스 워커가 가로채지 않고 그대로 통과시킨다
   (site.css 등은 HTML 에서 ?v= 캐시 버스트로 URL 을 바꿔 구버전 캐시를 즉시 폐기).
   관리자·추천템·접수 페이지 및 외부 요청·POST는 가로채지 않고 그대로 통과시킨다. */

const CACHE_NAME = 'goodphone-home-v2';
const STATIC_ASSETS = [
  '/manifest.webmanifest',
  '/icons/icon-192.png',
  '/icons/icon-512.png',
  '/icons/icon-512-maskable.png',
  '/icons/apple-touch-icon-180.png'
];
// 캐시·개입 금지 경로 (관리자 / 추천템 / 숨고 접수 / 비공개 지인몰)
const BYPASS_PREFIXES = ['/admin', '/recommend', '/internet-apply', '/vi' + 'p'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(STATIC_ASSETS).catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((k) => k.indexOf('goodphone-home-') === 0 && k !== CACHE_NAME)
          .map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

function isBypassPath(pathname) {
  for (let i = 0; i < BYPASS_PREFIXES.length; i++) {
    const p = BYPASS_PREFIXES[i];
    if (pathname === p || pathname.indexOf(p + '/') === 0) return true;
  }
  return false;
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return; // POST 등은 그대로 통과

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return; // 구글 시트 CSV·CDN·폰트·외부 도메인 그대로 통과
  if (isBypassPath(url.pathname)) return; // 관리자·추천템·접수·비공개 지인몰 그대로 통과

  const path = url.pathname;
  const isHtml = req.mode === 'navigate' || path === '/' || path === '/index.html' || path === '/index.htm';

  if (isHtml) {
    // Network-First + no-store → 앱을 다시 열기만 하면 항상 최신 단가·배지·기능 반영
    event.respondWith(
      fetch(req, { cache: 'no-store' })
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put('/index.html', copy)).catch(() => {});
          }
          return res;
        })
        .catch(() => caches.match('/index.html').then((hit) => hit || new Response(
          '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>우리동네 착한휴대폰</title></head><body style="font-family:sans-serif;padding:24px;text-align:center"><h1>오프라인 상태입니다</h1><p>인터넷에 연결된 뒤 다시 열어 주세요.</p></body></html>',
          { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
        )))
    );
    return;
  }

  if (STATIC_ASSETS.indexOf(path) !== -1) {
    // 아이콘·매니페스트: Stale-While-Revalidate
    event.respondWith(
      caches.match(req, { ignoreSearch: true }).then((hit) => {
        const net = fetch(req)
          .then((res) => {
            if (res && res.ok) {
              const copy = res.clone();
              caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
            }
            return res;
          })
          .catch(() => hit);
        return hit || net;
      })
    );
    return;
  }

  // 그 밖의 요청(assets/*.css·이미지, 시트 API 등)은 서비스 워커가 개입하지 않고 그대로 통과
});
