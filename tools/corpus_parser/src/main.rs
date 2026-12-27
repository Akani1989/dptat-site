//! corpus_parser — extraction brute et générique d'un PDF de texte de loi
//! vers un JSON plat d'articles (un article = un objet, avant tout
//! regroupement par section — voir docs/ARCHITECTURE.md §1 pour le rôle de
//! cet outil dans le pipeline à deux étapes du projet).
//!
//! Portée assumée (voir docs/ARCHITECTURE.md, section "Vue d'ensemble du
//! pipeline de données") : ce parseur couvre le cas générique — un PDF
//! "typographié propre", à couche de texte extractible, une colonne, avec
//! une numérotation d'article classique en français ("Article N",
//! "Art. N", "Article premier", suffixes bis/ter/quater, sous-numéros à
//! tiret type "120-1"). Les très nombreux cas particuliers déjà rencontrés
//! dans le corpus (scans nécessitant de l'OCR, mise en page à deux
//! colonnes, transcription manuelle complète...) restent, comme documenté,
//! traités en dehors de cet outil. Quand ce parseur ne convient pas pour un
//! nouveau texte, il le signale plutôt que de produire un résultat
//! silencieusement dégradé — jamais de contenu inventé pour combler un vide.
//!
//! Usage :
//!   cargo run --release -- chemin/vers/texte.pdf [--output chemin/sortie.json]
//!
//! Sortie (JSON) : voir la struct `RawOutput` ci-dessous. C'est un format
//! intermédiaire ("articles.json"), pas encore le format consommé par le
//! site (assets/data/*.json) — cette mise en forme finale reste du ressort
//! d'un script `tools/build_<texte>_json.py` par texte, comme documenté.

use regex::Regex;
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::env;
use std::fs;
use std::process::ExitCode;

#[derive(Serialize)]
struct RawArticle {
    num: String,
    content: String,
    chapitre: Option<String>,
    section: Option<String>,
    #[serde(rename = "needsReview")]
    needs_review: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    review_reason: Option<String>,
}

#[derive(Serialize)]
struct SourceMeta {
    source_path: String,
    sha256: String,
    extracted_at: String,
    page_count_hint: Option<usize>,
}

#[derive(Serialize)]
struct Report {
    article_count: usize,
    first_num: Option<String>,
    last_num: Option<String>,
    needs_review_count: usize,
    numeric_gaps: Vec<String>,
    numeric_duplicates: Vec<String>,
}

#[derive(Serialize)]
struct RawOutput {
    meta: SourceMeta,
    report: Report,
    articles: Vec<RawArticle>,
}

/// Normalise les artefacts de puces en zone privée Unicode rencontrés dans
/// plusieurs PDF du corpus (U+F0B7 suivi de U+F020) vers une puce normale,
/// comme documenté dans docs/ARCHITECTURE.md (fonction normalize_pua_bullets
/// du pipeline Python d'origine, ici réimplémentée côté Rust).
fn normalize_pua_bullets(text: &str) -> String {
    text.replace('\u{F0B7}', "•")
        .replace('\u{F020}', " ")
        .replace('\u{F0A7}', "•")
}

/// Recolle les mots coupés en fin de ligne par une césure typographique
/// (trait d'union ordinaire U+002D ou trait d'union de justification
/// U+2010/U+2011 suivi d'un retour à la ligne puis d'une minuscule) — même
/// défaut documenté sur plusieurs textes du corpus (AUDCG, AUS, AUPCAP...).
/// Volontairement conservateur : ne recolle que lorsque le mot qui suit
/// commence par une minuscule, pour ne pas fusionner par erreur un tiret de
/// numérotation d'article en fin de ligne (ex. "Article 120-" ne doit
/// jamais être recollé avec le numéro de l'article suivant).
fn dehyphenate(text: &str) -> String {
    let re = Regex::new(r"(\w)[\x{002D}\x{2010}\x{2011}]\n\s*([a-zàâäéèêëïîôöùûüç])").unwrap();
    re.replace_all(text, "$1$2").to_string()
}

