---
title: "Hurtownia faktur JDG: mały potok danych od plików CSV do modelu gwiazdy"
subtitle: "Projekt zaliczeniowy z przedmiotu Inżynieria danych"
author: "Dariusz Gradzik"
date: "Grudzień 2026"
lang: pl
---

# 1. Cel projektu

Osoba prowadząca jednoosobową działalność gospodarczą (JDG) wystawia faktury, ale pieniądze dostaje dopiero wtedy, gdy klient zapłaci. Klienci często płacą po terminie. Projekt buduje małą hurtownię danych, która zbiera faktury i koszty pięciu fikcyjnych przedsiębiorców i odpowiada na cztery pytania:

1. Jaki jest przychód netto każdego przedsiębiorcy w kolejnych miesiącach?
2. W której branży kontrahenci płacą z największym opóźnieniem?
3. Jaka część faktur jest płacona po terminie w kolejnych miesiącach?
4. Ile zostaje przedsiębiorcy w miesiącu po odjęciu kosztów od przychodów?

Głównym celem nie są jednak same odpowiedzi. Celem jest przejście przez cały cykl życia inżynierii danych opisany przez Reisa i Housleya [1] i pokazanie, jak etapy łączą się ze sobą. Wszystkie etapy są opisane krótko, a jeden z nich, **Przekształcanie**, szczegółowo.

Wszystkie dane w projekcie są syntetyczne. Tworzy je skrypt opisany w rozdziale 3. Żadna wartość nie pochodzi od prawdziwej osoby ani firmy.

Projekt celowo używa prostych narzędzi: Pythona z bibliotekami pandas i matplotlib oraz bazy PostgreSQL. Cały kod to dziewięć plików, razem około 930 linii, z czego dużą część stanowią komentarze.

# 2. Cykl życia inżynierii danych w projekcie

Reis i Housley dzielą pracę z danymi na etapy: generowanie, pobieranie, przekształcanie i serwowanie. Pod trzema ostatnimi leży przechowywanie, a całość wspierają prądy pomocnicze, na przykład bezpieczeństwo i orkiestracja [1]. Rysunek 1 pokazuje ten układ i wpisuje w każde pole to, co mu odpowiada w projekcie.

![Rysunek 1. Cykl życia inżynierii danych w projekcie. Etap opisany szczegółowo jest wyróżniony.](rysunki/potok.png)

| Etap | Co robi projekt | Plik | Wynik |
|---|---|---|---|
| Generowanie | tworzy dane 5 przedsiębiorców za rok 2025 i celowo je psuje | `01_generuj_dane.py` | 4 pliki CSV |
| Pobieranie | wczytuje pliki do bazy bez żadnych zmian | `02_pobierz.py` | schemat `surowe` |
| Przechowywanie | trzyma dane w jednej bazie, w osobnych warstwach | `schemat.sql` | schematy bazy |
| Przekształcanie | czyści dane i buduje model gwiazdy | `03_przeksztalc.sql` | schematy `czyste` i `hurtownia` |
| Serwowanie | odpowiada na pytania i rysuje wykres | `04_serwuj.sql` | schemat `wyniki`, folder `wyniki/` |

## Podróż jednej faktury

Żeby powiązania między etapami nie były abstrakcją, przez cały dokument śledzę jedną fakturę: **FV/001/2025/P01**. Wybrałem ją, bo ma dwa typowe błędy: datę i kwotę zapisane inaczej niż reszta.

| Etap | Gdzie jest faktura | Jak wygląda |
|---|---|---|
| Generowanie | wiersz w pliku `faktury.csv` | data `17.04.2025`, kwota `"5 108,70"` |
| Pobieranie | tabela `surowe.faktury`, wiersz nr 1 | te same teksty, bez zmian |
| Przekształcanie, T1 | tabela `czyste.faktury` | data `2025-04-17`, kwota `5108.70` |
| Przekształcanie, T5 | tabela `hurtownia.f_faktura` | VAT 1175,00 zł, brutto 6283,70 zł, 7 dni opóźnienia |
| Serwowanie | widok `wyniki.po_terminie_miesiecznie` | jedna z 9 faktur po terminie w maju 2025 |

# 3. Generowanie, pobieranie i przechowywanie

## 3.1. Generowanie

