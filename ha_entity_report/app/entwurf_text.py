"""Mitgelieferte Texte in der Sprache des Berichts, damit sie dort auch bearbeitbar sind."""
from sprache import T


def worte(layout):
    for s in layout["blaetter"]:
        s["name"] = T(s["name"])
        for b in s["bausteine"]:
            if not b.get("quelle"):
                for k in ("titel", "text"):
                    if b.get(k):
                        b[k] = T(b[k])
