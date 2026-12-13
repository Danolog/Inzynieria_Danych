-- ETAP 3: PRZEKSZTALCANIE.
--
-- Szesc algorytmow T1 do T6 zamienia surowe teksty z plikow CSV
-- w model gwiazdy. Kazdy algorytm zaczyna sie od linii "-- KROK".
-- Skrypt 03_przeksztalc.py wykonuje je po kolei i po kazdym
-- wypisuje liczbe wierszy w tabelach.

-- KROK T1: ujednolicenie formatow
-- Problem: w plikach ta sama rzecz jest zapisana na rozne sposoby.
--   kwota:     '1234.50' albo '1 234,50'
--   data:      '2025-03-05' albo '05.03.2025'
--   kategoria: 'Paliwo', 'PALIWO' albo ' paliwo '
-- Rozwiazanie: zamieniamy wszystko na jeden format i wlasciwy typ danych.

INSERT INTO czyste.przedsiebiorcy
SELECT TRIM(id_przedsiebiorcy), TRIM(nazwa), TRIM(branza),
       TRIM(forma_opodatkowania), TRIM(miasto)
FROM surowe.przedsiebiorcy;

INSERT INTO czyste.kontrahenci
SELECT TRIM(nip), TRIM(nazwa), TRIM(branza), TRIM(miasto)
FROM surowe.kontrahenci;

INSERT INTO czyste.faktury
SELECT
    nr_wiersza,
    TRIM(id_przedsiebiorcy),
    TRIM(numer_faktury),
    TRIM(nip_kontrahenta),
    -- Data: rozpoznajemy format po kropce. Puste pole staje sie NULL.
    CASE
        WHEN data_wystawienia = ''       THEN NULL
        WHEN data_wystawienia LIKE '%.%' THEN TO_DATE(data_wystawienia, 'DD.MM.YYYY')
        ELSE TO_DATE(data_wystawienia, 'YYYY-MM-DD')
    END,
    TO_DATE(termin_platnosci, 'YYYY-MM-DD'),
    CASE WHEN data_zaplaty = '' THEN NULL
         ELSE TO_DATE(data_zaplaty, 'YYYY-MM-DD') END,
    -- Kwota: usuwamy spacje, przecinek zamieniamy na kropke, tekst na liczbe.
    CAST(REPLACE(REPLACE(kwota_netto, ' ', ''), ',', '.') AS NUMERIC(12,2)),
    CAST(stawka_vat AS INTEGER)
FROM surowe.faktury;

INSERT INTO czyste.koszty
SELECT
    nr_wiersza,
    TRIM(id_przedsiebiorcy),
    TRIM(numer_dokumentu),
    CASE WHEN data = '' THEN NULL ELSE TO_DATE(data, 'YYYY-MM-DD') END,
    -- Kategoria: bez spacji na brzegach, pierwsza litera wielka, reszta male.
    UPPER(LEFT(TRIM(kategoria), 1)) || LOWER(SUBSTRING(TRIM(kategoria) FROM 2)),
    CAST(REPLACE(REPLACE(kwota_netto, ' ', ''), ',', '.') AS NUMERIC(12,2)),
    CAST(stawka_vat AS INTEGER)
FROM surowe.koszty;

-- KROK T2: odrzucenie wierszy z brakami
-- Problem: faktura albo wydatek bez daty nie da sie przypisac do miesiaca.
-- Rozwiazanie: taki wiersz przenosimy do tabeli czyste.odrzucone razem
-- z powodem. Nic nie znika po cichu: wiersz mozna pozniej obejrzec.

INSERT INTO czyste.odrzucone
SELECT 'faktury.csv', nr_wiersza, numer_faktury, 'brak daty wystawienia'
FROM czyste.faktury
WHERE data_wystawienia IS NULL;

DELETE FROM czyste.faktury
WHERE data_wystawienia IS NULL;

INSERT INTO czyste.odrzucone
SELECT 'koszty.csv', nr_wiersza, numer_dokumentu, 'brak daty wydatku'
FROM czyste.koszty
WHERE data IS NULL;

DELETE FROM czyste.koszty
WHERE data IS NULL;

-- KROK T3: usuniecie duplikatow
-- Problem: ten sam dokument wystepuje w pliku dwa razy, wiec jego kwota
-- liczylaby sie podwojnie.
-- Rozwiazanie: dokument rozpoznajemy po parze (przedsiebiorca, numer).
-- Zostawiamy wiersz, ktory byl w pliku pierwszy (ma mniejszy nr_wiersza),
-- a pozniejsze kopie przenosimy do odrzuconych.

