/**
 * search.js — Moteur de recherche plein texte, 100% côté client.
 * ---------------------------------------------------------------------
 * Ce fichier alimente la page /recherche.html. Il n'y a AUCUN serveur de
 * recherche : tout le corpus (actuellement : Constitution intégrale +
 * Code civil intégral, ~2300 articles) est chargé en JSON et parcouru en
 * mémoire dans le navigateur. C'est volontairement simple :
 *
 *   - Suffisant pour quelques centaines d'articles (notre cas aujourd'hui).
 *   - Zéro dépendance, zéro coût d'hébergement, fonctionne même hors-ligne
 *     une fois les JSON mis en cache.
 *
 * QUAND MIGRER VERS AUTRE CHOSE :
 * Si le corpus grossit beaucoup (plusieurs milliers d'articles, plusieurs
 * codes complets), remplacez `runSearch()` par un appel à un vrai moteur
 * (ex : Lunr.js / Pagefind pour rester 100% statique, ou un backend avec
 * recherche plein texte type PostgreSQL `tsvector` / Meilisearch si un
 * serveur existe). L'interface (le <form id="search-form"> et la zone de
 * résultats #search-results) n'a pas besoin de changer : seule la fonction
 * runSearch() doit être remplacée.
 *
 * Algorithme actuel (volontairement simple et lisible) :
 *   1. On découpe la requête en mots (≥ 2 caractères).
 *   2. Pour chaque article du corpus, on compte combien de mots de la
 *      requête apparaissent dans son contenu (insensible à la casse et
 *      aux accents).
 *   3. On trie les résultats par nombre de mots trouvés (score), puis on
 *      affiche un extrait avec les mots recherchés surlignés (<mark>).
 */

