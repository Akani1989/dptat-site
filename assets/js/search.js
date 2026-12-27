/**
 * search.js — Interface de la page /recherche.html.
 * ---------------------------------------------------------------------
 * La logique d'indexation et de scoring vit maintenant dans
 * assets/js/legal-search-core.js (partagée avec l'assistant de recherche
 * conversationnel, /assistant.html). Ce fichier ne s'occupe plus que de
 * l'UI : formulaire, affichage des résultats, surlignage, URL partageable.
 *
 * QUAND MIGRER VERS AUTRE CHOSE :
 * Si le corpus grossit beaucoup au-delà de sa taille actuelle, remplacez
 * LegalSearchCore.runSearch() par un appel à un vrai moteur (Lunr.js /
 * Pagefind pour rester 100% statique, ou un backend avec recherche plein
 * texte si un serveur existe un jour). L'interface (#search-form,
 * #search-results) n'a pas besoin de changer.
 */

(function () {
  'use strict';

  const { normalize, tokenize, runSearch } = window.LegalSearchCore;

  /** Construit un court extrait autour de la première occurrence, avec surlignage. */
  function buildSnippet(content, words) {
    const normalized = normalize(content);
    let idx = -1;
    for (const w of words) {
      const i = normalized.indexOf(w);
      if (i !== -1 && (idx === -1 || i < idx)) idx = i;
    }
    const start = Math.max(0, (idx === -1 ? 0 : idx) - 80);
    const end = Math.min(content.length, start + 240);
    let snippet = (start > 0 ? '… ' : '') + content.slice(start, end) + (end < content.length ? ' …' : '');

    // Surlignage : on échappe le HTML puis on entoure chaque mot trouvé de <mark>.
    const escaped = snippet
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    let html = escaped;
    words.forEach((w) => {
      if (w.length < 2) return;
      const re = new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
      html = html.replace(re, '<mark>$1</mark>');
    });
    return html;
  }

  function renderResults(container, results, words, query) {
    if (!query) {
      container.innerHTML = '<p class="text-muted">Saisissez un ou plusieurs mots-clés pour commencer (ex : « président », « mariage », « lois »).</p>';
      return;
    }
    if (results.length === 0) {
      container.innerHTML = `<p class="text-muted">Aucun résultat pour « ${query} » dans le corpus actuellement chargé. Voir <a href="/dptat-site/sources.html">Sources</a> pour la liste des textes disponibles.</p>`;
      return;
    }
    container.innerHTML = results.map((r) => `
      <a href="${r.sourceHref}" class="card" style="display:block; margin-bottom:12px;">
        <div class="row gap-2" style="justify-content:space-between; flex-wrap:wrap;">
          <span style="font-weight:700; font-size:13.5px;">${r.num} <span class="text-muted" style="font-weight:500;">— ${r.sectionLabel}</span></span>
          <span class="pill pill-muted">${r.sourceLabel}</span>
        </div>
        <p style="margin:8px 0 0; font-size:13.5px; line-height:1.6;">${buildSnippet(r.content, words)}</p>
      </a>
    `).join('');
  }

  async function init() {
    const form = document.getElementById('search-form');
    const input = document.getElementById('search-input');
    const results = document.getElementById('search-results');
    const status = document.getElementById('search-status');
    if (!form || !input || !results) return;

    status.textContent = 'Chargement du corpus…';
    const index = await window.LegalSearchCore.buildIndex();
    status.textContent = `${index.length} articles indexés sur l'ensemble des textes disponibles.`;

    function doSearch() {
      const query = input.value.trim();
      const words = tokenize(query);
      const found = runSearch(index, query);
      renderResults(results, found, words, query);
      // On garde l'état de la recherche dans l'URL, pour pouvoir partager un lien.
      const url = new URL(window.location.href);
      if (query) url.searchParams.set('q', query); else url.searchParams.delete('q');
      window.history.replaceState({}, '', url);
    }

    form.addEventListener('submit', (e) => { e.preventDefault(); doSearch(); });
    input.addEventListener('input', () => doSearch());

    // Pré-remplissage depuis ?q=... (ex : recherche lancée depuis la page d'accueil).
    const initialQuery = new URL(window.location.href).searchParams.get('q');
    if (initialQuery) {
      input.value = initialQuery;
      doSearch();
    } else {
      renderResults(results, [], [], '');
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
