"""Limba lansatorului. Textele se scriu în română, prin tr(); traducerile stau în english.py. Explicații: docs/l25-meniu.md"""
import configparser, os
from pathlib import Path

LANGUAGES = {"ro": "Română", "en": "English"}
CONFIG = ".config/warband-coop.ini"
language = "ro"


def N(text):
    """Marchează un text ținut într-o constantă; se traduce cu tr() abia când e arătat."""
    return text


def tr(text, /, **values):
    if language == "en":
        from english import TEXTS
        text = TEXTS.get(text, text)
    return text.format(**values) if values else text


def every(text):
    """Textul în toate limbile, pentru cine îl caută într-un jurnal scris de alt proces."""
    from english import TEXTS
    return {text, TEXTS.get(text, text)}


def stored():
    """Limba aleasă în meniu, sau None."""
    config = configparser.ConfigParser(interpolation=None)
    try:
        config.read(Path.home() / CONFIG, encoding="utf-8")
    except (configparser.Error, OSError, UnicodeError):
        return None
    found = config.get("menu", "language", fallback="").strip()
    return found if found in LANGUAGES else None


def system():
    """Limba sistemului: română sau, pentru orice altceva, engleză."""
    value = next(filter(None, map(os.environ.get, ("LC_ALL", "LC_MESSAGES", "LANG"))), "ro")
    return "ro" if value.lower().startswith("ro") else "en"


def use(name):
    global language
    language = name