/// Un en-tête hiérarchique en français légal : LIVRE / TITRE / CHAPITRE /
/// SECTION / SOUS-SECTION, en toutes lettres ou en capitales. On ne garde
/// que Chapitre et Section (les deux champs portés par le schéma JSON du
/// site, voir assets/data/*.json) ; Livre/Titre/Sous-section, quand
/// présents, sont fusionnés dans ces deux champs plutôt que jetés.
fn heading_kind(line: &str) -> Option<&'static str> {
    let upper = line.trim().to_uppercase();
    if upper.starts_with("LIVRE ") || upper.starts_with("TITRE ") {
        Some("chapitre")
    } else if upper.starts_with("CHAPITRE ") {
        Some("chapitre")
    } else if upper.starts_with("SECTION ") || upper.starts_with("SOUS-SECTION ") {
        Some("section")
    } else {
        None
    }
}

/// Un en-tête est traité comme tel seulement s'il ressemble vraiment à un
/// titre de structure (ligne courte, pas de ponctuation de fin de phrase) —
/// pour éviter de confondre un en-tête avec une phrase d'article qui
/// contiendrait incidemment le mot "section".
fn looks_like_heading_line(line: &str) -> bool {
    let trimmed = line.trim();
    if trimmed.is_empty() || trimmed.len() > 140 {
        return false;
    }
    !trimmed.ends_with('.') && !trimmed.ends_with(',')
}

fn article_number_regex() -> Regex {
    // Couvre : "Article 1", "Article 1er", "Article premier", "Art. 12",
    // "Article 120-1", "Art.4‐16" (tiret U+2010), "Article 586 bis/ter/quater".
    Regex::new(
        r"(?i)^\s*(?:Article|Art\.?)\s+(premier|1er|\d+(?:[\x{002D}\x{2010}\x{2011}]\d+)*(?:\s*(?:bis|ter|quater|quinquies))?)\s*[\.\-:—]?\s*",
    )
    .unwrap()
}

struct ParseResult {
    articles: Vec<RawArticle>,
}

fn parse_articles(text: &str) -> ParseResult {
    let art_re = article_number_regex();
    let mut articles: Vec<RawArticle> = Vec::new();
    let mut current_chapitre: Option<String> = None;
    let mut current_section: Option<String> = None;
    let mut current: Option<(String, Vec<String>)> = None;

    let flush = |current: &mut Option<(String, Vec<String>)>,
                 articles: &mut Vec<RawArticle>,
                 chapitre: &Option<String>,
                 section: &Option<String>| {
        if let Some((num, lines)) = current.take() {
            let content = lines.join(" ").split_whitespace().collect::<Vec<_>>().join(" ");
            let (needs_review, reason) = if content.trim().is_empty() {
                (true, Some("Contenu vide après extraction — à vérifier contre le PDF source.".to_string()))
            } else if content.split_whitespace().count() < 3 {
                (true, Some("Contenu anormalement court (moins de 3 mots) — à vérifier contre le PDF source.".to_string()))
            } else {
                (false, None)
            };
            articles.push(RawArticle {
                num,
                content,
                chapitre: chapitre.clone(),
                section: section.clone(),
                needs_review,
                review_reason: reason,
            });
        }
    };

    for raw_line in text.lines() {
        let line = raw_line.trim_end();
        if line.trim().is_empty() {
            continue;
        }

        if let Some(kind) = heading_kind(line) {
            if looks_like_heading_line(line) {
                flush(&mut current, &mut articles, &current_chapitre, &current_section);
                let label = line.trim().to_string();
                if kind == "chapitre" {
                    current_chapitre = Some(label);
                    current_section = None; // un nouveau chapitre efface la section en cours
                } else {
                    current_section = Some(label);
                }
                continue;
            }
        }

        if let Some(caps) = art_re.captures(line) {
            flush(&mut current, &mut articles, &current_chapitre, &current_section);
            let num_raw = caps.get(1).unwrap().as_str().to_lowercase();
            let num = match num_raw.as_str() {
                "premier" | "1er" => "1".to_string(),
                other => other.to_string(),
            };
            let rest = art_re.replace(line, "").trim().to_string();
            let mut lines = Vec::new();
            if !rest.is_empty() {
                lines.push(rest);
            }
            current = Some((num, lines));
            continue;
        }

        if let Some((_, lines)) = current.as_mut() {
            lines.push(line.trim().to_string());
        }
        // Les lignes rencontrées avant le premier article détecté (page de
        // garde, préambule) sont volontairement ignorées : ce sont les
        // lignes qui précèdent toute numérotation d'article, donc rien qui
        // doive apparaître dans le JSON d'articles.
    }
    flush(&mut current, &mut articles, &current_chapitre, &current_section);

    ParseResult { articles }
}

