"""ORKIESTRACJA: uruchamia caly potok od poczatku do konca.

Kroki wykonuja sie zawsze w tej samej kolejnosci. Jesli ktorys sie
nie uda, potok zatrzymuje sie i nastepne kroki nie ruszaja.

Uzycie:  python uruchom.py
"""

import subprocess
import sys

KROKI = [
    "01_generuj_dane.py",
    "02_pobierz.py",
    "03_przeksztalc.py",
    "04_serwuj.py",
]


def main():
    for krok in KROKI:
        print(f"\n=== {krok} ===")
        wynik = subprocess.run([sys.executable, krok])
        if wynik.returncode != 0:
            sys.exit(f"Potok zatrzymany: krok {krok} zakonczyl sie bledem.")
    print("\nPotok zakonczony poprawnie.")


if __name__ == "__main__":
    main()
