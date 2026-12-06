/**
 * contribute.js — Formulaire de contribution (/contribuer.html).
 * ---------------------------------------------------------------------
 * IMPORTANT : ce site est 100% statique, il n'y a pas de serveur pour
 * recevoir le formulaire. En attendant une vraie intégration (voir
 * docs/ARCHITECTURE.md, section "Prochaines étapes"), le formulaire
 * construit un lien `mailto:` avec le contenu pré-rempli et ouvre le
 * client mail de la personne.
 *
 * Options sérieuses pour remplacer ce mécanisme plus tard, sans changer
 * le HTML du formulaire (seul ce fichier serait à modifier) :
 *   - Un service de formulaires statiques (Formspree, Netlify Forms...)
 *   - Une Issue GitHub créée via un lien préformaté
 *     (https://github.com/<repo>/issues/new?title=...&body=...)
 *   - Un petit backend dédié (si le projet grandit)
 */

(function () {
  'use strict';

  const CONTACT_EMAIL = 'contact@droitpourtous.tg'; // TODO: remplacer par l'adresse réelle du projet

  function buildMailto(type, message, contact) {
    const subject = encodeURIComponent(`[Droit Pour Tous Au Togo] ${type}`);
    const body = encodeURIComponent(
      `Type de contribution : ${type}\n\n${message}\n\n---\nContact pour réponse : ${contact || '(non renseigné)'}`
    );
    return `mailto:${CONTACT_EMAIL}?subject=${subject}&body=${body}`;
  }

  function init() {
    const form = document.getElementById('contribute-form');
    if (!form) return;
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const type = document.getElementById('contribute-type').value;
      const message = document.getElementById('contribute-message').value.trim();
      const contact = document.getElementById('contribute-contact').value.trim();

      if (!message) {
        document.getElementById('contribute-status').textContent = 'Merci de décrire votre contribution avant d\'envoyer.';
        return;
      }

      window.location.href = buildMailto(type, message, contact);
      document.getElementById('contribute-status').textContent =
        'Votre client mail devrait s\'ouvrir avec le message pré-rempli. Si rien ne se passe, écrivez directement à ' + CONTACT_EMAIL + '.';
    });
  }

  document.addEventListener('DOMContentLoaded', init);
})();
