/**
 * app.js — Logique partagée par TOUTES les pages du site.
 * ---------------------------------------------------------------------
 * Responsabilités de ce fichier :
 *   1. Charger le header et le footer (partials/*.html) dans chaque page,
 *      pour ne pas dupliquer la navigation partout.
 *   2. Faire fonctionner le mega menu "morphing" (ouverture au clic/survol,
 *      fermeture au clic en dehors, animation via les classes CSS .is-open
 *      définies dans assets/css/main.css).
 *   3. Faire fonctionner le menu mobile simplifié.
 *
 * Aucune dépendance externe (pas de framework). Écrit en JS vanilla ES6+,
 * compatible avec tous les navigateurs modernes.
 *
 * Pour qu'une page bénéficie de tout ça, il suffit d'avoir dans le <body> :
 *   <div id="site-header"></div>
 *   ... contenu de la page ...
 *   <div id="site-footer"></div>
 *   <script src="/dptat-site/assets/js/app.js" defer></script>
 *
 * NOTE IMPORTANTE POUR UN FUTUR MAINTENEUR :
 * Ce site utilise `fetch()` pour charger les partials HTML. Cela NE
 * FONCTIONNE PAS si vous ouvrez un fichier .html directement depuis votre
 * explorateur de fichiers (protocole file://) à cause des règles CORS des
 * navigateurs. Il faut servir le site via un petit serveur HTTP local
 * (voir README.md, section "Lancer le site en local") ou le déployer sur
 * un hébergeur statique (Netlify, GitHub Pages, Vercel...).
 */

