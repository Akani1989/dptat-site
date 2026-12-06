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

  const SOURCES = [
    { id: 'constitution', url: '/dptat-site/assets/data/constitution.json', label: 'Constitution du 6 mai 2024 (complet)' },
    { id: 'code_civil', url: '/dptat-site/assets/data/code_civil.json', label: 'Code civil togolais (1956, intégral)' },
    { id: 'code_penal', url: '/dptat-site/assets/data/code_penal.json', label: 'Nouveau Code pénal (2015, intégral)' },
    { id: 'auscgie', url: '/dptat-site/assets/data/auscgie.json', label: 'AUSCGIE — OHADA, sociétés commerciales (2014, intégral)' },
    { id: 'cpf', url: '/dptat-site/assets/data/cpf.json', label: 'Code des personnes et de la famille (2012, intégral)' },
    { id: 'foncier', url: '/dptat-site/assets/data/foncier.json', label: 'Code foncier et domanial (2018, intégral)' },
    { id: 'cgi', url: '/dptat-site/assets/data/cgi.json', label: 'Code général des impôts + Livre des procédures fiscales (2025, intégral)' },
    { id: 'cpp', url: '/dptat-site/assets/data/cpp.json', label: 'Code de procédure pénale (1983, intégral)' },
    { id: 'enfant', url: '/dptat-site/assets/data/enfant.json', label: "Code de l'enfant (2007, intégral)" },
    { id: 'marine_marchande', url: '/dptat-site/assets/data/marine_marchande.json', label: 'Code de la marine marchande (2016, intégral)' },
    { id: 'auscoop', url: '/dptat-site/assets/data/auscoop.json', label: 'AUSCOOP — Acte uniforme OHADA sociétés coopératives (2010, intégral)' },
    { id: 'travail', url: '/dptat-site/assets/data/travail.json', label: 'Code du travail togolais (2021, intégral)' },
    { id: 'cima_traite', url: '/dptat-site/assets/data/cima_traite.json', label: 'Traité CIMA (1992, intégral)' },
    { id: 'cima_assurances', url: '/dptat-site/assets/data/cima_assurances.json', label: 'Code des assurances CIMA (2019, intégral)' },
    { id: 'cpc', url: '/dptat-site/assets/data/cpc.json', label: 'Code de procédure civile (2021, intégral)' },
    { id: 'aupsrve', url: '/dptat-site/assets/data/aupsrve.json', label: 'AUPSRVE — OHADA, voies d’exécution (2023, intégral)' },
    { id: 'decentralisation', url: '/dptat-site/assets/data/decentralisation.json', label: 'Décentralisation et libertés locales (2019, intégral)' },
    { id: 'audcg', url: '/dptat-site/assets/data/audcg.json', label: 'AUDCG — OHADA, droit commercial général (2010, intégral)' },
    { id: 'code_electoral', url: '/dptat-site/assets/data/code_electoral.json', label: 'Code électoral (2024, intégral)' },
    { id: 'aupcap', url: '/dptat-site/assets/data/aupcap.json', label: 'AUPCAP — OHADA, procédures collectives (2015, intégral)' },
    { id: 'code_douanes', url: '/dptat-site/assets/data/code_douanes.json', label: 'Code des douanes du Togo (2018, intégral)' },
    { id: 'aus', url: '/dptat-site/assets/data/aus.json', label: 'AUS — OHADA, sûretés (2010, intégral)' },
    { id: 'code_presse', url: '/dptat-site/assets/data/code_presse.json', label: 'Code de la presse et de la communication (2020, intégral)' },
    { id: 'code_sante_publique', url: '/dptat-site/assets/data/code_sante_publique.json', label: 'Code de la santé publique (2009, intégral)' },
    { id: 'code_route', url: '/dptat-site/assets/data/code_route.json', label: 'Code de la route (2013, intégral)' },
    { id: 'code_minier', url: '/dptat-site/assets/data/code_minier.json', label: 'Code minier (1996, texte de base)' },
    { id: 'code_minier_modif_2003', url: '/dptat-site/assets/data/code_minier_modif_2003.json', label: 'Code minier — loi modificative (2003)' },
    { id: 'auctmr', url: '/dptat-site/assets/data/auctmr.json', label: 'OHADA — Transport de marchandises par route (2003, intégral)' },
    { id: 'aua', url: '/dptat-site/assets/data/aua.json', label: "OHADA — Droit de l'arbitrage (2017, intégral)" },
    { id: 'mediation', url: '/dptat-site/assets/data/mediation.json', label: 'OHADA — Médiation (2017, intégral)' },
    { id: 'audcif', url: '/dptat-site/assets/data/audcif.json', label: 'OHADA — Droit comptable et information financière (2017, intégral)' },
    { id: 'sycebnl', url: '/dptat-site/assets/data/sycebnl.json', label: 'OHADA — Système comptable des entités à but non lucratif (2022, Acte uniforme)' },
  ];

  let dataBySource = {};
  let currentSourceId = null;
  let currentSectionId = null;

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

  function render() {
    const data = dataBySource[currentSourceId];
    if (!data) return;

    document.getElementById('source-title').textContent = data.title;
    document.getElementById('source-subtitle').textContent = data.subtitle || '';
    document.getElementById('source-breadcrumb').textContent = data.shortTitle;
    document.getElementById('source-provenance').textContent = data.provenance || '';

    if (!currentSectionId || !data.sections.some((s) => s.id === currentSectionId)) {
      const firstAvailable = data.sections.find((s) => s.available);
      currentSectionId = firstAvailable ? firstAvailable.id : data.sections[0].id;
    }

    renderSummary(document.getElementById('source-summary'), data);
    renderArticles(document.getElementById('source-articles'), data);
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
      updateHash();
      render();
    });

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
