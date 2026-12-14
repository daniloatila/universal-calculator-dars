// Serialized release inventory and revision are substituted only by the production build.
const { assets, locales } = /* BUILD_POLICY */ null;
const revision = /* BUILD_REVISION */ null;
const scope = self.registration.scope;
const urlOf = path => new URL(path, scope).href;
const absolute = new Map(Object.keys(assets).map(path => [urlOf(path), path]));
const cachePrefix = 'dars-static:' + scope + ':';
const cacheName = cachePrefix + revision;
const policyCache = 'dars-policy:' + scope;
const offlineKey = urlOf('.dars-local/offline');
const servingKey = urlOf('.dars-local/serving');
function readOfflineMode() {
  return caches.open(policyCache).then(cache => cache.match(offlineKey)).then(Boolean).catch(() => true);
}
let offlineMode = readOfflineMode();
let serving = caches.open(policyCache).then(cache => cache.match(servingKey)).then(async item => {
  const name = item && await item.text();
  return name?.startsWith(cachePrefix) ? name : cacheName;
});

function identity(path) {
  // Vite uses eight-character content hashes. Engines are identified by their owning worker.
  return path.replace(/-[\w-]{8}(?=\.[a-z]+$)/, '');
}
const replacements = new Map(Object.keys(assets).filter(path => !path.endsWith('.wasm')).map(path => [identity(path), path]));
const ownClient = client => client && new URL(client.url).origin === new URL(scope).origin && client.url.startsWith(scope);

async function checked(cache, path) {
  const url = urlOf(path);
  const cached = await cache.match(url, { ignoreVary: true });
  if (cached) return cached;
  if (await offlineMode) throw new Error('Offline');
  const response = await fetch(new Request(url, {
    credentials: 'same-origin', mode: 'same-origin', redirect: 'error', cache: 'reload', integrity: assets[path].digest,
  }));
  if (!response.ok || response.status !== 200) throw new Error('Incomplete distribution');
  // Some WebViews ignore Request.integrity. Validate identical bytes before either use or storage.
  const bytes = await response.clone().arrayBuffer();
  if (bytes.byteLength !== assets[path].size) throw new Error('Incorrect asset size');
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  if ('sha256-' + btoa(String.fromCharCode(...hash)) !== assets[path].digest) throw new Error('Incorrect build asset');
  await cache.put(url, response.clone());
  return response;
}

async function prepare(cache, paths) {
  const required = new Set(paths);
  for (const path of required) for (const dependency of assets[path].dependencies) required.add(dependency);
  // Bound parallel reads of the same-origin distribution.
  const queue = [...required];
  const readers = Array.from({ length: Math.min(4, queue.length) }, async () => {
    while (queue.length) await checked(cache, queue.shift());
  });
  // Do not allow other requests to write a partial generation after cleanup.
  const settled = await Promise.allSettled(readers);
  if (settled.some(item => item.status === 'rejected')) throw new Error('Incomplete distribution');
}

async function prepareGeneration() {
    const required = new Set(Object.keys(assets).filter(path => !assets[path].deferred));
    const previous = (await caches.keys()).filter(key => key.startsWith(cachePrefix) && key !== cacheName);
    for (const key of previous) {
      const old = await caches.open(key);
      for (const request of await old.keys()) {
        if (!request.url.startsWith(scope)) continue;
        const oldPath = request.url.slice(scope.length);
        const next = replacements.get(identity(oldPath));
        if (next) required.add(next);
      }
    }
    await prepare(await caches.open(cacheName), required);
}

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    if (await offlineMode) throw new Error('Offline');
    try { await prepareGeneration(); }
    catch (error) { await caches.delete(cacheName); throw error; }
    if (self.registration.active) {
      for (const client of await self.clients.matchAll({type:'window', includeUncontrolled:true})) {
        if (ownClient(client)) client.postMessage({type:'dars-update-prepared', revision});
      }
    }
    // The browser activates this worker only after the last existing client closes.
    // It must never take over a live calculation or discard an open document.
  })());
});

