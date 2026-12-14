"""Tests unitaires (sans réseau) du choix du meilleur résultat de recherche.

Les titres viennent des pages réellement enregistrées dans tests/cassettes.
"""

from wawacity.utils.matching import (
    CONTAINS,
    EXACT,
    WORD_CONTAINS,
    WORD_PREFIX,
    core_title,
    normalize,
    pick_best_match,
    score,
    single_title_first_link,
)


def test_core_title_strips_season_year_quality_and_language():
    assert core_title("FROM - Saison 4 - VOSTFR HD") == "FROM"
    assert core_title("Furia (2025) - Saison 2 - VF") == "Furia"
    assert core_title("La belle verte [DVDRIP] - TRUEFRENCH") == "La belle verte"
    assert core_title("La terre - Émile Zola (2026) [AudioBooks]") == "La terre - Émile Zola"


def test_normalize_ignores_case_accents_and_punctuation():
    assert normalize("La Quatrième Dimension") == "la quatrieme dimension"
    assert normalize("L’Illusion de Yakushima") == normalize("l'illusion de yakushima")
    assert normalize("F.B.I.") == "f b i"


def test_score_levels():
    assert score("the boys", "the boys") == EXACT
    assert score("the boys presents diabolical", "the boys") == WORD_PREFIX
    assert score("watch the boys now", "the boys") == WORD_CONTAINS
    assert score("fromage", "from") == CONTAINS
    assert score("cosby show", "creepshow 2") == 0


def test_exact_title_beats_an_earlier_prefix_match():
    # Avant : le premier titre qui commençait par la requête gagnait.
    candidates = [
        ("?p=serie&id=1-the-boys-presents-diabolical-saison1", "The Boys Presents: Diabolical - Saison 1 - VF"),
        ("?p=serie&id=2-the-boys-saison4", "The Boys - Saison 4 - VF"),
    ]
    link, level = pick_best_match(candidates, "The Boys")
    assert link == "?p=serie&id=2-the-boys-saison4"
    assert level == EXACT


def test_fuzzy_site_results_the_boys():
    # La recherche du site est floue : les premiers résultats sont hors sujet.
    candidates = [
        ("?p=serie&id=1820-the-dangerous-book-for-boys-saison1", "The Dangerous Book for Boys - Saison 1 - VF HD"),
        ("?p=serie&id=900-nowhere-boys-saison1", "Nowhere Boys : entre deux mondes - Saison 1 - VF HD"),
        ("?p=serie&id=3445-the-boys-saison1", "The Boys - Saison 1 - VF HD"),
    ]
    link, level = pick_best_match(candidates, "The Boys")
    assert link == "?p=serie&id=3445-the-boys-saison1"
    assert level == EXACT


def test_from_picks_the_series_not_similar_titles():
    candidates = [
        ("?p=serie&id=10-from-saison4", "FROM - Saison 4 - VOSTFR"),
        ("?p=serie&id=11-furies-saison2", "Furies - Saison 2 - VF HD"),
        ("?p=serie&id=12-for-all-mankind-saison5", "For All Mankind - Saison 5 - VF"),
    ]
    assert pick_best_match(candidates, "FROM")[0] == "?p=serie&id=10-from-saison4"


def test_film_title_with_quality_tag():
    candidates = [
        ("?p=film&id=1-belle-belle-belle", "Belle, Belle, Belle [WEB-DL 720p] - FRENCH"),
        ("?p=film&id=2-la-belle-verte", "La belle verte [DVDRIP] - TRUEFRENCH"),
        ("?p=film&id=3-la-belle-et-la-belle", "La Belle et la Belle [HDRIP] - FRENCH"),
    ]
    link, level = pick_best_match(candidates, "La Belle Verte")
    assert link == "?p=film&id=2-la-belle-verte"
    assert level == EXACT


def test_french_title_from_tmdb_is_used():
    candidates = [("?p=serie&id=5-la-quatrieme-dimension-saison1", "La Quatrième dimension - Saison 1 - VF")]
    link, level = pick_best_match(candidates, "The Twilight Zone", "La Quatrième Dimension")
    assert link == "?p=serie&id=5-la-quatrieme-dimension-saison1"
    assert level == EXACT


def test_unrelated_letter_listing_has_no_match():
    # Page "letter=c" pour Creepshow 2 : ni Cosby Show ni Clair de lune ne conviennent.
    candidates = [
        ("?p=serie&id=20-cosby-show-saison4", "Cosby Show - Saison 4 - VF"),
        ("?p=serie&id=21-clair-de-lune-saison4", "Clair de lune - Saison 4 - VF"),
    ]
    assert pick_best_match(candidates, "Creepshow 2") == (None, 0)


def test_unrelated_movie_letter_listing_has_no_match():
    candidates = [
        ("?p=film&id=30-invasion-los-angeles", "Invasion Los Angeles [4K LIGHT] - MULTI (TRUEFRENCH)"),
        ("?p=film&id=31-interstellar", "Interstellar [BLURAY REMUX 4K] - MULTI (TRUEFRENCH)"),
    ]
    assert pick_best_match(candidates, "ImagiedMovie") == (None, 0)


def test_first_candidate_wins_on_equal_score():
    candidates = [
        ("a", "From - Saison 1 - MULTI 4K UHD"),
        ("b", "From - Saison 1 - VF"),
    ]
    assert pick_best_match(candidates, "From")[0] == "a"


def test_empty_inputs():
    assert pick_best_match([], "The Boys") == (None, 0)
    assert pick_best_match([("a", "The Boys - Saison 1 - VF")], "") == (None, 0)
    assert pick_best_match([("a", "The Boys - Saison 1 - VF")], "   ") == (None, 0)


def test_fallback_allowed_when_site_returns_a_single_title():
    # "The Twilight Zone" (1959) sans titre français : un seul titre localisé est renvoyé.
    candidates = [
        ("?p=serie&id=5-la-quatrieme-dimension-saison1", "La Quatrième dimension - Saison 1 - VF"),
        ("?p=serie&id=6-la-quatrieme-dimension-saison1", "La Quatrième dimension - Saison 1 - VOSTFR"),
    ]
    assert pick_best_match(candidates, "The Twilight Zone") == (None, 0)
    assert single_title_first_link(candidates) == "?p=serie&id=5-la-quatrieme-dimension-saison1"


def test_fallback_refused_when_several_distinct_titles():
    candidates = [
        ("?p=serie&id=1820-the-dangerous-book-for-boys-saison1", "The Dangerous Book for Boys - Saison 1 - VF HD"),
        ("?p=serie&id=900-nowhere-boys-saison1", "Nowhere Boys : entre deux mondes - Saison 1 - VF HD"),
    ]
    assert single_title_first_link(candidates) is None


def test_fallback_with_films_of_the_same_title_in_several_qualities():
    candidates = [
        ("?p=film&id=1-noise", "Noise [WEBRIP] - TRUEFRENCH"),
        ("?p=film&id=2-noise", "Noise [WEBRIP 1080p] - MULTI (TRUEFRENCH)"),
    ]
    assert single_title_first_link(candidates) == "?p=film&id=1-noise"


def test_fallback_empty_candidates():
    assert single_title_first_link([]) is None