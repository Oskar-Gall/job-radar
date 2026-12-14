from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from job_radar import zrodla
from job_radar.interfejs import aplikacja
from job_radar.magazyn import Magazyn
from tests.conftest import utworz_oferte

uruchomienie = CliRunner()


@pytest.fixture
def udawane_api(
    monkeypatch: pytest.MonkeyPatch,
    dane_remotive: dict[str, Any],
    strona_arbeitnow: dict[str, Any],
) -> list[str]:
    """Przekierowuje każde zapytanie HTTP do przygotowanych danych."""
    wywolania: list[str] = []

    def obsluga(zadanie: httpx.Request) -> httpx.Response:
        wywolania.append(zadanie.url.host)
        dane = dane_remotive if "remotive" in zadanie.url.host else strona_arbeitnow
        return httpx.Response(200, json=dane)

    monkeypatch.setattr(
        zrodla,
        "utworz_clienta",
        lambda: httpx.Client(transport=httpx.MockTransport(obsluga)),
    )
    return wywolania


def test_pobranie_nastepnie_raport(
    tmp_path: Path,
    udawane_api: list[str],
) -> None:
    baza = str(tmp_path / "jobs.db")

    pobranie = uruchomienie.invoke(aplikacja, ["pobierz", "--baza", baza])
    assert pobranie.exit_code == 0, pobranie.output
    assert "remotive: 2 ofert, 2 nowych." in pobranie.output
    assert "arbeitnow: 1 ofert, 1 nowych." in pobranie.output
    assert len(udawane_api) == 2

    raport = uruchomienie.invoke(aplikacja, ["raport", "--baza", baza, "--json"])
    assert raport.exit_code == 0, raport.output
    dane = json.loads(raport.output)
    assert dane["laczna_liczba_ofert"] == 3
    assert dane["oferty_pythona"] == 2


def test_drugie_pobranie_jest_pomijane_bez_wymuszenia(
    tmp_path: Path,
    udawane_api: list[str],
) -> None:
    baza = str(tmp_path / "jobs.db")
    uruchomienie.invoke(aplikacja, ["pobierz", "--baza", baza, "-z", "remotive"])

    pomijanie = uruchomienie.invoke(
        aplikacja,
        ["pobierz", "--baza", baza, "-z", "remotive"],
    )
    assert "pomijanie" in pomijanie.output
    assert len(udawane_api) == 1

    wymuszone = uruchomienie.invoke(
        aplikacja,
        ["pobierz", "--baza", baza, "-z", "remotive", "--wymus"],
    )
    assert "0 nowych" in wymuszone.output
    assert len(udawane_api) == 2


def test_pobranie_odrzuca_nieznane_zrodlo(
    tmp_path: Path,
    udawane_api: list[str],
) -> None:
    wynik = uruchomienie.invoke(
        aplikacja,
        ["pobierz", "--baza", str(tmp_path / "x.db"), "-z", "nieznane"],
    )
    assert wynik.exit_code != 0
    assert udawane_api == []


def test_pobranie_raportuje_blad_http(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(500))
    monkeypatch.setattr(
        zrodla,
        "utworz_clienta",
        lambda: httpx.Client(transport=transport),
    )

    wynik = uruchomienie.invoke(
        aplikacja,
        ["pobierz", "--baza", str(tmp_path / "jobs.db"), "-z", "remotive"],
    )

    assert wynik.exit_code == 1
    assert "żądanie nie powiodło się" in wynik.output


def test_raport_bez_bazy(tmp_path: Path) -> None:
    wynik = uruchomienie.invoke(
        aplikacja,
        ["raport", "--baza", str(tmp_path / "brak.db")],
    )
    assert wynik.exit_code == 1
    assert "Najpierw uruchom" in wynik.output
    assert "pobierz" in wynik.output


def test_tabela_raportu(tmp_path: Path, udawane_api: list[str]) -> None:
    baza = str(tmp_path / "jobs.db")
    uruchomienie.invoke(aplikacja, ["pobierz", "--baza", baza])
    assert len(udawane_api) == 2

    wynik = uruchomienie.invoke(aplikacja, ["raport", "--baza", baza])

    assert wynik.exit_code == 0
    assert "2 z 3 ofert wspomina Python" in wynik.output
    assert "FastAPI" in wynik.output


def test_raport_zakresu_bezpieczenstwa(tmp_path: Path) -> None:
    baza = tmp_path / "jobs.db"
    with Magazyn(baza) as magazyn:
        magazyn.zapisz_oferty(
            [
                utworz_oferte(opis="Security with SIEM and Splunk"),
                utworz_oferte(id_zrodla="2", opis="Python and Docker"),
            ]
        )

    wynik = uruchomienie.invoke(
        aplikacja,
        [
            "raport",
            "--baza",
            str(baza),
            "--zakres",
            "bezpieczenstwo",
            "--json",
        ],
    )

    assert wynik.exit_code == 0, wynik.output
    dane = json.loads(wynik.output)
    assert dane["oferty_bezpieczenstwa"] == 1
    assert dict(dane["umiejetnosci_w_ofertach_bezpieczenstwa"]) == {
        "SIEM": 1,
        "Splunk": 1,
    }