(function () {
  'use strict';

  /**
   * ---------------------------------------------------------------------
   * Favoris & profil local (pas de backend : tout vit dans localStorage)
   * ---------------------------------------------------------------------
   * Le site reste 100% statique. "S'inscrire" ne crée PAS de compte réel :
   * ça enregistre juste un pseudo dans le navigateur, ce qui débloque la
   * possibilité d'ajouter des articles en favoris (eux aussi stockés
   * localement). Pas de mot de passe, pas de synchro entre appareils —
   * c'est un choix assumé (voir README) pour garder le site gratuit,
   * sans serveur ni base de données à maintenir.
   *
   * Exposé globalement via window.DPTAFavoris pour que corpus.js (et toute
   * autre page) puisse ajouter des boutons "★ favori" sans dépendre de
   * l'ordre de chargement : les fonctions ci-dessous sont définies de
   * façon synchrone dès l'exécution du script, pas dans init().
   */
  const FAV_KEY = 'dptat_favoris_v1';
  const PROFILE_KEY = 'dptat_profile_v1';

  function readJSON(key, fallback) {
    try {
      const raw = window.localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (err) {
      // Stockage indisponible (navigation privée stricte, quota, etc.) :
      // on continue sans persister plutôt que de casser la page.
      return fallback;
    }
  }

  function writeJSON(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch (err) {
      console.warn('[app.js] Impossible d\'écrire dans localStorage :', err);
    }
  }

  function getProfile() {
    return readJSON(PROFILE_KEY, null);
  }

  function setProfile(pseudo) {
    const profile = { pseudo: String(pseudo).trim().slice(0, 40), createdAt: new Date().toISOString() };
    writeJSON(PROFILE_KEY, profile);
    window.dispatchEvent(new CustomEvent('dptat:profile-changed', { detail: profile }));
    return profile;
  }

  function clearProfile() {
    try { window.localStorage.removeItem(PROFILE_KEY); } catch (err) { /* ignoré */ }
    window.dispatchEvent(new CustomEvent('dptat:profile-changed', { detail: null }));
  }

  function getFavorites() {
    return readJSON(FAV_KEY, []);
  }

  function saveFavorites(list) {
    writeJSON(FAV_KEY, list);
    window.dispatchEvent(new CustomEvent('dptat:favoris-changed', { detail: list }));
  }

  function favKey(sourceId, articleNum) {
    return sourceId + '::' + articleNum;
  }

  function isFavorite(sourceId, articleNum) {
    const key = favKey(sourceId, articleNum);
    return getFavorites().some((f) => favKey(f.sourceId, f.articleNum) === key);
  }

  function addFavorite(entry) {
    const key = favKey(entry.sourceId, entry.articleNum);
    const list = getFavorites();
    if (list.some((f) => favKey(f.sourceId, f.articleNum) === key)) return list;
    const next = list.concat([Object.assign({}, entry, { addedAt: new Date().toISOString() })]);
    saveFavorites(next);
    return next;
  }

  function removeFavorite(sourceId, articleNum) {
    const key = favKey(sourceId, articleNum);
    const next = getFavorites().filter((f) => favKey(f.sourceId, f.articleNum) !== key);
    saveFavorites(next);
    return next;
  }

  /**
   * Ajoute/retire un favori. Si aucun pseudo n'est encore choisi, ouvre
   * d'abord la modale de pseudo (pas de mot de passe) puis termine le
   * basculement une fois le pseudo validé — c'est le seul "mur" entre
   * la lecture libre et les favoris, volontairement léger.
   */
  function toggleFavorite(entry, callback) {
    function doToggle() {
      const already = isFavorite(entry.sourceId, entry.articleNum);
      if (already) {
        removeFavorite(entry.sourceId, entry.articleNum);
        if (callback) callback({ added: false });
      } else {
        addFavorite(entry);
        if (callback) callback({ added: true });
      }
    }
    if (!getProfile()) {
      openLoginModal((pseudo) => {
        setProfile(pseudo);
        doToggle();
      });
      return;
    }
    doToggle();
  }

  let modalEl = null;

  /** Petite modale "choisir un pseudo" — pas de mot de passe, pas d'e-mail. */
  function openLoginModal(onSuccess) {
    if (!modalEl) {
      modalEl = document.createElement('div');
      modalEl.id = 'dptat-login-modal';
      modalEl.setAttribute('role', 'dialog');
      modalEl.setAttribute('aria-modal', 'true');
      modalEl.setAttribute('aria-labelledby', 'dptat-login-title');
      modalEl.style.cssText = 'position:fixed; inset:0; z-index:200; display:none; align-items:center; justify-content:center; background:rgba(21,23,26,0.45); padding:20px;';
      modalEl.innerHTML = [
        '<div style="background:#fff; border-radius:var(--radius-xl); box-shadow:var(--shadow-xl); padding:28px; max-width:360px; width:100%;">',
        '  <h2 id="dptat-login-title" style="margin:0 0 6px; font-size:17px;">Choisir un pseudo</h2>',
        '  <p style="margin:0 0 16px; font-size:13px; color:var(--color-muted); line-height:1.55;">',
        '    Pas de mot de passe, pas d\'e-mail : juste un nom pour retrouver vos textes favoris sur cet appareil.',
        '  </p>',
        '  <form id="dptat-login-form" class="stack gap-3">',
        '    <input id="dptat-login-input" type="text" maxlength="40" placeholder="Ex. Komi, Maître Adjo…" autocomplete="off"',
        '           style="padding:11px 14px; font-size:14px; border-radius:10px; border:1px solid var(--color-border-strong); font-family:inherit;">',
        '    <div class="row gap-2" style="justify-content:flex-end;">',
        '      <button type="button" id="dptat-login-cancel" class="btn btn-outline">Annuler</button>',
        '      <button type="submit" class="btn btn-accent">Valider</button>',
        '    </div>',
        '  </form>',
        '</div>',
      ].join('\n');
      document.body.appendChild(modalEl);
    }

    modalEl.style.display = 'flex';
    const input = modalEl.querySelector('#dptat-login-input');
    const form = modalEl.querySelector('#dptat-login-form');
    const cancelBtn = modalEl.querySelector('#dptat-login-cancel');
    input.value = '';
    setTimeout(() => input.focus(), 30);

    function close() {
      modalEl.style.display = 'none';
      cleanup();
    }
    function onSubmit(e) {
      e.preventDefault();
      const val = input.value.trim();
      if (!val) { input.focus(); return; }
      close();
      onSuccess(val);
    }
    function onKeydown(e) { if (e.key === 'Escape') close(); }
    function onBackdrop(e) { if (e.target === modalEl) close(); }
    function cleanup() {
      form.removeEventListener('submit', onSubmit);
      cancelBtn.removeEventListener('click', close);
      document.removeEventListener('keydown', onKeydown);
      modalEl.removeEventListener('click', onBackdrop);
    }
    form.addEventListener('submit', onSubmit);
    cancelBtn.addEventListener('click', close);
    document.addEventListener('keydown', onKeydown);
    modalEl.addEventListener('click', onBackdrop);
  }

  /** Remplit #account-widget (dans le header) selon l'état profil/favoris. */
  function renderAccountWidget() {
    const container = document.getElementById('account-widget');
    if (!container) return;
    const profile = getProfile();
    const count = getFavorites().length;

    if (!profile) {
      container.innerHTML = [
        '<button type="button" id="dptat-account-login" class="btn btn-outline" style="font-size:12.5px; padding:9px 16px;">',
        '  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
        '  Se connecter',
        '</button>',
      ].join('\n');
      container.querySelector('#dptat-account-login').addEventListener('click', () => {
        openLoginModal((pseudo) => {
          setProfile(pseudo);
          renderAccountWidget();
        });
      });
      return;
    }

    container.innerHTML = [
      '<a href="/dptat-site/mes-favoris.html" class="btn btn-outline" style="font-size:12.5px; padding:9px 14px; text-decoration:none;">',
      '  <svg width="14" height="14" viewBox="0 0 24 24" fill="' + (count ? 'currentColor' : 'none') + '" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 17.3l-5.4 3.2 1.4-6-4.6-4 6-.5L12 4l2.6 5.9 6 .5-4.6 4 1.4 6z"/></svg>',
      '  ' + profile.pseudo + ' · ' + count + ' favori' + (count === 1 ? '' : 's'),
      '</a>',
      '<button type="button" id="dptat-account-logout" class="btn btn-outline" aria-label="Se déconnecter" title="Se déconnecter" style="padding:9px 10px;">',
      '  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/></svg>',
      '</button>',
    ].join('\n');
    container.querySelector('#dptat-account-logout').addEventListener('click', () => {
      clearProfile();
      renderAccountWidget();
    });
  }

  window.addEventListener('dptat:favoris-changed', renderAccountWidget);
  window.addEventListener('dptat:profile-changed', renderAccountWidget);

  window.DPTAFavoris = {
    getProfile,
    setProfile,
    clearProfile,
    getFavorites,
    isFavorite,
    addFavorite,
    removeFavorite,
    toggleFavorite,
    openLoginModal,
  };

  /** Charge un fragment HTML dans un conteneur, puis exécute un callback. */
  async function loadPartial(url, containerId, onLoaded) {
    const container = document.getElementById(containerId);
    if (!container) return;
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error(`HTTP ${res.status} en chargeant ${url}`);
      container.innerHTML = await res.text();
      if (typeof onLoaded === 'function') onLoaded();
    } catch (err) {
      // En cas d'échec (ex : site ouvert en file://), on affiche un message
      // clair plutôt qu'une page cassée silencieusement.
      container.innerHTML =
        '<p style="padding:16px 48px;color:#a16207;font-size:13px;">' +
        'Impossible de charger la navigation (' + url + '). ' +
        'Le site doit être servi via un serveur HTTP local — voir README.md.' +
        '</p>';
      console.error('[app.js] loadPartial a échoué :', err);
    }
  }

  /** Met en place le mega menu "morphing" une fois le header injecté. */
  function initMegaMenu() {
    const root = document.getElementById('mega-nav-root');
    if (!root) return;

    const buttons = root.querySelectorAll('.mega-nav button[data-menu]');
    const panels = root.querySelectorAll('.mega-panel');
    const overlay = document.getElementById('mega-overlay');
    const headerEl = document.getElementById('site-header-el');

    function closeAll() {
      buttons.forEach((b) => b.setAttribute('aria-expanded', 'false'));
      panels.forEach((p) => p.classList.remove('is-open'));
      overlay.classList.remove('is-open');
      headerEl.classList.remove('has-open-menu');
    }

    function open(name) {
      buttons.forEach((b) => b.setAttribute('aria-expanded', String(b.dataset.menu === name)));
      panels.forEach((p) => p.classList.toggle('is-open', p.dataset.panel === name));
      overlay.classList.add('is-open');
      headerEl.classList.add('has-open-menu');
    }

    function isOpen(name) {
      const btn = root.querySelector(`button[data-menu="${name}"]`);
      return btn && btn.getAttribute('aria-expanded') === 'true';
    }

    buttons.forEach((btn) => {
      const name = btn.dataset.menu;
      // IMPORTANT : le clic n'est PAS un simple toggle. Un vrai clic de souris
      // déclenche d'abord "mouseenter" (qui ouvre déjà le menu), PUIS "click" :
      // avec un toggle naïf (if open -> close), un utilisateur qui survole
      // puis clique refermerait le menu qu'il vient d'ouvrir. On distingue
      // donc : le clic ferme seulement si CE menu était déjà ouvert AVANT que
      // la souris n'arrive dessus (cas clavier/tactile, sans mouseenter réel).
      let openedByHover = false;
      btn.addEventListener('mouseenter', () => {
        open(name);
        openedByHover = true;
      });
      btn.addEventListener('mouseleave', () => { openedByHover = false; });
      btn.addEventListener('click', () => {
        if (isOpen(name) && !openedByHover) { closeAll(); return; }
        open(name);
      });
    });

    // Survol d'un lien simple (Rechercher / Contribuer) ou sortie de la zone
    // nav+panneaux : on referme, pour éviter qu'un panneau reste ouvert
    // quand l'utilisateur est passé à autre chose.
    root.addEventListener('mouseleave', closeAll);

    // Clic sur l'overlay (en dehors du panneau) : referme.
    overlay.addEventListener('click', closeAll);

    // Touche Échap : referme (accessibilité clavier).
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAll();
    });
  }

  /** Menu mobile (hamburger) : liste simple, pas de mega menu sur petit écran. */
  function initMobileNav() {
    const toggle = document.getElementById('mobile-nav-toggle');
    const nav = document.getElementById('mobile-nav');
    const headerEl = document.getElementById('site-header-el');
    if (!toggle || !nav) return;
    // Le header s'étale sur UNE ou DEUX lignes selon la largeur (logo+bouton,
    // puis éventuellement "Se connecter"/"Code source" qui passe à la ligne
    // suivante sur mobile) — une hauteur fixe en CSS (--header-height) ne
    // convient pas ici, elle avait d'ailleurs été calée pour le header à une
    // seule ligne et faisait recouvrir la 2e ligne par ce panneau (bug
    // remonté par un utilisateur : les boutons "Se connecter"/"Code source"
    // disparaissaient derrière le panneau plein écran). On mesure donc la
    // vraie hauteur du header à l'ouverture.
    function positionPanel() {
      if (!headerEl) return;
      const bottom = headerEl.getBoundingClientRect().bottom;
      nav.style.top = Math.max(0, Math.round(bottom)) + 'px';
    }
    toggle.addEventListener('click', () => {
      const isHidden = nav.hasAttribute('hidden');
      if (isHidden) {
        positionPanel();
        nav.removeAttribute('hidden');
        toggle.setAttribute('aria-expanded', 'true');
      } else {
        nav.setAttribute('hidden', '');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
    // Rotation d'écran pendant que le panneau est ouvert : la hauteur du
    // header peut changer (passage 1 ligne <-> 2 lignes), on recale.
    window.addEventListener('resize', () => {
      if (!nav.hasAttribute('hidden')) positionPanel();
    });
    // Échap referme, comme le mega menu desktop (cohérence clavier).
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !nav.hasAttribute('hidden')) {
        nav.setAttribute('hidden', '');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /** Marque le lien de nav correspondant à la page courante (soulignage actif). */
  function markActiveLink() {
    const path = window.location.pathname.replace(/index\.html$/, '');
    document.querySelectorAll('.mega-nav a, .mobile-nav a').forEach((a) => {
      const href = a.getAttribute('href') || '';
      if (href !== '/dptat-site/' && path.endsWith(href.replace(/^\//, ''))) {
        a.style.color = 'var(--color-accent)';
        a.style.fontWeight = '700';
      }
    });
  }

  /**
   * Mode hors-ligne : enregistre le service worker (sw.js) qui met en
   * cache l'app shell et le corpus JSON. Quand la connexion revient, on
   * lui demande de resynchroniser silencieusement les données en arrière-
   * plan (sans bloquer ni recharger la page).
   */
  function initOfflineMode() {
    if (!('serviceWorker' in navigator)) return;
    navigator.serviceWorker.register('/dptat-site/sw.js').catch(() => {
      // Hors du périmètre servi (ex. prévisualisation locale sans racine) :
      // on échoue silencieusement, le site reste utilisable en ligne.
    });
    window.addEventListener('online', () => {
      navigator.serviceWorker.controller && navigator.serviceWorker.controller.postMessage('resync');
    });
  }

  function init() {
    loadPartial('/dptat-site/assets/partials/header.html', 'site-header', () => {
      initMegaMenu();
      initMobileNav();
      markActiveLink();
      renderAccountWidget();
    });
    loadPartial('/dptat-site/assets/partials/footer.html', 'site-footer', () => {
      const yearEl = document.getElementById('footer-year');
      if (yearEl) yearEl.textContent = String(new Date().getFullYear());
    });
    initOfflineMode();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
