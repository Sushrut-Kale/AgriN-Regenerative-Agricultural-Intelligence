import { createHash } from 'node:crypto'

export default function scanAppShell() {
  return {
    name: 'agrin-scan-app-shell',
    apply: 'build',
    generateBundle(_output, bundle) {
      const entries = Object.keys(bundle).filter(name =>
        name.startsWith('assets/') && !name.endsWith('.wasm')).sort()
      const cache = 'agrin-shell-' + createHash('sha256').update(entries.join(' ')).digest('hex').slice(0, 12)
      const assets = ['/index.html', '/agrin.webmanifest', '/scanner-192.png', '/scanner-512.png', ...entries.map(name => '/' + name)]
      this.emitFile({ type: 'asset', fileName: 'agrin-sw.js', source: `
const cacheName = ${JSON.stringify(cache)};
const shellFiles = ${JSON.stringify(assets)};
const optionalWasm = ${JSON.stringify(Object.keys(bundle).filter(name => name.endsWith('.wasm')).map(name => '/' + name))};
self.addEventListener('install', event => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.addAll(shellFiles)));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(key => key.startsWith('agrin-shell-') && key !== cacheName).map(key => caches.delete(key))
  )).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (request.mode === 'navigate' && url.pathname === '/crop-scanner') {
    event.respondWith(fetch(request).catch(() => caches.match('/index.html')));
  } else if (optionalWasm.includes(url.pathname)) {
    event.respondWith(caches.open('agrin-offline-crop-v1').then(cache => cache.match(url.pathname, { ignoreVary: true })).then(cached => cached || fetch(request)));
  } else if (shellFiles.includes(url.pathname)) {
    event.respondWith(caches.open(cacheName).then(cache => cache.match(url.pathname, { ignoreVary: true })).then(cached => cached || fetch(request)));
  }
});
` })
    },
  }
}
