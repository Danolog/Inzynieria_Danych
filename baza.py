"""Wspolne funkcje do pracy z baza danych.

Kazdy krok potoku importuje ten plik, zeby polaczyc sie z PostgreSQL
w ten sam sposob. Dane logowania pasuja do pliku docker-compose.yml.
To baza cwiczeniowa z danymi syntetycznymi, dlatego haslo jest jawne.
"""

import os

import psycopg

# Wartosci domyslne mozna nadpisac zmiennymi srodowiskowymi.
USTAWIENIA = {
    "host": os.environ.get("PGHOST", "localhost"),
    "port": os.environ.get("PGPORT", "5434"),
    "dbname": os.environ.get("PGDATABASE", "hurtownia"),
    "user": os.environ.get("PGUSER", "student"),
    "password": os.environ.get("PGPASSWORD", "student"),
}


def polacz():
    """Zwraca otwarte polaczenie z baza."""
    return psycopg.connect(**USTAWIENIA)


def wykonaj_plik_sql(polaczenie, nazwa_pliku):
    """Wykonuje wszystkie polecenia SQL zapisane w pliku."""
    with open(nazwa_pliku, encoding="utf-8") as plik:
        tresc = plik.read()
    polaczenie.execute(tresc)
    polaczenie.commit()


def policz_wiersze(polaczenie, tabela):
    """Zwraca liczbe wierszy w tabeli."""
    wynik = polaczenie.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()
    return wynik[0]
