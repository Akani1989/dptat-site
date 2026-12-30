/**
 * legal-search-core.js — Moteur de recherche plein texte partagé.
 * ---------------------------------------------------------------------
 * Ce module factorise la logique utilisée à la fois par /recherche.html
 * (assets/js/search.js) et par l'assistant de recherche conversationnel
 * (/assistant.html, assets/js/assistant.js). Il n'y a AUCUN serveur : tout
 * le corpus est chargé en JSON et parcouru en mémoire dans le navigateur.
 *
 * Expose window.LegalSearchCore = { buildIndex, tokenize, runSearch,
 * normalize, SOURCES, findExactArticle }.
 *
 * HISTORIQUE DU SCORE (important pour un futur mainteneur) :
 * La première version du score comptait simplement, pour chaque mot de la
 * requête, le nombre brut d'occurrences dans le contenu de l'article, et
 * sommait ces comptes. Problème découvert en pratique : quelques articles
 * très longs (ex. un article de 47 000 caractères listant un plan
 * comptable dans le code des assurances CIMA, ou un article du Code
 * foncier plein de définitions) contiennent presque tous les mots
 * français usuels des dizaines de fois chacun, et dominaient donc le
 * classement sur presque n'importe quelle requête — noyant des articles
 * courts et bien plus pertinents.
 *
 * Le score ci-dessous corrige ça : on privilégie le nombre de MOTS
 * DISTINCTS de la requête trouvés dans l'article (plutôt que le compte
 * brut), on amortit le compte brut par un logarithme (la répétition reste
 * un signal, mais un signal faible), et on divise le tout par un
 * logarithme de la longueur de l'article (pénalise les textes
 * exceptionnellement longs sans punir un article normal de quelques
 * centaines de caractères). Résultat vérifié sur le corpus réel : les
 * articles-fleuves cessent de dominer, et des articles courts et
 * pertinents (ex. Code civil, bail à usage d'habitation) remontent.
 */