Generowanie to etap, w którym dane powstają. Inżynier danych zwykle nie ma na niego wpływu: dostaje dane takie, jakie tworzy system źródłowy. W projekcie rolę systemu źródłowego gra skrypt `01_generuj_dane.py`. Tworzy on cztery pliki CSV.

| Plik | Jeden wiersz to | Liczba wierszy |
|---|---|---|
| `przedsiebiorcy.csv` | jedna osoba prowadząca JDG | 5 |
| `kontrahenci.csv` | jeden klient | 20 |
| `faktury.csv` | jedna faktura sprzedaży | 305 |
| `koszty.csv` | jeden wydatek firmowy | 405 |

Rysunek 2 pokazuje, jak pliki są ze sobą powiązane. To układ znany z relacyjnych baz danych: każda informacja jest zapisana w jednym miejscu, a tabele łączą się kluczami.

![Rysunek 2. Model danych źródłowych.](rysunki/erd-zrodlo.png){ width=60% }

Dwie cechy generatora są ważne:

- **Powtarzalność.** Losowanie startuje ze stałego ziarna (`random.seed(2025)`), więc każde uruchomienie daje dokładnie te same pliki. Sprawdziłem to, porównując sumy kontrolne plików z dwóch uruchomień.
- **Celowe błędy.** Prawdziwe dane rzadko są czyste, dlatego generator psuje część wierszy. Każdy rodzaj błędu ma swój algorytm naprawy w rozdziale 4.

| Błąd w danych | Przykład | Ile razy | Algorytm |
|---|---|---|---|
| kwota zapisana po polsku | `1 234,50` zamiast `1234.50` | 31 faktur | T1 |
| data w innym formacie | `17.04.2025` zamiast `2025-04-17` | 45 faktur | T1 |
| kategoria zapisana różnie | `Paliwo`, `PALIWO`, ` paliwo ` | część kosztów | T1 |
| brak daty | puste pole | 4 faktury, 3 koszty | T2 |
| ten sam dokument dwa razy | dwa identyczne wiersze | 5 faktur, 5 kosztów | T3 |
| kontrahent spoza listy | NIP `9990000099` | 3 faktury | T4 |

Parametry generatora, na przykład średnie opóźnienie płatności w branży, są moimi założeniami, a nie wiedzą o rynku.

## 3.2. Pobieranie

Pobieranie przenosi dane ze źródła do miejsca, w którym można nad nimi pracować. Skrypt `02_pobierz.py` czyta każdy plik CSV biblioteką pandas i zapisuje go do tabeli w schemacie `surowe`.

Najważniejsza decyzja tego etapu: **niczego nie poprawiam**. Wszystkie kolumny trafiają do bazy jako tekst, dokładnie tak, jak są w pliku. Dzięki temu w bazie zostaje wierna kopia źródła. Gdy przekształcenie się pomyli, poprawiam je i uruchamiam jeszcze raz, bez ponownego czytania plików.

Do każdego wiersza skrypt dopisuje trzy informacje techniczne: numer wiersza w pliku, nazwę pliku i chwilę wczytania. Numer wiersza przydaje się później do wskazania, który wiersz został odrzucony.

Pobieranie jest tu w najprostszej postaci: pełne przeładowanie. Przy każdym uruchomieniu tabela surowa jest budowana od nowa. Przy 700 wierszach to wystarcza. Przy dużych danych stosuje się ładowanie przyrostowe, czyli pobieranie tylko nowych i zmienionych wierszy. Jest to poza zakresem projektu.

## 3.3. Przechowywanie

Wszystko mieści się w jednej bazie PostgreSQL uruchamianej w Dockerze. Dane są rozdzielone na warstwy, a każda warstwa ma własny schemat. Schemat można sobie wyobrazić jako folder z tabelami.

| Schemat | Co zawiera | Kto go tworzy |
|---|---|---|
| `surowe` | wierna kopia plików CSV, same teksty | `02_pobierz.py` |
| `czyste` | dane z właściwymi typami, bez braków i duplikatów | `03_przeksztalc.sql`, T1 do T3 |
| `hurtownia` | model gwiazdy: tabele faktów i wymiarów | `03_przeksztalc.sql`, T4 do T6 |
| `wyniki` | widoki z odpowiedziami na pytania | `04_serwuj.sql` |

