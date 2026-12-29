"""Zählerstand auf einem Foto finden, komplett auf dem eigenen Rechner (PP-OCR über RapidOCR)."""
import logging
import re
import threading
import time

_sperre, _ocr, _zuletzt = threading.Lock(), None, 0.0
AEHNLICH = str.maketrans({"O": "0", "o": "0", "D": "0", "I": "1", "l": "1", "|": "1", "B": "8", "S": "5", "Z": "2"})


def _maschine():
    global _ocr, _zuletzt
    if _ocr is None:
        from rapidocr import RapidOCR
        logging.getLogger("RapidOCR").setLevel(logging.WARNING)
        _ocr = RapidOCR()
        threading.Thread(target=_aufraeumen, daemon=True).start()
    _zuletzt = time.time()
    return _ocr


def _aufraeumen():
    """Nach zehn Minuten ohne Foto den Arbeitsspeicher wieder freigeben"""
    global _ocr
    while True:
        time.sleep(60)
        with _sperre:
            if time.time() - _zuletzt > 600:
                _ocr = None
                return


def _ziffern(t):
    """Nur Texte, die im Kern eine Zahl sind"""
    t = re.sub(r"(kwh|mwh|m3|m³|km)$", "", t.strip(), flags=re.I).strip()
    if sum(c.isdigit() for c in t) < 0.6 * len(t.replace(" ", "")) or not t:
        return None
    t = re.sub(r"\s", "", t.translate(AEHNLICH))
    return t if re.fullmatch(r"\d+([.,]\d+)?|\d*[.,]\d+", t) else None


def finde(daten):
    """[(Ziffernfolge, Güte)], beste zuerst, dazu alle gelesenen Texte"""
    import cv2
    import numpy as np
    bild = cv2.imdecode(np.frombuffer(daten, np.uint8), cv2.IMREAD_COLOR)
    if bild is None:
        return [], []
    with _sperre:
        ocr = _maschine()
        r = ocr(bild, use_det=True, use_cls=True, use_rec=True)
        if r.txts is None or not len(r.txts):
            return [], []
        texte = list(r.txts)
        kaesten = [np.array(b, dtype=np.float32) for b in r.boxes]
        breit = max(range(len(texte)), key=lambda i: np.linalg.norm(kaesten[i][1] - kaesten[i][0]))
        v = kaesten[breit][1] - kaesten[breit][0]
        w = np.degrees(np.arctan2(v[1], v[0]))
        M = cv2.getRotationMatrix2D((bild.shape[1] / 2, bild.shape[0] / 2), w, 1)
        gerade = cv2.warpAffine(bild, M, (bild.shape[1], bild.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        teile = []
        for t, k, s in zip(texte, kaesten, r.scores):
            z = _ziffern(t)
            if z:
                q = cv2.transform(k[None], M)[0]
                x0, y0, x1, y1 = q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()
                teile.append({"t": z, "s": float(s), "x0": x0, "x1": x1, "y0": y0, "y1": y1, "h": y1 - y0})
        teile.sort(key=lambda a: a["x0"])
        gruppen = []
        for a in teile:
            for g in gruppen:
                h = max(b["h"] for b in g)
                gx, gy = max(b["x1"] for b in g), np.median([(b["y0"] + b["y1"]) / 2 for b in g])
                if abs((a["y0"] + a["y1"]) / 2 - gy) < 0.45 * h and a["x0"] - gx < 1.1 * h and 0.4 < a["h"] / h < 2.5:
                    g.append(a)
                    break
            else:
                gruppen.append([a])
        aus = []
        for g in gruppen:
            h = max(b["h"] for b in g)
            x0, x1, y0, y1 = min(b["x0"] for b in g), max(b["x1"] for b in g), min(b["y0"] for b in g), max(b["y1"] for b in g)
            moeglich = [(g[0]["t"], g[0]["s"])] if len(g) == 1 else []
            if len(g) > 1:  # in Stücke zerfallen: den ganzen Streifen noch einmal am Stück lesen
                for rand in (0.02, 0.12, -0.08):
                    s = gerade[max(0, int(y0 - rand * h)):int(y1 + rand * h), max(0, int(x0 - 0.15 * h)):int(x1 + 0.15 * h)]
                    if s.size:
                        n = ocr(s, use_det=False, use_cls=False)
                        for t, sc in zip(n.txts or [], n.scores or []):
                            z = _ziffern(t)
                            if z:
                                moeglich.append((z, float(sc)))
                # Notweg: überlappungsfreie Stücke aneinanderreihen
                kette, bis = "", -1e9
                for b in g:
                    if b["x0"] >= bis - 0.25 * h:
                        kette += b["t"]
                        bis = b["x1"]
                moeglich.append((kette, 0.6 * min(b["s"] for b in g)))
            laenge = max(len(re.sub(r"\D", "", t)) for t, _ in moeglich)
            for t, sc in moeglich:
                n = len(re.sub(r"\D", "", t))
                if n >= 3:
                    # Das Zählwerk ist groß und hat viele Stellen, Jahreszahlen und Kennwerte sind klein
                    aus.append((t, sc * (h / gerade.shape[0]) * min(n, 8) * (1 if n == laenge else 0.5)))
        return sorted(aus, key=lambda a: -a[1]), texte


def deute(folgen, nachkomma, letzter=None, je_tag=None, tage=1.0):
    """Komma setzen und den Wert nehmen, der zur letzten Ablesung passt"""
    werte = []
    for t, s in folgen:
        w = float(t.replace(",", ".")) if re.search(r"[.,]", t) else int(t) / 10 ** nachkomma
        if letzter is not None:
            grenze = max(1.0, 8 * (je_tag or 0) * tage, 0.25 * letzter)
            s *= 3 if letzter <= w <= letzter + grenze else 1
        werte.append((float(w), float(s)))
    return max(werte, key=lambda a: a[1])[0] if werte else None
