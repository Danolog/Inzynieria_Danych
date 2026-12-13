"""ETAP 2: POBIERANIE.

Skrypt wczytuje cztery pliki CSV do bazy, do schematu "surowe".
Niczego nie poprawia: wszystkie kolumny trafiaja do bazy jako tekst,
dokladnie tak, jak sa zapisane w pliku. Dzieki temu w bazie zostaje
wierna kopia zrodla, a naprawianie danych jest osobnym etapem.

Do kazdego wiersza dopisywane sa trzy informacje techniczne:
numer wiersza w pliku, nazwa pliku i chwila wczytania.
"""

import os
from datetime import datetime

import pandas as pd

from baza import polacz, policz_wiersze

FOLDER = "dane"
PLIKI = ["przedsiebiorcy", "kontrahenci", "faktury", "koszty"]


def wczytaj_plik(polaczenie, nazwa):
    sciezka = os.path.join(FOLDER, nazwa + ".csv")

    # dtype=str: nie pozwalamy pandas zgadywac typow, wszystko zostaje tekstem.
    # keep_default_na=False: puste pole zostaje pustym tekstem.
    dane = pd.read_csv(sciezka, dtype=str, keep_default_na=False)

    kolumny = list(dane.columns)
    tabela = f"surowe.{nazwa}"

    # Tabela surowa jest budowana od nowa przy kazdym uruchomieniu.
    definicje = ", ".join(f"{kolumna} TEXT" for kolumna in kolumny)
    polaczenie.execute(f"DROP TABLE IF EXISTS {tabela}")
    polaczenie.execute(
        f"CREATE TABLE {tabela} ("
        f"nr_wiersza INTEGER, {definicje}, plik TEXT, wczytano TIMESTAMP)"
    )

    znaki_zapytania = ", ".join(["%s"] * (len(kolumny) + 3))
    teraz = datetime.now()
    wiersze = []
    for numer, wiersz in enumerate(dane.itertuples(index=False), start=1):
        wiersze.append((numer, *wiersz, nazwa + ".csv", teraz))

    with polaczenie.cursor() as kursor:
        kursor.executemany(f"INSERT INTO {tabela} VALUES ({znaki_zapytania})", wiersze)

    print(f"  {tabela}: {policz_wiersze(polaczenie, tabela)} wierszy")


def main():
    print("Pobieranie plikow CSV do schematu surowe")
    with polacz() as polaczenie:
        polaczenie.execute("CREATE SCHEMA IF NOT EXISTS surowe")
        for nazwa in PLIKI:
            wczytaj_plik(polaczenie, nazwa)
        polaczenie.commit()


if __name__ == "__main__":
    main()
