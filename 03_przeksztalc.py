"""ETAP 3: PRZEKSZTALCANIE.

Skrypt tworzy puste tabele (schemat.sql), a potem wykonuje po kolei
algorytmy T1 do T6 zapisane w pliku 03_przeksztalc.sql.
Po kazdym algorytmie wypisuje liczbe wierszy w tabelach, zeby bylo
widac, co sie zmienilo. Na koncu pokazuje wyniki kontroli zgodnosci.
"""

import sys

from baza import polacz, policz_wiersze, wykonaj_plik_sql

TABELE = [
    "czyste.faktury",
    "czyste.koszty",
    "czyste.odrzucone",
    "hurtownia.d_data",
    "hurtownia.d_przedsiebiorca",
    "hurtownia.d_kontrahent",
    "hurtownia.d_kategoria_kosztu",
    "hurtownia.f_faktura",
    "hurtownia.f_koszt",
]


def podziel_na_kroki(nazwa_pliku):
    """Dzieli plik SQL na czesci zaczynajace sie od linii '-- KROK'."""
    with open(nazwa_pliku, encoding="utf-8") as plik:
        tresc = plik.read()
    czesci = tresc.split("-- KROK ")[1:]   # pierwsza czesc to naglowek pliku
    kroki = []
    for czesc in czesci:
        tytul = czesc.splitlines()[0]
        kroki.append((tytul, czesc[len(tytul):]))
    return kroki


def wypisz_liczby_wierszy(polaczenie):
    for tabela in TABELE:
        liczba = policz_wiersze(polaczenie, tabela)
        if liczba > 0:
            print(f"      {tabela}: {liczba}")


def main():
    print("Przeksztalcanie: z warstwy surowej do hurtowni")
    with polacz() as polaczenie:
        wykonaj_plik_sql(polaczenie, "schemat.sql")

        for tytul, sql in podziel_na_kroki("03_przeksztalc.sql"):
            polaczenie.execute(sql)
            polaczenie.commit()
            print(f"  {tytul}")
            wypisz_liczby_wierszy(polaczenie)

        print("  Wyniki kontroli zgodnosci:")
        kontrole = polaczenie.execute(
            "SELECT nazwa, oczekiwane, otrzymane, wynik FROM hurtownia.kontrola"
        ).fetchall()
        for nazwa, oczekiwane, otrzymane, wynik in kontrole:
            print(f"      [{wynik}] {nazwa}: {oczekiwane} i {otrzymane}")

        if any(wynik != "OK" for _, _, _, wynik in kontrole):
            sys.exit("BLAD: co najmniej jedna kontrola nie przeszla.")


if __name__ == "__main__":
    main()
