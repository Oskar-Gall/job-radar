# Plan rozwoju

## v0.1: punkt wyjścia ✅

Pobieranie z dwóch publicznych API, zapis w SQLite, ekstrakcja umiejętności
przez regexy, raport CLI, testy i CI.

## Proste zadania

- [ ] `raport --od 30d`: liczenie ofert opublikowanych w ostatnich N dniach.
- [ ] Pokazanie `najlepsze_firmy` w tabeli terminala (już są w JSON).
- [ ] `job-radar eksport --csv oferty.csv` do analizy w arkuszu lub pandas.

## v0.2: ekstrakcja umiejętności przez LLM z oceną

Cel nie brzmi „użyj AI”, lecz „udowodnij, czy AI jest tutaj lepsze i ile kosztuje”.

- [ ] Ręczne oznaczenie 50 ofert wraz z rzeczywistymi umiejętnościami
      (`evals/zloto.jsonl`).
- [ ] Polecenie `ocen`: precyzja / czułość / F1 ekstraktora wobec zestawu złotego.
- [ ] Pomiar punktu wyjścia opartego na regexach i zapisanie wyników.
- [ ] Ekstraktor LLM zwracający strukturyzowane dane sprawdzane przez Pydantic.
- [ ] Porównanie jakości, kosztu na 1000 ofert i czasu. Wyniki w README.
- [ ] Cache wyników LLM według identyfikatora oferty, aby nie płacić dwa razy.

## v0.3: wynagrodzenia

- [ ] Parsowanie `wynagrodzenie_raw` (`"$80k - $100k"`, `"€60.000–70.000 rocznie"`)
      na minimum, maksimum, walutę i okres.
- [ ] Najpierw reguły, LLM tylko gdy reguły nie potrafią sparsować danych;
      liczenie użycia obu ścieżek.
- [ ] Mediana wynagrodzenia dla każdej umiejętności w raporcie.

## v0.4: trendy w czasie

- [ ] Zaplanowane GitHub Action pobierające dane codziennie i zapisujące
      JSON ze stanem raportu.
- [ ] Wykres zmian zapotrzebowania na umiejętności tydzień po tygodniu
      publikowany przez GitHub Pages.

## v0.5: więcej danych

- [ ] Źródło ofert polskich, np. serwis z publicznym API i zgodnymi warunkami.
- [ ] Deduplikacja tej samej oferty publikowanej na kilku portalach.
