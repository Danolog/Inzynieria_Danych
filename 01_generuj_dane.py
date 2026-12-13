"""ETAP 1: GENEROWANIE.

Skrypt tworzy cztery pliki CSV z danymi pieciu fikcyjnych osob
prowadzacych jednoosobowa dzialalnosc gospodarcza (JDG) za rok 2025.
Wszystkie dane sa zmyslone. Zadna wartosc nie pochodzi od prawdziwej
osoby ani firmy.

Skrypt celowo psuje czesc danych (inne formaty kwot i dat, duplikaty,
braki), zeby etap PRZEKSZTALCANIE mial co naprawiac.
"""

import csv
import os
import random
from datetime import date, timedelta

# Stale ziarno: kazde uruchomienie daje dokladnie te same dane.
random.seed(2025)

FOLDER = "dane"

PRZEDSIEBIORCY = [
    # id, nazwa, branza, forma opodatkowania, miasto
    ("P01", "Anna Kowalska Grafika", "Grafika", "RYCZALT", "Poznan"),
    ("P02", "Jan Nowak Uslugi IT", "IT", "RYCZALT", "Warszawa"),
    ("P03", "Piotr Wisniewski Remonty", "Budownictwo", "SKALA", "Wroclaw"),
    ("P04", "Maria Zielinska Ksiegowosc", "Ksiegowosc", "LINIOWY", "Gdansk"),
    ("P05", "Tomasz Lewandowski Transport", "Transport", "SKALA", "Krakow"),
]

BRANZE_KONTRAHENTOW = ["Handel", "Budownictwo", "IT", "Gastronomia", "Produkcja"]
MIASTA = ["Poznan", "Warszawa", "Wroclaw", "Gdansk", "Krakow", "Lodz"]

# Srednie opoznienie platnosci w dniach dla branzy kontrahenta.
# To zalozenie generatora, a nie wiedza o rynku.
SREDNIE_OPOZNIENIE = {
    "Handel": 0,
    "Budownictwo": 12,
    "IT": -3,
    "Gastronomia": 7,
    "Produkcja": 3,
}

KATEGORIE_KOSZTOW = [
    # nazwa, najmniejsza kwota, najwieksza kwota, stawka VAT
    ("Paliwo", 150, 600, 23),
    ("Materialy", 200, 3000, 23),
    ("Ksiegowosc", 300, 500, 23),
    ("Telefon i internet", 80, 200, 23),
    ("Oprogramowanie", 50, 400, 23),
    ("Leasing", 900, 1800, 23),
    ("Szkolenia", 300, 1500, 0),
]


def losowa_data(rok):
    """Losuje dowolny dzien podanego roku."""
    poczatek = date(rok, 1, 1)
    return poczatek + timedelta(days=random.randint(0, 364))


def kwota_po_polsku(kwota):
    """Zamienia 1234.5 na tekst '1 234,50', czyli zapis uzywany w Polsce."""
    tekst = f"{kwota:,.2f}"          # '1,234.50'
    return tekst.replace(",", " ").replace(".", ",")


def zapisz_csv(nazwa, naglowek, wiersze):
    sciezka = os.path.join(FOLDER, nazwa)
    with open(sciezka, "w", newline="", encoding="utf-8") as plik:
        pisarz = csv.writer(plik)
        pisarz.writerow(naglowek)
        pisarz.writerows(wiersze)
    print(f"  {nazwa}: {len(wiersze)} wierszy")


def generuj_kontrahentow():
    kontrahenci = []
    for numer in range(1, 21):
        nip = f"99900000{numer:02d}"  # zmyslony numer, nie jest prawdziwym NIP-em
        branza = random.choice(BRANZE_KONTRAHENTOW)
        nazwa = f"Firma {branza} {numer:02d}"
        miasto = random.choice(MIASTA)
        kontrahenci.append([nip, nazwa, branza, miasto])
    return kontrahenci


