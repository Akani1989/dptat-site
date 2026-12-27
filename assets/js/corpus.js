/**
 * corpus.js — Logique de la visionneuse de corpus (/sources.html).
 * ---------------------------------------------------------------------
 * Fonctionnement :
 *   - Charge la liste des sources disponibles (actuellement : Constitution
 *     et Code civil) depuis assets/data/*.json.
 *   - Affiche un sélecteur de source, un sommaire cliquable (sections),
 *     et le contenu des articles de la section sélectionnée.
 *   - Les sections sans contenu encore découpé sont affichées mais
 *     désactivées (jamais de contenu inventé pour les combler).
 *   - L'état (source + section choisies) est répercuté dans l'URL
 *     (#source=...&section=...) pour permettre de partager un lien direct
 *     vers un article (ex : /sources.html#constitution:main-1).
 *
 * Pour ajouter une nouvelle source (ex: Code du travail une fois parsé) :
 *   1. Générer un fichier assets/data/<id>.json avec la même forme que
 *      constitution.json / code_civil.json (voir docs/ARCHITECTURE.md).
 *   2. L'ajouter au tableau SOURCES ci-dessous.
 *   C'est tout : le reste de la page (sélecteur, sommaire, articles)
 *   s'adapte automatiquement.
 */

(function () {
  'use strict';

  // Liste canonique partagée — voir assets/js/sources-data.js (chargé avant
  // ce fichier dans sources.html).
  const SOURCES = window.DPTA_SOURCES;

  let dataBySource = {};
  let currentSourceId = null;
  let currentSectionId = null;
  // Texte de recherche "dans ce document" en cours (vide = navigation normale
  // section par section). Voir searchWithinDocument() plus bas.
  let inDocQuery = '';

  function normalize(s) {
    return (s || '').toString().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  function parseHash() {
    // Format attendu : #sourceId  ou  #sourceId:sectionId
    const raw = (window.location.hash || '').replace(/^#/, '');
    const [sourceId, sectionId] = raw.split(':');
    return { sourceId: sourceId || null, sectionId: sectionId || null };
  }

  function updateHash() {
    window.location.hash = currentSectionId
      ? `${currentSourceId}:${currentSectionId}`
      : currentSourceId;
  }

  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([k, v]) => {
      if (k === 'text') node.textContent = v;
      else if (k === 'html') node.innerHTML = v;
      else node.setAttribute(k, v);
    });
    (children || []).forEach((c) => node.appendChild(c));
    return node;
  }

  function renderSourceSelect(select) {
    select.innerHTML = '';
    SOURCES.forEach((s) => {
      const opt = el('option', { value: s.id, text: s.label });
      select.appendChild(opt);
    });
    select.value = currentSourceId;
  }

  function renderSummary(container, data) {
    container.innerHTML = '';
    data.sections.forEach((section) => {
      const isActive = section.id === currentSectionId;
      const btn = el('button', {
        type: 'button',
        class: 'mega-row' + (section.available ? '' : ' is-locked'),
        style: `width:100%; text-align:left; border:1px solid ${isActive ? 'var(--color-accent)' : 'transparent'}; background:${isActive ? '#e8f1fb' : 'transparent'}; opacity:1; transform:none;`,
      });
      btn.innerHTML = `
        <span style="flex:1; font-size:12.5px; font-weight:600; color:${section.available ? (isActive ? 'var(--color-accent)' : 'var(--color-ink)') : 'var(--color-faint)'};">${section.label}</span>
        ${section.available ? '' : '<span class="pill pill-muted" style="font-size:10px;">verrouillé</span>'}
      `;
      if (section.available) {
        btn.addEventListener('click', () => {
          currentSectionId = section.id;
          // Cliquer sur une section du sommaire reprend la navigation normale,
          // on quitte donc le mode "recherche dans ce texte" s'il était actif.
          if (inDocQuery) {
            inDocQuery = '';
            const input = document.getElementById('in-doc-search');
            const clearBtn = document.getElementById('in-doc-search-clear');
            if (input) input.value = '';
            if (clearBtn) clearBtn.hidden = true;
          }
          updateHash();
          render();
        });
      }
      container.appendChild(btn);
    });
  }

  /**
   * Bouton "★ favori" pour un article donné. Repose sur window.DPTAFavoris,
   * exposé par app.js (favoris + pseudo stockés en localStorage, pas de
   * backend). Si app.js n'est pas encore chargé pour une raison quelconque,
   * on renvoie un élément vide plutôt que de casser le rendu des articles.
   */
  function buildFavoriteButton(data, section, art) {
    const api = window.DPTAFavoris;
    if (!api) return el('span', {});

    const entry = {
      sourceId: currentSourceId,
      sourceLabel: data.shortTitle || data.title,
      sectionId: section.id,
      sectionLabel: section.label,
      articleNum: art.num,
      content: art.content,
    };

    const btn = el('button', {
      type: 'button',
      class: 'favori-star-btn',
      style: 'flex-shrink:0; border:none; background:none; cursor:pointer; padding:4px; line-height:0; color:var(--color-faint);',
    });

    function paint(isFav) {
      btn.setAttribute('aria-pressed', String(isFav));
      btn.setAttribute('aria-label', isFav ? 'Retirer des favoris' : 'Ajouter aux favoris');
      btn.title = isFav ? 'Retirer des favoris' : 'Ajouter aux favoris';
      btn.style.color = isFav ? '#d98c00' : 'var(--color-faint)';
      btn.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="${isFav ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 17.3l-5.4 3.2 1.4-6-4.6-4 6-.5L12 4l2.6 5.9 6 .5-4.6 4 1.4 6z"/></svg>`;
    }

    paint(api.isFavorite(entry.sourceId, entry.articleNum));

    btn.addEventListener('click', () => {
      api.toggleFavorite(entry, (result) => {
        if (result) paint(result.added);
      });
    });

    return btn;
  }

  function escapeRegExp(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  /**
   * Entoure de <mark> chaque occurrence (insensible à la casse, mais pas aux
   * accents — voir limitation documentée plus haut) de chacun des mots de
   * `words` dans `text`. `text` est d'abord échappé en HTML pour éviter
   * toute injection, donc le résultat est du HTML sûr à injecter directement.
   */
  function highlightWords(text, words) {
    const escaped = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    if (!words.length) return escaped;
    const pattern = new RegExp('(' + words.map(escapeRegExp).join('|') + ')', 'gi');
    return escaped.replace(pattern, '<mark>$1</mark>');
  }

  /**
   * Recherche "dans ce texte" (toutes sections confondues du document
   * actuellement ouvert) : simple filtre AND sur les mots tapés, insensible
   * à la casse et aux accents pour la correspondance (via normalize()).
   * Ne fabrique ni ne reformule jamais le contenu des articles : affiche le
   * texte réel, juste surligné et filtré.
   */
  function searchWithinDocument(container, data, query) {
    const rawWords = query.trim().split(/\s+/).filter(Boolean);
    const normWords = rawWords.map(normalize);

    const matches = [];
    data.sections.forEach((section) => {
      if (!section.available) return;
      section.articles.forEach((art) => {
        const hayContent = normalize(art.content);
        const hayNum = normalize(art.num);
        const ok = normWords.every((w) => hayContent.includes(w) || hayNum.includes(w));
        if (ok) matches.push({ section, art });
      });
    });

    const status = document.getElementById('in-doc-search-status');
    if (status) {
      status.textContent = matches.length
        ? `${matches.length} article${matches.length > 1 ? 's' : ''} trouvé${matches.length > 1 ? 's' : ''} dans « ${data.shortTitle || data.title} ».`
        : `Aucun article de « ${data.shortTitle || data.title} » ne contient tous ces mots.`;
    }

    container.innerHTML = '';
    if (!matches.length) {
      container.innerHTML = `
        <div style="padding:40px 28px; border:1px dashed var(--color-border-strong); border-radius:14px; text-align:center; color:var(--color-faint);">
          Aucun résultat dans ce document pour « ${query.replace(/</g, '&lt;')} ». Essayez un autre mot, ou utilisez
          <a href="/dptat-site/recherche.html?q=${encodeURIComponent(query)}">la recherche sur l'ensemble du corpus</a>.
        </div>`;
      return;
    }

    const list = el('div', { style: 'display:flex; flex-direction:column; gap:22px;' });
    matches.forEach(({ section, art }) => {
      const row = el('div', { style: 'display:flex; gap:16px; align-items:flex-start; flex-wrap:wrap;' });
      // Largeur FIXE (min ET max) : sans max-width, le libellé de section
      // (potentiellement long, ex. "LIVRE PREMIER : DES PERSONNES — TITRE
      // II : DES ACTES DE L'ETAT CIVIL") forçait cette colonne à s'élargir
      // bien au-delà de 92px — malgré le white-space:normal sur la pilule —
      // et écrasait l'extrait de texte dans une colonne minuscule sur
      // mobile (bug trouvé via une capture d'écran de l'utilisateur).
      const labelCol = el('span', { style: 'width:110px; min-width:110px; max-width:110px; flex-shrink:0; display:flex; flex-direction:column; gap:3px;' });
      labelCol.appendChild(el('span', { style: 'font-size:13px; font-weight:700; color:var(--color-accent); font-style:italic;', text: art.num }));
      labelCol.appendChild(el('span', { class: 'pill pill-muted', style: 'font-size:10px; white-space:normal; line-height:1.3;', text: section.label }));
      row.appendChild(labelCol);
      const p = el('p', { style: 'margin:0; font-size:14.5px; line-height:1.65; flex:1; min-width:200px;', html: highlightWords(art.content, rawWords) });
      row.appendChild(p);
      if (art.needsReview) {
        row.appendChild(el('span', { class: 'pill pill-muted', text: 'à vérifier' }));
      }
      row.appendChild(buildFavoriteButton(data, section, art));
      list.appendChild(row);
    });
    container.appendChild(list);
  }

  function renderArticles(container, data) {
    const section = data.sections.find((s) => s.id === currentSectionId);
    container.innerHTML = '';
    if (!section || !section.available) {
      container.innerHTML = `
        <div style="padding:40px 28px; border:1px dashed var(--color-border-strong); border-radius:14px; text-align:center; color:var(--color-faint);">
          Section non encore chargée dans ce test. Le texte existe dans le document source mais n'a pas encore été découpé en articles.
        </div>`;
      return;
    }
    const header = el('div', {
      style: 'padding:12px 18px; background:var(--color-accent); color:#fff; font-size:13.5px; font-weight:700; border-radius:4px; margin-bottom:20px;',
      text: section.label,
    });
    container.appendChild(header);

    const list = el('div', { style: 'display:flex; flex-direction:column; gap:22px;' });
    // Sous-en-têtes Chapitre/Section : uniquement pour les sources qui portent
    // cette granularité (ex: Code civil). Absent (undefined) pour la
    // Constitution, qui n'a pas de niveau Chapitre/Section dans son JSON —
    // dans ce cas lastChapitre/lastSection restent undefined et aucun
    // sous-en-tête n'est jamais inséré (comportement inchangé).
    let lastChapitre = undefined;
    let lastSection = undefined;
    section.articles.forEach((art) => {
      if (art.chapitre !== undefined && art.chapitre !== lastChapitre) {
        lastChapitre = art.chapitre;
        lastSection = undefined; // un nouveau chapitre efface la section en cours
        if (lastChapitre) {
          list.appendChild(el('div', {
            style: 'margin-top:8px; font-size:12.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.03em; color:var(--color-ink-soft); border-bottom:1px solid var(--color-border); padding-bottom:6px;',
            text: lastChapitre,
          }));
        }
      }
      if (art.section !== undefined && art.section !== lastSection) {
        lastSection = art.section;
        if (lastSection) {
          list.appendChild(el('div', {
            style: 'font-size:12px; font-weight:600; color:var(--color-faint); margin-top:-4px;',
            text: lastSection,
          }));
        }
      }
      const row = el('div', { style: 'display:flex; gap:16px; align-items:flex-start;' });
      row.appendChild(el('span', {
        style: 'min-width:92px; flex-shrink:0; font-size:13px; font-weight:700; color:var(--color-accent); font-style:italic;',
        text: art.num,
      }));
      const p = el('p', { style: 'margin:0; font-size:14.5px; line-height:1.65; flex:1;' });
      p.textContent = art.content;
      row.appendChild(p);
      if (art.needsReview) {
        row.appendChild(el('span', { class: 'pill pill-muted', text: 'à vérifier' }));
      }
      row.appendChild(buildFavoriteButton(data, section, art));
      list.appendChild(row);
    });
    container.appendChild(list);
  }

  /**
   * Trouve une URL http(s) exploitable dans les métadonnées de provenance
   * d'une source (meta.source_url en priorité, sinon la première URL
   * trouvée dans un champ texte comme meta.source). Ne fabrique jamais de
   * lien : si rien n'est trouvé, on l'affiche simplement.
   */
  function findSourceUrl(meta) {
    if (!meta) return null;
    if (meta.source_url) return meta.source_url;
    const urlPattern = /https?:\/\/[^\s)»"']+/;
    for (const val of Object.values(meta)) {
      if (typeof val === 'string') {
        const match = val.match(urlPattern);
        if (match) return match[0].replace(/[.,;]+$/, '');
      }
    }
    return null;
  }

  function renderOriginalDocLink(data) {
    const el = document.getElementById('source-original-doc');
    if (!el) return;
    const meta = data.meta;
    const url = findSourceUrl(meta);
    const checksum = meta && meta.checksum_sha256;

    if (!url && !checksum) { el.innerHTML = ''; return; }

    let html = '';
    if (url) {
      html += `<a href="${url}" target="_blank" rel="noopener noreferrer" style="font-size:12.5px; font-weight:600; display:inline-flex; align-items:center; gap:6px;">`
        + `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6"/><path d="M10 14 21 3"/></svg>`
        + `Consulter le document officiel d'origine</a>`;
    } else {
      html += `<span style="font-size:12px; color:var(--color-faint); font-style:italic;">Aucun lien externe stable trouvé vers ce document.</span>`;
    }
    if (checksum) {
      html += `<div style="font-size:11px; font-family:monospace; color:var(--color-faint); margin-top:3px; word-break:break-all;">SHA-256 : ${checksum}</div>`;
    }
    el.innerHTML = html;
  }

  function render() {
    const data = dataBySource[currentSourceId];
    if (!data) return;

    document.getElementById('source-title').textContent = data.title;
    document.getElementById('source-subtitle').textContent = data.subtitle || '';
    document.getElementById('source-breadcrumb').textContent = data.shortTitle;
    document.getElementById('source-provenance').textContent = data.provenance || '';
    renderOriginalDocLink(data);

    if (!currentSectionId || !data.sections.some((s) => s.id === currentSectionId)) {
      const firstAvailable = data.sections.find((s) => s.available);
      currentSectionId = firstAvailable ? firstAvailable.id : data.sections[0].id;
    }

    renderSummary(document.getElementById('source-summary'), data);
    if (inDocQuery) {
      searchWithinDocument(document.getElementById('source-articles'), data, inDocQuery);
    } else {
      const status = document.getElementById('in-doc-search-status');
      if (status) status.textContent = '';
      renderArticles(document.getElementById('source-articles'), data);
    }
  }

  async function init() {
    const select = document.getElementById('source-select');
    renderSourceSelect(select);

    for (const s of SOURCES) {
      const res = await fetch(s.url);
      dataBySource[s.id] = await res.json();
    }

    const fromHash = parseHash();
    currentSourceId = (fromHash.sourceId && dataBySource[fromHash.sourceId]) ? fromHash.sourceId : SOURCES[0].id;
    currentSectionId = fromHash.sectionId;
    select.value = currentSourceId;

    select.addEventListener('change', () => {
      currentSourceId = select.value;
      currentSectionId = null; // on repart sur la première section disponible de la nouvelle source
      // On change de document : une recherche en cours portait sur l'ancien,
      // elle n'a plus de sens ici.
      inDocQuery = '';
      const inDocInputOnChange = document.getElementById('in-doc-search');
      const inDocClearOnChange = document.getElementById('in-doc-search-clear');
      if (inDocInputOnChange) inDocInputOnChange.value = '';
      if (inDocClearOnChange) inDocClearOnChange.hidden = true;
      updateHash();
      render();
    });

    const inDocInput = document.getElementById('in-doc-search');
    const inDocClear = document.getElementById('in-doc-search-clear');
    if (inDocInput) {
      inDocInput.addEventListener('input', () => {
        inDocQuery = inDocInput.value;
        if (inDocClear) inDocClear.hidden = !inDocQuery;
        render();
      });
    }
    if (inDocClear) {
      inDocClear.addEventListener('click', () => {
        inDocQuery = '';
        if (inDocInput) inDocInput.value = '';
        inDocClear.hidden = true;
        render();
        if (inDocInput) inDocInput.focus();
      });
    }

    window.addEventListener('hashchange', () => {
      const h = parseHash();
      if (h.sourceId && dataBySource[h.sourceId]) {
        currentSourceId = h.sourceId;
        select.value = currentSourceId;
      }
      currentSectionId = h.sectionId || currentSectionId;
      render();
    });

    render();
  }

  document.addEventListener('DOMContentLoaded', init);
})();
