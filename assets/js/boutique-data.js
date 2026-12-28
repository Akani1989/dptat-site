/**
 * Catalogue de la Boutique — section additionnelle, non essentielle à
 * l'accès au droit (qui reste et restera 100% gratuit sur ce site). Vend
 * des produits physiques (codes imprimés, goodies) pour soutenir
 * financièrement l'hébergement et le travail de fiabilisation du corpus,
 * dans le même esprit que la vitrine « bibliothèque /
 * boutique.lefebvre-dalloz.fr » (catalogue par besoin, fiches produit),
 * mais pour un projet associatif sans équipe commerciale.
 *
 * IMPORTANT — produits physiques, pas numériques : contrairement au reste
 * du site, ces produits impliquent impression et expédition réelles. Ce
 * fichier ne gère ni stock ni logistique (hors périmètre d'un site
 * statique) — c'est au porteur du projet de s'assurer, avant de publier un
 * produit, qu'il peut réellement l'imprimer/l'expédier.
 *
 * IMPORTANT — activation des paiements :
 * Chaque produit a un champ `stripeUrl`. Tant qu'il vaut `null`, le bouton
 * "Acheter" de la boutique affiche "Bientôt disponible" et ne fait rien —
 * on ne publie jamais un bouton qui a l'air de déclencher un vrai paiement
 * s'il n'y a rien de réel derrière. Pour activer un produit : créez un lien
 * de paiement Stripe (Stripe Dashboard → Paiements → Liens de paiement,
 * en pensant à y configurer les frais de port et les variantes — taille de
 * t-shirt, par exemple) et collez son URL ici. Rien d'autre à changer : la
 * page lit ce fichier.
 */
window.DPTA_BOUTIQUE = {
  intro: {
    title: "Boutique",
    subtitle: "Une vitrine pour soutenir le projet — jamais une condition d'accès au droit.",
    body: "Le corpus juridique, la recherche et les fiches pratiques restent et resteront 100% gratuits en " +
      "ligne : c'est la raison d'être de ce site. Les produits ci-dessous sont physiques (livres imprimés, " +
      "goodies) et expédiés séparément — jamais une information juridique autrement inaccessible.",
  },
  categories: [
    { id: "codes", label: "Codes imprimés" },
    { id: "goodies", label: "Goodies" },
    { id: "soutien", label: "Soutenir le projet" },
  ],
  products: [
    {
      id: "code-civil-imprime",
      category: "codes",
      title: "Code civil togolais — édition imprimée",
      price: "À définir",
      description:
        "Le Code civil togolais (1956, en vigueur) tel que numérisé sur ce site, relié et imprimé — le même " +
        "texte intégral (2212 articles), dans un format papier pratique à consulter sans écran.",
      includes: [],
      stripeUrl: null,
    },
    {
      id: "code-penal-imprime",
      category: "codes",
      title: "Code pénal togolais — édition imprimée",
      price: "À définir",
      description:
        "Le nouveau Code pénal togolais (2015, 1206 articles) tel que numérisé sur ce site, relié et imprimé.",
      includes: [],
      stripeUrl: null,
    },
    {
      id: "code-travail-imprime",
      category: "codes",
      title: "Code du travail togolais — édition imprimée",
      price: "À définir",
      description:
        "Le Code du travail togolais (2021, 378 articles) tel que numérisé sur ce site, relié et imprimé.",
      includes: [],
      stripeUrl: null,
    },
    {
      id: "goodie-tour-de-cou",
      category: "goodies",
      title: "Tour de cou Droit Pour Tous Au Togo",
      price: "À définir",
      description: "Tour de cou (lanière) brodé ou imprimé au nom du projet.",
      includes: [],
      stripeUrl: null,
    },
    {
      id: "goodie-tshirt",
      category: "goodies",
      title: "T-shirt Droit Pour Tous Au Togo",
      price: "À définir",
      description: "T-shirt floqué au nom et au logo du projet — tailles et couleurs à préciser sur Stripe.",
      includes: [],
      stripeUrl: null,
    },
    {
      id: "soutien-libre",
      category: "soutien",
      title: "Faire un don",
      price: "Montant libre",
      description: "Un don ponctuel ou récurrent pour soutenir l'hébergement et le travail sur le corpus, sans contrepartie.",
      includes: [],
      stripeUrl: null,
    },
  ],
};