INSERT INTO czyste.odrzucone
SELECT 'faktury.csv', kopia.nr_wiersza, kopia.numer_faktury, 'duplikat'
FROM czyste.faktury AS kopia
JOIN czyste.faktury AS pierwszy
  ON  pierwszy.id_przedsiebiorcy = kopia.id_przedsiebiorcy
  AND pierwszy.numer_faktury     = kopia.numer_faktury
  AND pierwszy.nr_wiersza        < kopia.nr_wiersza;

DELETE FROM czyste.faktury
WHERE nr_wiersza IN (SELECT nr_wiersza FROM czyste.odrzucone
                     WHERE zrodlo = 'faktury.csv' AND powod = 'duplikat');

INSERT INTO czyste.odrzucone
SELECT 'koszty.csv', kopia.nr_wiersza, kopia.numer_dokumentu, 'duplikat'
FROM czyste.koszty AS kopia
JOIN czyste.koszty AS pierwszy
  ON  pierwszy.id_przedsiebiorcy = kopia.id_przedsiebiorcy
  AND pierwszy.numer_dokumentu   = kopia.numer_dokumentu
  AND pierwszy.nr_wiersza        < kopia.nr_wiersza;

DELETE FROM czyste.koszty
WHERE nr_wiersza IN (SELECT nr_wiersza FROM czyste.odrzucone
                     WHERE zrodlo = 'koszty.csv' AND powod = 'duplikat');

-- KROK T4: budowa wymiarow i kluczy zastepczych
-- Wymiar opisuje kontekst faktu: kto, komu, kiedy, na co.
-- Kazdy wiersz wymiaru dostaje klucz zastepczy, czyli wlasny numer
-- nadany w hurtowni. Klucz ze zrodla (np. NIP) zostaje zwykla kolumna.

-- D_DATA: jeden wiersz na kazdy dzien. Nie powstaje z danych, tylko
-- z kalendarza: od 1 stycznia 2025 do 31 grudnia 2026.
INSERT INTO hurtownia.d_data
SELECT
    CAST(TO_CHAR(dzien, 'YYYYMMDD') AS INTEGER),
    CAST(dzien AS DATE),
    EXTRACT(DAY FROM dzien),
    EXTRACT(MONTH FROM dzien),
    (ARRAY['styczen', 'luty', 'marzec', 'kwiecien', 'maj', 'czerwiec',
           'lipiec', 'sierpien', 'wrzesien', 'pazdziernik', 'listopad',
           'grudzien'])[EXTRACT(MONTH FROM dzien)],
    EXTRACT(QUARTER FROM dzien),
    EXTRACT(YEAR FROM dzien),
    (ARRAY['poniedzialek', 'wtorek', 'sroda', 'czwartek', 'piatek',
           'sobota', 'niedziela'])[EXTRACT(ISODOW FROM dzien)]
FROM GENERATE_SERIES(DATE '2025-01-01', DATE '2026-12-31', INTERVAL '1 day') AS dzien;

-- D_PRZEDSIEBIORCA: klucz zastepczy nadaje baza (kolejne liczby 1, 2, 3...).
INSERT INTO hurtownia.d_przedsiebiorca
    (kod_zrodlowy, nazwa, branza, forma_opodatkowania, miasto)
SELECT id_przedsiebiorcy, nazwa, branza, forma_opodatkowania, miasto
FROM czyste.przedsiebiorcy
ORDER BY id_przedsiebiorcy;

-- D_KONTRAHENT: najpierw wiersz specjalny o kluczu 0. Trafia do niego
-- kazda faktura z NIP-em, ktorego nie ma na liscie kontrahentow.
INSERT INTO hurtownia.d_kontrahent (id_kontrahenta, nip, nazwa, branza, miasto)
VALUES (0, 'brak', 'Kontrahent nieznany', 'nieznana', 'nieznane');

INSERT INTO hurtownia.d_kontrahent (nip, nazwa, branza, miasto)
SELECT nip, nazwa, branza, miasto
FROM czyste.kontrahenci
ORDER BY nip;

-- D_KATEGORIA_KOSZTU: lista roznych kategorii, ktore wystapily w kosztach.
INSERT INTO hurtownia.d_kategoria_kosztu (nazwa)
SELECT DISTINCT kategoria
FROM czyste.koszty
ORDER BY kategoria;

-- KROK T5: budowa tabel faktow
-- Dla kazdej faktury i kazdego wydatku:
--   1. klucze ze zrodla (P01, NIP, data) zamieniamy na klucze zastepcze,
--   2. wyliczamy miary: VAT, brutto, dni opoznienia.

