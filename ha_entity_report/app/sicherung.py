"""Alle eigenen Daten der App als eine Datei: zum Aufheben und für den Umzug in eine andere Installation."""
import json
from datetime import datetime

from daten import DATEN

KENNUNG = "ha-entity-report-sicherung"
# Datei im Datenordner -> erwartete Form
TEILE = {"einstellungen": dict, "grunddaten": dict, "entwuerfe": list, "vorlagen": list, "zaehler": list, "kosten": dict, "klima": dict, "versprechen": list}


class Falsch(Exception):
    pass


def hole(version):
    teile = {}
    for n in TEILE:
        try:
            teile[n] = json.loads((DATEN / f"{n}.json").read_text("utf-8"))
        except FileNotFoundError:
            continue
    return {"art": KENNUNG, "version": version, "am": datetime.now().isoformat(timespec="seconds"), "teile": teile}


def _ablegen(n, inhalt):
    ziel, neu = DATEN / f"{n}.json", DATEN / f"{n}.neu"
    if inhalt is None:
        ziel.unlink(missing_ok=True)
        return
    neu.write_bytes(inhalt)
    neu.replace(ziel)


def spiele_ein(d, lade):
    """Ersetzt alle Daten. Lässt sich die Sicherung nicht lesen, bleibt alles, wie es war."""
    teile = d.get("teile") if isinstance(d, dict) else None
    if not isinstance(teile, dict) or d.get("art") != KENNUNG or not any(n in TEILE for n in teile):
        raise Falsch("Die Datei ist keine Sicherung dieser App.")
    if any(n in teile and not isinstance(teile[n], form) for n, form in TEILE.items()):
        raise Falsch("Die Sicherung ist beschädigt.")
    DATEN.mkdir(parents=True, exist_ok=True)
    vorher = {n: (DATEN / f"{n}.json").read_bytes() if (DATEN / f"{n}.json").is_file() else None for n in TEILE}
    try:
        for n in TEILE:
            _ablegen(n, json.dumps(teile[n], ensure_ascii=False).encode() if n in teile else None)
        lade()
    except Exception as e:
        for n, inhalt in vorher.items():
            _ablegen(n, inhalt)
        lade()
        raise Falsch("Die Sicherung ist beschädigt.") from e
