# Hurtownia faktur JDG

Projekt zaliczeniowy z przedmiotu Inżynieria danych. Mały potok danych, który
przechodzi przez wszystkie etapy cyklu życia inżynierii danych: od plików CSV
do hurtowni w schemacie gwiazdy i odpowiedzi na cztery pytania analityczne.

Wszystkie dane są syntetyczne. Tworzy je skrypt `01_generuj_dane.py`.

Pełny opis: [docs/dokumentacja.md](docs/dokumentacja.md).

## Co robi potok

| Etap | Plik | Wynik |
|---|---|---|
| 1. Generowanie | `01_generuj_dane.py` | 4 pliki CSV w folderze `dane/` |
| 2. Pobieranie | `02_pobierz.py` | tabele w schemacie `surowe` |
| 3. Przekształcanie | `schemat.sql`, `03_przeksztalc.sql`, `03_przeksztalc.py` | schematy `czyste` i `hurtownia` |
| 4. Serwowanie | `04_serwuj.sql`, `04_serwuj.py` | widoki w schemacie `wyniki`, pliki w folderze `wyniki/` |
| Orkiestracja | `uruchom.py` | uruchamia kroki 1 do 4 po kolei |

Plik `baza.py` zawiera wspólne funkcje do łączenia się z bazą.

## Jak uruchomić

Potrzebne: Python 3.10 lub nowszy oraz Docker.

```bash
# 1. Baza danych PostgreSQL w Dockerze (port 5434)
docker compose up -d

# 2. Biblioteki Pythona
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Cały potok
python uruchom.py
```

Każdy krok można też uruchomić osobno, na przykład `python 03_przeksztalc.py`.
Potok można uruchamiać wiele razy: za każdym razem buduje tabele od nowa
i daje ten sam wynik.

## Jak obejrzeć wynik

```bash
docker compose exec baza psql -U student hurtownia
```

```sql
SELECT * FROM hurtownia.kontrola;               -- wyniki kontroli zgodności
SELECT * FROM czyste.odrzucone;                 -- wiersze odrzucone z powodem
SELECT * FROM wyniki.opoznienia_wg_branzy;      -- odpowiedź na pytanie 2
```

Wykres i pliki CSV z odpowiedziami są w folderze `wyniki/`.

## Uwagi

- Kod i dane w plikach używają liter bez polskich znaków (np. `Poznan`,
  `kwota_netto`), żeby uniknąć kłopotów z kodowaniem na różnych systemach.
- Hasło do bazy jest jawne, bo to baza ćwiczeniowa z danymi syntetycznymi,
  dostępna tylko lokalnie.
- Projekt był testowany na PostgreSQL 16. Plik `docker-compose.yml` używa
  obrazu `postgres:17`.

## Dokumentacja

- `docs/dokumentacja.md`: pełny opis projektu.
- `docs/Hurtownia-faktur-JDG-dokumentacja.docx`: ten sam opis w formacie Word.
  Powstaje poleceniem `pandoc dokumentacja.md -o Hurtownia-faktur-JDG-dokumentacja.docx --resource-path=.`
  uruchomionym w folderze `docs/`.
- `docs/rysunki/`: rysunki i ich źródła (pliki `.mmd` to diagramy Mermaid).
