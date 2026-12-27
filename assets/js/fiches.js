/**
 * fiches.js — Générateur de fiches de révision (/espaces/etudiants.html).
 * ---------------------------------------------------------------------
 * Principe (identique au reste du site) : la fiche n'est JAMAIS un résumé
 * ni une reformulation générée — c'est une compilation du texte officiel
 * déjà présent dans le corpus (assets/data/*.json), limitée aux
 * titres/chapitres choisis par l'étudiant, mise en page pour l'impression
 * ou l'export PDF (window.print()). « Générer » signifie : sélectionner
 * et compiler, jamais écrire à la place du législateur.
 */

(function () {
  'use strict';

  const SOURCES = window.DPTA_SOURCES;
  let currentData = null;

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

  function populateSourceSelect() {
    const select = document.getElementById('fiche-source');
    select.innerHTML = '<option value="">— Choisir un texte —</option>' +
      SOURCES.map((s) => `<option value="${s.id}">${s.label}</option>`).join('');
    select.addEventListener('change', () => loadSource(select.value));
  }

  async function loadSource(sourceId) {
    const sectionsEl = document.getElementById('fiche-sections');
    const genBtn = document.getElementById('fiche-generate');
    currentData = null;
    genBtn.disabled = true;

    if (!sourceId) { sectionsEl.innerHTML = ''; return; }

    sectionsEl.innerHTML = '<p class="text-muted" style="font-size:13px;">Chargement…</p>';
    const source = SOURCES.find((s) => s.id === sourceId);
    const res = await fetch(source.url);
    currentData = await res.json();

    const available = currentData.sections.filter((s) => s.available && s.articles && s.articles.length);
    if (!available.length) {
      sectionsEl.innerHTML = '<p class="text-muted" style="font-size:13px;">Aucune section découpée pour ce texte pour le moment.</p>';
      return;
    }

    sectionsEl.innerHTML = '';
    const toolbar = el('div', { class: 'row gap-3', style: 'margin-bottom:8px;' }, [
      el('button', { type: 'button', id: 'fiche-select-all', class: 'btn', style: 'font-size:12.5px; padding:6px 12px;', text: 'Tout cocher' }),
      el('button', { type: 'button', id: 'fiche-select-none', class: 'btn', style: 'font-size:12.5px; padding:6px 12px;', text: 'Tout décocher' }),
    ]);
    sectionsEl.appendChild(toolbar);

    const list = el('div', { class: 'stack gap-2' });
    available.forEach((section) => {
      const label = el('label', { class: 'row gap-2', style: 'align-items:flex-start; font-size:13.5px; cursor:pointer;' });
      const checkbox = el('input', { type: 'checkbox', value: section.id, style: 'margin-top:3px;' });
      checkbox.addEventListener('change', updateGenerateState);
      label.appendChild(checkbox);
      label.appendChild(el('span', { text: `${section.label} (${section.articles.length} article${section.articles.length > 1 ? 's' : ''})` }));
      list.appendChild(label);
    });
    sectionsEl.appendChild(list);

    document.getElementById('fiche-select-all').addEventListener('click', () => {
      list.querySelectorAll('input[type=checkbox]').forEach((c) => { c.checked = true; });
      updateGenerateState();
    });
    document.getElementById('fiche-select-none').addEventListener('click', () => {
      list.querySelectorAll('input[type=checkbox]').forEach((c) => { c.checked = false; });
      updateGenerateState();
    });
  }

  function selectedSectionIds() {
    return [...document.querySelectorAll('#fiche-sections input[type=checkbox]:checked')].map((c) => c.value);
  }

  function updateGenerateState() {
    document.getElementById('fiche-generate').disabled = selectedSectionIds().length === 0;
  }

  function buildFicheHTML() {
    const ids = selectedSectionIds();
    const sections = currentData.sections.filter((s) => ids.includes(s.id));
    const today = new Date().toLocaleDateString('fr-FR', { year: 'numeric', month: 'long', day: 'numeric' });

    let body = `<h1 style="font-size:20px; margin-bottom:2px;">${currentData.title}</h1>`;
    body += `<p style="font-size:12px; color:#555; margin:0 0 18px;">Fiche de révision générée le ${today} — texte officiel intégral, non reformulé. Source : ${currentData.shortTitle || currentData.title}.</p>`;

    sections.forEach((section) => {
      body += `<h2 style="font-size:14.5px; background:#f1f1f1; padding:8px 12px; margin:18px 0 10px;">${section.label}</h2>`;
      let lastChapitre;
      let lastSousSection;
      section.articles.forEach((art) => {
        if (art.chapitre !== undefined && art.chapitre !== lastChapitre) {
          lastChapitre = art.chapitre;
          lastSousSection = undefined;
          if (lastChapitre) body += `<div style="font-size:12px; font-weight:700; text-transform:uppercase; margin:10px 0 4px; border-bottom:1px solid #ccc;">${lastChapitre}</div>`;
        }
        if (art.section !== undefined && art.section !== lastSousSection) {
          lastSousSection = art.section;
          if (lastSousSection) body += `<div style="font-size:11.5px; font-style:italic; margin:6px 0 3px;">${lastSousSection}</div>`;
        }
        const flag = art.needsReview ? ' <span style="font-size:10px; color:#b00;">[à vérifier dans le document source]</span>' : '';
        body += `<p style="margin:0 0 9px; font-size:12.5px; line-height:1.55;"><strong>${art.num}.</strong> ${art.content}${flag}</p>`;
      });
    });

    return body;
  }

  function doPrint() {
    const zone = document.getElementById('print-zone');
    zone.innerHTML = buildFicheHTML();
    document.body.classList.add('is-printing');
    window.print();
  }

  function init() {
    const select = document.getElementById('fiche-source');
    if (!select) return; // page sans générateur de fiches
    populateSourceSelect();
    document.getElementById('fiche-generate').addEventListener('click', doPrint);
    window.addEventListener('afterprint', () => document.body.classList.remove('is-printing'));
  }

  document.addEventListener('DOMContentLoaded', init);
})();