Dane przesuwają się między warstwami tylko w jedną stronę. Baza jest odtwarzalna: po usunięciu można ją zbudować od zera jednym poleceniem `python uruchom.py`.

# 4. Przekształcanie

Przekształcanie zamienia surowe dane w postać wygodną do analizy. To etap opisany szczegółowo. Składa się z dwóch części: projektu modelu hurtowni i sześciu algorytmów, które ten model wypełniają.

## 4.1. Model hurtowni: gwiazda

Baza źródłowa z rysunku 2 dobrze nadaje się do zapisywania pojedynczych dokumentów. Hurtownia ma inny cel: szybkie i proste odpowiadanie na pytania o sumy i średnie. Dlatego dane układa się w niej inaczej, w dwa rodzaje tabel [2]:

- **Tabela faktów** zawiera zdarzenia i liczby, które można sumować, czyli miary. Tu: faktury i koszty z kwotami.
- **Tabela wymiaru** opisuje kontekst zdarzenia: kto, komu, kiedy, na co.

Tabela faktów w środku i wymiary dookoła tworzą kształt gwiazdy. Rysunek 3 pokazuje model zbudowany w projekcie.

![Rysunek 3. Model hurtowni zbudowany w projekcie: dwie tabele faktów i cztery wymiary.](rysunki/erd-gwiazda.png){ width=85% }

| Tabela | Rola | Ziarno, czyli co oznacza jeden wiersz | Liczba wierszy |
|---|---|---|---|
| `f_faktura` | fakty | jedna faktura sprzedaży | 296 |
| `f_koszt` | fakty | jeden wydatek firmowy | 397 |
| `d_data` | wymiar | jeden dzień kalendarza | 730 |
| `d_przedsiebiorca` | wymiar | jedna osoba prowadząca JDG | 5 |
| `d_kontrahent` | wymiar | jeden klient oraz wiersz „nieznany” | 21 |
| `d_kategoria_kosztu` | wymiar | jedna kategoria wydatku | 7 |

Model wprowadza cztery pojęcia, których nie było w bazach relacyjnych z poprzednich semestrów:

- **Klucz zastępczy.** Każdy wiersz wymiaru dostaje własny numer nadany w hurtowni (`id_kontrahenta`). Klucz ze źródła (NIP) zostaje zwykłą kolumną. Dzięki temu hurtownia nie zależy od tego, jak źródło numeruje swoje dane.
- **Wymiar wspólny.** `d_data` i `d_przedsiebiorca` są używane przez obie tabele faktów. Dzięki temu przychody i koszty tej samej osoby w tym samym miesiącu da się zestawić ze sobą (pytanie 4).
- **Wymiar w kilku rolach.** `f_faktura` wskazuje `d_data` trzy razy: datą wystawienia, terminem płatności i datą zapłaty. To jedna tabela wymiaru użyta w trzech znaczeniach.
- **Wiersz „nieznany”.** Faktura z NIP-em spoza listy nie jest wyrzucana. Wskazuje specjalny wiersz wymiaru o kluczu 0. Jej kwota nadal liczy się do przychodu.

Klucz `id_daty` jest wyjątkiem od zasady kolejnych numerów: to data zapisana jako liczba, na przykład 20250417. Taki klucz da się odczytać gołym okiem.

### Gwiazda a płatek śniegu

W gwieździe każdy wymiar to jedna tabela, nawet jeśli pewne wartości się w niej powtarzają. Na przykład branża jest wpisana tekstem przy każdym kontrahencie. W **płatku śniegu** takie powtarzające się wartości wydziela się do osobnych tabel, tak jak w bazie znormalizowanej. Rysunek 4 pokazuje, jak wyglądałby ten sam model jako płatek.

![Rysunek 4. Wariant płatka śniegu tego samego modelu. Ilustracja: ten wariant nie został zbudowany w projekcie.](rysunki/erd-platek-wariant.png)

Wybrałem gwiazdę z dwóch powodów. Po pierwsze, zapytania są prostsze: żeby policzyć opóźnienia według branży, wystarcza jedno złączenie, a w płatku potrzebne byłyby dwa. Po drugie, przy tej skali płatek nic nie daje: oszczędność miejsca na 21 wierszach kontrahentów jest pomijalna. Płatek ma sens, gdy wymiar jest bardzo duży albo ma głęboką hierarchię.