(function () {
  'use strict';

  /** Retire les accents pour une comparaison plus tolérante (naïve mais efficace en français). */
  function stripAccents(str) {
    return str.normalize('NFD').replace(/[̀-ͯ]/g, '');
  }

  function normalize(str) {
    return stripAccents(String(str || '').toLowerCase());
  }

  /** Construit l'index plein texte à partir des fichiers JSON du corpus. */
  async function buildIndex() {
    const sources = [
      { id: 'constitution', url: '/dptat-site/assets/data/constitution.json' },
      { id: 'code_civil', url: '/dptat-site/assets/data/code_civil.json' },
      { id: 'code_penal', url: '/dptat-site/assets/data/code_penal.json' },
      { id: 'auscgie', url: '/dptat-site/assets/data/auscgie.json' },
      { id: 'cpf', url: '/dptat-site/assets/data/cpf.json' },
      { id: 'foncier', url: '/dptat-site/assets/data/foncier.json' },
      { id: 'cgi', url: '/dptat-site/assets/data/cgi.json' },
      { id: 'cpp', url: '/dptat-site/assets/data/cpp.json' },
      { id: 'enfant', url: '/dptat-site/assets/data/enfant.json' },
      { id: 'marine_marchande', url: '/dptat-site/assets/data/marine_marchande.json' },
      { id: 'auscoop', url: '/dptat-site/assets/data/auscoop.json' },
      { id: 'travail', url: '/dptat-site/assets/data/travail.json' },
      { id: 'cima_traite', url: '/dptat-site/assets/data/cima_traite.json' },
      { id: 'cima_assurances', url: '/dptat-site/assets/data/cima_assurances.json' },
      { id: 'cpc', url: '/dptat-site/assets/data/cpc.json' },
      { id: 'aupsrve', url: '/dptat-site/assets/data/aupsrve.json' },
      { id: 'decentralisation', url: '/dptat-site/assets/data/decentralisation.json' },
      { id: 'audcg', url: '/dptat-site/assets/data/audcg.json' },
      { id: 'code_electoral', url: '/dptat-site/assets/data/code_electoral.json' },
      { id: 'aupcap', url: '/dptat-site/assets/data/aupcap.json' },
      { id: 'code_douanes', url: '/dptat-site/assets/data/code_douanes.json' },
      { id: 'aus', url: '/dptat-site/assets/data/aus.json' },
      { id: 'code_presse', url: '/dptat-site/assets/data/code_presse.json' },
      { id: 'code_sante_publique', url: '/dptat-site/assets/data/code_sante_publique.json' },
      { id: 'code_route', url: '/dptat-site/assets/data/code_route.json' },
      { id: 'code_minier', url: '/dptat-site/assets/data/code_minier.json' },
      { id: 'code_minier_modif_2003', url: '/dptat-site/assets/data/code_minier_modif_2003.json' },
      { id: 'auctmr', url: '/dptat-site/assets/data/auctmr.json' },
      { id: 'aua', url: '/dptat-site/assets/data/aua.json' },
      { id: 'mediation', url: '/dptat-site/assets/data/mediation.json' },
      { id: 'audcif', url: '/dptat-site/assets/data/audcif.json' },
      { id: 'sycebnl', url: '/dptat-site/assets/data/sycebnl.json' },
    ];

    const entries = [];
    for (const src of sources) {
      const res = await fetch(src.url);
      if (!res.ok) continue;
      const data = await res.json();
      (data.sections || []).forEach((section) => {
        (section.articles || []).forEach((art) => {
          entries.push({
            sourceId: data.sourceId,
            sourceLabel: data.shortTitle || data.title,
            sourceHref: `/sources.html#${data.sourceId}`,
            sectionLabel: section.label,
            num: art.num,
            content: art.content,
            normalizedContent: normalize(art.content),
          });
        });
      });
    }
    return entries;
  }

  /**
   * Mots-outils français très fréquents (articles, prépositions, pronoms…).
   * À mesure que le corpus a grossi (plusieurs dizaines de milliers d'articles,
   * dont certains textes très longs comme le CGI ou le Code des assurances
   * CIMA), un mot-outil comme « des » ou « non » peut apparaître des centaines
   * de fois dans UN SEUL document et dominer le score par simple comptage
   * d'occurrences — noyant une expression propre à un texte beaucoup plus
   * court (ex : « registre des donateurs », « entité à but non lucratif »,
   * propres au SYCEBNL). On les retire donc du calcul de score quand la
   * requête contient aussi des mots plus significatifs, sans jamais les
   * retirer complètement (si la requête ne contient QUE des mots-outils, ou
   * aucun mot de 2 caractères ou plus, la recherche les utilise quand même,
   * pour ne jamais renvoyer "aucun résultat" par excès de filtrage).
   */
  const STOPWORDS = new Set([
    'de', 'des', 'du', 'un', 'une', 'et', 'ou', 'non', 'a', 'au', 'aux', 'en',
    'par', 'pour', 'sur', 'dans', 'que', 'qui', 'est', 'sont', 'se', 'ce',
    'ces', 'cette', 'il', 'elle', 'ils', 'elles', 'avec', 'sans', 'ne', 'pas',
    'plus', 'tout', 'toute', 'toutes', 'tous', 'ete', 'etre', 'avoir', 'ont',
    'leur', 'leurs', 'son', 'sa', 'ses', 'mais', 'donc', 'or', 'ni', 'car',
    'comme', 'ainsi', 'selon', 'entre', 'sous', 'vers', 'chez', 'dont', 'la',
    'le', 'les',
  ]);

  /** Découpe une requête en mots significatifs. */
  function tokenize(query) {
    const all = normalize(query)
      .split(/[^a-z0-9àâäéèêëïîôöùûüç']+/i)
      .filter((w) => w.length >= 2);
    const meaningful = all.filter((w) => !STOPWORDS.has(w));
    return meaningful.length > 0 ? meaningful : all;
  }

  /** Cherche dans l'index et renvoie les résultats triés par pertinence. */
  function runSearch(index, query) {
    const words = tokenize(query);
    if (words.length === 0) return [];

    const scored = [];
    for (const entry of index) {
      let score = 0;
      for (const w of words) {
        // On compte les occurrences, pas seulement la présence : un mot
        // répété plusieurs fois dans un article est un signal plus fort.
        const matches = entry.normalizedContent.split(w).length - 1;
        score += matches;
      }
      if (score > 0) scored.push({ entry, score });
    }
    scored.sort((a, b) => b.score - a.score);
    return scored.slice(0, 40).map((s) => s.entry);
  }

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
      container.innerHTML = `<p class="text-muted">Aucun résultat pour « ${query} » dans le corpus actuellement chargé (Constitution + Code civil + Code pénal + AUSCGIE + Code des personnes et de la famille + Code foncier et domanial + Code général des impôts + Code de procédure pénale + Code de l'enfant + Code de la marine marchande + AUSCOOP + Code du travail + Traité CIMA + Code des assurances CIMA + Code de procédure civile + AUPSRVE + Décentralisation et libertés locales + AUDCG + Code électoral + AUPCAP).</p>`;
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
    const index = await buildIndex();
    status.textContent = `${index.length} articles indexés (Constitution + Code civil + Code pénal + AUSCGIE + Code des personnes et de la famille + Code foncier et domanial + Code général des impôts + Code de procédure pénale + Code de l'enfant + Code de la marine marchande + AUSCOOP + Code du travail + Traité CIMA + Code des assurances CIMA + Code de procédure civile + AUPSRVE + Décentralisation et libertés locales + AUDCG + Code électoral + AUPCAP).`;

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
