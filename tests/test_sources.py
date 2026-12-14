from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from job_radar.zrodla import (
    Arbeitnow,
    Remotive,
    html_na_tekst,
    przetworz_arbeitnow,
    przetworz_remotive,
)


def test_html_na_tekst_usuwa_znaczniki_encje_i_odstepy() -> None:
    assert html_na_tekst("<p>Python &amp;\n\n <b>SQL</b></p>") == "Python & SQL"


def test_przetwarza_remotive(dane_remotive: dict[str, Any]) -> None:
    oferty = przetworz_remotive(dane_remotive)

    assert len(oferty) == 2
    pierwsza, druga = oferty
    assert pierwsza.id_zrodla == "101"
    assert pierwsza.tytul == "Backend Engineer"
    assert pierwsza.opis == "We use Python & FastAPI."
    assert pierwsza.opublikowano == datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    assert pierwsza.tagi == ("python", "aws")
    assert pierwsza.zdalna is True
    assert druga.lokalizacja == "Nieznana"
    assert druga.wynagrodzenie_raw is None


def test_pomija_wadliwe_elementy(
    dane_remotive: dict[str, Any],
    caplog: pytest.LogCaptureFixture,
) -> None:
    del dane_remotive["jobs"][0]["title"]

    oferty = przetworz_remotive(dane_remotive)

    assert [oferta.id_zrodla for oferta in oferty] == ["102"]
    assert "Pomijanie wadliwego elementu remotive" in caplog.text


def test_przetwarza_arbeitnow(strona_arbeitnow: dict[str, Any]) -> None:
    (oferta,) = przetworz_arbeitnow(strona_arbeitnow)

    assert oferta.id_zrodla == "data-engineer-berlin-1"
    assert oferta.zdalna is False
    assert oferta.lokalizacja == "Berlin"
    assert oferta.opublikowano == datetime.fromtimestamp(1764583200, tz=UTC)


def test_remotive_pobiera_kategorie(dane_remotive: dict[str, Any]) -> None:
    zobaczone: list[httpx.Request] = []

    def obsluga(zadanie: httpx.Request) -> httpx.Response:
        zobaczone.append(zadanie)
        return httpx.Response(200, json=dane_remotive)

    with httpx.Client(transport=httpx.MockTransport(obsluga)) as klient:
        oferty = Remotive(kategoria="data").pobierz(klient)

    assert len(oferty) == 2
    assert zobaczone[0].url.params["category"] == "data"


def test_arbeitnow_podaza_za_stronami_do_braku_nastepnej(
    strona_arbeitnow: dict[str, Any],
) -> None:
    strony: list[str] = []

    def obsluga(zadanie: httpx.Request) -> httpx.Response:
        numer_strony = zadanie.url.params["page"]
        strony.append(numer_strony)
        tresc = dict(
            strona_arbeitnow,
            links={"next": "dalej" if numer_strony == "1" else None},
        )
        return httpx.Response(200, json=tresc)

    with httpx.Client(transport=httpx.MockTransport(obsluga)) as klient:
        oferty = Arbeitnow(maks_stron=5).pobierz(klient)

    assert strony == ["1", "2"]
    assert len(oferty) == 2


def test_arbeitnow_respektuje_maks_stron(strona_arbeitnow: dict[str, Any]) -> None:
    odwiedzane_strony: list[str] = []

    def obsluga(zadanie: httpx.Request) -> httpx.Response:
        odwiedzane_strony.append(zadanie.url.params["page"])
        return httpx.Response(
            200,
            json=dict(strona_arbeitnow, links={"next": "zawsze"}),
        )

    with httpx.Client(transport=httpx.MockTransport(obsluga)) as klient:
        oferty = Arbeitnow(maks_stron=3).pobierz(klient)

    assert len(oferty) == 3
    assert odwiedzane_strony == ["1", "2", "3"]


def test_pobieranie_zglasza_blad_http() -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(503))
    with httpx.Client(transport=transport) as klient, pytest.raises(httpx.HTTPStatusError):
        Remotive().pobierz(klient)