## 4.2. Sześć algorytmów

Algorytmy są zapisane w pliku `03_przeksztalc.sql` i wykonują się po kolei. Skrypt `03_przeksztalc.py` po każdym z nich wypisuje liczbę wierszy w tabelach.

| Nr | Algorytm | Faktury po kroku | Koszty po kroku | Odrzucone łącznie |
|---|---|---|---|---|
| | stan początkowy (warstwa surowa) | 305 | 405 | 0 |
| T1 | ujednolicenie formatów | 305 | 405 | 0 |
| T2 | odrzucenie wierszy z brakami | 301 | 402 | 7 |
| T3 | usunięcie duplikatów | 296 | 397 | 17 |
| T4 | budowa wymiarów | 296 | 397 | 17 |
| T5 | budowa tabel faktów | 296 | 397 | 17 |
| T6 | kontrola zgodności | 296 | 397 | 17 |

### T1. Ujednolicenie formatów

**Problem.** W plikach ta sama rzecz jest zapisana na różne sposoby. Tekstu `5 108,70` nie da się dodać do innej kwoty, a tekstu `17.04.2025` nie da się porównać z inną datą.

**Rozwiązanie.** Każdą wartość zamieniam na jeden format i właściwy typ danych.

```sql
-- Data: rozpoznajemy format po kropce. Puste pole staje sie NULL.
CASE
    WHEN data_wystawienia = ''       THEN NULL
    WHEN data_wystawienia LIKE '%.%' THEN TO_DATE(data_wystawienia, 'DD.MM.YYYY')
    ELSE TO_DATE(data_wystawienia, 'YYYY-MM-DD')
END,
-- Kwota: usuwamy spacje, przecinek zamieniamy na kropke, tekst na liczbe.
CAST(REPLACE(REPLACE(kwota_netto, ' ', ''), ',', '.') AS NUMERIC(12,2)),
```

Kategorie kosztów dostają jedną pisownię: bez spacji na brzegach, pierwsza litera wielka, reszta małe.

| | `data_wystawienia` | `kwota_netto` | typ kolumn |
|---|---|---|---|
| przed (surowe) | `17.04.2025` | `5 108,70` | tekst |
| po (czyste) | `2025-04-17` | `5108.70` | data, liczba |

Przykład z kosztów: w pliku kategoria paliwa występuje w trzech zapisach (`Paliwo` 55 razy, ` paliwo ` 11 razy, `PALIWO` 2 razy). Po T1 jest jedna: `Paliwo`.

**Kontrola.** Gdyby jakiejś wartości nie dało się zamienić, baza zgłosiłaby błąd i krok by się zatrzymał. Krok przeszedł dla wszystkich 305 faktur i 405 kosztów.

### T2. Odrzucenie wierszy z brakami

**Problem.** Faktury bez daty wystawienia nie da się przypisać do miesiąca. Nie wolno też wymyślać brakującej daty.

**Rozwiązanie.** Taki wiersz przenoszę do tabeli `czyste.odrzucone` razem z powodem. Nic nie znika po cichu: każdy odrzucony wiersz można później obejrzeć i wyjaśnić u źródła.

```sql
INSERT INTO czyste.odrzucone
SELECT 'faktury.csv', nr_wiersza, numer_faktury, 'brak daty wystawienia'
FROM czyste.faktury
WHERE data_wystawienia IS NULL;

DELETE FROM czyste.faktury
WHERE data_wystawienia IS NULL;
```

**Wynik.** Odrzucone zostały 4 faktury i 3 koszty. Przykład: faktura `FV/016/2025/P01` z wiersza 16 pliku.

Pusta data zapłaty nie jest brakiem. Oznacza fakturę jeszcze niezapłaconą (15 faktur po oczyszczeniu) i taki wiersz zostaje.

### T3. Usunięcie duplikatów

**Problem.** Ten sam dokument występuje w pliku dwa razy. Jego kwota liczyłaby się podwójnie.

**Rozwiązanie.** Dokument rozpoznaję po parze: przedsiębiorca i numer dokumentu. Sam numer nie wystarcza, bo dwie osoby mogą mieć fakturę o tym samym numerze. Zostawiam wiersz, który był w pliku pierwszy, a późniejsze kopie przenoszę do odrzuconych.

