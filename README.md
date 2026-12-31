# ROZDANIA

Zbiera **rozdania (giveaway) i darmowe pakiety** z kilku źródeł i — co jest
istotne — **weryfikuje**, czy oferta naprawdę jest darmowa. Osobno: zbieranie
to jedno zadanie, sprawdzanie drugie, więc są dwa osobne programy.

| Stan (przykład z lokalnej bazy, zmienia się po pobraniu) | |
|---|---|
| gier (metadane) | **513** |
| paczek w bazie | **1164** (ok. 29 521 GB łącznie, metadane) |
| darmowych ofert | **89** |
| kontrola danych | `./sprawdz.sh` / `./sprawdz.sh --bez-http` (wynik zależy od bazy) |
| zależności zewnętrzne | **zero** — standardowa biblioteka |

## Uruchomienie

```bash
./setup.sh        # sprawdza Pythona, stdlib, kompiluje pliki, tworzy dane/cache
./pobierz.sh      # domyślnie: pojedyncze gry (metadane) + darmowe oferty
./pobierz.sh --platformy nes,snes,ps1,ps2,n64  # gry z wybranych platform
./pobierz.sh --platformy software --pakiety     # metadane z kolekcji archive.org/details/software (opcja, limitowana)
./pobierz.sh --pakiety  # duże paczki/archiwa ROM-ów (ostrożnie, dużo śmieci/ryzyka)
./sprawdz.sh      # kontrole na danych (w tym kilka żywych URL-i archive.org)
./sprawdz.sh --bez-http  # te same kontrole lokalne, bez ruchu sieciowego
./weryfikuj.sh    # otwiera stronę każdej oferty i czyta — wolne, osobno
./start.sh        # serwer do podglądania
./status.sh       # sprawdza czy serwer działa
./stop.sh         # zatrzymuje serwer
python3 eksportuj.py  # eksport katalogu do Markdown (awesome-retro)
```

Wymagania: **Python >= 3.10**. Brak zależności zewnętrznych (stdlib only, bez pip/venv).
Szybkie sprawdzenie środowiska: `./setup.sh`.

## Bezpieczeństwo (ważne)

- **Tylko metadane/linki.** ROZDANIA nie pobiera ROM-ów, archiwów ani plików wykonywalnych.
- **Archive.org jest niezaufane.** Paczki mogą zawierać uszkodzone pliki, śmieci, nielegalne treści w Twojej jurysdykcji albo **złośliwe oprogramowanie**. To dotyczy też „normalnie wyglądających” paczek.
- **Nic nie uruchamiaj automatycznie.** Przed użyciem: weryfikuj hash/źródło, sprawdzaj formaty, skanuj w izolacji/sandboxie, używaj osobnego środowiska.
- **Serwer tylko lokalnie.** UI działa na `127.0.0.1` (nie wystawiaj publicznie).
- **Ochrona przed SSRF/prywatnymi adresami.** Skrypty HTTP blokują `localhost`, adresy prywatne/loopback/link-local, `file://` i podejrzane redirecty.
- **Brak gwarancji.** Wpis w katalogu nie oznacza, że coś jest bezpieczne, kompletne, legalne do pobrania/użycia ani warte uwagi.

## Wyszukiwarka / metadane lokalne

- Po pobraniu metadane są lokalnie w SQLite (`dane/rozdania.db`).
- Wyszukiwanie gier i paczek używa lokalnego FTS5 (szybkie, offline po pobraniu).
- API: `/api/gry?q=...`, `/api/pakiety?q=...`, `/api/szukaj?q=...`.
- Źródła można scalać (kolejne uruchomienia `pobierz.sh` łączą rekordy po ID).

## Katalog retro (awesome-retro)

Projekt może służyć jako lokalny katalog retro pogrupowany po konsolach/platformach:
metadane, rok, gatunek, region, link do archive.org. Eksport:

```bash
python3 eksportuj.py --out katalog
```

Tworzy `katalog/README.md` i `katalog/<platforma>.md`. To widok katalogu, nie
rekomendacja pobierania.

## Uczciwie o tym, co to potwierdza

`sprawdz.sh` sprawdza dane lokalnie i (domyślnie) robi też kilka żywych HTTP-checków URL-i.
Użyj `./sprawdz.sh --bez-http`, gdy chcesz pełnego checka bez ruchu sieciowego.
Wynik „zaliczone” znaczy „sprawdzone na danych", nie „na pewno działa”.
Weryfikacja ceny wymaga otwarcia każdej strony sklepu — dlatego `weryfikuj.sh`
jest osobnym, wolnym krokiem, a nie częścią pobierania.

Nie ma tu testów jednostkowych. I to jest świadome, z komentarzem w kodzie
(`sprawdz.py`):

> Nie jest to test „czy kod jest poprawny". Test napisany przez tego samego
> model, który napisał kod, potwierdza tylko to, co ten model już wiedział.

## Limity pobierania (świadome, nie opcjonalne)

- **cache 24 h** — inaczej każde uruchomienie odpytuje archiwum od nowa
- **2,0 s przerwy** między zapytaniami (konfigurowalne: `--przerwa`, min 1.0s)
- **retry z backoffem** przy HTTP 429/503 (2s, 4s, 8s + Retry-After)
- **limit requestów** (domyślnie 120, `--max-requestow 0` = bez limitu)
- **limit gier na platformę** (domyślnie 40)
- **`--gry`** — pobiera pojedyncze gry z archive.org (metadane, okładki)
- **User-Agent** identyfikuje ROZDANIA (nie udaje przeglądarki)

## Szanowanie infrastruktury (archive.org)

ROZDANIA jest „uprzejmym obywatelem” (polite citizen):
- nie pobiera więcej niż potrzeba (limit + cache + deduplikacja),
- czeka między requestami (2.0s domyślnie),
- ponawia z backoffem przy 429 (nie zalewa serwera),
- szanuje `Retry-After` z nagłówka,
- cache 24h — nie odpytuje tego samego dwa razy,
- stabilne klucze cache (ten sam query = ten sam plik cache),
- limit 120 requestów na uruchomienie (zabezpieczenie przed runaway).

Nie używamy `curl | bash`, nie scrapujemy HTML z Wayback Machine bez potrzeby.
Metadata pobieramy z oficjalnego API archive.org (advancedsearch + metadata).

## Źródła

Wszystkie adresy są w jednym miejscu: `zrodla.py`. Nic nie jest kopiowane
z innego projektu — to jedyne miejsce, które trzeba edytować, gdy źródło się
zmieni.

- `archive.org` — pakiety (wolumeny, roczne wydania)
- `freebies.indiegala.com`, `store.epicgames.com`, `www.gamerpower.com` — oferty

## Struktura

| Plik | Rola |
|---|---|
| `pobierz.py` | pobiera do `dane/`, cache 24 h, limity |
| `zrodla.py` | jedyne miejsce z adresami źródeł |
| `baza.py` | schemat bazy (dwie tabele), zero migracji |
| `sprawdz.py` | 10 kontroli na danych |
| `weryfikuj.py` | otwiera stronę każdej oferty, czyta treść |
| `eksportuj.py` | eksport katalogu retro do Markdown (`katalog/`) |
| `serwer.py` / `ui.html` | podgląd |

Baza i cache są generowane i **nie są w repo** (`.gitignore`).