INSERT INTO hurtownia.f_faktura
    (numer_faktury, id_przedsiebiorcy, id_kontrahenta,
     id_daty_wystawienia, id_daty_terminu, id_daty_zaplaty,
     kwota_netto, kwota_vat, kwota_brutto, dni_opoznienia, czy_po_terminie)
SELECT
    f.numer_faktury,
    p.id_przedsiebiorcy,
    COALESCE(k.id_kontrahenta, 0),          -- brak na liscie = kontrahent nieznany
    CAST(TO_CHAR(f.data_wystawienia, 'YYYYMMDD') AS INTEGER),
    CAST(TO_CHAR(f.termin_platnosci, 'YYYYMMDD') AS INTEGER),
    CAST(TO_CHAR(f.data_zaplaty, 'YYYYMMDD') AS INTEGER),
    f.kwota_netto,
    ROUND(f.kwota_netto * f.stawka_vat / 100, 2),
    f.kwota_netto + ROUND(f.kwota_netto * f.stawka_vat / 100, 2),
    f.data_zaplaty - f.termin_platnosci,    -- odejmowanie dat daje liczbe dni
    CASE
        WHEN f.data_zaplaty IS NULL               THEN NULL
        WHEN f.data_zaplaty > f.termin_platnosci  THEN 1
        ELSE 0
    END
FROM czyste.faktury AS f
JOIN hurtownia.d_przedsiebiorca AS p ON p.kod_zrodlowy = f.id_przedsiebiorcy
LEFT JOIN hurtownia.d_kontrahent AS k ON k.nip = f.nip_kontrahenta
ORDER BY f.nr_wiersza;

INSERT INTO hurtownia.f_koszt
    (numer_dokumentu, id_przedsiebiorcy, id_kategorii, id_daty,
     kwota_netto, kwota_vat, kwota_brutto)
SELECT
    k.numer_dokumentu,
    p.id_przedsiebiorcy,
    kat.id_kategorii,
    CAST(TO_CHAR(k.data, 'YYYYMMDD') AS INTEGER),
    k.kwota_netto,
    ROUND(k.kwota_netto * k.stawka_vat / 100, 2),
    k.kwota_netto + ROUND(k.kwota_netto * k.stawka_vat / 100, 2)
FROM czyste.koszty AS k
JOIN hurtownia.d_przedsiebiorca AS p ON p.kod_zrodlowy = k.id_przedsiebiorcy
JOIN hurtownia.d_kategoria_kosztu AS kat ON kat.nazwa = k.kategoria
ORDER BY k.nr_wiersza;

-- KROK T6: kontrola zgodnosci
-- Sprawdzamy, czy po drodze nic nie zginelo i nic sie nie podwoilo.
-- Kazda kontrola porownuje dwie liczby, ktore musza byc rowne.

INSERT INTO hurtownia.kontrola (nazwa, oczekiwane, otrzymane)
VALUES
    ('faktury: surowe = czyste + odrzucone',
        (SELECT COUNT(*) FROM surowe.faktury),
        (SELECT COUNT(*) FROM czyste.faktury)
      + (SELECT COUNT(*) FROM czyste.odrzucone WHERE zrodlo = 'faktury.csv')),
    ('koszty: surowe = czyste + odrzucone',
        (SELECT COUNT(*) FROM surowe.koszty),
        (SELECT COUNT(*) FROM czyste.koszty)
      + (SELECT COUNT(*) FROM czyste.odrzucone WHERE zrodlo = 'koszty.csv')),
    ('faktury: liczba wierszy czyste = fakty',
        (SELECT COUNT(*) FROM czyste.faktury),
        (SELECT COUNT(*) FROM hurtownia.f_faktura)),
    ('koszty: liczba wierszy czyste = fakty',
        (SELECT COUNT(*) FROM czyste.koszty),
        (SELECT COUNT(*) FROM hurtownia.f_koszt)),
    ('faktury: suma netto czyste = fakty',
        (SELECT SUM(kwota_netto) FROM czyste.faktury),
        (SELECT SUM(kwota_netto) FROM hurtownia.f_faktura)),
    ('koszty: suma netto czyste = fakty',
        (SELECT SUM(kwota_netto) FROM czyste.koszty),
        (SELECT SUM(kwota_netto) FROM hurtownia.f_koszt)),
    ('faktury z kontrahentem nieznanym = faktury z NIP-em spoza listy',
        (SELECT COUNT(*) FROM czyste.faktury
          WHERE nip_kontrahenta NOT IN (SELECT nip FROM czyste.kontrahenci)),
        (SELECT COUNT(*) FROM hurtownia.f_faktura WHERE id_kontrahenta = 0));

UPDATE hurtownia.kontrola
SET wynik = CASE WHEN oczekiwane = otrzymane THEN 'OK' ELSE 'BLAD' END;