```sql
INSERT INTO czyste.odrzucone
SELECT 'faktury.csv', kopia.nr_wiersza, kopia.numer_faktury, 'duplikat'
FROM czyste.faktury AS kopia
JOIN czyste.faktury AS pierwszy
  ON  pierwszy.id_przedsiebiorcy = kopia.id_przedsiebiorcy
  AND pierwszy.numer_faktury     = kopia.numer_faktury
  AND pierwszy.nr_wiersza        < kopia.nr_wiersza;
```

To złączenie tabeli z samą sobą. Dla każdego wiersza szukam innego wiersza o tym samym numerze, który był w pliku wcześniej. Jeśli taki istnieje, bieżący wiersz jest kopią.

**Wynik.** Faktura `FV/006/2025/P01` była w wierszach 6 i 301. Wiersz 6 został, wiersz 301 trafił do odrzuconych. Łącznie usunąłem 5 kopii faktur i 5 kopii kosztów.

**Kontrola.** W tabelach faktów para przedsiębiorca i numer ma więzy `UNIQUE`. Gdyby duplikat przetrwał, baza nie pozwoliłaby go wstawić.

### T4. Budowa wymiarów i kluczy zastępczych

**Problem.** Tabele faktów mają wskazywać wymiary krótkimi kluczami liczbowymi, a nie tekstami.

**Rozwiązanie.** Każdy wymiar powstaje inaczej:

- `d_data` nie powstaje z danych, tylko z kalendarza. Funkcja `GENERATE_SERIES` tworzy po jednym wierszu na każdy dzień od 1 stycznia 2025 do 31 grudnia 2026. Dzięki temu w wymiarze są też dni, w których nic się nie wydarzyło.
- `d_przedsiebiorca` i `d_kontrahent` powstają z list w warstwie czystej. Klucz zastępczy nadaje baza: kolumna typu `GENERATED AS IDENTITY` sama wstawia kolejne liczby.
- `d_kategoria_kosztu` powstaje z różnych wartości, które wystąpiły w kosztach (`SELECT DISTINCT`).

Przed kontrahentami wstawiam wiersz specjalny:

```sql
INSERT INTO hurtownia.d_kontrahent (id_kontrahenta, nip, nazwa, branza, miasto)
VALUES (0, 'brak', 'Kontrahent nieznany', 'nieznana', 'nieznane');
```

**Wynik.** Kontrahent o NIP-ie `9990000007` dostał klucz zastępczy 7. Wymiar kontrahentów ma 21 wierszy: 20 z pliku i jeden „nieznany”.

### T5. Budowa tabel faktów

**Problem.** Trzeba połączyć wszystko w całość: zamienić klucze ze źródła na klucze zastępcze i wyliczyć miary.

**Rozwiązanie.** Dla każdej czystej faktury szukam jej przedsiębiorcy i kontrahenta w wymiarach.

```sql
SELECT
    f.numer_faktury,
    p.id_przedsiebiorcy,
    COALESCE(k.id_kontrahenta, 0),          -- brak na liscie = kontrahent nieznany
    CAST(TO_CHAR(f.data_wystawienia, 'YYYYMMDD') AS INTEGER),
    ...
    ROUND(f.kwota_netto * f.stawka_vat / 100, 2),
    f.kwota_netto + ROUND(f.kwota_netto * f.stawka_vat / 100, 2),
    f.data_zaplaty - f.termin_platnosci,    -- odejmowanie dat daje liczbe dni
    ...
FROM czyste.faktury AS f
JOIN hurtownia.d_przedsiebiorca AS p ON p.kod_zrodlowy = f.id_przedsiebiorcy
LEFT JOIN hurtownia.d_kontrahent AS k ON k.nip = f.nip_kontrahenta
```

Ważny jest rodzaj złączenia z kontrahentem. Zwykły `JOIN` zgubiłby faktury z NIP-em spoza listy. `LEFT JOIN` zostawia je z pustym kluczem, a `COALESCE` zamienia pusty klucz na 0, czyli na kontrahenta nieznanego.

Wiersz naszej faktury po T5:

