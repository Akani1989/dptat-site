/**
 * directory.js — Logique de l'annuaire des avocats (/annuaire.html).
 * ---------------------------------------------------------------------
 * Charge les données des avocats et affiche :
 *   - une liste de cartes filtrable (par ville et par spécialité, en
 *     JS pur, sans backend),
 *   - un panneau de détail à droite avec les coordonnées cliquables
 *     (mailto:, tel:, lien Google Maps),
 *   - une carte MapLibre GL avec un marqueur par avocat géolocalisé.
 *
 * Les filtres sont de vrais filtres fonctionnels (pas une maquette) :
 * ils recalculent la liste affichée à chaque changement.
 *
 * --- Points d'extension prévus (non implémentés ici) --------------------
 *
 * 1) Source de données swappable (fichier statique → vraie API) :
 *    toutes les données passent par `loadLawyerData()`, qui aujourd'hui
 *    fait un simple `fetch('/dptat-site/assets/data/lawyers.json')`. Le jour où
 *    l'annuaire est alimenté par une vraie API (ex. un futur backend du
 *    "Projet 2", ou un registre public du Barreau), il suffit de
 *    remplacer le corps de cette seule fonction — tout le reste du
 *    fichier (filtres, rendu, carte) consomme déjà `{ lawyers, provenance }`
 *    sans savoir d'où ça vient. Ne pas éparpiller des `fetch()` ailleurs
 *    dans ce fichier.
 *
 * 2) Greffon d'animation/visuel 3D sur la carte :
 *    après le chargement de la carte, `initMap()` appelle
 *    `window.DPTAT_MAP_PLUGINS` (tableau de fonctions `(map, maplibregl) => void`,
 *    vide par défaut) — voir plus bas. MapLibre GL supporte nativement
 *    l'inclinaison de caméra (pitch) et les couches `fill-extrusion`
 *    (bâtiments en relief) à partir d'une source vectorielle ; un futur
 *    greffon peut ajouter une telle source + couche ici, ou toute autre
 *    animation (ex. une bibliothèque three.js superposée au canvas de la
 *    carte), sans toucher au reste de la logique de l'annuaire. Aucune
 *    source vectorielle 3D réelle de Lomé n'étant disponible gratuitement
 *    à ce jour, ce point reste un greffon vide et honnête plutôt qu'un
 *    faux effet 3D.
 */