async function selectGeneration(previous) {
    try { await prepareGeneration(); }
    catch (error) {
      // A module may first be visited while an update waits. Keep the complete old
      // generation until its replacement assets can be verified on a cold open.
      if (previous !== cacheName && await caches.has(previous)) {
        await (await caches.open(policyCache)).put(servingKey, new Response(previous));
        return previous;
      }
      throw error;
    }
    const policy = await caches.open(policyCache);
    await policy.put(servingKey, new Response(cacheName));
    const old = (await caches.keys()).filter(key => key.startsWith(cachePrefix) && key !== cacheName);
    await Promise.all(old.map(key => caches.delete(key)));
    return cacheName;
}

self.addEventListener('activate', event => {
  // The previous controller can accept a new offline choice while this worker waits.
  // Refresh it before attempting any work for the generation that will serve the next page.
  offlineMode = readOfflineMode();
  event.waitUntil((async () => {
    const prior = (await caches.keys()).filter(key => key.startsWith(cachePrefix) && key !== cacheName);
    const previous = await serving;
    serving = selectGeneration(previous !== cacheName ? previous : prior.at(-1) ?? cacheName);
    await serving;
    await self.clients.claim();
  })());
});

async function rememberWaiting(path) {
  if (assets[path].deferred && self.registration.waiting && !await offlineMode) {
    self.registration.waiting.postMessage({ type: 'dars-visited-during-update', identity: identity(path) });
  }
}

self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  const entryDocument = request.mode === 'navigate' && (url.origin + url.pathname === scope || url.origin + url.pathname === urlOf('index.html'));
  const path = entryDocument ? 'index.html' : absolute.get(url.href);
  if (entryDocument) {
    serving = serving.then(async selected => {
      if (selected === cacheName || await offlineMode || !self.navigator.onLine) return selected;
      const windows = await self.clients.matchAll({type:'window', includeUncontrolled:true});
      if (windows.some(client => ownClient(client) && client.id !== event.clientId && client.id !== event.resultingClientId)) return selected;
      return selectGeneration(selected);
    });
  }
  if (request.method === 'GET' && (entryDocument || url.href.startsWith(urlOf('assets/')) || absolute.has(url.href))) {
    event.respondWith((async () => {
      const selected = await serving;
      if (selected !== cacheName) {
        return (await (await caches.open(selected)).match(entryDocument ? urlOf('index.html') : request, {ignoreVary:true})) ?? Response.error();
      }
      if (!path) return Response.error();
      const response = await checked(await caches.open(cacheName), path);
      await rememberWaiting(path);
      return response;
    })().catch(() => Response.error()));
  } else {
    event.respondWith((async () => await offlineMode ? Response.error() : fetch(request))());
  }
});

self.addEventListener('message', event => {
  const message = event.data;
  if (message?.type === 'dars-visited-during-update') {
    if (event.source?.scriptURL !== self.registration.active?.scriptURL) return;
    const path = replacements.get(message.identity);
    if (path) event.waitUntil((async () => {
      // A previous release may still send this hint after it switched to offline.
      if (!await readOfflineMode()) await prepare(await caches.open(cacheName), [path]);
    })().catch(() => {}));
    return;
  }
  if (!ownClient(event.source)) return;
  if (message?.type === 'dars-cache-visited' && Array.isArray(message.urls) && message.urls.length <= 128) {
    event.waitUntil((async () => {
      const cache = await caches.open(cacheName);
      for (const url of new Set(message.urls)) {
        const path = absolute.get(url);
        if (!path || !assets[path].deferred || await offlineMode || !self.navigator.onLine) continue;
        try { await checked(cache, path); await rememberWaiting(path); } catch { /* Retry on next visit. */ }
      }
    })());
    return;
  }
  if (message?.type === 'dars-static-policy' && event.ports[0]) {
    if (typeof message.offline === 'boolean') {
      offlineMode = offlineMode.then(async previous => {
        try {
          const policy = await caches.open(policyCache);
          if (message.offline) await policy.put(offlineKey, new Response('1'));
          else await policy.delete(offlineKey);
          for (const client of await self.clients.matchAll({ type: 'window' })) {
            if (ownClient(client)) client.postMessage({ type: 'dars-static-policy', offline: message.offline });
          }
          return message.offline;
        } catch { return previous; }
      });
    }
    event.waitUntil(offlineMode.then(offline => event.ports[0].postMessage({ offline })));
    return;
  }
  if (message?.type === 'dars-cache-locale' && Object.hasOwn(locales, message.locale)) {
    event.waitUntil(caches.open(cacheName).then(cache => checked(cache, locales[message.locale])).catch(() => {}));
  }
});
