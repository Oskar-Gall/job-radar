from __future__ import annotations

from job_radar.raport import zbuduj_raport
from tests.conftest import utworz_oferte


def test_raport_zlicza_umiejetnosci_tylko_w_ofertach_pythona() -> None:
    oferty = [
        utworz_oferte(
            id_zrodla="1",
            opis="Python, Docker, AWS",
            firma="Acme",
        ),
        utworz_oferte(
            id_zrodla="2",
            opis="Python and Docker",
            firma="Acme",
            zdalna=False,
        ),
        utworz_oferte(
            id_zrodla="3",
            tytul="Java dev",
            opis="Java, Docker",
            firma="Beta",
        ),
    ]

    raport = zbuduj_raport(oferty)

    assert raport.laczna_liczba_ofert == 3
    assert raport.liczba_ofert_w_zakresie == 2
    assert raport.liczba_zdalnych_ofert_w_zakresie == 1
    assert raport.umiejetnosci_w_zakresie == [("Docker", 2), ("AWS", 1)]
    assert raport.najlepsze_firmy == [("Acme", 2)]
    assert raport.udzial_zakresu == 2 / 3


def test_raport_respektuje_limit() -> None:
    oferty = [utworz_oferte(opis="Python Docker AWS SQL Redis")]

    assert len(zbuduj_raport(oferty, limit=2).umiejetnosci_w_zakresie) == 2


def test_raport_bezpieczenstwa_zlicza_tylko_oferty_bezpieczenstwa() -> None:
    oferty = [
        utworz_oferte(
            id_zrodla="1",
            opis="Security: SIEM, Splunk, Sentinel, OSCP and cloud",
            firma="Acme",
        ),
        utworz_oferte(
            id_zrodla="2",
            opis="Cybersecurity with Splunk and cloud",
            firma="Acme",
            zdalna=False,
        ),
        utworz_oferte(
            id_zrodla="3",
            opis="Python and Docker",
            firma="Beta",
        ),
        utworz_oferte(
            id_zrodla="4",
            opis="SIEM only",
            firma="Gamma",
        ),
    ]

    raport = zbuduj_raport(oferty, zakres="bezpieczenstwo")

    assert raport.laczna_liczba_ofert == 4
    assert raport.liczba_ofert_w_zakresie == 3
    assert raport.liczba_zdalnych_ofert_w_zakresie == 2
    assert dict(raport.umiejetnosci_w_zakresie) == {
        "SIEM": 2,
        "Splunk": 2,
        "Sentinel": 1,
        "OSCP": 1,
        "Cloud": 2,
    }
    assert raport.najlepsze_firmy == [("Acme", 2), ("Gamma", 1)]


def test_raport_bez_ofert() -> None:
    raport = zbuduj_raport([])

    assert raport.laczna_liczba_ofert == 0
    assert raport.udzial_zakresu == 0.0
    assert raport.do_slownika()["udzial_pythona"] == 0.0
