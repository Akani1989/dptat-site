/**
 * quiz.js — Quiz de révision (QCM) (/espaces/etudiants.html).
 * ---------------------------------------------------------------------
 * Même principe que fiches.js : AUCUN texte n'est généré ni reformulé.
 * Chaque question montre un numéro d'article réel du corpus ; les 4
 * options de réponse sont toutes des extraits VERBATIM d'articles réels
 * du même texte (un seul est le bon article, les trois autres sont de
 * vrais articles différents pris comme "leurres"). "Générer un quiz"
 * veut dire : sélectionner et mélanger des articles existants, jamais
 * inventer une question ou une réponse.
 *
 * Objectif pédagogique : réviser en associant le numéro d'un article à
 * son contenu exact, ce qui oblige à avoir vraiment lu le texte plutôt
 * que de reconnaître un résumé.
 */

(function () {
  'use strict';

  const SOURCES = window.DPTA_SOURCES;
  let quizData = null; // { sourceLabel, articles: [{num, content, sectionLabel}] }
  let questions = [];
  let currentIndex = 0;
  let score = 0;
  let answered = false;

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

  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function truncate(str, max) {
    if (str.length <= max) return str;
    return str.slice(0, max).trim() + '…';
  }

  function populateSourceSelect() {
    const select = document.getElementById('quiz-source');
    select.innerHTML = '<option value="">— Choisir un texte —</option>' +
      SOURCES.map((s) => `<option value="${s.id}">${s.label}</option>`).join('');
    select.addEventListener('change', () => loadSource(select.value));
  }

  async function loadSource(sourceId) {
    const sectionsEl = document.getElementById('quiz-sections');
    const genBtn = document.getElementById('quiz-generate');
    quizData = null;
    genBtn.disabled = true;
    document.getElementById('quiz-area').innerHTML = '';

    if (!sourceId) { sectionsEl.innerHTML = ''; return; }

    sectionsEl.innerHTML = '<p class="text-muted" style="font-size:13px;">Chargement…</p>';
    const source = SOURCES.find((s) => s.id === sourceId);
    const res = await fetch(source.url);
    const data = await res.json();

    const available = (data.sections || []).filter((s) => s.articles && s.articles.length);
    if (!available.length) {
      sectionsEl.innerHTML = '<p class="text-muted" style="font-size:13px;">Aucun article disponible pour ce texte.</p>';
      return;
    }

    quizData = { sourceLabel: data.shortTitle || data.title, sections: available };

    sectionsEl.innerHTML = '';
    const toolbar = el('div', { class: 'row gap-3', style: 'margin-bottom:8px;' }, [
      el('button', { type: 'button', id: 'quiz-select-all', class: 'btn', style: 'font-size:12.5px; padding:6px 12px;', text: 'Tout cocher' }),
      el('button', { type: 'button', id: 'quiz-select-none', class: 'btn', style: 'font-size:12.5px; padding:6px 12px;', text: 'Tout décocher' }),
    ]);
    sectionsEl.appendChild(toolbar);

    available.forEach((section, i) => {
      const id = `quiz-sec-${i}`;
      const row = el('label', { class: 'row gap-2', style: 'align-items:flex-start; font-size:13px; padding:4px 0;' }, [
        el('input', { type: 'checkbox', id, 'data-idx': String(i), checked: 'checked' }),
        el('span', { text: `${section.label} (${section.articles.length} articles)` }),
      ]);
      sectionsEl.appendChild(row);
    });

    document.getElementById('quiz-select-all').addEventListener('click', () => {
      sectionsEl.querySelectorAll('input[type=checkbox]').forEach((c) => { c.checked = true; });
      updateGenerateState();
    });
    document.getElementById('quiz-select-none').addEventListener('click', () => {
      sectionsEl.querySelectorAll('input[type=checkbox]').forEach((c) => { c.checked = false; });
      updateGenerateState();
    });
    sectionsEl.querySelectorAll('input[type=checkbox]').forEach((c) => c.addEventListener('change', updateGenerateState));

    updateGenerateState();
  }

  function selectedArticles() {
    if (!quizData) return [];
    const sectionsEl = document.getElementById('quiz-sections');
    const checked = Array.from(sectionsEl.querySelectorAll('input[type=checkbox]:checked')).map((c) => Number(c.dataset.idx));
    const articles = [];
    checked.forEach((idx) => {
      const section = quizData.sections[idx];
      section.articles.forEach((a) => articles.push({ num: a.num, content: a.content, sectionLabel: section.label }));
    });
    return articles;
  }

  function updateGenerateState() {
    const genBtn = document.getElementById('quiz-generate');
    const articles = selectedArticles();
    genBtn.disabled = articles.length < 4;
    genBtn.textContent = articles.length < 4
      ? 'Générer le quiz (sélectionnez au moins 4 articles)'
      : `Générer le quiz (${Math.min(10, articles.length)} questions)`;
  }

  function buildQuestions(articles) {
    const count = Math.min(10, articles.length);
    const pool = shuffle(articles).slice(0, count);
    return pool.map((correct) => {
      const distractorsPool = articles.filter((a) => a !== correct);
      const distractors = shuffle(distractorsPool).slice(0, 3);
      const options = shuffle([correct, ...distractors]);
      return { article: correct, options, correctOption: correct };
    });
  }

  function renderQuestion() {
    const area = document.getElementById('quiz-area');
    if (currentIndex >= questions.length) {
      area.innerHTML = `
        <div class="card stack gap-2">
          <h3 style="font-size:16px; margin:0;">Score : ${score} / ${questions.length}</h3>
          <p class="text-muted" style="margin:0; font-size:13.5px;">Tous les extraits ci-dessus sont le texte officiel exact — aucune question ni réponse n'a été générée ou reformulée, seulement sélectionnée dans le corpus.</p>
          <button type="button" id="quiz-restart" class="btn btn-accent" style="align-self:flex-start;">Recommencer</button>
        </div>
      `;
      document.getElementById('quiz-restart').addEventListener('click', () => {
        questions = buildQuestions(selectedArticles());
        currentIndex = 0;
        score = 0;
        answered = false;
        renderQuestion();
      });
      return;
    }

    answered = false;
    const q = questions[currentIndex];
    area.innerHTML = `
      <div class="card stack gap-3">
        <div class="row gap-2" style="justify-content:space-between;">
          <span class="eyebrow">Question ${currentIndex + 1} / ${questions.length}</span>
          <span class="pill pill-muted">Score : ${score}</span>
        </div>
        <p style="margin:0; font-size:14.5px;">Lequel de ces 4 extraits correspond au contenu réel de <strong>l'article ${q.article.num}</strong> (${quizData.sourceLabel} — ${q.article.sectionLabel}) ?</p>
        <div id="quiz-options" class="stack gap-2"></div>
        <div id="quiz-feedback" style="font-size:13.5px;"></div>
        <button type="button" id="quiz-next" class="btn btn-accent" style="align-self:flex-start; display:none;">Question suivante</button>
      </div>
    `;
    const optionsEl = document.getElementById('quiz-options');
    q.options.forEach((opt, i) => {
      const btn = el('button', {
        type: 'button',
        class: 'result-card',
        style: 'display:block; width:100%; text-align:left; cursor:pointer; font: inherit; border:1px solid var(--color-border-strong); border-radius:var(--radius-md); padding:10px 14px; background:#fff;',
      }, [el('span', { text: truncate(opt.content, 220) })]);
      btn.addEventListener('click', () => handleAnswer(i, btn));
      optionsEl.appendChild(btn);
    });
  }

  function handleAnswer(i, btnEl) {
    if (answered) return;
    answered = true;
    const q = questions[currentIndex];
    const isCorrect = q.options[i] === q.correctOption;
    const optionsEl = document.getElementById('quiz-options');
    Array.from(optionsEl.children).forEach((btn, idx) => {
      btn.style.cursor = 'default';
      if (q.options[idx] === q.correctOption) {
        btn.style.borderColor = '#1a8f4c';
        btn.style.background = '#eafbf1';
      } else if (idx === i) {
        btn.style.borderColor = '#c0392b';
        btn.style.background = '#fdecec';
      }
    });
    if (isCorrect) score += 1;
    const feedback = document.getElementById('quiz-feedback');
    feedback.innerHTML = isCorrect
      ? '<strong style="color:#1a8f4c;">Exact.</strong> C\u2019est bien le texte réel de cet article.'
      : `<strong style="color:#c0392b;">Non.</strong> Le bon extrait est surligné en vert — c\u2019est le texte réel de l\u2019article ${questions[currentIndex].article.num}.`;
    document.getElementById('quiz-next').style.display = 'inline-flex';
    document.getElementById('quiz-next').addEventListener('click', () => {
      currentIndex += 1;
      renderQuestion();
    }, { once: true });
  }

  function init() {
    const select = document.getElementById('quiz-source');
    if (!select) return;
    populateSourceSelect();
    document.getElementById('quiz-generate').addEventListener('click', () => {
      const articles = selectedArticles();
      questions = buildQuestions(articles);
      currentIndex = 0;
      score = 0;
      renderQuestion();
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
