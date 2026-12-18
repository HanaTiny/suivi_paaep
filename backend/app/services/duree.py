"""Normalisation des durees de travaux DAO.

Formats acceptes (FR / EN, avec ou sans accents) :
    2 ans 3 mois · 2 ans et 3 mois · 1 an · 15 mois · 18 · 1,5 an · 1a2m · 2 years 6 months
Renvoie un total en mois, ou None si non interpretable.
"""

from __future__ import annotations

import re
import unicodedata

_NUM = r"(\d+(?:[.,]\d+)?)"


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return text.lower().strip()


def parse_duree_mois(value) -> int | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return int(round(float(value)))
    text = _norm(value)
    if not text:
        return None

    # compact : 1a2m / 1an2mois (traite en premier pour eviter "2m" isole)
    m = re.fullmatch(_NUM + r"\s*a\s*" + _NUM + r"\s*m", text)
    if m:
        return int(round(float(m.group(1).replace(",", ".")) * 12 + float(m.group(2).replace(",", "."))))

    total = 0.0
    found = False

    m = re.search(_NUM + r"\s*(?:ans?|annees?|years?|y)\b", text)
    if m:
        total += float(m.group(1).replace(",", ".")) * 12
        found = True
    m = re.search(_NUM + r"\s*(?:mois|months?|m)\b", text)
    if m:
        total += float(m.group(1).replace(",", "."))
        found = True
    if found:
        return int(round(total))

    # nombre seul -> mois
    m = re.fullmatch(_NUM, text)
    if m:
        return int(round(float(m.group(1).replace(",", "."))))
    return None


def format_duree(mois: int | None) -> str | None:
    if mois is None:
        return None
    annees, reste = divmod(int(mois), 12)
    parts = []
    if annees:
        parts.append(f"{annees} an" + ("s" if annees > 1 else ""))
    if reste or not annees:
        parts.append(f"{reste} mois")
    return " ".join(parts)
