/**
 * atelier.js — Logique de l'Atelier professionnel (/atelier.html).
 * ---------------------------------------------------------------------
 * Trois choses réellement fonctionnelles, pas des maquettes :
 *   1. Des onglets multi-documents : chaque onglet charge un vrai texte
 *      depuis assets/data/<id>.json (même corpus que /sources.html) et on
 *      peut en ouvrir plusieurs en parallèle.
 *   2. Un calculateur de délai basé sur les vraies règles de l'AUDCG
 *      (Actes uniformes OHADA, bail à usage professionnel — articles 123
 *      à 126, texte intégral cité dans assets/data/audcg.json). Pure
 *      arithmétique de dates, aucune valeur inventée.
 *   3. Un export PDF réel via window.print() + une feuille de style
 *      d'impression dédiée (pas de librairie PDF : juste le moteur
 *      d'impression du navigateur, qui propose "Enregistrer en PDF").
 *
 * Jamais de texte de loi inventé : tout le contenu affiché vient des
 * fichiers JSON du corpus réel (voir assets/data/*.json).
 */

(function () {
  'use strict';

  // Même liste que assets/js/corpus.js (gardée en double volontairement :
  // c'est une simple table de métadonnées statique, pas de logique).
  const SOURCES = [
    { id: 'constitution', url: '/dptat-site/assets/data/constitution.json', label: 'Constitution du 6 mai 2024' },
    { id: 'code_civil', url: '/dptat-site/assets/data/code_civil.json', label: 'Code civil togolais (1956)' },
    { id: 'code_penal', url: '/dptat-site/assets/data/code_penal.json', label: 'Nouveau Code pénal (2015)' },
    { id: 'auscgie', url: '/dptat-site/assets/data/auscgie.json', label: 'AUSCGIE — OHADA, sociétés commerciales (2014)' },
    { id: 'cpf', url: '/dptat-site/assets/data/cpf.json', label: 'Code des personnes et de la famille (2012)' },
    { id: 'foncier', url: '/dptat-site/assets/data/foncier.json', label: 'Code foncier et domanial (2018)' },
    { id: 'cgi', url: '/dptat-site/assets/data/cgi.json', label: 'Code général des impôts (2025)' },
    { id: 'cpp', url: '/dptat-site/assets/data/cpp.json', label: 'Code de procédure pénale (1983)' },
    { id: 'enfant', url: '/dptat-site/assets/data/enfant.json', label: "Code de l'enfant (2007)" },
    { id: 'marine_marchande', url: '/dptat-site/assets/data/marine_marchande.json', label: 'Code de la marine marchande (2016)' },
    { id: 'auscoop', url: '/dptat-site/assets/data/auscoop.json', label: 'AUSCOOP — OHADA, sociétés coopératives (2010)' },
    { id: 'travail', url: '/dptat-site/assets/data/travail.json', label: 'Code du travail togolais (2021)' },
    { id: 'cima_traite', url: '/dptat-site/assets/data/cima_traite.json', label: 'Traité CIMA (1992)' },
    { id: 'cima_assurances', url: '/dptat-site/assets/data/cima_assurances.json', label: 'Code des assurances CIMA (2019)' },
    { id: 'cpc', url: '/dptat-site/assets/data/cpc.json', label: 'Code de procédure civile (2021)' },
    { id: 'aupsrve', url: '/dptat-site/assets/data/aupsrve.json', label: 'AUPSRVE — OHADA, voies d’exécution (2023)' },
    { id: 'decentralisation', url: '/dptat-site/assets/data/decentralisation.json', label: 'Décentralisation et libertés locales (2019)' },
    { id: 'audcg', url: '/dptat-site/assets/data/audcg.json', label: 'AUDCG — OHADA, droit commercial général (2010)' },
    { id: 'code_electoral', url: '/dptat-site/assets/data/code_electoral.json', label: 'Code électoral (2024)' },
    { id: 'aupcap', url: '/dptat-site/assets/data/aupcap.json', label: 'AUPCAP — OHADA, procédures collectives (2015)' },
    { id: 'code_douanes', url: '/dptat-site/assets/data/code_douanes.json', label: 'Code des douanes du Togo (2018)' },
    { id: 'aus', url: '/dptat-site/assets/data/aus.json', label: 'AUS — OHADA, sûretés (2010)' },
    { id: 'code_presse', url: '/dptat-site/assets/data/code_presse.json', label: 'Code de la presse et de la communication (2020)' },
    { id: 'code_sante_publique', url: '/dptat-site/assets/data/code_sante_publique.json', label: 'Code de la santé publique (2009)' },
    { id: 'code_route', url: '/dptat-site/assets/data/code_route.json', label: 'Code de la route (2013)' },
    { id: 'code_minier', url: '/dptat-site/assets/data/code_minier.json', label: 'Code minier (1996)' },
    { id: 'code_minier_modif_2003', url: '/dptat-site/assets/data/code_minier_modif_2003.json', label: 'Code minier — loi modificative (2003)' },
    { id: 'auctmr', url: '/dptat-site/assets/data/auctmr.json', label: 'OHADA — Transport de marchandises par route (2003)' },
    { id: 'aua', url: '/dptat-site/assets/data/aua.json', label: "OHADA — Droit de l'arbitrage (2017)" },
    { id: 'mediation', url: '/dptat-site/assets/data/mediation.json', label: 'OHADA — Médiation (2017)' },
    { id: 'audcif', url: '/dptat-site/assets/data/audcif.json', label: 'OHADA — Droit comptable et information financière (2017)' },
    { id: 'sycebnl', url: '/dptat-site/assets/data/sycebnl.json', label: 'OHADA — SYCEBNL, entités à but non lucratif (2022)' },
  ];

  const dataCache = {}; // sourceId -> parsed JSON (mis en cache, partagé par tous les onglets)
  let tabs = [];         // [{ tabId, sourceId, sectionId }]
  let activeTabId = null;
  let nextTabId = 1;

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

  async function loadSource(sourceId) {
    if (dataCache[sourceId]) return dataCache[sourceId];
    const src = SOURCES.find((s) => s.id === sourceId);
    if (!src) throw new Error('Source inconnue : ' + sourceId);
    const res = await fetch(src.url);
    if (!res.ok) throw new Error('HTTP ' + res.status + ' sur ' + src.url);
    const json = await res.json();
    dataCache[sourceId] = json;
    return json;
  }

  // ------------------------------------------------------------------
  // Onglets
  // ------------------------------------------------------------------

  async function openTab(sourceId, sectionId) {
    const tabId = 'tab-' + (nextTabId++);
    const tab = { tabId, sourceId, sectionId: sectionId || null };
    tabs.push(tab);
    activeTabId = tabId;
    renderTabBar();
    renderActivePanel();
    try {
      const data = await loadSource(sourceId);
      if (!tab.sectionId) {
        const firstAvailable = data.sections.find((s) => s.available);
        tab.sectionId = firstAvailable ? firstAvailable.id : (data.sections[0] && data.sections[0].id);
      }
    } catch (err) {
      tab.error = err.message;
    }
    renderTabBar();
    renderActivePanel();
  }

  function closeTab(tabId) {
    const idx = tabs.findIndex((t) => t.tabId === tabId);
    if (idx === -1) return;
    tabs.splice(idx, 1);
    if (activeTabId === tabId) {
      activeTabId = tabs.length ? tabs[Math.max(0, idx - 1)].tabId : null;
    }
    renderTabBar();
    renderActivePanel();
  }

  function renderTabBar() {
    const bar = document.getElementById('atelier-tabs');
    if (!bar) return;
    bar.innerHTML = '';
    tabs.forEach((tab) => {
      const src = SOURCES.find((s) => s.id === tab.sourceId);
      const isActive = tab.tabId === activeTabId;
      const tabEl = el('button', {
        type: 'button',
        class: 'atelier-tab' + (isActive ? ' is-active' : ''),
      });
      const label = (src ? src.label.split(' — ')[0].split(' (')[0] : tab.sourceId);
      tabEl.appendChild(el('span', { text: label }));
      const closeBtn = el('span', { class: 'atelier-tab-close', 'aria-label': 'Fermer l’onglet', text: '×' });
      closeBtn.addEventListener('click', (e) => { e.stopPropagation(); closeTab(tab.tabId); });
      tabEl.appendChild(closeBtn);
      tabEl.addEventListener('click', () => { activeTabId = tab.tabId; renderTabBar(); renderActivePanel(); });
      bar.appendChild(tabEl);
    });

    const addBtn = el('button', { type: 'button', class: 'atelier-tab atelier-tab-add', 'aria-label': 'Ouvrir un nouveau texte', text: '+' });
    addBtn.addEventListener('click', openSourcePicker);
    bar.appendChild(addBtn);
  }

  function openSourcePicker() {
    const existing = document.getElementById('atelier-picker');
    if (existing) { existing.remove(); return; }
    const picker = el('div', { id: 'atelier-picker', class: 'card', style: 'position:absolute; z-index:40; margin-top:6px; max-height:360px; overflow:auto; width:340px; padding:8px;' });
    SOURCES.forEach((s) => {
      const row = el('button', {
        type: 'button',
        class: 'mega-row',
        style: 'width:100%; text-align:left; opacity:1; transform:none;',
      });
      row.innerHTML = '<span style="font-size:13px;">' + s.label + '</span>';
      row.addEventListener('click', () => {
        picker.remove();
        openTab(s.id, null);
      });
      picker.appendChild(row);
    });
    const bar = document.getElementById('atelier-tabs');
    bar.parentElement.style.position = 'relative';
    bar.parentElement.appendChild(picker);
    setTimeout(() => {
      document.addEventListener('click', function onDoc(e) {
        if (!picker.contains(e.target) && e.target.id !== 'atelier-picker') {
          picker.remove();
          document.removeEventListener('click', onDoc);
        }
      });
    }, 10);
  }

  // ------------------------------------------------------------------
  // Panneau actif : sommaire + articles (même logique que /sources.html)
  // ------------------------------------------------------------------

  function renderActivePanel() {
    const root = document.getElementById('atelier-panel');
    const breadcrumb = document.getElementById('atelier-breadcrumb');
    if (!root) return;

    const tab = tabs.find((t) => t.tabId === activeTabId);
    if (!tab) {
      root.innerHTML = '<div style="padding:60px 20px; text-align:center; color:var(--color-faint);">Aucun onglet ouvert. Cliquez sur « + » pour ouvrir un texte du corpus.</div>';
      if (breadcrumb) breadcrumb.textContent = '—';
      return;
    }

    if (tab.error) {
      root.innerHTML = '<div style="padding:40px 20px; color:var(--color-warning);">Erreur de chargement : ' + tab.error + '</div>';
      return;
    }

    const data = dataCache[tab.sourceId];
    if (!data) {
      root.innerHTML = '<div style="padding:40px 20px; color:var(--color-faint);">Chargement…</div>';
      return;
    }

    if (breadcrumb) breadcrumb.textContent = data.shortTitle || data.title;

    const layout = el('div', { class: 'row gap-6', style: 'align-items:flex-start; flex-wrap:wrap;' });

    const aside = el('aside', { style: 'flex:1 1 260px; min-width:220px; max-width:300px; border:1px solid var(--color-border); border-radius:14px; overflow:hidden;' });
    aside.appendChild(el('div', { style: 'padding:12px 16px; background:var(--color-bg-soft); border-bottom:1px solid var(--color-border);' }, [
      el('span', { class: 'eyebrow', text: 'Sommaire' }),
    ]));
    const summaryBox = el('div', { class: 'stack', style: 'padding:8px; gap:2px;' });
    data.sections.forEach((section) => {
      const isActive = section.id === tab.sectionId;
      const btn = el('button', {
        type: 'button',
        class: 'mega-row' + (section.available ? '' : ' is-locked'),
        style: `width:100%; text-align:left; border:1px solid ${isActive ? 'var(--color-accent)' : 'transparent'}; background:${isActive ? '#e8f1fb' : 'transparent'}; opacity:1; transform:none;`,
      });
      btn.innerHTML = `<span style="flex:1; font-size:12.5px; font-weight:600; color:${section.available ? (isActive ? 'var(--color-accent)' : 'var(--color-ink)') : 'var(--color-faint)'};">${section.label}</span>${section.available ? '' : '<span class="pill pill-muted" style="font-size:10px;">verrouillé</span>'}`;
      if (section.available) {
        btn.addEventListener('click', () => { tab.sectionId = section.id; renderActivePanel(); });
      }
      summaryBox.appendChild(btn);
    });
    aside.appendChild(summaryBox);
    layout.appendChild(aside);

    const main = el('div', { style: 'flex:999 1 420px; min-width:0;' });
    const section = data.sections.find((s) => s.id === tab.sectionId);
    if (!section || !section.available) {
      main.innerHTML = '<div style="padding:40px 28px; border:1px dashed var(--color-border-strong); border-radius:14px; text-align:center; color:var(--color-faint);">Section non encore découpée en articles dans le corpus.</div>';
    } else {
      main.appendChild(el('div', {
        style: 'padding:12px 18px; background:var(--color-accent); color:#fff; font-size:13.5px; font-weight:700; border-radius:4px; margin-bottom:18px;',
        text: section.label,
      }));
      const list = el('div', { style: 'display:flex; flex-direction:column; gap:20px;' });
      section.articles.forEach((art) => {
        const row = el('div', { style: 'display:flex; gap:14px; align-items:flex-start;' });
        row.appendChild(el('span', { style: 'min-width:86px; flex-shrink:0; font-size:13px; font-weight:700; color:var(--color-accent); font-style:italic;', text: art.num }));
        const p = el('p', { style: 'margin:0; font-size:14px; line-height:1.65; flex:1;' });
        p.textContent = art.content;
        row.appendChild(p);

        // Favori (réutilise le même moteur que /sources.html)
        if (window.DPTAFavoris) {
          const favBtn = el('button', { type: 'button', class: 'favori-star-btn', style: 'border:none; background:none; cursor:pointer; padding:4px; line-height:0;' });
          const entry = { sourceId: tab.sourceId, sourceLabel: data.shortTitle || data.title, sectionId: section.id, sectionLabel: section.label, articleNum: art.num, content: art.content };
          function paintFav(isFav) {
            favBtn.style.color = isFav ? '#d98c00' : 'var(--color-faint)';
            favBtn.title = isFav ? 'Retirer des favoris' : 'Ajouter aux favoris';
            favBtn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="${isFav ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 17.3l-5.4 3.2 1.4-6-4.6-4 6-.5L12 4l2.6 5.9 6 .5-4.6 4 1.4 6z"/></svg>`;
          }
          paintFav(window.DPTAFavoris.isFavorite(entry.sourceId, entry.articleNum));
          favBtn.addEventListener('click', () => window.DPTAFavoris.toggleFavorite(entry, (r) => r && paintFav(r.added)));
          row.appendChild(favBtn);
        }

        // Export PDF de cet article précis
        const printBtn = el('button', {
          type: 'button',
          class: 'favori-star-btn',
          title: 'Exporter cet article en PDF',
          style: 'border:none; background:none; cursor:pointer; padding:4px; line-height:0; color:var(--color-faint);',
        });
        printBtn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M6 9V2h12v7M6 18H4a1 1 0 0 1-1-1v-6a1 1 0 0 1 1-1h16a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1h-2M6 14h12v8H6z"/></svg>';
        printBtn.addEventListener('click', () => {
          exportArticlePDF({
            sourceTitle: data.title,
            sourceShort: data.shortTitle,
            provenance: data.provenance,
            sectionLabel: section.label,
            articleNum: art.num,
            content: art.content,
          });
        });
        row.appendChild(printBtn);

        list.appendChild(row);
      });
      main.appendChild(list);
    }
    layout.appendChild(main);

    root.innerHTML = '';
    root.appendChild(layout);
  }

  // ------------------------------------------------------------------
  // Export PDF — window.print() + feuille de style d'impression dédiée.
  // Pas de librairie : on remplit une zone cachée (#print-zone), on
  // l'affiche uniquement pour le média "print" via la classe body
  // .is-printing, puis on déclenche l'impression native du navigateur
  // (qui propose "Enregistrer au format PDF").
  // ------------------------------------------------------------------

  function printZoneHTML({ title, meta, body }) {
    return `
      <div style="font-size:11px; letter-spacing:0.06em; text-transform:uppercase; color:#555; margin-bottom:6px;">Droit Pour Tous Au Togo — document généré le ${new Date().toLocaleDateString('fr-FR')}</div>
      <h1 style="font-size:19px; margin:0 0 4px;">${title}</h1>
      <div style="font-size:12px; color:#444; margin-bottom:18px;">${meta}</div>
      <div style="font-size:14px; line-height:1.7;">${body}</div>
      <div style="margin-top:28px; padding-top:10px; border-top:1px solid #ccc; font-size:10.5px; color:#666;">
        Document informatif, sans valeur officielle. En cas de doute, seul le texte publié au Journal Officiel fait foi — voir /sources.html.
      </div>`;
  }

  function doPrint(html) {
    const zone = document.getElementById('print-zone');
    zone.innerHTML = html;
    document.body.classList.add('is-printing');
    window.print();
  }

  window.addEventListener('afterprint', () => {
    document.body.classList.remove('is-printing');
  });

  function exportArticlePDF({ sourceTitle, sourceShort, provenance, sectionLabel, articleNum, content }) {
    const html = printZoneHTML({
      title: (sourceShort || sourceTitle) + ' — ' + articleNum,
      meta: sectionLabel + (provenance ? ' · ' + provenance : ''),
      body: '<strong>' + articleNum + '.</strong> ' + escapeHTML(content),
    });
    doPrint(html);
  }

  function escapeHTML(s) {
    return String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  }

  // ------------------------------------------------------------------
  // Calculateur de délai — règles réelles AUDCG (bail à usage
  // professionnel), articles 123 à 126, texte intégral dans
  // assets/data/audcg.json (section audcg-s6).
  // ------------------------------------------------------------------

  function addMonths(date, months) {
    const d = new Date(date.getTime());
    const day = d.getDate();
    d.setDate(1);
    d.setMonth(d.getMonth() + months);
    const lastDay = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
    d.setDate(Math.min(day, lastDay));
    return d;
  }

  function fmtDate(d) {
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' });
  }

  function renderCalculator(container) {
    container.innerHTML = `
      <div class="stack gap-3">
        <div class="row gap-2" role="radiogroup" aria-label="Type de bail">
          <label class="row gap-1" style="font-size:13.5px;"><input type="radio" name="bail-type" value="determine" checked> Bail à durée déterminée</label>
          <label class="row gap-1" style="font-size:13.5px;"><input type="radio" name="bail-type" value="indetermine"> Bail à durée indéterminée</label>
        </div>

        <div id="calc-determine" class="stack gap-2">
          <label class="stack gap-1" style="font-size:13px;">
            Date d'expiration du bail
            <input type="date" id="calc-date-expiration" style="padding:9px 12px; border-radius:8px; border:1px solid var(--color-border-strong); font-family:inherit; font-size:14px;">
          </label>
          <p style="margin:0; font-size:12.5px; color:var(--color-muted);">Art. 124 AUDCG : le preneur doit demander le renouvellement au plus tard 3 mois avant l'expiration, sous peine de déchéance. Le bailleur doit répondre au plus tard 1 mois avant l'expiration (silence = acceptation tacite).</p>
        </div>

        <div id="calc-indetermine" class="stack gap-2" style="display:none;">
          <label class="stack gap-1" style="font-size:13px;">
            Date d'effet du congé souhaitée
            <input type="date" id="calc-date-effet" style="padding:9px 12px; border-radius:8px; border:1px solid var(--color-border-strong); font-family:inherit; font-size:14px;">
          </label>
          <p style="margin:0; font-size:12.5px; color:var(--color-muted);">Art. 125 AUDCG : le congé doit être signifié au moins 6 mois avant la date d'effet. Le preneur peut contester ce congé jusqu'à la date d'effet elle-même.</p>
        </div>

        <button type="button" id="calc-submit" class="btn btn-accent" style="align-self:flex-start;">Calculer la date limite</button>

        <div id="calc-result" style="display:none; padding:16px 18px; border-radius:12px; background:var(--color-success-bg); border:1px solid #cfead9;"></div>
      </div>`;

    const radios = container.querySelectorAll('input[name="bail-type"]');
    const determineBox = container.querySelector('#calc-determine');
    const indetermineBox = container.querySelector('#calc-indetermine');
    radios.forEach((r) => r.addEventListener('change', () => {
      const isDet = container.querySelector('input[name="bail-type"]:checked').value === 'determine';
      determineBox.style.display = isDet ? '' : 'none';
      indetermineBox.style.display = isDet ? 'none' : '';
      container.querySelector('#calc-result').style.display = 'none';
    }));

    container.querySelector('#calc-submit').addEventListener('click', () => {
      const isDet = container.querySelector('input[name="bail-type"]:checked').value === 'determine';
      const resultBox = container.querySelector('#calc-result');
      let html;
      let printBody;

      if (isDet) {
        const raw = container.querySelector('#calc-date-expiration').value;
        if (!raw) { resultBox.style.display = 'block'; resultBox.style.background = 'var(--color-warning-bg)'; resultBox.innerHTML = 'Indiquez une date d’expiration.'; return; }
        const expiration = new Date(raw + 'T00:00:00');
        const deadlinePreneur = addMonths(expiration, -3);
        const deadlineBailleur = addMonths(expiration, -1);
        html = `
          <p style="margin:0 0 8px; font-weight:700;">Date limite pour demander le renouvellement : ${fmtDate(deadlinePreneur)}</p>
          <p style="margin:0; font-size:13px; color:var(--color-ink-soft);">Le bailleur doit répondre au plus tard le ${fmtDate(deadlineBailleur)} (son silence après cette date vaut acceptation du principe du renouvellement — Art. 124 AUDCG).</p>`;
        printBody = 'Bail à durée déterminée — expiration prévue le ' + fmtDate(expiration) + '.<br><br>'
          + '<strong>Date limite pour demander le renouvellement : ' + fmtDate(deadlinePreneur) + '</strong> (3 mois avant l’expiration, Art. 124 AUDCG).<br>'
          + 'Date limite de réponse du bailleur : ' + fmtDate(deadlineBailleur) + ' (silence = acceptation tacite).';
      } else {
        const raw = container.querySelector('#calc-date-effet').value;
        if (!raw) { resultBox.style.display = 'block'; resultBox.style.background = 'var(--color-warning-bg)'; resultBox.innerHTML = 'Indiquez une date d’effet souhaitée.'; return; }
        const effet = new Date(raw + 'T00:00:00');
        const deadlineConge = addMonths(effet, -6);
        html = `
          <p style="margin:0 0 8px; font-weight:700;">Date limite pour signifier le congé : ${fmtDate(deadlineConge)}</p>
          <p style="margin:0; font-size:13px; color:var(--color-ink-soft);">Le preneur peut contester ce congé jusqu'à la date d'effet elle-même, soit le ${fmtDate(effet)} (Art. 125 AUDCG).</p>`;
        printBody = 'Bail à durée indéterminée — date d’effet souhaitée du congé : ' + fmtDate(effet) + '.<br><br>'
          + '<strong>Date limite pour signifier le congé : ' + fmtDate(deadlineConge) + '</strong> (6 mois avant la date d’effet, Art. 125 AUDCG).<br>'
          + 'Le preneur peut contester ce congé jusqu’au ' + fmtDate(effet) + ' inclus.';
      }

      resultBox.style.background = 'var(--color-success-bg)';
      resultBox.style.display = 'block';
      resultBox.innerHTML = html + '<button type="button" id="calc-print" class="btn btn-outline" style="margin-top:12px; font-size:12.5px;">Exporter ce calcul en PDF</button>';
      resultBox.querySelector('#calc-print').addEventListener('click', () => {
        doPrint(printZoneHTML({
          title: 'Calcul de délai — bail à usage professionnel (AUDCG)',
          meta: 'Fondement : articles 123 à 126 de l’Acte uniforme OHADA portant droit commercial général (AUDCG, 2010)',
          body: printBody,
        }));
      });
    });
  }

  function init() {
    // Onglet par défaut : AUDCG, renouvellement du bail (les articles
    // mis en avant par le calculateur) — un cas réel et directement utile
    // pour un huissier ou un avocat.
    openTab('audcg', 'audcg-s6');
    const calcContainer = document.getElementById('calc-body');
    if (calcContainer) renderCalculator(calcContainer);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
