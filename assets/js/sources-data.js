/**
 * sources-data.js — Liste canonique des sources du corpus juridique.
 * ---------------------------------------------------------------------
 * Référencée par corpus.js (/sources.html), atelier.js (/atelier.html)
 * et le générateur de fiches de révision (/espaces/etudiants.html), afin
 * d'éviter trois copies divergentes du même tableau.
 *
 * Pour ajouter une nouvelle source : ajouter une entrée ici (voir
 * docs/ARCHITECTURE.md pour la forme attendue du fichier JSON associé) —
 * les trois pages s'adaptent automatiquement.
 */
window.DPTA_SOURCES = [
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
  { id: 'cide', url: '/dptat-site/assets/data/cide.json', label: 'CIDE — Convention relative aux droits de l’enfant, ONU (1989, intégral)' },
  { id: 'cerd', url: '/dptat-site/assets/data/cerd.json', label: 'CERD — Convention sur l’élimination de la discrimination raciale, ONU (1965, intégral)' },
  { id: 'pidesc', url: '/dptat-site/assets/data/pidesc.json', label: 'PIDESC — Pacte international relatif aux droits économiques, sociaux et culturels, ONU (1966, intégral)' },
  { id: 'pidcp', url: '/dptat-site/assets/data/pidcp.json', label: 'PIDCP — Pacte international relatif aux droits civils et politiques, ONU (1966, intégral)' },
  { id: 'cedef', url: '/dptat-site/assets/data/cedef.json', label: 'CEDEF — Convention sur l’élimination de toutes les formes de discrimination à l’égard des femmes, ONU (1979, intégral)' },
  { id: 'cat', url: '/dptat-site/assets/data/cat.json', label: 'CAT — Convention contre la torture et autres peines ou traitements cruels, inhumains ou dégradants, ONU (1984, intégral)' },
  { id: 'crpd', url: '/dptat-site/assets/data/crpd.json', label: 'CRPD — Convention relative aux droits des personnes handicapées, ONU (2006, intégral)' },
  { id: 'banjul', url: '/dptat-site/assets/data/banjul.json', label: 'Charte de Banjul — Charte africaine des droits de l’homme et des peuples, Union africaine (1981, intégral)' },
  { id: 'maputo', url: '/dptat-site/assets/data/maputo.json', label: 'Protocole de Maputo — droits des femmes en Afrique, Union africaine (2003, intégral)' },
  { id: 'cadbe', url: '/dptat-site/assets/data/cadbe.json', label: 'CADBE — Charte africaine des droits et du bien-être de l’enfant, Union africaine (1990, intégral)' },
  { id: 'oapi-bangui', url: '/dptat-site/assets/data/oapi_bangui.json', label: 'OAPI — Accord de Bangui, texte de base (2015, hors annexes techniques)' },
  { id: 'oapi-annexe1', url: '/dptat-site/assets/data/oapi_annexe1.json', label: 'OAPI — Annexe I, Brevets d’invention (2015, intégral)' },
  { id: 'oapi-annexe2', url: '/dptat-site/assets/data/oapi_annexe2.json', label: 'OAPI — Annexe II, Modèles d’utilité (2015, intégral)' },
  { id: 'oapi-annexe3', url: '/dptat-site/assets/data/oapi_annexe3.json', label: 'OAPI — Annexe III, Marques (2015, intégral)' },
];
