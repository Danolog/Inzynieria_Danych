"""ETAP 4: SERWOWANIE.

Skrypt tworzy w bazie cztery widoki z odpowiedziami (04_serwuj.sql),
zapisuje kazda odpowiedz do pliku CSV w folderze wyniki/ i rysuje
jeden wykres. To jest koniec potoku: dane trafiaja do czytelnika.
"""

import os

import matplotlib
matplotlib.use("Agg")   # rysowanie do pliku, bez okna na ekranie
import matplotlib.pyplot as plt
import pandas as pd

from baza import polacz, wykonaj_plik_sql

FOLDER = "wyniki"
WIDOKI = [
    "przychod_miesieczny",
    "opoznienia_wg_branzy",
    "po_terminie_miesiecznie",
    "wynik_miesieczny",
]


def pobierz_widok(polaczenie, nazwa):
    """Czyta caly widok z bazy do tabeli pandas."""
    kursor = polaczenie.execute(f"SELECT * FROM wyniki.{nazwa}")
    kolumny = [opis.name for opis in kursor.description]
    return pd.DataFrame(kursor.fetchall(), columns=kolumny)


def rysuj_wykres(dane):
    """Wykres slupkowy: procent faktur zaplaconych po terminie w miesiacu."""
    etykiety = [f"{m:02d}.{r}" for m, r in zip(dane["miesiac"], dane["rok"])]
    wartosci = [float(x) for x in dane["procent_po_terminie"]]

    plt.figure(figsize=(10, 4.5))
    plt.bar(etykiety, wartosci, color="#4C72B0")
    plt.title("Faktury zapłacone po terminie według miesiąca terminu płatności")
    plt.ylabel("procent faktur")
    plt.ylim(0, 100)
    plt.xticks(rotation=45)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FOLDER, "wykres.png"), dpi=150)
    plt.close()


def main():
    os.makedirs(FOLDER, exist_ok=True)
    print("Serwowanie: odpowiedzi na pytania do folderu wyniki/")
    with polacz() as polaczenie:
        wykonaj_plik_sql(polaczenie, "04_serwuj.sql")
        for nazwa in WIDOKI:
            dane = pobierz_widok(polaczenie, nazwa)
            dane.to_csv(os.path.join(FOLDER, nazwa + ".csv"), index=False)
            print(f"  {nazwa}.csv: {len(dane)} wierszy")
            if nazwa == "po_terminie_miesiecznie":
                rysuj_wykres(dane)
                print("  wykres.png")


if __name__ == "__main__":
    main()
