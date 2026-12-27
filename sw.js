/**
 * sw.js — Service worker de Droit Pour Tous Au Togo.
 * ---------------------------------------------------------------------
 * Objectif : permettre de consulter le corpus juridique déjà visité
 * hors-ligne (réseau faible ou coupé), avec une resynchronisation
 * automatique et silencieuse dès que la connexion revient.
 *
 * Stratégie :
 *   - App shell (pages, CSS, JS, partials) + corpus JSON complet :
 *     précachés à l'installation, puis servis en « stale-while-revalidate »
 *     (affichage immédiat depuis le cache, re-téléchargement en arrière-plan
 *     pour la prochaine visite — c'est la resynchronisation automatique).
 *   - Pages (navigation) : réseau d'abord, avec repli sur le cache si hors-ligne.
 *   - Tuiles de carte (MapLibre/OSM, autre origine) : non interceptées,
 *     laissées au comportement par défaut du navigateur.
 *   - Police Inter : auto-hébergée depuis ce site (assets/fonts/inter/,
 *     voir assets/css/fonts.css) depuis le 27/12/2026 — plus de dépendance
 *     à Google Fonts, donc précachée comme n'importe quel autre fichier
 *     statique du site (nécessaire pour un rendu correct hors-ligne).
 *
 * Pour ajouter un nouveau texte au corpus : ajouter son fichier JSON à
 * CORPUS_DATA ci-dessous (liste régénérée à la main pour l'instant).
 */

const CACHE_VERSION = 'dptat-v3';

const APP_SHELL = [
  '/dptat-site/',
  '/dptat-site/index.html',
  '/dptat-site/annuaire.html',
  '/dptat-site/assistant.html',
  '/dptat-site/atelier.html',
  '/dptat-site/contribuer.html',
  '/dptat-site/mes-favoris.html',
  '/dptat-site/recherche.html',
  '/dptat-site/sources.html',
  '/dptat-site/espaces/cabinets.html',
  '/dptat-site/espaces/citoyens.html',
  '/dptat-site/espaces/contributeurs.html',
  '/dptat-site/espaces/etudiants.html',
  '/dptat-site/pratique/index.html',
  '/dptat-site/pratique/logement.html',
  '/dptat-site/assets/css/main.css',
  '/dptat-site/assets/css/tokens.css',
  '/dptat-site/assets/css/fonts.css',
  '/dptat-site/assets/fonts/inter/inter-latin-400-normal.woff2',
  '/dptat-site/assets/fonts/inter/inter-latin-500-normal.woff2',
  '/dptat-site/assets/fonts/inter/inter-latin-600-normal.woff2',
  '/dptat-site/assets/fonts/inter/inter-latin-700-normal.woff2',
  '/dptat-site/assets/fonts/inter/inter-latin-800-normal.woff2',
  '/dptat-site/assets/js/app.js',
  '/dptat-site/assets/js/assistant.js',
  '/dptat-site/assets/js/atelier.js',
  '/dptat-site/assets/js/contribute.js',
  '/dptat-site/assets/js/corpus.js',
  '/dptat-site/assets/js/directory.js',
  '/dptat-site/assets/js/fiches.js',
  '/dptat-site/assets/js/legal-search-core.js',
  '/dptat-site/assets/js/quiz.js',
  '/dptat-site/assets/js/search.js',
  '/dptat-site/assets/js/sources-data.js',
  '/dptat-site/assets/partials/footer.html',
  '/dptat-site/assets/partials/header.html',
];

const CORPUS_DATA = ["/dptat-site/assets/data/aua.json", "/dptat-site/assets/data/auctmr.json", "/dptat-site/assets/data/audcg.json", "/dptat-site/assets/data/audcif.json", "/dptat-site/assets/data/aupcap.json", "/dptat-site/assets/data/aupsrve.json", "/dptat-site/assets/data/aus.json", "/dptat-site/assets/data/auscgie.json", "/dptat-site/assets/data/auscoop.json", "/dptat-site/assets/data/cgi.json", "/dptat-site/assets/data/cima_assurances.json", "/dptat-site/assets/data/cima_traite.json", "/dptat-site/assets/data/code_civil.json", "/dptat-site/assets/data/code_douanes.json", "/dptat-site/assets/data/code_electoral.json", "/dptat-site/assets/data/code_minier.json", "/dptat-site/assets/data/code_minier_modif_2003.json", "/dptat-site/assets/data/code_penal.json", "/dptat-site/assets/data/code_presse.json", "/dptat-site/assets/data/code_route.json", "/dptat-site/assets/data/code_sante_publique.json", "/dptat-site/assets/data/constitution.json", "/dptat-site/assets/data/cpc.json", "/dptat-site/assets/data/cpf.json", "/dptat-site/assets/data/cpp.json", "/dptat-site/assets/data/decentralisation.json", "/dptat-site/assets/data/enfant.json", "/dptat-site/assets/data/foncier.json", "/dptat-site/assets/data/lawyers.json", "/dptat-site/assets/data/marine_marchande.json", "/dptat-site/assets/data/mediation.json", "/dptat-site/assets/data/sycebnl.json", "/dptat-site/assets/data/travail.json"];

const PRECACHE_URLS = [...APP_SHELL, ...CORPUS_DATA];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_VERSION).then((cache) =>
      // addAll échoue entièrement si une seule requête échoue : on préfère
      // tout essayer individuellement et ne jamais bloquer l'installation
      // pour un fichier manquant ou temporairement inaccessible.
      Promise.allSettled(PRECACHE_URLS.map((url) => cache.add(url)))
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_VERSION).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

function isSameOrigin(url) {
  return new URL(url).origin === self.location.origin;
}

async function staleWhileRevalidate(request) {
  const cache = await caches.open(CACHE_VERSION);
  const cached = await cache.match(request);
  const networkFetch = fetch(request)
    .then((response) => {
      if (response && response.ok) cache.put(request, response.clone());
      return response;
    })
    .catch(() => null);
  return cached || (await networkFetch) || new Response('', { status: 504, statusText: 'Hors-ligne' });
}

async function networkFirst(request) {
  const cache = await caches.open(CACHE_VERSION);
  try {
    const response = await fetch(request);
    if (response && response.ok) cache.put(request, response.clone());
    return response;
  } catch (err) {
    const cached = await cache.match(request);
    if (cached) return cached;
    // Dernier repli : page d'accueil en cache, pour ne jamais afficher
    // l'écran d'erreur générique du navigateur hors-ligne.
    const fallback = await cache.match('/dptat-site/index.html');
    return fallback || new Response(
      '<h1>Hors-ligne</h1><p>Cette page n\u2019a pas encore été consultée et n\u2019est pas disponible hors-ligne.</p>',
      { headers: { 'Content-Type': 'text/html; charset=utf-8' } }
    );
  }
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || !isSameOrigin(request.url)) return;

  if (request.mode === 'navigate') {
    event.respondWith(networkFirst(request));
    return;
  }

  const url = new URL(request.url);
  if (url.pathname.startsWith('/dptat-site/assets/')) {
    event.respondWith(staleWhileRevalidate(request));
  }
});

// Resynchronisation auto déclenchée par la page (voir app.js : écoute
// l'événement `online` du navigateur et poste ce message) — on revalide
// alors tout le corpus en arrière-plan, sans attendre une navigation.
self.addEventListener('message', (event) => {
  if (event.data === 'resync') {
    caches.open(CACHE_VERSION).then((cache) => {
      PRECACHE_URLS.forEach((url) => {
        fetch(url).then((response) => {
          if (response && response.ok) cache.put(url, response);
        }).catch(() => {});
      });
    });
  }
});
