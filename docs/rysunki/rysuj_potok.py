"""Rysuje schemat potoku projektu w ukladzie cyklu zycia inzynierii danych.

Uzycie (z glownego folderu repozytorium):  python docs/rysunki/rysuj_potok.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SZARY = "#f1f1f1"
NIEBIESKI = "#dbeafe"
RAMKA = "#444444"


def pole(os_, x, y, szer, wys, tytul, opis, kolor=SZARY, gruba=False):
    ramka = FancyBboxPatch((x, y), szer, wys, boxstyle="round,pad=0.02,rounding_size=0.08",
                           facecolor=kolor, edgecolor="#2563eb" if gruba else RAMKA,
                           linewidth=3 if gruba else 1.2)
    os_.add_patch(ramka)
    os_.text(x + szer / 2, y + wys - 0.28, tytul, ha="center", va="center",
             fontsize=12, fontweight="bold")
    os_.text(x + szer / 2, y + wys / 2 - 0.2, opis, ha="center", va="center", fontsize=9.5)


def strzalka(os_, x1, x2, y):
    os_.annotate("", xy=(x2, y), xytext=(x1, y),
                 arrowprops=dict(arrowstyle="-|>", color=RAMKA, lw=1.6))


rysunek, os_ = plt.subplots(figsize=(13, 6.2))
os_.set_xlim(0, 13)
os_.set_ylim(0, 6.2)
os_.axis("off")

os_.text(6.5, 5.85, "Cykl życia inżynierii danych w projekcie", ha="center",
         fontsize=15, fontweight="bold")

# Etapy
pole(os_, 0.2, 3.6, 2.2, 1.6, "1. Generowanie", "01_generuj_dane.py\n4 pliki CSV\nz celowymi błędami")
pole(os_, 2.9, 3.6, 2.2, 1.6, "2. Pobieranie", "02_pobierz.py\nkopia 1:1,\nwszystko jako tekst")
pole(os_, 5.3, 3.6, 2.4, 1.6, "3. Przekształcanie", "03_przeksztalc.sql\nalgorytmy T1 do T6\nmodel gwiazdy", kolor=NIEBIESKI, gruba=True)
pole(os_, 7.9, 3.6, 2.2, 1.6, "4. Serwowanie", "04_serwuj.sql\n4 widoki\ni wykres")
pole(os_, 10.6, 3.6, 2.2, 1.6, "Analiza", "odpowiedzi\nna 4 pytania\no płatności i wynik")

strzalka(os_, 2.4, 2.9, 4.4)
strzalka(os_, 5.1, 5.3, 4.4)
strzalka(os_, 7.7, 7.9, 4.4)
strzalka(os_, 10.1, 10.6, 4.4)

# Przechowywanie pod etapami 2, 3 i 4
pole(os_, 2.9, 2.2, 7.2, 1.2, "Przechowywanie: jedna baza PostgreSQL",
     "schemat surowe   →   schemat czyste   →   schemat hurtownia   →   schemat wyniki")
pole(os_, 0.2, 2.2, 2.2, 1.2, "Pliki", "folder dane/")

# Prady pomocnicze
os_.plot([0.2, 12.8], [1.85, 1.85], color=RAMKA, lw=2)
os_.text(6.5, 1.55, "Prądy pomocnicze", ha="center", fontsize=12, fontweight="bold")
prady = [
    ("Bezpieczeństwo", "dane syntetyczne"),
    ("Zarządzanie danymi", "tabela odrzuconych"),
    ("DataOps", "kontrole T6"),
    ("Architektura danych", "trzy warstwy"),
    ("Orkiestracja", "uruchom.py"),
    ("Inżynieria oprogr.", "git, README"),
]
for numer, (nazwa, opis) in enumerate(prady):
    x = 0.2 + numer * 2.12
    ramka = FancyBboxPatch((x, 0.25), 1.95, 1.0, boxstyle="round,pad=0.02,rounding_size=0.08",
                           facecolor="white", edgecolor=RAMKA, linewidth=1)
    os_.add_patch(ramka)
    os_.text(x + 0.975, 0.92, nazwa, ha="center", va="center", fontsize=9.5, fontweight="bold")
    os_.text(x + 0.975, 0.55, opis, ha="center", va="center", fontsize=9)

plt.tight_layout()
plt.savefig(os.path.join(os.path.dirname(__file__), "potok.png"), dpi=160)
