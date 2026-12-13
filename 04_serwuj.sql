-- ETAP 4: SERWOWANIE.
--
-- Cztery pytania analityczne zapisane jako widoki w schemacie "wyniki".
-- Widok to zapamietane zapytanie: wyglada jak tabela, ale jego wynik
-- liczy sie na biezaco z tabel hurtowni.

DROP SCHEMA IF EXISTS wyniki CASCADE;
CREATE SCHEMA wyniki;

-- Pytanie 1: jaki jest przychod netto kazdego przedsiebiorcy
-- w kolejnych miesiacach? (miesiac wedlug daty wystawienia faktury)
CREATE VIEW wyniki.przychod_miesieczny AS
SELECT
    d.rok,
    d.miesiac,
    p.nazwa               AS przedsiebiorca,
    COUNT(*)              AS liczba_faktur,
    SUM(f.kwota_netto)    AS przychod_netto
FROM hurtownia.f_faktura AS f
JOIN hurtownia.d_data AS d           ON d.id_daty = f.id_daty_wystawienia
JOIN hurtownia.d_przedsiebiorca AS p ON p.id_przedsiebiorcy = f.id_przedsiebiorcy
GROUP BY d.rok, d.miesiac, p.nazwa
ORDER BY d.rok, d.miesiac, p.nazwa;

-- Pytanie 2: w ktorej branzy kontrahenci placa z najwiekszym opoznieniem?
-- Liczymy tylko faktury zaplacone, bo niezaplacone nie maja dni opoznienia.
CREATE VIEW wyniki.opoznienia_wg_branzy AS
SELECT
    k.branza                                   AS branza_kontrahenta,
    COUNT(*)                                   AS liczba_zaplaconych_faktur,
    ROUND(AVG(f.dni_opoznienia), 1)            AS srednie_dni_opoznienia,
    ROUND(100.0 * SUM(f.czy_po_terminie) / COUNT(*), 1) AS procent_po_terminie
FROM hurtownia.f_faktura AS f
JOIN hurtownia.d_kontrahent AS k ON k.id_kontrahenta = f.id_kontrahenta
WHERE f.dni_opoznienia IS NOT NULL
GROUP BY k.branza
ORDER BY srednie_dni_opoznienia DESC;

-- Pytanie 3: jaka czesc faktur jest placona po terminie
-- w kolejnych miesiacach? (miesiac wedlug terminu platnosci)
CREATE VIEW wyniki.po_terminie_miesiecznie AS
SELECT
    d.rok,
    d.miesiac,
    d.nazwa_miesiaca,
    COUNT(*)                                   AS liczba_zaplaconych_faktur,
    SUM(f.czy_po_terminie)                     AS liczba_po_terminie,
    ROUND(100.0 * SUM(f.czy_po_terminie) / COUNT(*), 1) AS procent_po_terminie
FROM hurtownia.f_faktura AS f
JOIN hurtownia.d_data AS d ON d.id_daty = f.id_daty_terminu
WHERE f.czy_po_terminie IS NOT NULL
GROUP BY d.rok, d.miesiac, d.nazwa_miesiaca
ORDER BY d.rok, d.miesiac;

-- Pytanie 4: ile zostaje przedsiebiorcy w miesiacu po odjeciu kosztow
-- od przychodow?
-- Uwaga: faktur i kosztow nie wolno laczyc ze soba bezposrednio, bo kazda
-- faktura polaczylaby sie z kazdym kosztem i sumy bylyby zawyzone.
-- Dlatego najpierw sumujemy kazda tabele faktow osobno do tego samego
-- poziomu (przedsiebiorca i miesiac), a dopiero potem laczymy wyniki.
CREATE VIEW wyniki.wynik_miesieczny AS
WITH przychody AS (
    SELECT f.id_przedsiebiorcy, d.rok, d.miesiac,
           SUM(f.kwota_netto) AS przychod_netto
    FROM hurtownia.f_faktura AS f
    JOIN hurtownia.d_data AS d ON d.id_daty = f.id_daty_wystawienia
    GROUP BY f.id_przedsiebiorcy, d.rok, d.miesiac
),
koszty AS (
    SELECT k.id_przedsiebiorcy, d.rok, d.miesiac,
           SUM(k.kwota_netto) AS koszty_netto
    FROM hurtownia.f_koszt AS k
    JOIN hurtownia.d_data AS d ON d.id_daty = k.id_daty
    GROUP BY k.id_przedsiebiorcy, d.rok, d.miesiac
)
SELECT
    COALESCE(pr.rok, ko.rok)                 AS rok,
    COALESCE(pr.miesiac, ko.miesiac)         AS miesiac,
    p.nazwa                                  AS przedsiebiorca,
    COALESCE(pr.przychod_netto, 0)           AS przychod_netto,
    COALESCE(ko.koszty_netto, 0)             AS koszty_netto,
    COALESCE(pr.przychod_netto, 0) - COALESCE(ko.koszty_netto, 0) AS wynik
FROM przychody AS pr
FULL JOIN koszty AS ko
       ON  ko.id_przedsiebiorcy = pr.id_przedsiebiorcy
       AND ko.rok = pr.rok
       AND ko.miesiac = pr.miesiac
JOIN hurtownia.d_przedsiebiorca AS p
  ON p.id_przedsiebiorcy = COALESCE(pr.id_przedsiebiorcy, ko.id_przedsiebiorcy)
ORDER BY rok, miesiac, przedsiebiorca;
