"""Trwałość danych w SQLite przy użyciu tylko standardowej biblioteki."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from job_radar.modele import Oferta

_SCHEMAT = """
CREATE TABLE IF NOT EXISTS jobs (
    source       TEXT NOT NULL,
    source_id    TEXT NOT NULL,
    title        TEXT NOT NULL,
    company      TEXT NOT NULL,
    url          TEXT NOT NULL,
    location     TEXT NOT NULL,
    remote       INTEGER NOT NULL,
    published_at TEXT NOT NULL,
    tags         TEXT NOT NULL,
    description  TEXT NOT NULL,
    salary_raw   TEXT,
    fetched_at   TEXT NOT NULL,
    PRIMARY KEY (source, source_id)
);
CREATE TABLE IF NOT EXISTS fetch_log (
    source     TEXT PRIMARY KEY,
    fetched_at TEXT NOT NULL
);
"""

_WSTAW_OFERTE = """
INSERT OR IGNORE INTO jobs (
    source, source_id, title, company, url, location, remote,
    published_at, tags, description, salary_raw, fetched_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_WYBIERZ_OFERTY = """
SELECT
    source, source_id, title, company, url, location, remote,
    published_at, tags, description, salary_raw
FROM jobs
ORDER BY source, source_id
"""


class Magazyn:
    def __init__(self, sciezka: Path | str) -> None:
        self.polaczenie = sqlite3.connect(sciezka)
        self.polaczenie.row_factory = sqlite3.Row
        self.polaczenie.executescript(_SCHEMAT)

    def zamknij(self) -> None:
        self.polaczenie.close()

    def __enter__(self) -> Magazyn:
        return self

    def __exit__(self, *_: object) -> None:
        self.zamknij()

    def zapisz_oferty(
        self,
        oferty: Iterable[Oferta],
        czas: datetime | None = None,
    ) -> int:
        """Wstawia tylko nowe oferty i zwraca ich liczbę."""
        pobrano_o = (czas or datetime.now(UTC)).isoformat()
        przed = self.polaczenie.total_changes
        with self.polaczenie:
            self.polaczenie.executemany(
                _WSTAW_OFERTE,
                (
                    (
                        oferta.zrodlo,
                        oferta.id_zrodla,
                        oferta.tytul,
                        oferta.firma,
                        oferta.adres,
                        oferta.lokalizacja,
                        int(oferta.zdalna),
                        oferta.opublikowano.isoformat(),
                        json.dumps(list(oferta.tagi)),
                        oferta.opis,
                        oferta.wynagrodzenie_raw,
                        pobrano_o,
                    )
                    for oferta in oferty
                ),
            )
        return self.polaczenie.total_changes - przed

    def zaladuj_oferty(self) -> list[Oferta]:
        wiersze = self.polaczenie.execute(_WYBIERZ_OFERTY)
        return [
            Oferta(
                zrodlo=wiersz["source"],
                id_zrodla=wiersz["source_id"],
                tytul=wiersz["title"],
                firma=wiersz["company"],
                adres=wiersz["url"],
                lokalizacja=wiersz["location"],
                zdalna=bool(wiersz["remote"]),
                opublikowano=datetime.fromisoformat(wiersz["published_at"]),
                tagi=tuple(json.loads(wiersz["tags"])),
                opis=wiersz["description"],
                wynagrodzenie_raw=wiersz["salary_raw"],
            )
            for wiersz in wiersze
        ]

    def ostatnie_pobranie(self, zrodlo: str) -> datetime | None:
        wiersz = self.polaczenie.execute(
            "SELECT fetched_at FROM fetch_log WHERE source = ?",
            (zrodlo,),
        ).fetchone()
        return datetime.fromisoformat(wiersz["fetched_at"]) if wiersz else None

    def zapisz_pobranie(
        self,
        zrodlo: str,
        kiedy: datetime | None = None,
    ) -> None:
        with self.polaczenie:
            self.polaczenie.execute(
                "INSERT INTO fetch_log VALUES (?, ?)"
                " ON CONFLICT(source) DO UPDATE SET fetched_at = excluded.fetched_at",
                (zrodlo, (kiedy or datetime.now(UTC)).isoformat()),
            )
