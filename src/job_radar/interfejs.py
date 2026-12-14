"""Interfejs wiersza poleceń: ``job-radar pobierz`` i ``job-radar raport``."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

import httpx
import typer
from rich.console import Console
from rich.table import Table

from job_radar import zrodla
from job_radar.magazyn import Magazyn
from job_radar.raport import Raport, Zakres, zbuduj_raport

aplikacja = typer.Typer(
    help="Jakie umiejętności rynek chce obok Pythona?",
    no_args_is_help=True,
)
konsole = Console()

OpcjaBazy = Annotated[
    Path,
    typer.Option(
        "--baza",
        envvar="JOB_RADAR_DB",
        help="Plik SQLite przechowujący oferty.",
    ),
]
DOMYSLNA_BAZA = Path("job_radar.db")


@aplikacja.command()
def pobierz(
    baza: OpcjaBazy = DOMYSLNA_BAZA,
    zrodlo: Annotated[
        list[str] | None,
        typer.Option("--zrodlo", "-z", help="Tylko wskazane źródła."),
    ] = None,
    wymus: Annotated[
        bool,
        typer.Option("--wymus", help="Pomiń minimalną przerwę między pobraniami."),
    ] = False,
) -> None:
    """Pobiera świeże oferty z publicznych API i zapisuje nowe pozycje."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    nazwy = zrodlo or list(zrodla.WSZYSTKIE_ZRODLA)
    nieznane = set(nazwy) - set(zrodla.WSZYSTKIE_ZRODLA)
    if nieznane:
        raise typer.BadParameter(f"nieznane źródło(a): {', '.join(sorted(nieznane))}")

    minimalna_przerwa = timedelta(hours=zrodla.MIN_GODZIN_MIEDZY_POBRANIAMI)
    problem = False
    with Magazyn(baza) as magazyn, zrodla.utworz_clienta() as klient:
        for nazwa in nazwy:
            ostatnie = magazyn.ostatnie_pobranie(nazwa)
            if ostatnie and not wymus and datetime.now(UTC) - ostatnie < minimalna_przerwa:
                konsole.print(f"[yellow]{nazwa}[/]: pobrano o {ostatnie:%H:%M} UTC, pomijanie.")
                continue

            obiekt_zrodla = zrodla.WSZYSTKIE_ZRODLA[nazwa]()
            try:
                oferty = obiekt_zrodla.pobierz(klient)
            except httpx.HTTPError as wyjatek:
                konsole.print(f"[red]{nazwa}[/]: żądanie nie powiodło się: {wyjatek}")
                problem = True
                continue

            nowe = magazyn.zapisz_oferty(oferty)
            magazyn.zapisz_pobranie(nazwa)
            konsole.print(f"[green]{nazwa}[/]: {len(oferty)} ofert, {nowe} nowych.")
            konsole.print(f"  [dim]Dane: {obiekt_zrodla.uznanie}[/]")

    if problem:
        raise typer.Exit(code=1)


@aplikacja.command()
def raport(
    baza: OpcjaBazy = DOMYSLNA_BAZA,
    limit: Annotated[
        int,
        typer.Option("--ile", min=1, help="Ile umiejętności wyświetlić."),
    ] = 15,
    jako_json: Annotated[
        bool,
        typer.Option("--json", help="Wyświetl JSON zamiast tabeli."),
    ] = False,
    zakres: Annotated[
        Zakres,
        typer.Option(
            "--zakres",
            help="Umiejętności obok Pythona lub w ofertach bezpieczeństwa.",
        ),
    ] = "python",
) -> None:
    """Pokazuje umiejętności w ofertach Pythona lub bezpieczeństwa."""
    if not baza.exists():
        konsole.print(
            f"[red]Brak bazy pod ścieżką {baza}.[/] Najpierw uruchom [bold]job-radar pobierz[/]."
        )
        raise typer.Exit(code=1)

    with Magazyn(baza) as magazyn:
        wynik = zbuduj_raport(
            magazyn.zaladuj_oferty(),
            limit=limit,
            zakres=zakres,
        )

    if jako_json:
        typer.echo(json.dumps(wynik.do_slownika(), indent=2, ensure_ascii=False))
    else:
        _wyswietl_raport(wynik, zakres)


def _wyswietl_raport(wynik: Raport, zakres: Zakres) -> None:
    etykieta_zakresu = "Python" if zakres == "python" else "Bezpieczeństwo"
    konsole.print(
        f"\n[bold]{wynik.liczba_ofert_w_zakresie}[/] "
        f"z {wynik.laczna_liczba_ofert} ofert wspomina {etykieta_zakresu} "
        f"([bold]{wynik.udzial_zakresu:.0%}[/]), "
        f"{wynik.liczba_zdalnych_ofert_w_zakresie} z nich zdalnych.\n"
    )
    if not wynik.liczba_ofert_w_zakresie:
        return

    tytul_tabeli = (
        "Umiejętności najczęściej wymagane obok Pythona"
        if zakres == "python"
        else "Umiejętności bezpieczeństwa w ofertach bezpieczeństwa"
    )
    tabela = Table(title=tytul_tabeli)
    tabela.add_column("Umiejętność")
    tabela.add_column("Oferty", justify="right")
    tabela.add_column("Udział", justify="right")
    tabela.add_column("")
    for umiejetnosc, liczba in wynik.umiejetnosci_w_zakresie:
        udzial = liczba / wynik.liczba_ofert_w_zakresie
        tabela.add_row(
            umiejetnosc,
            str(liczba),
            f"{udzial:.0%}",
            "█" * max(1, round(udzial * 30)),
        )
    konsole.print(tabela)

    linia_zrodel = ", ".join(
        f"{nazwa}: {liczba}" for nazwa, liczba in wynik.oferty_po_zrodlach.items()
    )
    konsole.print(f"[dim]Oferty według źródeł: {linia_zrodel}[/]")


if __name__ == "__main__":
    aplikacja()