| kolumna | wartość | skąd |
|---|---|---|
| `id_przedsiebiorcy` | 1 | klucz zastępczy dla `P01` |
| `id_kontrahenta` | 7 | klucz zastępczy dla NIP `9990000007` |
| `id_daty_wystawienia` | 20250417 | z daty 2025-04-17 |
| `kwota_netto` | 5108,70 | z warstwy czystej |
| `kwota_vat` | 1175,00 | 5108,70 × 23%, zaokrąglone do groszy |
| `kwota_brutto` | 6283,70 | netto + VAT |
| `dni_opoznienia` | 7 | 2025-05-08 minus 2025-05-01 |
| `czy_po_terminie` | 1 | bo zapłata po terminie |

### T6. Kontrola zgodności

**Problem.** Skąd wiadomo, że po drodze nic nie zginęło i nic się nie podwoiło?

**Rozwiązanie.** Porównuję liczby, które muszą być równe, i zapisuję wynik w tabeli `hurtownia.kontrola`. Jeśli któraś kontrola da wynik `BLAD`, potok zatrzymuje się z błędem.

| Kontrola | Oczekiwane | Otrzymane | Wynik |
|---|---|---|---|
| faktury: surowe = czyste + odrzucone | 305 | 305 | OK |
| koszty: surowe = czyste + odrzucone | 405 | 405 | OK |
| faktury: liczba wierszy czyste = fakty | 296 | 296 | OK |
| koszty: liczba wierszy czyste = fakty | 397 | 397 | OK |
| faktury: suma netto czyste = fakty | 1 348 150,58 | 1 348 150,58 | OK |
| koszty: suma netto czyste = fakty | 269 001,42 | 269 001,42 | OK |
| faktury z kontrahentem nieznanym = faktury z NIP-em spoza listy | 3 | 3 | OK |

Oprócz tych kontroli poprawności pilnuje sama baza. Każdy klucz w tabeli faktów ma więzy klucza obcego (`REFERENCES`), więc fakt nie może wskazywać wymiaru, który nie istnieje.

# 5. Serwowanie

Serwowanie to etap, w którym dane trafiają do odbiorcy. W projekcie odbiorca dostaje cztery widoki w schemacie `wyniki`, te same odpowiedzi w plikach CSV oraz jeden wykres.

Dzięki gwieździe zapytania są krótkie. Odpowiedź na pytanie 2 to jedno złączenie tabeli faktów z wymiarem i jedno grupowanie:

```sql
SELECT
    k.branza                         AS branza_kontrahenta,
    COUNT(*)                         AS liczba_zaplaconych_faktur,
    ROUND(AVG(f.dni_opoznienia), 1)  AS srednie_dni_opoznienia
FROM hurtownia.f_faktura AS f
JOIN hurtownia.d_kontrahent AS k ON k.id_kontrahenta = f.id_kontrahenta
WHERE f.dni_opoznienia IS NOT NULL
GROUP BY k.branza;
```

| Branża kontrahenta | Zapłacone faktury | Średnie opóźnienie (dni) | Po terminie |
|---|---|---|---|
| Budownictwo | 49 | 13,3 | 95,9% |
| Gastronomia | 41 | 7,0 | 70,7% |
| nieznana | 3 | 7,0 | 100,0% |
| Produkcja | 57 | 3,6 | 64,9% |
| Handel | 108 | 0,0 | 47,2% |
| IT | 23 | -3,5 | 34,8% |

Wynik odtwarza założenia wpisane do generatora, więc niczego nie mówi o prawdziwym rynku. Pokazuje natomiast, że potok nie zniekształcił danych po drodze. Wiersz „nieznana” to trzy faktury z NIP-em spoza listy: nie zginęły, tylko są widoczne jako osobna grupa.

![Rysunek 5. Odpowiedź na pytanie 3: procent faktur zapłaconych po terminie według miesiąca terminu płatności.](rysunki/wykres.png)

## Pułapka przy dwóch tabelach faktów

Pytanie 4 wymaga obu tabel faktów. Nie wolno ich złączyć ze sobą bezpośrednio po przedsiębiorcy i miesiącu. Każda faktura połączyłaby się wtedy z każdym kosztem z tego samego miesiąca i sumy byłyby wielokrotnie zawyżone.

