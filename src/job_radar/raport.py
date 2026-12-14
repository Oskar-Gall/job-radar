"""Przekształca listę ofert w liczby przydatne do analizy."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Literal

from job_radar.modele import Oferta
from job_radar.umiejetnosci import wyodrebnij_umiejetnosci

Zakres = Literal["python", "bezpieczenstwo"]

_UMIEJETNOSCI_BEZPIECZENSTWA = {"SIEM", "Splunk", "Sentinel", "OSCP", "Cloud"}
_UMIEJETNOSCI_OFERT_BEZPIECZENSTWA = _UMIEJETNOSCI_BEZPIECZENSTWA - {"Cloud"} | {"Security"}


@dataclass(frozen=True)
class Raport:
    zakres: Zakres
    laczna_liczba_ofert: int
    liczba_ofert_w_zakresie: int
    liczba_zdalnych_ofert_w_zakresie: int
    oferty_po_zrodlach: dict[str, int]
    umiejetnosci_w_zakresie: list[tuple[str, int]]
    najlepsze_firmy: list[tuple[str, int]]

    @property
    def udzial_zakresu(self) -> float:
        if not self.laczna_liczba_ofert:
            return 0.0
        return self.liczba_ofert_w_zakresie / self.laczna_liczba_ofert

    def do_slownika(self) -> dict[str, Any]:
        dane = asdict(self)
        dane.pop("zakres")
        if self.zakres == "python":
            dane["oferty_pythona"] = dane.pop("liczba_ofert_w_zakresie")
            dane["zdalne_oferty_pythona"] = dane.pop("liczba_zdalnych_ofert_w_zakresie")
            dane["umiejetnosci_obok_pythona"] = dane.pop("umiejetnosci_w_zakresie")
            dane["udzial_pythona"] = round(self.udzial_zakresu, 4)
        else:
            dane["oferty_bezpieczenstwa"] = dane.pop("liczba_ofert_w_zakresie")
            dane["zdalne_oferty_bezpieczenstwa"] = dane.pop("liczba_zdalnych_ofert_w_zakresie")
            dane["umiejetnosci_w_ofertach_bezpieczenstwa"] = dane.pop("umiejetnosci_w_zakresie")
            dane["udzial_bezpieczenstwa"] = round(self.udzial_zakresu, 4)
        return dane


def zbuduj_raport(
    oferty: list[Oferta],
    limit: int = 15,
    zakres: Zakres = "python",
) -> Raport:
    if zakres not in ("python", "bezpieczenstwo"):
        raise ValueError(f"Nieobsługiwany zakres: {zakres}")

    umiejetnosci_ofert = [
        (oferta, wyodrebnij_umiejetnosci(oferta.tekst_do_przeszukania)) for oferta in oferty
    ]
    if zakres == "python":
        oferty_w_zakresie = [
            (oferta, umiejetnosci)
            for oferta, umiejetnosci in umiejetnosci_ofert
            if "Python" in umiejetnosci
        ]
    else:
        oferty_w_zakresie = [
            (oferta, umiejetnosci)
            for oferta, umiejetnosci in umiejetnosci_ofert
            if _UMIEJETNOSCI_OFERT_BEZPIECZENSTWA & umiejetnosci
        ]

    licznik_umiejetnosci: Counter[str] = Counter()
    for _, umiejetnosci in oferty_w_zakresie:
        if zakres == "python":
            licznik_umiejetnosci.update(umiejetnosci - {"Python"})
        else:
            licznik_umiejetnosci.update(umiejetnosci & _UMIEJETNOSCI_BEZPIECZENSTWA)

    return Raport(
        zakres=zakres,
        laczna_liczba_ofert=len(oferty),
        liczba_ofert_w_zakresie=len(oferty_w_zakresie),
        liczba_zdalnych_ofert_w_zakresie=sum(1 for oferta, _ in oferty_w_zakresie if oferta.zdalna),
        oferty_po_zrodlach=dict(Counter(oferta.zrodlo for oferta in oferty)),
        umiejetnosci_w_zakresie=licznik_umiejetnosci.most_common(limit),
        najlepsze_firmy=Counter(oferta.firma for oferta, _ in oferty_w_zakresie).most_common(5),
    )
