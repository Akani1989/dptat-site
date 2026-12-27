/**
 * assistant.js — Assistant de recherche conversationnel (/assistant.html).
 * ---------------------------------------------------------------------
 * Ce n'est PAS un chatbot IA générative : aucun texte n'est généré ni
 * reformulé. L'interface est conversationnelle (façon chat), mais chaque
 * réponse se contente de chercher dans le corpus réel (via
 * assets/js/legal-search-core.js, le même moteur que /recherche.html) et
 * d'afficher les articles trouvés, mot pour mot, avec leur source. Si rien
 * n'est trouvé, l'assistant le dit clairement plutôt que d'inventer une
 * réponse. Ce choix est délibéré : respecter la règle du projet « jamais
 * de texte de loi inventé » tout en gardant le site 100% statique, sans
 * serveur et sans coût (pas de clé API, pas de proxy).
 *
 * Pour en faire un jour un vrai chatbot génératif (réponses en langage
 * naturel, reformulation, synthèse), il faudrait un backend qui appelle
 * un modèle de langage — ce qui romprait la promesse "zéro serveur,
 * gratuit" de ce dépôt. Voir tools/mcp_server pour l'équivalent côté
 * assistants IA externes (Claude Desktop, etc.), qui lui aussi ne fait
 * que restituer le corpus tel quel, jamais le reformuler.
 */