(function () {
  'use strict';

  let lawyers = [];
  let provenance = null;
  let selectedId = null;
  let filters = { city: '', specialty: '', q: '' };

  function normalize(s) {
    return (s || '').toString().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  let map = null;
  let markers = {};

  /**
   * Point d'extension : liste de greffons appelés avec (map, maplibregl)
   * une fois la carte chargée (`map.on('load')`). Vide par défaut — voir
   * l'en-tête du fichier. Un futur greffon (ex. bâtiments 3D, animation)
   * peut pousser une fonction ici depuis un autre script chargé avant
   * directory.js, sans modifier ce fichier.
   *   window.DPTAT_MAP_PLUGINS.push(function (map, maplibregl) { ... });
   */
  window.DPTAT_MAP_PLUGINS = window.DPTAT_MAP_PLUGINS || [];

  function telHref(phone) { return 'tel:' + phone.replace(/\s+/g, ''); }
  function mapHref(address) { return 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(address + ', Togo'); }

  function uniqueValues(key) {
    return [...new Set(lawyers.map((l) => l[key]))].sort();
  }

  function populateFilterSelect(id, key, allLabel) {
    const select = document.getElementById(id);
    select.innerHTML = `<option value="">${allLabel}</option>` +
      uniqueValues(key).map((v) => `<option value="${v}">${v}</option>`).join('');
    select.addEventListener('change', () => {
      filters[key] = select.value;
      renderList();
    });
  }

  function filteredLawyers() {
    const q = normalize(filters.q);
    return lawyers.filter((l) =>
      (!filters.city || l.city === filters.city) &&
      (!filters.specialty || l.specialty === filters.specialty) &&
      (!q || [l.name, l.city, l.specialty].some((field) => normalize(field).includes(q)))
    );
  }

  /**
   * Carrousel défilant en haut de page : une carte par avocat (données
   * réelles, jamais inventées), dupliquées une fois pour permettre une
   * boucle visuelle continue en CSS (translateX(-50%) sur une piste deux
   * fois plus longue que son contenu réel). Cliquer une carte sélectionne
   * l'avocat, comme un clic sur la liste ou sur un marqueur de la carte.
   */
  function renderCarousel() {
    const track = document.getElementById('lawyer-carousel-track');
    if (!track || lawyers.length === 0) return;

    const cardHTML = (l) => `
      <button type="button" class="lawyer-carousel-card" data-id="${l.id}">
        <span class="badge" style="width:26px; height:26px; background:#e8f1fb; color:var(--color-accent); font-size:11px;">${l.initials}</span>
        ${l.name} — ${l.city}
      </button>
    `;
    track.innerHTML = lawyers.map(cardHTML).join('') + lawyers.map(cardHTML).join('');

    track.querySelectorAll('button[data-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedId = btn.dataset.id;
        filters = { city: '', specialty: '', q: '' };
        document.getElementById('filter-city').value = '';
        document.getElementById('filter-specialty').value = '';
        document.getElementById('filter-search').value = '';
        renderList();
        focusMarker(selectedId);
      });
    });
  }

  function renderList() {
    const list = filteredLawyers();
    const container = document.getElementById('lawyer-list');
    const countEl = document.getElementById('lawyer-count');
    countEl.textContent = `${list.length} résultat${list.length > 1 ? 's' : ''}`;

    if (list.length === 0) {
      container.innerHTML = '<p class="text-muted">Aucun avocat ne correspond à ces filtres.</p>';
      return;
    }

    // Si l'élément sélectionné n'est plus dans la liste filtrée, on sélectionne le premier.
    if (!list.some((l) => l.id === selectedId)) selectedId = list[0].id;

    container.innerHTML = list.map((l) => `
      <button type="button" data-id="${l.id}" class="card" style="display:flex; align-items:center; gap:12px; text-align:left; width:100%; cursor:pointer; border-color:${l.id === selectedId ? 'var(--color-accent)' : 'var(--color-border)'};">
        <span class="badge" style="width:40px; height:40px; background:#e8f1fb; color:var(--color-accent); font-size:14px;">${l.initials}</span>
        <span class="stack" style="gap:2px;">
          <span style="font-weight:700; font-size:14.5px;">${l.name}</span>
          <span class="text-muted" style="font-size:12.5px;">${l.city} — ${l.specialty}</span>
        </span>
      </button>
    `).join('');

    container.querySelectorAll('button[data-id]').forEach((btn) => {
      btn.addEventListener('click', () => { selectedId = btn.dataset.id; renderList(); renderDetail(); focusMarker(selectedId); });
    });

    renderDetail();
    updateMarkerStyles();
  }

  /**
   * Chargement à la demande de MapLibre GL (JS + CSS, ~220 Ko) : sur un
   * réseau très lent, cette bibliothèque (et les tuiles OSM qui suivent)
   * étaient la première cause des ~35s avant affichage complet de la
   * page (voir claude/tests-reels-constats-27-12-2026.md dans le projet
   * claude.ai). Elle n'est donc plus chargée automatiquement : seulement
   * quand la personne clique sur le bouton "Afficher la carte" — voir
   * l'écouteur sur #map-load-btn plus bas. Retourne une promesse résolue
   * une fois `window.maplibregl` disponible (ne recharge rien si déjà fait).
   */
  function loadMapLibre() {
    if (typeof maplibregl !== 'undefined') return Promise.resolve();
    if (window.__dptaMapLibrePromise) return window.__dptaMapLibrePromise;

    if (!document.querySelector('link[data-maplibre-css]')) {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css';
      link.setAttribute('data-maplibre-css', '');
      document.head.appendChild(link);
    }

    window.__dptaMapLibrePromise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js';
      script.onload = () => resolve();
      script.onerror = () => reject(new Error('Échec du chargement de MapLibre GL'));
      document.body.appendChild(script);
    });
    return window.__dptaMapLibrePromise;
  }

  /**
   * Carte MapLibre GL — un marqueur par avocat ayant des coordonnées réelles
   * (voir lawyers.json champ "geo", jamais inventées : géocodées via
   * OpenStreetMap Nominatim, avec la précision honnêtement indiquée —
   * rue / quartier / ville — quand l'adresse exacte n'a pas pu être
   * localisée).
   */
  function initMap() {
    if (typeof maplibregl === 'undefined' || !document.getElementById('map')) return;

    const loadBtn = document.getElementById('map-load-btn');
    if (loadBtn) loadBtn.remove();

    map = new maplibregl.Map({
      container: 'map',
      style: {
        version: 8,
        sources: {
          osm: {
            type: 'raster',
            tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
            tileSize: 256,
            attribution: '© contributeurs OpenStreetMap',
          },
        },
        layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
      },
      center: [1.2159, 6.1304],
      zoom: 12.5,
      // maxPitch > 0 : la caméra peut déjà s'incliner (Ctrl+glisser, ou
      // map.easeTo({pitch:...}) programmatique) — utile si un futur
      // greffon ajoute des bâtiments en relief (fill-extrusion).
      maxPitch: 60,
    });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');

    map.on('load', () => {
      lawyers.forEach((l) => {
        if (!l.geo) return;
        const el = document.createElement('button');
        el.type = 'button';
        el.setAttribute('aria-label', l.name);
        el.style.cssText = 'width:26px; height:26px; border-radius:50%; border:2px solid #fff; background:var(--color-accent); box-shadow:0 1px 4px rgba(0,0,0,.35); cursor:pointer; padding:0;';

        const popup = new maplibregl.Popup({ offset: 16, closeButton: false }).setHTML(
          `<strong>${l.name}</strong>${l.city} — ${l.specialty}<br><span style="color:#7a7a7a;">${l.geo.precision_label}</span>`
        );

        const marker = new maplibregl.Marker({ element: el })
          .setLngLat([l.geo.lon, l.geo.lat])
          .setPopup(popup)
          .addTo(map);

        el.addEventListener('click', () => { selectedId = l.id; renderList(); });
        markers[l.id] = marker;
      });
      updateMarkerStyles();

      // Point d'extension 3D/animation — voir l'en-tête du fichier.
      window.DPTAT_MAP_PLUGINS.forEach((plugin) => {
        try { plugin(map, maplibregl); }
        catch (e) { console.error('[annuaire] greffon carte en erreur :', e); }
      });
    });
  }

  function updateMarkerStyles() {
    Object.entries(markers).forEach(([id, marker]) => {
      const el = marker.getElement();
      const isVisible = filteredLawyers().some((l) => l.id === id);
      el.style.opacity = isVisible ? '1' : '0.25';
      el.style.outline = id === selectedId ? '3px solid #ffb703' : 'none';
    });
  }

  function focusMarker(id) {
    const marker = markers[id];
    if (!marker || !map) return;
    map.flyTo({ center: marker.getLngLat(), zoom: 14.5, duration: 600 });
    marker.togglePopup();
  }

  function renderDetail() {
    const l = lawyers.find((x) => x.id === selectedId);
    const panel = document.getElementById('lawyer-detail');
    if (!l) { panel.innerHTML = ''; return; }

    panel.innerHTML = `
      <div style="height:160px; border-radius:14px; background:linear-gradient(135deg,#e8f1fb,#dce8f5); display:flex; align-items:center; justify-content:center; margin-bottom:16px;">
        <span class="badge" style="width:64px; height:64px; background:var(--color-accent); font-size:22px;">${l.initials}</span>
      </div>
      <h3 style="font-size:17px; margin-bottom:2px;">${l.name}</h3>
      <p class="text-muted" style="margin:0 0 14px; font-size:13px;">${l.title}</p>

      <div class="stack gap-3" style="font-size:13.5px;">
        <div><strong>Ville :</strong> ${l.city}</div>
        <div><strong>Spécialité :</strong> ${l.specialty}</div>
      </div>

      <div class="stack gap-2" style="margin-top:16px;">
        <a href="mailto:${l.email}" class="row gap-2" style="padding:10px 12px; border:1px solid var(--color-border); border-radius:10px;">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="M22 7l-10 6L2 7"/></svg>
          ${l.email}
        </a>
        <a href="${telHref(l.phone)}" class="row gap-2" style="padding:10px 12px; border:1px solid var(--color-border); border-radius:10px;">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.8a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.9.34 1.84.57 2.8.7A2 2 0 0 1 22 16.92z"/></svg>
          ${l.phone}
        </a>
        <a href="${mapHref(l.address)}" target="_blank" rel="noopener" class="row gap-2" style="padding:10px 12px; border:1px solid var(--color-border); border-radius:10px;">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
          ${l.address}
        </a>
      </div>

      <p class="text-muted" style="margin-top:16px; font-size:11.5px;">
        Source : ${provenance.label} — <a href="${provenance.url}" target="_blank" rel="noopener">voir le document</a>.
      </p>
    `;
  }

  /**
   * Source de données de l'annuaire — point d'extension API, voir
   * l'en-tête du fichier. Retourne { lawyers: [...], provenance: {...} }.
   * Aujourd'hui : fichier statique versionné avec le site.
   */
  async function loadLawyerData() {
    const res = await fetch('/dptat-site/assets/data/lawyers.json');
    return res.json();
  }

  async function init() {
    const data = await loadLawyerData();
    lawyers = data.lawyers;
    provenance = data.provenance;

    document.getElementById('provenance-note').textContent = provenance.note;

    populateFilterSelect('filter-city', 'city', 'Toutes les villes');
    populateFilterSelect('filter-specialty', 'specialty', 'Toutes les spécialités');

    const searchInput = document.getElementById('filter-search');
    searchInput.addEventListener('input', () => { filters.q = searchInput.value; renderList(); });

    selectedId = lawyers[0] ? lawyers[0].id : null;
    renderCarousel();
    renderList();

    const loadBtn = document.getElementById('map-load-btn');
    if (loadBtn) {
      loadBtn.addEventListener('click', () => {
        loadBtn.disabled = true;
        loadBtn.textContent = 'Chargement de la carte…';
        loadMapLibre()
          .then(() => initMap())
          .catch((err) => {
            console.error('[annuaire]', err);
            loadBtn.disabled = false;
            loadBtn.textContent = '🗺️ Afficher la carte des avocats (réessayer)';
          });
      });
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
