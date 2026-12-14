"""Typy danych używane przez całą aplikację."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Oferta:
    """Jedna oferta pracy znormalizowana tak, aby każde źródło wyglądało tak samo."""

    zrodlo: str
    id_zrodla: str
    tytul: str
    firma: str
    adres: str
    lokalizacja: str
    zdalna: bool
    opublikowano: datetime
    tagi: tuple[str, ...] = ()
    opis: str = ""
    wynagrodzenie_raw: str | None = None

    @property
    def tekst_do_przeszukania(self) -> str:
        """Całość tekstu używana do wyszukiwania umiejętności."""
        return " ".join((self.tytul, " ".join(self.tagi), self.opis))