(function () {
  'use strict';

  const STARTERS = [
    'Licenciement abusif',
    'Garde à vue',
    'Résiliation de bail',
    'Pension alimentaire',
    'Succession',
    'Création d\u2019entreprise',
  ];

  const NO_LEGAL_WORDS_MSG =
    'Je n\u2019ai pas trouvé de mots-clés exploitables dans votre question. Essayez avec des mots plus précis (ex : « licenciement », « bail », « garde à vue », « succession »).';

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  /** Extrait plus large que celui de /recherche.html : on est dans une conversation, le lecteur veut du contexte. */
  function buildExcerpt(content, words, maxLen) {
    const normalized = window.LegalSearchCore.normalize(content);
    let idx = -1;
    for (const w of words) {
      const i = normalized.indexOf(w);
      if (i !== -1 && (idx === -1 || i < idx)) idx = i;
    }
    const start = Math.max(0, (idx === -1 ? 0 : idx) - 60);
    const end = Math.min(content.length, start + maxLen);
    let snippet = (start > 0 ? '… ' : '') + content.slice(start, end) + (end < content.length ? ' …' : '');
    let html = escapeHtml(snippet);
    words.forEach((w) => {
      if (w.length < 2) return;
      const re = new RegExp('(' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
      html = html.replace(re, '<mark>$1</mark>');
    });
    return html;
  }

  /**
   * Étiquette de pertinence QUALITATIVE (jamais un pourcentage inventé — le
   * score interne de legal-search-core.js est un score de classement, pas
   * une probabilité calibrée : afficher "98%" donnerait une fausse précision
   * scientifique à un simple tri). On calcule trois paliers à partir de
   * deux signaux réels : le score du résultat RELATIF au meilleur résultat
   * de cette recherche, et la couverture des mots de la requête (tous
   * trouvés ou seulement une partie).
   */
  function relevanceTier(result, words, topScore) {
    const fullCoverage = result._matchDistinct >= words.length;
    const ratio = topScore > 0 ? result._matchScore / topScore : 1;
    if (fullCoverage && ratio >= 0.6) return { cls: 'high', label: 'Pertinence élevée' };
    if (ratio >= 0.3) return { cls: 'medium', label: 'Pertinence moyenne' };
    return { cls: 'low', label: 'Pertinence faible' };
  }

  function scrollToBottom(log) {
    log.scrollTop = log.scrollHeight;
    log.closest('main') && window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
  }

  function appendUserMessage(log, text) {
    const row = document.createElement('div');
    row.className = 'chat-msg user';
    row.innerHTML = `<div class="chat-bubble"><p>${escapeHtml(text)}</p></div>`;
    log.appendChild(row);
  }

  function appendBotMessage(log, htmlContent) {
    const row = document.createElement('div');
    row.className = 'chat-msg bot';
    row.innerHTML = `<div class="chat-bubble">${htmlContent}</div>`;
    log.appendChild(row);
    return row;
  }

  function renderAnswer(query, words, results) {
    if (results.length === 0) {
      return `
        <p>Je n\u2019ai trouvé aucun article correspondant à « ${escapeHtml(query)} » dans le corpus actuellement disponible sur ce site.</p>
        <p>Je ne devine pas la réponse : il est possible que le texte concerné ne soit pas encore numérisé ici, ou qu\u2019il faille reformuler avec d\u2019autres mots. Vous pouvez aussi consulter <a href="/dptat-site/sources.html">la liste des textes disponibles</a> ou <a href="/dptat-site/annuaire.html">un avocat</a> pour votre situation précise.</p>
      `;
    }
    const top = results.slice(0, 5);
    const topScore = top[0]._matchScore || 0;
    const cards = top.map((r, i) => {
      const tier = relevanceTier(r, words, topScore);
      return `
      <a href="${r.sourceHref}" class="result-card${i === 0 ? ' is-top-result' : ''}">
        <div class="result-head">
          <span class="result-num">${escapeHtml(String(r.num))} <span class="result-section">— ${escapeHtml(r.sectionLabel)}</span></span>
          <span class="row gap-2" style="flex-wrap:nowrap;">
            <span class="relevance-pill ${tier.cls}">${tier.label}</span>
            <span class="result-source">${escapeHtml(r.sourceLabel)}</span>
          </span>
        </div>
        <p class="result-excerpt">${buildExcerpt(r.content, words, 320)}</p>
      </a>
    `;
    }).join('');
    const intro = top.length === 1
      ? 'Voici ce que dit le texte officiel à ce sujet :'
      : `Voici ${top.length} articles du corpus qui correspondent à votre question, du plus au moins pertinent :`;
    return `
      <p>${intro}</p>
      ${cards}
      <p style="margin-top:12px; font-size:12.5px; color:var(--color-ink-soft);">Ces extraits sont le texte exact de la loi, non reformulé. Cliquez sur un résultat pour voir la source complète.</p>
    `;
  }

  async function init() {
    const log = document.getElementById('chat-log');
    const chipsWrap = document.getElementById('starter-chips');
    const status = document.getElementById('chat-status');
    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');
    const send = document.getElementById('chat-send');
    if (!log || !form || !input || !send) return;

    const index = await window.LegalSearchCore.buildIndex();
    status.textContent = `${index.length} articles indexés — prêt à répondre.`;
    input.disabled = false;
    send.disabled = false;

    STARTERS.forEach((label) => {
      const chip = document.createElement('button');
      chip.type = 'button';
      chip.className = 'starter-chip';
      chip.textContent = label;
      chip.addEventListener('click', () => {
        input.value = label;
        form.requestSubmit();
      });
      chipsWrap.appendChild(chip);
    });

    appendBotMessage(log, '<p>Bonjour. Posez votre question sur le droit togolais, ou choisissez un sujet ci-dessous pour commencer.</p>');

    function autoResize() {
      input.style.height = 'auto';
      input.style.height = Math.min(120, input.scrollHeight) + 'px';
    }
    input.addEventListener('input', autoResize);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        form.requestSubmit();
      }
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const query = input.value.trim();
      if (!query) return;
      appendUserMessage(log, query);
      input.value = '';
      autoResize();
      chipsWrap.innerHTML = '';

      const words = window.LegalSearchCore.tokenize(query);
      if (words.length === 0) {
        appendBotMessage(log, `<p>${NO_LEGAL_WORDS_MSG}</p>`);
      } else {
        const results = window.LegalSearchCore.runSearch(index, query, { limit: 5 });
        appendBotMessage(log, renderAnswer(query, words, results));
      }
      scrollToBottom(log);
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