(function (global) {
  'use strict';

  function stripAccents(str) {
    return str.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  function normalize(str) {
    return stripAccents(String(str || '').toLowerCase());
  }

  // ATTENTION : cette liste est une copie distincte de window.DPTA_SOURCES
  // (assets/js/sources-data.js) — /recherche.html et /assistant.html ne
  // chargent pas sources-data.js, donc cette liste doit être tenue à jour
  // manuellement en parallèle à chaque nouvelle source. Oubli réel constaté
  // à l'intégration de la CIDE (§1.31, docs/ARCHITECTURE.md) : le texte
  // apparaissait bien dans /sources.html (qui lit sources-data.js) mais
  // restait introuvable par la recherche tant qu'il manquait ici.
  const SOURCES = [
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
    { id: 'cide', url: '/dptat-site/assets/data/cide.json' },
    { id: 'cerd', url: '/dptat-site/assets/data/cerd.json' },
    { id: 'pidesc', url: '/dptat-site/assets/data/pidesc.json' },
    { id: 'pidcp', url: '/dptat-site/assets/data/pidcp.json' },
    { id: 'cedef', url: '/dptat-site/assets/data/cedef.json' },
    { id: 'cat', url: '/dptat-site/assets/data/cat.json' },
    { id: 'crpd', url: '/dptat-site/assets/data/crpd.json' },
    { id: 'banjul', url: '/dptat-site/assets/data/banjul.json' },
    { id: 'maputo', url: '/dptat-site/assets/data/maputo.json' },
    { id: 'cadbe', url: '/dptat-site/assets/data/cadbe.json' },
    { id: 'oapi-bangui', url: '/dptat-site/assets/data/oapi_bangui.json' },
    { id: 'oapi-annexe1', url: '/dptat-site/assets/data/oapi_annexe1.json' },
    { id: 'oapi-annexe2', url: '/dptat-site/assets/data/oapi_annexe2.json' },
    { id: 'oapi-annexe3', url: '/dptat-site/assets/data/oapi_annexe3.json' },
  ];

  async function buildIndex() {
    const entries = [];
    for (const src of SOURCES) {
      const res = await fetch(src.url);
      if (!res.ok) continue;
      const data = await res.json();
      (data.sections || []).forEach((section) => {
        (section.articles || []).forEach((art) => {
          entries.push({
            sourceId: data.sourceId,
            sourceLabel: data.shortTitle || data.title,
            sourceHref: `/dptat-site/sources.html#${data.sourceId}`,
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

  const STOPWORDS = new Set([
    'de', 'des', 'du', 'un', 'une', 'et', 'ou', 'non', 'a', 'au', 'aux', 'en',
    'par', 'pour', 'sur', 'dans', 'que', 'qui', 'est', 'sont', 'se', 'ce',
    'ces', 'cette', 'il', 'elle', 'ils', 'elles', 'avec', 'sans', 'ne', 'pas',
    'plus', 'tout', 'toute', 'toutes', 'tous', 'ete', 'etre', 'avoir', 'ont',
    'leur', 'leurs', 'son', 'sa', 'ses', 'mais', 'donc', 'or', 'ni', 'car',
    'comme', 'ainsi', 'selon', 'entre', 'sous', 'vers', 'chez', 'dont', 'la',
    'le', 'les', 'je', 'tu', 'nous', 'vous', 'mon', 'ma', 'mes', 'ton', 'ta',
    'tes', 'notre', 'nos', 'votre', 'vos', 'est-ce', 'quoi', 'comment',
    'pourquoi', 'quand', 'ai', 'as', 'peut', 'peux', 'puis', 'suis', 'si',
  ]);

  function tokenize(query) {
    const all = normalize(query)
      .split(/[^a-z0-9àâäéèêëïîôöùûüç']+/i)
      .filter((w) => w.length >= 2);
    const meaningful = all.filter((w) => !STOPWORDS.has(w));
    return meaningful.length > 0 ? meaningful : all;
  }

  /**
   * Recherche dans l'index. Score = priorité au nombre de mots DISTINCTS de
   * la requête trouvés, amorti par un log(fréquence brute), le tout divisé
   * par log(longueur de l'article) pour ne pas laisser les textes-fleuves
   * dominer. Voir le commentaire en tête de fichier pour le détail.
   */
  function runSearch(index, query, opts) {
    const words = tokenize(query);
    if (words.length === 0) return [];
    const limit = (opts && opts.limit) || 40;
    const onlySourceId = opts && opts.sourceId;

    const scored = [];
    for (const entry of index) {
      if (onlySourceId && entry.sourceId !== onlySourceId) continue;
      let distinct = 0;
      let raw = 0;
      for (const w of words) {
        const matches = entry.normalizedContent.split(w).length - 1;
        if (matches > 0) {
          distinct += 1;
          raw += matches;
        }
      }
      if (distinct === 0) continue;
      const lengthPenalty = Math.log(10 + entry.normalizedContent.length);
      const score = (distinct * 3 + Math.log(1 + raw)) / lengthPenalty;
      scored.push({ entry, score, distinct });
    }
    scored.sort((a, b) => b.score - a.score || b.distinct - a.distinct);
    // On attache le score et le nombre de mots distincts trouvés à chaque
    // entrée retournée (sans rien retirer : /recherche.html continue de lire
    // les mêmes champs qu'avant). Ça sert à /assistant.html pour calculer une
    // pertinence RELATIVE au meilleur résultat — jamais un pourcentage de
    // confiance absolu, que ce score ne permet pas d'estimer honnêtement
    // (ce n'est pas une probabilité calibrée). Voir relevanceTier() dans
    // assets/js/assistant.js.
    return scored.slice(0, limit).map((s) => ({ ...s.entry, _matchScore: s.score, _matchDistinct: s.distinct }));
  }

  /** Essaie de trouver un article précis par code + numéro (ex: "code_civil", "1737"). */
  function findExactArticle(index, sourceId, num) {
    const target = String(num).trim().toLowerCase().replace(/^art(icle)?\.?\s*/i, '');
    return index.find((e) => e.sourceId === sourceId && String(e.num).trim().toLowerCase().replace(/^art(icle)?\.?\s*/i, '') === target);
  }

  global.LegalSearchCore = { buildIndex, tokenize, runSearch, normalize, SOURCES, findExactArticle };
})(window);