Poprawny sposób: najpierw sumuję każdą tabelę faktów osobno do tego samego poziomu (przedsiębiorca i miesiąc), a dopiero potem łączę dwa wyniki. W SQL służą do tego dwa podzapytania `WITH`. Sprawdziłem wynik: suma przychodów w widoku `wynik_miesieczny` to 1 348 150,58 zł, a suma kosztów to 269 001,42 zł. To dokładnie te same kwoty co w kontroli T6.

# 6. Prądy pomocnicze

Prądy pomocnicze to zagadnienia, które towarzyszą wszystkim etapom [1]. W tak małym projekcie każdy z nich ma jeden konkretny ślad.

| Prąd pomocniczy | Jak jest obecny w projekcie |
|---|---|
| Bezpieczeństwo | Projekt nie zawiera żadnych prawdziwych danych. Hasło do bazy jest jawne, bo baza działa tylko lokalnie i jest ćwiczeniowa. W prawdziwym projekcie hasło byłoby poza repozytorium. |
| Zarządzanie danymi | Każda tabela faktów ma ziarno zapisane jednym zdaniem. Odrzucone wiersze są zachowane razem z powodem. Każdy wiersz surowy pamięta plik i numer wiersza, z którego pochodzi. |
| DataOps | Kontrole T6 uruchamiają się przy każdym przebiegu i zatrzymują potok, gdy liczby się nie zgadzają. Potok można powtarzać: zawsze daje ten sam wynik. |
| Architektura danych | Dane są rozdzielone na warstwy: surową, czystą i hurtownię. Każda ma jedno zadanie. |
| Orkiestracja | Plik `uruchom.py` wykonuje kroki w stałej kolejności i zatrzymuje się na pierwszym błędzie. W dużych projektach tę rolę pełnią osobne narzędzia, na przykład Apache Airflow. |
| Inżynieria oprogramowania | Kod jest w repozytorium git, ma plik README z instrukcją i listę bibliotek w `requirements.txt`. |

# 7. Wnioski i ograniczenia

**Czego się nauczyłem.**

- Etapy cyklu życia zależą od siebie. Decyzja z pobierania (wszystko jako tekst) sprawiła, że całe naprawianie danych znalazło się w jednym miejscu, w T1.
- Najwięcej pracy w przekształcaniu to nie budowa gwiazdy, tylko czyszczenie danych. Trzy z sześciu algorytmów zajmują się wyłącznie błędami w źródle.
- Model gwiazdy opłaca się przy pytaniach: każde z czterech zapytań to kilka lub kilkanaście linii.
- Kontrole zgodności są tanie, a dają pewność. Bez nich nie wiedziałbym, czy 9 brakujących faktur to błąd, czy zamierzony skutek T2 i T3.

**Ograniczenia.**

- Dane są syntetyczne. Wyniki pokazują, że potok działa, ale nie mówią niczego o prawdziwych firmach.
- Potok zawsze przeładowuje wszystko od zera. Przy dużych danych potrzebne byłoby ładowanie przyrostowe.
- Wymiary nie pamiętają historii. Gdyby kontrahent zmienił branżę, stara wartość zostałaby nadpisana. Rozwiązaniem jest technika SCD typu 2, która jest poza zakresem projektu.
- Faktura niezapłacona nie ma dni opóźnienia, nawet jeśli jej termin dawno minął. Pytania 2 i 3 liczą tylko faktury zapłacone.
- Projekt nie ma etapów uczenia maszynowego ani odwróconego ETL, które występują na rysunku cyklu życia w książce [1].

**Użycie AI.** Kod, zapytania SQL, rysunki i tekst dokumentu przygotował asystent AI (Claude) na podstawie moich ustaleń. Moje decyzje to: temat, zakres uzgodniony z prowadzącym, wybór etapu opisanego szczegółowo, rozszerzenie modelu do dwóch tabel faktów, wybór bazy PostgreSQL oraz pokazanie wariantu płatka śniegu jako ilustracji.

# Źródła

[1] J. Reis, M. Housley, *Inżynieria danych w praktyce*, Helion, 2023.

[2] R. Kimball, M. Ross, *The Data Warehouse Toolkit. The Definitive Guide to Dimensional Modeling*, wyd. 3, Wiley, 2013.

[3] Dokumentacja PostgreSQL, https://www.postgresql.org/docs/
