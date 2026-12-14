from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from job_radar.magazyn import Magazyn
from job_radar.modele import Oferta
from tests.conftest import utworz_oferte


def test_oferty_przetrwaja_otwarcie_bazy(tmp_path: Path) -> None:
    baza = tmp_path / "jobs.db"
    oferta = utworz_oferte(tagi=("python", "sql"), wynagrodzenie_raw="100k", zdalna=False)

    with Magazyn(baza) as magazyn:
        magazyn.zapisz_oferty([oferta])

    with Magazyn(baza) as magazyn:
        zaladowane = magazyn.zaladuj_oferty()

    assert zaladowane == [oferta]


def test_zapis_ofert_zlicza_tylko_nowe(tmp_path: Path) -> None:
    with Magazyn(tmp_path / "jobs.db") as magazyn:
        assert (
            magazyn.zapisz_oferty([utworz_oferte(id_zrodla="1"), utworz_oferte(id_zrodla="2")]) == 2
        )
        assert (
            magazyn.zapisz_oferty([utworz_oferte(id_zrodla="2"), utworz_oferte(id_zrodla="3")]) == 1
        )
        assert [oferta.id_zrodla for oferta in magazyn.zaladuj_oferty()] == ["1", "2", "3"]


def test_duplikat_nie_nadpisuje_oferty(tmp_path: Path) -> None:
    oryginal = utworz_oferte(id_zrodla="1", tytul="Oryginał")
    zamiennik = utworz_oferte(id_zrodla="1", tytul="Zamiennik")

    with Magazyn(tmp_path / "jobs.db") as magazyn:
        assert magazyn.zapisz_oferty([oryginal]) == 1
        assert magazyn.zapisz_oferty([zamiennik]) == 0
        assert magazyn.zaladuj_oferty() == [oryginal]


def test_ten_sam_id_z_innych_zrodel_jest_zachowany(tmp_path: Path) -> None:
    with Magazyn(tmp_path / "jobs.db") as magazyn:
        magazyn.zapisz_oferty([utworz_oferte(zrodlo="a"), utworz_oferte(zrodlo="b")])
        assert [oferta.zrodlo for oferta in magazyn.zaladuj_oferty()] == ["a", "b"]


def test_blad_partii_nie_zostawia_czesciowych_wierszy(tmp_path: Path) -> None:
    def oferty_potem_blad() -> Iterator[Oferta]:
        yield utworz_oferte(id_zrodla="1")
        raise RuntimeError("wadliwa partia")

    with Magazyn(tmp_path / "jobs.db") as magazyn:
        with pytest.raises(RuntimeError, match="wadliwa partia"):
            magazyn.zapisz_oferty(oferty_potem_blad())
        assert magazyn.zaladuj_oferty() == []


def test_dziennik_pobran_zapisuje_i_aktualizuje_czas(tmp_path: Path) -> None:
    pierwszy = datetime(2026, 12, 1, 8, tzinfo=UTC)
    drugi = datetime(2026, 12, 1, 16, tzinfo=UTC)

    with Magazyn(tmp_path / "jobs.db") as magazyn:
        assert magazyn.ostatnie_pobranie("remotive") is None
        magazyn.zapisz_pobranie("remotive", pierwszy)
        assert magazyn.ostatnie_pobranie("remotive") == pierwszy
        magazyn.zapisz_pobranie("remotive", drugi)
        assert magazyn.ostatnie_pobranie("remotive") == drugi