/// Compare les numéros d'article consécutifs (quand ils sont numériques) et
/// relève les trous / doublons — même exigence de vérification que celle
/// suivie manuellement pour chaque texte du corpus existant (voir
/// references/README.md, colonne "Statut parsing").
fn build_report(articles: &[RawArticle]) -> Report {
    let mut numeric: Vec<(usize, i64)> = Vec::new();
    for (i, a) in articles.iter().enumerate() {
        if let Ok(n) = a.num.parse::<i64>() {
            numeric.push((i, n));
        }
    }
    let mut gaps = Vec::new();
    let mut duplicates = Vec::new();
    for w in numeric.windows(2) {
        let (_, prev) = w[0];
        let (_, next) = w[1];
        if next == prev {
            duplicates.push(format!("{}", next));
        } else if next > prev + 1 {
            gaps.push(format!("{}..{}", prev + 1, next - 1));
        }
    }

    Report {
        article_count: articles.len(),
        first_num: articles.first().map(|a| a.num.clone()),
        last_num: articles.last().map(|a| a.num.clone()),
        needs_review_count: articles.iter().filter(|a| a.needs_review).count(),
        numeric_gaps: gaps,
        numeric_duplicates: duplicates,
    }
}

fn run() -> Result<(), String> {
    let args: Vec<String> = env::args().collect();
    let mut pdf_path: Option<String> = None;
    let mut output_path = "articles.json".to_string();

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--output" | "-o" => {
                i += 1;
                output_path = args
                    .get(i)
                    .ok_or("--output nécessite un chemin")?
                    .clone();
            }
            other => {
                if pdf_path.is_none() {
                    pdf_path = Some(other.to_string());
                } else {
                    return Err(format!("Argument inattendu : {other}"));
                }
            }
        }
        i += 1;
    }

    let pdf_path = pdf_path.ok_or(
        "Usage : corpus_parser <chemin/vers/texte.pdf> [--output chemin/sortie.json]",
    )?;

    let bytes = fs::read(&pdf_path).map_err(|e| format!("Impossible de lire {pdf_path} : {e}"))?;

    let mut hasher = Sha256::new();
    hasher.update(&bytes);
    let sha256 = format!("{:x}", hasher.finalize());
    println!("SHA-256 : {sha256}");
    println!("(à comparer manuellement avec references/README.md avant toute utilisation du résultat)");

    // pdf-extract ne se contente pas toujours de renvoyer une Err() propre : certaines
    // structures PDF non gérées par la crate (ex. type de fonction PostScript non
    // implémenté) font paniquer la bibliothèque elle-même. On capture ce panic plutôt que
    // de planter tout l'outil sans explication — conformément à l'esprit du projet, un
    // échec doit toujours être signalé clairement, jamais silencieux ni incompréhensible.
    let previous_hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {})); // on affiche nous-mêmes un message clair, pas la trace brute
    let extraction = std::panic::catch_unwind(|| pdf_extract::extract_text_from_mem(&bytes));
    std::panic::set_hook(previous_hook);
    let raw_text = match extraction {
        Ok(Ok(text)) => text,
        Ok(Err(e)) => {
            return Err(format!(
                "Échec d'extraction du texte ({e}). Ce PDF n'a probablement pas de couche de texte \
                 exploitable (scan) — ce cas est hors du périmètre de cet outil générique, voir \
                 docs/ARCHITECTURE.md pour les cas déjà traités par OCR ou transcription manuelle."
            ));
        }
        Err(_) => {
            return Err(
                "La bibliothèque d'extraction PDF a rencontré une structure interne qu'elle ne \
                 sait pas gérer (panic dans pdf-extract — PDF probablement complexe : formulaires, \
                 dégradés, polices avancées...). Ce cas est hors du périmètre de cet outil \
                 générique ; un texte dans ce cas nécessite un autre outil d'extraction \
                 (ex. pdftotext, PyMuPDF — voir les cas documentés dans docs/ARCHITECTURE.md)."
                    .to_string(),
            );
        }
    };

    if raw_text.trim().is_empty() {
        return Err(
            "Aucun texte extrait : ce PDF est probablement un scan sans couche de texte. \
             Hors périmètre de ce parseur générique (voir docs/ARCHITECTURE.md)."
                .to_string(),
        );
    }

    let normalized = normalize_pua_bullets(&raw_text);
    let dehyphenated = dehyphenate(&normalized);

    let parsed = parse_articles(&dehyphenated);
    if parsed.articles.is_empty() {
        return Err(
            "Aucun article détecté. Les patterns de numérotation reconnus (\"Article N\", \
             \"Art. N\", \"Article premier\"...) ne correspondent peut-être pas à ce document — \
             vérifier manuellement avant d'adapter les expressions régulières dans ce fichier."
                .to_string(),
        );
    }

    let report = build_report(&parsed.articles);

    println!("\nRapport d'extraction :");
    println!("  Articles détectés : {}", report.article_count);
    println!(
        "  Numérotation : {} → {}",
        report.first_num.clone().unwrap_or_default(),
        report.last_num.clone().unwrap_or_default()
    );
    println!("  À vérifier (needsReview) : {}", report.needs_review_count);
    if report.numeric_gaps.is_empty() {
        println!("  Trous de numérotation : aucun");
    } else {
        println!("  Trous de numérotation : {}", report.numeric_gaps.join(", "));
    }
    if report.numeric_duplicates.is_empty() {
        println!("  Doublons de numérotation : aucun");
    } else {
        println!("  Doublons de numérotation : {}", report.numeric_duplicates.join(", "));
    }
    if report.needs_review_count > 0 {
        println!(
            "\n⚠ {} article(s) marqué(s) needsReview : contenu vide ou anormalement court. \
             Ne jamais compléter ces champs à la main sans revérifier contre le PDF source.",
            report.needs_review_count
        );
    }

    let output = RawOutput {
        meta: SourceMeta {
            source_path: pdf_path.clone(),
            sha256,
            extracted_at: chrono::Local::now().to_rfc3339(),
            page_count_hint: None,
        },
        report,
        articles: parsed.articles,
    };

    let json = serde_json::to_string_pretty(&output).map_err(|e| e.to_string())?;
    fs::write(&output_path, json).map_err(|e| format!("Impossible d'écrire {output_path} : {e}"))?;
    println!("\nÉcrit : {output_path}");
    println!(
        "Étape suivante (hors de cet outil) : un script tools/build_<texte>_json.py propre au \
         texte regroupe ces articles par section et produit assets/data/<texte>.json — voir \
         docs/ARCHITECTURE.md §1."
    );

    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("Erreur : {e}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dehyphenate_recombine_mot_coupe() {
        let input = "Ce para-\ngraphe teste la cés-\nure.";
        assert_eq!(dehyphenate(input), "Ce paragraphe teste la césure.");
    }

    #[test]
    fn dehyphenate_ne_touche_pas_un_tiret_de_numerotation() {
        // Un tiret suivi d'un chiffre (sous-numéro d'article) ne doit jamais être
        // recollé par la dé-césure : seul un tiret suivi d'une minuscule l'est.
        let input = "Article 120-\n1 est un sous-numéro.";
        assert_eq!(dehyphenate(input), "Article 120-\n1 est un sous-numéro.");
    }

    #[test]
    fn parse_articles_numerotation_simple() {
        let text = "CHAPITRE I : INTRODUCTION\n\nArticle premier. Première phrase.\n\nArticle 2. Deuxième phrase.";
        let result = parse_articles(text);
        assert_eq!(result.articles.len(), 2);
        assert_eq!(result.articles[0].num, "1");
        assert_eq!(result.articles[0].content, "Première phrase.");
        assert_eq!(result.articles[0].chapitre.as_deref(), Some("CHAPITRE I : INTRODUCTION"));
        assert_eq!(result.articles[1].num, "2");
    }

    #[test]
    fn parse_articles_sous_numero_et_suffixe() {
        let text = "Article 4-1. Sous-numéro.\n\nArticle 5 bis. Suffixe bis.";
        let result = parse_articles(text);
        assert_eq!(result.articles[0].num, "4-1");
        assert_eq!(result.articles[1].num, "5 bis");
    }

    #[test]
    fn parse_articles_contenu_vide_marque_needs_review() {
        let text = "Article 1.\n\nArticle 2. Contenu normal présent ici.";
        let result = parse_articles(text);
        assert!(result.articles[0].needs_review);
        assert!(!result.articles[1].needs_review);
    }

    #[test]
    fn build_report_detecte_trou_et_doublon() {
        let text = "Article 1. Un.\n\nArticle 3. Trois.\n\nArticle 3. Encore trois.";
        let result = parse_articles(text);
        let report = build_report(&result.articles);
        assert_eq!(report.numeric_gaps, vec!["2..2"]);
        assert_eq!(report.numeric_duplicates, vec!["3"]);
    }
}
