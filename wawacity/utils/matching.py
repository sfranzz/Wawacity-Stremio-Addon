"""Choix du meilleur résultat dans une liste de résultats de recherche Wawacity.

Module volontairement sans dépendance externe : la logique de sélection est
testable sans réseau ni HTML (voir tests/test_matching.py).

Formats de titres rencontrés sur le site :
  - séries : "FROM - Saison 4 - VOSTFR HD", "Furia (2025) - Saison 2 - VF"
  - films  : "La belle verte [DVDRIP] - TRUEFRENCH"
  - livres : "La terre - Émile Zola (2026) [AudioBooks]"
"""

import re
import unicodedata
from typing import Optional, Sequence, Tuple

# --- Niveaux de correspondance (du plus fiable au moins fiable) ---
EXACT = 4  # le titre "nettoyé" est identique à la requête
WORD_PREFIX = 3  # le titre commence par la requête, à une limite de mot
WORD_CONTAINS = 2  # la requête apparaît comme suite de mots entière
CONTAINS = 1  # la requête apparaît dans le titre, sans limite de mot
NO_MATCH = 0

_YEAR = re.compile(r"\s*\((?:19|20)\d{2}\)")
_SEASON = re.compile(r"\s+-\s+saison\s*\d+.*$", re.IGNORECASE)
_BRACKETS = re.compile(r"\s*\[[^\]]*\].*$")
_NON_ALNUM = re.compile(r"[^0-9a-z]+")


def normalize(text: str) -> str:
    """Minuscules, sans accents ni ponctuation, espaces réduits."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    ascii_text = "".join(c for c in decomposed if not unicodedata.combining(c))
    return _NON_ALNUM.sub(" ", ascii_text.lower()).strip()


def core_title(raw: str) -> str:
    """Retire année, saison, qualité et langue pour ne garder que le titre."""
    text = _YEAR.sub("", raw or "")
    text = _SEASON.sub("", text)
    text = _BRACKETS.sub("", text)
    return text


def score(candidate: str, target: str) -> int:
    """Note un titre de résultat (déjà normalisé) par rapport à la requête."""
    if not target or not candidate:
        return NO_MATCH
    if candidate == target:
        return EXACT
    if candidate.startswith(target + " "):
        return WORD_PREFIX
    if f" {target} " in f" {candidate} ":
        return WORD_CONTAINS
    if target in candidate:
        return CONTAINS
    return NO_MATCH


def pick_best_match(
    candidates: Sequence[Tuple[str, str]],
    title: str,
    title_fr: Optional[str] = None,
) -> Tuple[Optional[str], int]:
    """Retourne (lien, niveau) du meilleur résultat, ou (None, 0).

    `candidates` : liste de (lien, texte affiché) dans l'ordre de la page.
    À niveau égal, le premier résultat de la page l'emporte.
    """
    targets = []
    for value in (title, title_fr):
        normalized = normalize(value) if value else ""
        if normalized and normalized not in targets:
            targets.append(normalized)

    best_link: Optional[str] = None
    best_score = NO_MATCH

    for link, text in candidates:
        candidate = normalize(core_title(text))
        current = max((score(candidate, target) for target in targets), default=NO_MATCH)
        if current > best_score:
            best_link, best_score = link, current
            if best_score == EXACT:
                break

    return best_link, best_score


def single_title_first_link(candidates: Sequence[Tuple[str, str]]) -> Optional[str]:
    """Lien du premier résultat, uniquement si tous les résultats portent le même titre.

    La recherche du site est floue : quand plusieurs titres différents sont renvoyés
    sans qu'aucun ne corresponde à la requête, le premier est le plus souvent hors
    sujet (ex. « The Dangerous Book for Boys » pour « The Boys »). En revanche, quand
    un seul titre est renvoyé (seules les saisons, qualités ou langues varient), il
    s'agit presque toujours du bon contenu sous un titre localisé.
    """
    cores = set()
    first_link: Optional[str] = None
    for link, text in candidates:
        core = normalize(core_title(text))
        if not core:
            continue
        cores.add(core)
        if first_link is None:
            first_link = link
    if len(cores) == 1:
        return first_link or None
    return None