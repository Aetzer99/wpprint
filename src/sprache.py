"""Sprache der Oberfläche, unabhängig von Zahlen- und Datumsformaten."""
import os


def deutsch():
    sprache = (os.getenv("LANGUAGE") or os.getenv("LC_ALL") or
               os.getenv("LC_MESSAGES") or os.getenv("LANG") or "C")
    return sprache.split(":")[0].split(".")[0].split("_")[0].lower() == "de"


DE = deutsch()


def text(de, en):
    return de if DE else en


def initialisieren():
    # Nur für diesen Prozess. Die GTK- und CUPS-Backends lesen die Locale
    # bereits bei der Initialisierung. Andere Sprachen fallen auf Englisch zurück.
    os.environ.pop("LC_ALL", None)
    if DE:
        os.environ["LANGUAGE"] = "de"
        os.environ["LC_MESSAGES"] = "de_DE.UTF-8"
    else:
        os.environ["LANGUAGE"] = "en"
        os.environ["LC_MESSAGES"] = "C.UTF-8"
