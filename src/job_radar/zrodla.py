"""Pobiera oferty pracy z publicznych API dwóch serwisów.

Każde źródło jest podzielone na:
- ``pobierz`` wykonuje zapytanie HTTP,
- ``przetworz_*`` zamienia JSON na obiekty ``Oferta``.

Oba API wymagają podania autora i nie powinny być nadmiernie odpytywane.
"""

from __future__ import annotations

import html
import logging
import re
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx

from job_radar.modele import Oferta

logger = logging.getLogger(__name__)

AGENT_UZYTKOWNIKA = "job-radar/0.1 (projekt portfolio o otwartym kodzie)"

# Remotive pozwala na najwyżej 4 zapytania dziennie; zostajemy znacznie poniżej limitu.
MIN_GODZIN_MIEDZY_POBRANIAMI = 6

_WZORZEC_TAGOW = re.compile(r"<[^>]+>")
_WZORZEC_BIALYCH_ZNAKOW = re.compile(r"\s+")


def html_na_tekst(tekst: str) -> str:
    """Usuwa znaczniki HTML i encje oraz porządkuje odstępy."""
    tekst = _WZORZEC_TAGOW.sub(" ", tekst)
    return _WZORZEC_BIALYCH_ZNAKOW.sub(" ", html.unescape(tekst)).strip()


def _do_utc(wartosc: datetime) -> datetime:
    return wartosc.replace(tzinfo=UTC) if wartosc.tzinfo is None else wartosc.astimezone(UTC)


def _przetworz_elementy(
    elementy: Iterable[dict[str, Any]],
    przetworz_jeden: Callable[[dict[str, Any]], Oferta],
    zrodlo: str,
) -> list[Oferta]:
    """Przetwarza wszystkie elementy, pomijając wadliwe zamiast kończyć działanie."""
    oferty: list[Oferta] = []
    for element in elementy:
        try:
            oferty.append(przetworz_jeden(element))
        except (KeyError, TypeError, ValueError) as blad:
            logger.warning(
                "Pomijanie wadliwego elementu %s %r: %s",
                zrodlo,
                element.get("id"),
                blad,
            )
    return oferty


class Zrodlo(Protocol):
    nazwa: str
    uznanie: str

    def pobierz(self, klient: httpx.Client) -> list[Oferta]: ...


# --- Remotive -----------------------------------------------------------------


def _przetworz_element_remotive(element: dict[str, Any]) -> Oferta:
    return Oferta(
        zrodlo="remotive",
        id_zrodla=str(element["id"]),
        tytul=element["title"].strip(),
        firma=element["company_name"].strip(),
        adres=element["url"],
        lokalizacja=element.get("candidate_required_location") or "Nieznana",
        zdalna=True,
        opublikowano=_do_utc(datetime.fromisoformat(element["publication_date"])),
        tagi=tuple(element.get("tags") or ()),
        opis=html_na_tekst(element.get("description") or ""),
        wynagrodzenie_raw=element.get("salary") or None,
    )


def przetworz_remotive(dane: dict[str, Any]) -> list[Oferta]:
    return _przetworz_elementy(dane.get("jobs", []), _przetworz_element_remotive, "remotive")


class Remotive:
    nazwa = "remotive"
    uznanie = "Remotive (https://remotive.com)"
    adres = "https://remotive.com/api/remote-jobs"

    def __init__(self, kategoria: str = "software-dev") -> None:
        self.kategoria = kategoria

    def pobierz(self, klient: httpx.Client) -> list[Oferta]:
        odpowiedz = klient.get(self.adres, params={"category": self.kategoria})
        odpowiedz.raise_for_status()
        return przetworz_remotive(odpowiedz.json())


# --- Arbeitnow ----------------------------------------------------------------


def _przetworz_element_arbeitnow(element: dict[str, Any]) -> Oferta:
    return Oferta(
        zrodlo="arbeitnow",
        id_zrodla=element["slug"],
        tytul=element["title"].strip(),
        firma=element["company_name"].strip(),
        adres=element["url"],
        lokalizacja=element.get("location") or "Nieznana",
        zdalna=bool(element.get("remote")),
        opublikowano=datetime.fromtimestamp(int(element["created_at"]), tz=UTC),
        tagi=tuple(element.get("tags") or ()),
        opis=html_na_tekst(element.get("description") or ""),
    )


def przetworz_arbeitnow(dane: dict[str, Any]) -> list[Oferta]:
    return _przetworz_elementy(dane.get("data", []), _przetworz_element_arbeitnow, "arbeitnow")


class Arbeitnow:
    nazwa = "arbeitnow"
    uznanie = "Arbeitnow (https://www.arbeitnow.com)"
    adres = "https://www.arbeitnow.com/api/job-board-api"

    def __init__(self, maks_stron: int = 3) -> None:
        self.maks_stron = maks_stron

    def pobierz(self, klient: httpx.Client) -> list[Oferta]:
        oferty: list[Oferta] = []
        for numer_strony in range(1, self.maks_stron + 1):
            odpowiedz = klient.get(self.adres, params={"page": numer_strony})
            odpowiedz.raise_for_status()
            dane = odpowiedz.json()
            oferty.extend(przetworz_arbeitnow(dane))
            if not dane.get("links", {}).get("next"):
                break
        return oferty


WSZYSTKIE_ZRODLA: dict[str, Callable[[], Zrodlo]] = {
    "remotive": Remotive,
    "arbeitnow": Arbeitnow,
}


def utworz_clienta() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": AGENT_UZYTKOWNIKA},
        timeout=30.0,
        follow_redirects=True,
    )
