"""Übersetzung: Der deutsche Text ist zugleich der Schlüssel. Die Wörterbücher liegen in sprachen/.

Gerechnet und gespeichert wird immer auf Deutsch. Übersetzt wird erst beim Ausgeben: im Browser durch
static/sprache.js, in PDF und Excel durch die Funktion T. Beide arbeiten nach denselben Regeln.
"""
import functools
import json
import pathlib
import re
from contextvars import ContextVar

ORDNER = pathlib.Path(__file__).parent / "sprachen"
SPRACHEN = {"de": "Deutsch", "en": "English"}
JETZT = ContextVar("sprache", default="de")
MONATE = "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
FEHLT = None  # Menge für werkzeug/fehlt.py: Texte ohne Übersetzung


@functools.cache
def woerter(sp):
    return json.loads((ORDNER / f"{sp}.json").read_text("utf-8")) if sp != "de" else {}


@functools.cache
def _bereit(sp):
    D, M = dict(woerter(sp)), []
    for k, v in woerter(sp).items():
        a, b = k.split("\n"), v.split("\n")
        if len(a) > 1 and len(a) == len(b):  # Briefe werden Zeile für Zeile ausgegeben
            for x, y in zip(a, b):
                if x.strip():
                    D.setdefault(x, y)
    for k, v in D.items():
        fest = re.sub(r"\{\w+\}", "", k)
        if fest != k and "\n" not in k and len(re.findall(r"[A-Za-zÄÖÜäöüß]", fest)) >= 3:
            n = [0]
            def feld(m):
                return f"(?P<f{m[1]}>.+?)" if (n.append(m[1]) or n.count(m[1]) == 1) else f"(?P=f{m[1]})"
            M.append((len(fest), re.compile("".join(re.sub(r"\{(\w+)\}", feld, t) if t[:1] == "{" and t[-1:] == "}" else re.escape(t) for t in re.split(r"(\{\w+\})", k)), re.S), v))
    M.sort(key=lambda x: -x[0])
    return D, M


@functools.lru_cache(20000)
def _t(s, sp):
    D, M = _bereit(sp)
    if s in D:
        return D[s]
    k = s.strip()
    if not re.search(r"[A-Za-zÄÖÜäöüß]{2}", k):
        return _datum(s, sp)
    if k != s:
        return s[:len(s) - len(s.lstrip())] + _t(k, sp) + s[len(s.rstrip()):]
    if "\n" in s:
        return "".join(t if i % 2 else _t(t, sp) if t else "" for i, t in enumerate(re.split(r"(\n+)", s)))
    i = s.rfind(", ")
    while i > 0:  # längsten bekannten Anfang zusammenlassen
        if s[:i] in D:
            return D[s[:i]] + ", " + _t(s[i + 2:], sp)
        i = s.rfind(", ", 0, i)
    satz = re.search(r"[.!?:] +\S", s)
    for n, r, v in M:
        if satz and n < 12:  # kurze Muster wie „{0} bis {1}“ nur innerhalb eines Satzes
            break
        m = r.fullmatch(s)
        if m:
            return re.sub(r"\{(\w+)\}", lambda x: _t(m[f"f{x[1]}"], sp), v)
    m = re.fullmatch(rf"(.+?),? ((?:(?:{MONATE}) )?(?:19|20)\d\d|in (?:kWh|€|m³|km|Kd|min|%|L|kg|ct|kWh/Kd))", s)
    if m and _t(m[1], sp) != m[1]:
        return f"{_t(m[1], sp)} {_datum(m[2], sp)}"
    m = re.fullmatch(r"([^\d(]+?) (\d.*)", s, re.S)
    if m and m[1] in D:
        return f"{D[m[1]]} {_t(m[2], sp)}"
    for trenner in (r"(?<=[.!?:]) +", r"; ", r", ", r" \("):
        teile = re.split(f"({trenner})", s)
        if len(teile) > 1:
            return "".join(t if i % 2 else _t(t, sp) if t else "" for i, t in enumerate(teile))
    neu = _datum(s, sp)
    if FEHLT is not None and neu == s:
        FEHLT.add(s)
    return neu


def _datum(s, sp):
    s = re.sub(r"\b(ab|bis) (?=\d\d\.\d\d\.)", lambda m: _bereit(sp)[0].get(m[1], m[1]) + " ", s)
    s = re.sub(r"^(\d\d)\.$", r"\1", s)
    s = re.sub(r"\b(\d\d)\.(\d\d)\.(?=\d{4}\b)", r"\1/\2/", s)
    s = re.sub(r"\b(\d\d)\.(\d\d)\.(?!\d)", r"\1/\2", s)
    return re.sub(rf"\b({MONATE})(?= \d{{4}}\b)", lambda m: _bereit(sp)[0].get(m[1], m[1]), s)


def T(s):
    sp = JETZT.get()
    return s if sp == "de" or not isinstance(s, str) or not s else _t(s, sp)


def zahl(s):
    """Fertig formatierte englische Zahl (1,234.5) in der Schreibweise der Sprache"""
    return s if JETZT.get() == "en" else s.translate(str.maketrans(",.", ".,"))


def komma(s):
    """Nur das Dezimalzeichen, ohne Tausender"""
    return s if JETZT.get() == "en" else s.replace(".", ",")


def zahl_lesen(v):
    """Eingetippte Zahl: 1.234,5 und 1,234.5 und 1234.5"""
    if v is None or isinstance(v, (int, float)):
        return None if v is None else float(v)
    x = re.sub(r"[€\s]", "", str(v))
    k, p = x.rfind(","), x.rfind(".")
    if k >= 0 and p >= 0:
        x = x.replace(".", "").replace(",", ".") if k > p else x.replace(",", "")
    elif k >= 0:
        x = x.replace(",", "") if JETZT.get() == "en" and re.fullmatch(r"\d{1,3}(,\d{3})+", x) else x.replace(",", ".")
    try:
        r = float(x)
        return r if r == r and abs(r) != float("inf") else None
    except ValueError:
        return None