def generuj_faktury(kontrahenci):
    faktury = []
    for osoba in PRZEDSIEBIORCY:
        id_osoby = osoba[0]
        for numer in range(1, 61):  # 60 faktur na osobe
            nip, _, branza, _ = random.choice(kontrahenci)
            wystawiono = losowa_data(2025)
            termin = wystawiono + timedelta(days=random.choice([14, 30]))

            # Klient placi kilka dni przed terminem albo po terminie.
            opoznienie = round(random.gauss(SREDNIE_OPOZNIENIE[branza], 8))
            zaplacono = termin + timedelta(days=opoznienie)
            if zaplacono < wystawiono:
                zaplacono = wystawiono
            # Okolo 5% faktur jest jeszcze niezaplaconych.
            if random.random() < 0.05:
                zaplacono = None

            netto = round(random.uniform(300, 9000), 2)
            vat = random.choice([23, 23, 23, 8])
            faktury.append([
                id_osoby,
                f"FV/{numer:03d}/2025/{id_osoby}",
                nip,
                wystawiono.isoformat(),
                termin.isoformat(),
                zaplacono.isoformat() if zaplacono else "",
                f"{netto:.2f}",
                vat,
            ])
    return faktury


def generuj_koszty():
    koszty = []
    for osoba in PRZEDSIEBIORCY:
        id_osoby = osoba[0]
        for numer in range(1, 81):  # 80 wydatkow na osobe
            nazwa, minimum, maksimum, vat = random.choice(KATEGORIE_KOSZTOW)
            netto = round(random.uniform(minimum, maksimum), 2)
            koszty.append([
                id_osoby,
                f"K/{numer:03d}/2025/{id_osoby}",
                losowa_data(2025).isoformat(),
                nazwa,
                f"{netto:.2f}",
                vat,
            ])
    return koszty


def zepsuj_faktury(faktury):
    """Wstawia do faktur bledy opisane w dokumentacji."""
    # Blad 1: co dziesiata kwota zapisana po polsku, np. '1 234,50'.
    for wiersz in faktury[::10]:
        wiersz[6] = kwota_po_polsku(float(wiersz[6]))
    # Blad 2: co siodma data wystawienia w formacie DD.MM.RRRR.
    for wiersz in faktury[::7]:
        rok, miesiac, dzien = wiersz[3].split("-")
        wiersz[3] = f"{dzien}.{miesiac}.{rok}"
    # Blad 3: cztery faktury bez daty wystawienia.
    for indeks in (15, 95, 170, 260):
        faktury[indeks][3] = ""
    # Blad 4: trzy faktury z NIP-em, ktorego nie ma na liscie kontrahentow.
    for indeks in (33, 133, 233):
        faktury[indeks][2] = "9990000099"
    # Blad 5: piec faktur zapisanych dwa razy.
    for indeks in (5, 77, 140, 201, 288):
        faktury.append(list(faktury[indeks]))


def zepsuj_koszty(koszty):
    """Wstawia do kosztow bledy opisane w dokumentacji."""
    # Blad 1: ta sama kategoria zapisana roznie.
    for wiersz in koszty[::6]:
        wiersz[3] = wiersz[3].upper()
    for wiersz in koszty[3::9]:
        wiersz[3] = " " + wiersz[3].lower() + " "
    # Blad 2: co osma kwota zapisana po polsku.
    for wiersz in koszty[::8]:
        wiersz[4] = kwota_po_polsku(float(wiersz[4]))
    # Blad 3: trzy wydatki bez daty.
    for indeks in (20, 150, 310):
        koszty[indeks][2] = ""
    # Blad 4: piec wydatkow zapisanych dwa razy.
    for indeks in (9, 99, 199, 299, 399):
        koszty.append(list(koszty[indeks]))


def main():
    os.makedirs(FOLDER, exist_ok=True)
    print("Generowanie danych do folderu dane/")

    kontrahenci = generuj_kontrahentow()
    faktury = generuj_faktury(kontrahenci)
    koszty = generuj_koszty()

    zepsuj_faktury(faktury)
    zepsuj_koszty(koszty)

    zapisz_csv("przedsiebiorcy.csv",
               ["id_przedsiebiorcy", "nazwa", "branza", "forma_opodatkowania", "miasto"],
               PRZEDSIEBIORCY)
    zapisz_csv("kontrahenci.csv",
               ["nip", "nazwa", "branza", "miasto"],
               kontrahenci)
    zapisz_csv("faktury.csv",
               ["id_przedsiebiorcy", "numer_faktury", "nip_kontrahenta",
                "data_wystawienia", "termin_platnosci", "data_zaplaty",
                "kwota_netto", "stawka_vat"],
               faktury)
    zapisz_csv("koszty.csv",
               ["id_przedsiebiorcy", "numer_dokumentu", "data", "kategoria",
                "kwota_netto", "stawka_vat"],
               koszty)


if __name__ == "__main__":
    main()
