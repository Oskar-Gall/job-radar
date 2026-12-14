# job-radar

**Jakie umiejętności rynek pracy naprawdę chce obok Pythona?**

`job-radar` pobiera oferty z darmowych, publicznych API serwisów pracy, zapisuje
je w SQLite i liczy technologie, które pojawiają się obok Pythona. Dzięki temu
możesz sprawdzić, czego pracodawcy faktycznie wymagają, zamiast zgadywać.

```text
$ job-radar pobierz
remotive: 12 ofert, 12 nowych.
arbeitnow: 900 ofert, 900 nowych.

$ job-radar raport --ile 12
172 z 912 ofert wspomina Python (19%), 10 z nich zdalnych.

    Umiejętności najczęściej wymagane obok Pythona
┌──────────────────┬────────┬───────┬─────────────┐
│ Umiejętność      │ Oferty │ Udział│             │
├──────────────────┼────────┼───────┼─────────────┤
│ SQL              │     63 │   37% │ ███████████ │
│ Machine Learning │     52 │   30% │ █████████   │
│ CI/CD            │     48 │   28% │ ████████    │
│ AWS              │     45 │   26% │ ████████    │
│ LLM              │     41 │   24% │ ███████     │
│ Azure            │     38 │   22% │ ███████     │
│ Kubernetes       │     34 │   20% │ ██████      │
│ GCP              │     33 │   19% │ ██████      │
│ Git              │     26 │   15% │ █████       │
│ Terraform        │     25 │   15% │ ████        │
│ Docker           │     22 │   13% │ ████        │
│ Linux            │     22 │   13% │ ████        │
└──────────────────┴────────┴───────┴─────────────┘
```

<sub>Prawdziwy wynik z 14 grudnia 2026. Większość ofert pochodzi z Arbeitnow,
więc próbka bardziej odzwierciedla rynek niemiecki.</sub>

## Szybki start

Wymaga [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Oskar-Gall/job-radar.git
cd job-radar
uv sync
uv run job-radar pobierz           # pobiera dane najwyżej raz na 6 godzin z każdego źródła
uv run job-radar raport            # tabela w terminalu
uv run job-radar raport --json     # wynik dla maszyn
uv run job-radar raport --zakres bezpieczenstwo  # umiejętności bezpieczeństwa
```

Jeśli `uv` nie jest dostępne w `PATH` w Windows, użyj:

```powershell
python -m uv run job-radar raport --zakres bezpieczenstwo --json
```

## Jak działa

```text
 Remotive API ─┐                                      ┌─> tabela w terminalu
               ├─> zrodla.py ─> magazyn.py (SQLite) ─> raport.py
Arbeitnow API ─┘    przetworz_*()      deduplikacja    umiejetnosci.py  └─> JSON
```

| Moduł | Odpowiedzialność |
|---|---|
| `zrodla.py` | Zapytania HTTP i czyste funkcje `przetworz_*`, które normalizują dane API |
| `magazyn.py` | SQLite; deduplikacja ofert i zapis czasu ostatniego pobrania |
| `umiejetnosci.py` | Ekstraktor bazowy oparty na słowniku wyrażeń regularnych |
| `raport.py` | Łączy dane: udział Pythona, umiejętności obok Pythona i najlepsze firmy |
| `interfejs.py` | Interfejs wiersza poleceń oparty na `typer` i `rich` |

## Decyzje projektowe

- **Parsowanie jest osobno od HTTP.** `przetworz_remotive()` i
  `przetworz_arbeitnow()` są czystymi funkcjami, więc testy przekazują im JSON
  bez korzystania z sieci. HTTP jest testowany przez `httpx.MockTransport`.
- **Jedna wadliwa oferta nie zatrzymuje całego pobierania.** Wadliwe rekordy
  są zapisane w logu i pomijane.
- **Domyślnie działamy z rozsądkiem.** Każde źródło jest pobierane najwyżej
  raz na 6 godzin. `--wymus` pomija tę zasadę. Każdy wynik podaje źródło danych.
- **Ekstraktor umiejętności jest punktem odniesienia, nie ostateczną odpowiedzią.**
  Dopasowanie regexów jest szybkie, darmowe i wyjaśnialne, ale ma ograniczenia:
  „react” jako czasownik, oferty po niemiecku oraz nietypowe zapisy umiejętności.

## Rozwój

```bash
uv run pytest --cov=job_radar
uv run ruff check . && uv run ruff format --check .
uv run mypy
```

CI uruchamia wszystkie kontrole dla Python 3.11 i 3.14 przy każdym pushu
i pull requestcie.

## Źródła danych

Dane pochodzą z [Remotive](https://remotive.com) i
[Arbeitnow](https://www.arbeitnow.com) przez ich darmowe publiczne API.
Oferty prowadzą do oryginalnych ogłoszeń. Projekt analizuje dane lokalnie
i nie publikuje ich ponownie.

## Licencja

MIT
