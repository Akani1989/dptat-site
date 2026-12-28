/**
 * Rendu de la page Boutique : filtres par catégorie (chips, façon
 * "parcourir par besoin" des boutiques juridiques professionnelles) +
 * grille de fiches produit. Aucune logique de paiement ici : chaque
 * produit s'ouvre vers son propre lien de paiement Stripe (externe),
 * ou affiche "Bientôt disponible" tant que ce lien n'a pas été renseigné
 * dans assets/js/boutique-data.js. Rien n'est géré côté serveur — cohérent
 * avec un site 100% statique.
 */
(function () {
  function init() {
    var data = window.DPTA_BOUTIQUE;
    if (!data) return;

    var introTitle = document.getElementById('boutique-title');
    var introBody = document.getElementById('boutique-intro-body');
    if (introTitle) introTitle.textContent = data.intro.title;
    if (introBody) introBody.textContent = data.intro.body;

    var chipsEl = document.getElementById('boutique-chips');
    var gridEl = document.getElementById('boutique-grid');
    if (!chipsEl || !gridEl) return;

    var activeCategory = 'all';

    function renderChips() {
      var chips = [{ id: 'all', label: 'Tout voir' }].concat(data.categories);
      chipsEl.innerHTML = '';
      chips.forEach(function (cat) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'chip' + (cat.id === activeCategory ? ' is-active' : '');
        btn.textContent = cat.label;
        btn.setAttribute('data-cat', cat.id);
        btn.addEventListener('click', function () {
          activeCategory = cat.id;
          renderChips();
          renderGrid();
        });
        chipsEl.appendChild(btn);
      });
    }

    function productCardHtml(p) {
      var includesHtml = '';
      if (p.includes && p.includes.length) {
        includesHtml = '<ul class="boutique-includes">' +
          p.includes.map(function (line) { return '<li>' + line + '</li>'; }).join('') +
          '</ul>';
      }
      var ctaHtml;
      if (p.stripeUrl) {
        ctaHtml = '<a class="btn btn-accent" href="' + p.stripeUrl + '" target="_blank" rel="noopener">Acheter — ' + p.price + '</a>';
      } else {
        ctaHtml = '<button type="button" class="btn btn-outline" disabled title="Le paiement en ligne n\u2019est pas encore activé pour ce produit">Bientôt disponible</button>';
      }
      return (
        '<div class="boutique-card" data-cat="' + p.category + '">' +
          '<div class="stack gap-2">' +
            '<strong style="font-size:16px;">' + p.title + '</strong>' +
            '<span class="text-muted" style="font-size:13.5px; line-height:1.55;">' + p.description + '</span>' +
            includesHtml +
          '</div>' +
          '<div class="row gap-2" style="justify-content:space-between; align-items:center; margin-top:14px;">' +
            '<span style="font-weight:700; font-size:15px;">' + p.price + '</span>' +
            ctaHtml +
          '</div>' +
        '</div>'
      );
    }

    function renderGrid() {
      var list = data.products.filter(function (p) {
        return activeCategory === 'all' || p.category === activeCategory;
      });
      gridEl.innerHTML = list.map(productCardHtml).join('');
    }

    renderChips();
    renderGrid();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
