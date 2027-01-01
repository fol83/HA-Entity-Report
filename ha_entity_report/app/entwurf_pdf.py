"""Selbst entworfene Berichte als PDF: gleiche Anordnung wie auf dem Bildschirm, zwölf Spalten auf A4."""
import base64
import io
import math
from datetime import datetime

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader
from reportlab.platypus import CondPageBreak, Flowable, Image, KeepTogether, NextPageTemplate, PageBreak, Paragraph, Spacer, Table, TableStyle

from entwurf import FARBEN, RNAME, rechnung, schluessel, stellen
from abrechnung import fuelle
from grunddaten import MUSTER, MUSTER_AN, Grunddaten
from sprache import T
from einblick import achsentext, grundlinie
from form import datum, de, kennzahlen, marke, proz
from pdf import BREIT, FLAECHE, H2, INK, LINIE, SOFT, S, TXT, Balken, achse, baue, kacheln, kopf, p, seite_pkw, tabelle

HOCH = {1: 34 * mm, 2: 56 * mm, 3: 84 * mm}
LUECKE = 4 * mm


def kuerze(t, breit, font="T", gr=7.2):
    t = T(t)
    if pdfmetrics.stringWidth(t, font, gr) <= breit:
        return t
    while t and pdfmetrics.stringWidth(t + "…", font, gr) > breit:
        t = t[:-1]
    return t + "…"


class Bild(Flowable):
    def __init__(self, breit, hoch):
        super().__init__()
        self.width, self.height = breit, hoch

    def wrap(self, *_):
        return self.width, self.height

    def legende(self, reihen, einheit=""):
        """Legende oben, bei Bedarf mehrzeilig. Liefert die belegte Höhe."""
        c, x, z = self.canv, 0, 0
        c.setFont("T", 7.2)
        for n, f in reihen:
            n = kuerze(n, self.width - 40)
            w = 24 + pdfmetrics.stringWidth(n, "T", 7.2)
            if x and x + w > self.width - 30:
                x, z = 0, z + 1
            y = self.height - 9 - z * 11
            c.setFillColor(HexColor(f))
            c.roundRect(x, y, 8, 8, 2, stroke=0, fill=1)
            c.setFillColor(INK)
            c.drawString(x + 11, y + 1.4, n)
            x += w
        c.setFillColor(SOFT)
        c.drawRightString(self.width, self.height - 7.6, einheit)
        return 14 + z * 11


class Linien(Bild):
    def __init__(self, keys, reihen, einheit, breit, hoch, fuellen=False):
        super().__init__(breit, hoch)
        self.keys, self.reihen, self.einheit, self.fuellen = keys, reihen, einheit, fuellen

    def draw(self):
        c = self.canv
        o = self.legende([(n, f) for n, f, *_ in self.reihen], self.einheit) + 4
        alle = [x for _, _, w, v in self.reihen for x in [*w, *(v or [])] if x is not None] or [0, 1]
        lo, hi = min(alle), max(alle)
        lo = 0 if 0 <= lo < hi * 0.6 or self.fuellen and lo > 0 else lo
        st, _ = achse(max(hi - lo, 1e-6))
        lo, hi = math.floor(lo / st) * st, math.ceil(hi / st) * st
        hi = hi if hi > lo else lo + st
        l, u, W, H = 32, 14, self.width, self.height
        y = lambda v: u + (H - u - o) * (v - lo) / (hi - lo)
        v = lo
        c.setLineWidth(0.5)
        while v <= hi + st * 1e-6:
            c.setStrokeColor(SOFT if abs(v) < st * 1e-6 else LINIE)
            c.line(l, y(v), W, y(v))
            c.setFillColor(SOFT)
            c.drawRightString(l - 4, y(v) - 2.5, de(v, 0 if abs(st - round(st)) < 1e-9 else 1 if abs(st * 10 - round(st * 10)) < 1e-9 else 2))
            v += st
        w = (W - l) / len(self.keys)
        for i, k in enumerate(self.keys):
            if i % max(1, math.ceil((12 if len(k) == 10 else 21) / w)) == 0:
                c.drawCentredString(l + (i + 0.5) * w, 3, marke(k, True))
        for _, f, werte, vj in self.reihen:
            for reihe, strich in ((vj, True), (werte, False)):
                if not reihe:
                    continue
                teile, akt = [], []
                for i, a in enumerate(reihe):
                    if a is None:
                        teile, akt = [*teile, akt], []
                    else:
                        akt.append((l + (i + 0.5) * w, y(a)))
                for t in [x for x in [*teile, akt] if x]:
                    c.setStrokeColor(HexColor(f))
                    if self.fuellen and not strich and len(t) > 1:
                        q = c.beginPath()
                        q.moveTo(t[0][0], y(max(lo, 0)))
                        for a in t:
                            q.lineTo(*a)
                        q.lineTo(t[-1][0], y(max(lo, 0)))
                        q.close()
                        c.setFillColor(HexColor(f))
                        c.setFillAlpha(0.16)
                        c.drawPath(q, stroke=0, fill=1)
                        c.setFillAlpha(1)
                    c.setLineWidth(1 if strich else 1.7)
                    c.setDash([2.5, 2.5] if strich else [])
                    c.setLineJoin(1)
                    q = c.beginPath()
                    q.moveTo(*t[0])
                    for a in t[1:]:
                        q.lineTo(*a)
                    c.drawPath(q)
                    c.setDash([])
                    if len(t) == 1 and not strich:
                        c.setFillColor(HexColor(f))
                        c.circle(*t[0], 2, stroke=0, fill=1)


class Gruppen(Bild):
    """Säulen nebeneinander, auch mit negativen Werten"""

    def __init__(self, keys, reihen, einheit, breit, hoch):
        super().__init__(breit, hoch)
        self.keys, self.reihen, self.einheit = keys, reihen, einheit

    def draw(self):
        c = self.canv
        o = self.legende([(n, f) for n, f, *_ in self.reihen], self.einheit) + 4
        alle = [x for _, _, w, v in self.reihen for x in [*w, *(v or [])] if x is not None] or [0, 1]
        lo, hi = min(0, *alle), max(0, *alle, 1e-6 if min(0, *alle) == 0 else 0)
        st, _ = achse(hi - lo)
        lo, hi = math.floor(lo / st + 1e-9) * st, math.ceil(hi / st - 1e-9) * st
        l, u, W, H = 32, 14, self.width, self.height
        y = lambda v: u + (H - u - o) * (v - lo) / (hi - lo)
        v = lo
        while v <= hi + st * 1e-6:
            c.setStrokeColor(SOFT if abs(v) < st * 1e-6 else LINIE)
            c.setLineWidth(0.5)
            c.line(l, y(v), W, y(v))
            c.setFillColor(SOFT)
            c.drawRightString(l - 4, y(v) - 2.5, de(v, 0 if abs(st - round(st)) < 1e-9 else 1 if abs(st * 10 - round(st * 10)) < 1e-9 else 2))
            v += st
        w = (W - l) / len(self.keys)
        bb = min(w * 0.8 / len(self.reihen), 30)
        for i, k in enumerate(self.keys):
            for j, (_, f, werte, vj) in enumerate(self.reihen):
                x = l + (i + 0.5) * w + (j - len(self.reihen) / 2) * bb
                if werte[i] is not None:
                    c.setFillColor(HexColor(f))
                    c.rect(x + 0.4, min(y(0), y(werte[i])), max(0.6, bb - 0.8), abs(y(werte[i]) - y(0)), stroke=0, fill=1)
                if vj and vj[i] is not None:
                    c.setStrokeColor(INK)
                    c.setLineWidth(1.1)
                    c.line(x, y(vj[i]), x + bb, y(vj[i]))
            if i % max(1, math.ceil((12 if len(k) == 10 else 21) / w)) == 0:
                c.setFillColor(SOFT)
                c.drawCentredString(l + (i + 0.5) * w, 3, marke(k, True))


class Ring(Bild):
    def __init__(self, teile, einheit, breit, hoch):
        super().__init__(breit, hoch)
        self.teile, self.einheit = [t for t in teile if t[2] and t[2] > 0], einheit

    def draw(self):
        c, su = self.canv, sum(t[2] for t in self.teile)
        if not su:
            c.setFont("T", 8)
            c.setFillColor(SOFT)
            c.drawString(0, self.height / 2, "Keine Werte im Zeitraum")
            return
        r = min(self.height / 2 - 4, self.width * 0.22)
        x, y, w = r + 2, self.height / 2, 90.0
        for _, f, v in self.teile:
            a = 360 * v / su
            c.setFillColor(HexColor(f))
            c.setStrokeColor(white)
            c.setLineWidth(1.2)
            if a > 359.9:
                c.circle(x, y, r, stroke=0, fill=1)
            else:
                c.wedge(x - r, y - r, x + r, y + r, w, -a, stroke=1, fill=1)
            w -= a
        c.setFillColor(white)
        c.circle(x, y, r * 0.6, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("TB", 9.5)
        c.drawCentredString(x, y - 1, de(su, stellen(su, self.einheit)))
        c.setFont("T", 7)
        c.setFillColor(SOFT)
        c.drawCentredString(x, y - 10, self.einheit)
        n = len(self.teile)
        h = min(13, (self.height - 4) / n)
        yy = y + n * h / 2 - h * 0.7
        for name, f, v in self.teile:
            c.setFillColor(HexColor(f))
            c.roundRect(2 * r + 14, yy - 1, 7, 7, 2, stroke=0, fill=1)
            c.setFillColor(INK)
            c.setFont("T", min(7.6, h * 0.7))
            t = (f"{de(v, stellen(v, self.einheit))} {self.einheit}, " if self.width > 95 * mm else "") + f"{de(v / su * 100, 0)} %"
            tw = pdfmetrics.stringWidth(t, "T", 7.6)
            c.drawString(2 * r + 25, yy, kuerze(name, self.width - 2 * r - 32 - tw, gr=7.6))
            c.setFillColor(SOFT)
            c.drawRightString(self.width, yy, t)
            yy -= h


class Rang(Bild):
    def __init__(self, teile, breit):
        super().__init__(breit, max(20, len(teile) * 19))
        self.teile = teile

    def draw(self):
        c, m, y = self.canv, max([abs(t[2] or 0) for t in self.teile], default=1) or 1, self.height - 8
        for n, f, v, e in self.teile:
            t = f"{de(v, stellen(v, e))} {e}"
            c.setFont("TB", 7.8)
            c.setFillColor(INK)
            c.drawRightString(self.width, y, t)
            c.setFont("T", 7.8)
            c.drawString(0, y, kuerze(n, self.width - pdfmetrics.stringWidth(t, "TB", 7.8) - 8, gr=7.8))
            c.setFillColor(FLAECHE)
            c.roundRect(0, y - 7, self.width, 4.5, 2, stroke=0, fill=1)
            c.setFillColor(HexColor(f))
            c.roundRect(0, y - 7, max(2, self.width * abs(v or 0) / m), 4.5, 2, stroke=0, fill=1)
            y -= 19


# ---------- Abrechnungsbausteine ----------
R = lambda t, fett=False, gr=8.8, farbe=INK: p(t, S(gr, font="TB" if fett else "T", farbe=farbe, alignment=2))
L = lambda t, fett=False, gr=8.8, farbe=INK: p(t, S(gr, font="TB" if fett else "T", farbe=farbe))


def gitter(zeilen, breiten, stil=(), wiederholen=1):
    t = Table(zeilen, colWidths=breiten, repeatRows=wiederholen)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), *stil]))
    return t


def t_rechnung(d, b, breit):
    if d["leer"]:
        return [p("Noch keine Beträge eingetragen.", S(8, farbe=SOFT))]
    an, mengen = d["anteile"], any(x["menge"] is not None for x in d["zeilen"])
    anteil = [0.46, 0.001, 0.001, 0.16, 0.218, 0.16] if an and not mengen else [0.34, 0.15, 0.14, 0.13, 0.12, 0.12] if an else [0.46, 0.2, 0.18, 0.16]
    kz = lambda t, r=True: (R if r else L)(t, True, 7.6, SOFT)
    z = [[kz("Position", False), *([kz("Menge"), kz("Preis")] if mengen or not an else ["", ""]), *([kz("Gesamt"), kz("Verteilung")] if an else []), kz("Betrag")]]
    for x in d["zeilen"]:
        name = [L(x["name"])] + ([L(x["zusatz"], gr=7.4, farbe=SOFT)] if x["zusatz"] else [])
        menge = "" if x["menge"] is None else f"{de(x['menge'], 2 if x['einheit'] in ('Monate', '%', '') else 3 if x['einheit'] == 'm³' else 1)} {x['einheit']}"
        preis = "" if x["preis"] is None else f"{de(x['preis'], 4 if x['preis'] < 10 and x['einheit'] != 'Monate' else 2)} {x.get('preiseinheit', '€')}"
        z.append([name, R(menge) if menge else "", R(preis) if preis else "", *([R("–" if x["gesamt"] is None else f"{de(x['gesamt'])} €"), R(x["schluessel"], gr=7.4)] if an else []), R("–" if x["betrag"] is None else f"{de(x['betrag'])} €")])
    n, leer = len(z), [""] * (len(anteil) - 2)
    stil = [("LINEBELOW", (0, 0), (-1, 0), 0.8, SOFT), ("LINEBELOW", (0, 1), (-1, n - 1), 0.35, LINIE)]
    if d["rest"] is not None:
        z.append([L("Summe", True), *leer, R(f"{de(d['summe'])} €", True)])
        z.append([L("abzüglich Vorauszahlungen" + (f" ({d['voraus_text']})" if d["voraus_text"] else "")), *leer, R(f"-{de(d['voraus'])} €")])
        stil += [("SPAN", (0, i), (-2, i)) for i in (n, n + 1)]
    z.append([L(d["ergebnis"], True, 11), *leer, R(f"{de(d['betrag'])} €", True, 11)])
    stil += [("SPAN", (0, -1), (-3, -1)), ("SPAN", (-2, -1), (-1, -1)), ("BACKGROUND", (0, -1), (-1, -1), FLAECHE), ("TOPPADDING", (0, -1), (-1, -1), 6), ("BOTTOMPADDING", (0, -1), (-1, -1), 7)]
    z[-1] = [z[-1][0], *leer[:-1], z[-1][-1], ""]
    aus = [gitter(z, [breit * a for a in anteil], stil)]
    klein = ([f"Darin enthalten: {de(d['mwst_satz'], 0)} % Mehrwertsteuer, {de(d['mwst'])} €."] if d["mwst"] else []) + ([f"Zwischenstand mit Messwerten bis {d['messbis']}."] if d["laufend"] else [])
    aus += [Spacer(1, 3), p(" ".join(klein), S(7.6, farbe=SOFT))] if klein else []
    if d.get("alle"):
        z = [[kz("Wohnung", False), kz("Mieter", False), kz("Anteil"), kz("Vorauszahlung"), kz("Ergebnis")]]
        for x in d["alle"]:
            r = round(x["betrag"] - x["voraus"], 2)
            z.append([L(x["name"]), L(x["wer"]), R(f"{de(x['betrag'])} €"), R(f"{de(x['voraus'])} €"), R(f"{'Nachzahlung' if r > 0 else 'Guthaben' if r < 0 else ''} {de(abs(r))} €", True)])
        aus += [Spacer(1, 8), p("Verteilung auf alle Wohnungen", S(9.5, font="TB")), Spacer(1, 3), gitter(z, [breit * a for a in (0.24, 0.24, 0.15, 0.15, 0.22)], [("LINEBELOW", (0, 0), (-1, 0), 0.8, SOFT), ("LINEBELOW", (0, 1), (-1, -1), 0.35, LINIE)])]
    return aus


def bild(d, breit, hoch, wo="LEFT"):
    """Logo oder gezeichnete Unterschrift"""
    try:
        f = io.BytesIO(base64.b64decode(d.split(",", 1)[1]))
        w, h = ImageReader(f).getSize()
    except (OSError, ValueError, IndexError):
        return []
    k = min(breit / w, hoch / h)
    f.seek(0)
    return [Image(f, w * k, h * k, hAlign=wo, mask="auto")]


def din5008(d, quer=False):
    """Briefkopf nach DIN 5008: Anschriftfeld passend zum Fensterumschlag, Informationsblock, Falz- und Lochmarken.

    Form B lässt oben 45 mm für den Briefkopf, Form A 27 mm. Liefert den Anfang des Textes in mm, die Zeichenfunktion und die Ausrichtung.
    Im Querformat bleiben die Abstände von links und oben, Falzmarken gibt es nur im Hochformat.
    """
    kopf = 27 if d.get("form") == "a" else 45
    B, H = (A4[1], A4[0]) if quer else A4
    ib = B / mm - 85
    y = lambda v: H - v * mm
    def mal(c):
        # Briefkopf: Name links, Logo rechts
        if d["logo"]:
            for x in bild(d["logo"], 60 * mm, (kopf - 17) * mm):
                x.drawOn(c, B - 20 * mm - x.drawWidth, y(10) - x.drawHeight)
        c.setFillColor(INK)
        if d["absender"]:
            c.setFont("TB", 13)
            c.drawString(25 * mm, y(kopf - 25 if kopf > 30 else 15), kuerze(d["absender"][0], 95 * mm, "TB", 13))
        # Rücksendeangabe: letzte Zeile der 17,7 mm hohen Zusatz- und Vermerkzone
        c.setFillColor(SOFT)
        c.setFont("T", 7.5)
        c.drawString(25 * mm, y(kopf + 16.4), kuerze(", ".join(d["absender"]), 78 * mm, "T", 7.5))
        # Anschriftzone: sechs Zeilen
        c.setFillColor(INK)
        c.setFont("T", 11)
        for i, z in enumerate(d["an"][:6]):
            c.drawString(25 * mm, y(kopf + 17.7 + 3.9 + i * 4.55), kuerze(z, 78 * mm, "T", 11))
        # Informationsblock: 5 mm unter dem Anschriftfeld-Anfang, 125 mm von links
        z = kopf + 5 + 3
        for n, w in d["info"]:
            c.setFillColor(SOFT)
            c.setFont("T", 9)
            c.drawString(ib * mm, y(z), n)
            c.setFillColor(INK)
            c.drawString((ib + 25) * mm, y(z), kuerze(w, 40 * mm, "T", 9))
            z += 4.7
        # Falzmarken und Lochmarke
        c.setStrokeColor(SOFT)
        c.setLineWidth(0.4)
        for v, l in () if quer else ((kopf + 60, 3.5), (148.5, 6), (kopf + 165, 3.5)):
            c.line(4 * mm, y(v), (4 + l) * mm, y(v))
        # Geschäftsangaben unten
        if any(d["fuss"]):
            c.setStrokeColor(LINIE)
            c.line(25 * mm, 25.5 * mm, B - 20 * mm, 25.5 * mm)
            c.setFillColor(SOFT)
            c.setFont("T", 7.5)
            for i, sp in enumerate(d["fuss"]):
                for k, t in enumerate(sp[:3]):
                    c.drawString((25 + i * 55) * mm, (22 - k * 3.4) * mm, kuerze(t, 53 * mm, "T", 7.5))
    return kopf + 53.46, mal, quer


def brief_daten(y, E, D):
    """Kopfart „Brief“ aus älteren Layouts: dieselbe Gestaltung wie der Baustein"""
    k, zeilen = D["k"], lambda t: [z.strip() for z in t.split("\n") if z.strip()]
    ab = zeilen(y["absender"] or D["absender"]) or Grunddaten.zeilen(MUSTER)
    return {"form": "a", "absender": ab, "an": zeilen(y["empfaenger"]) or Grunddaten.zeilen(MUSTER_AN), "logo": y["logo"], "info": [("Unser Zeichen", k["nummer"]), ("Datum", k["heute"])], "fuss": [], "betreff": fuelle(y["betreff"], k) or f"{E['name']} {D['titel']}"}


def betreff(d):
    return [p(d["betreff"], S(11, font="TB")), Spacer(1, 9 * mm - 4)]


def t_briefkopf(d, b, breit):
    """Zweiter Briefkopf auf derselben Seite: nur Empfänger und Betreff"""
    return [p(", ".join(d["an"]) or " ", S(9.5, farbe=SOFT)), Spacer(1, 4), p(d["betreff"], S(11, font="TB"))]


def t_gruss(d, b, breit):
    return [Spacer(1, 4), p(d["gruss"], S(11)), Spacer(1, 6), *(bild(d["bild"], 55 * mm, 18 * mm) or [Spacer(1, 15 * mm)]), gitter([[L(d["name"] or "Unterschrift", gr=11), ""]], [70 * mm, max(1, breit - 70 * mm)], [("LINEABOVE", (0, 0), (0, 0), 0.7, INK), ("LEFTPADDING", (0, 0), (-1, -1), 0)], 0), *([L(d["ort"], gr=8, farbe=SOFT)] if d["ort"] else [])]


URTEIL = {"gut": ("gut", "#1f8a4c"), "achtung": ("beobachten", "#a86a00"), "schlecht": ("handeln", "#c0322b"), "leer": ("ohne Werte", "#777777")}


def t_klima(d, b, breit):
    if not d["raeume"]:
        return [p("Noch keine Räume ausgewählt. Du findest sie unter Auswerten, Raumklima.", S(8, farbe=SOFT))]
    kz = lambda t, r=True: (R if r else L)(t, True, 7.6, SOFT)
    v = lambda x, e, n=0: "–" if x is None else f"{de(x, n)} {e}".strip()
    z, stil = [[kz("Raum", False), kz("Luftfeuchte"), kz("Temperatur"), kz("Lüften je Tag"), kz("Dauer je Tag"), kz("Bewertung")]], [("LINEBELOW", (0, 0), (-1, 0), 0.8, SOFT)]
    for x in d["raeume"]:
        t, f = URTEIL[x["urteil"]]
        z.append([L(x["name"], True), R(v(x["feuchte"], "%")), R(v(x["temperatur"], "°C", 1)), R(v(x["n"], "Mal", 1)), R(v(x["min"], "min")), R(t, True, farbe=HexColor(f))])
        z.append([L(" ".join(x["rat"]), gr=7.8, farbe=SOFT), "", "", "", "", ""])
        n = len(z) - 1
        stil += [("SPAN", (0, n), (-1, n)), ("TOPPADDING", (0, n), (-1, n), 0), ("LINEBELOW", (0, n), (-1, n), 0.35, LINIE), ("NOSPLIT", (0, n - 1), (-1, n))]
    return [gitter(z, [breit * a for a in (0.28, 0.14, 0.14, 0.15, 0.14, 0.15)], stil), Spacer(1, 3), p("Empfohlen sind 40 bis 60 Prozent Luftfeuchte (Umweltbundesamt). Die Feuchte an kalten Wandstellen ist geschätzt und ersetzt keine Messung.", S(7.4, farbe=SOFT))]


def t_analyse(d, b, breit):
    if d["fehlt"]:
        return [p(d["fehlt"], S(8, farbe=SOFT))]
    aus = []
    if d["karten"]:
        n = 4 if breit > 120 * mm else 2
        z = [[p(a, S(8, farbe=SOFT)), p(w, S(13.5, font="TB")), p(c, S(7.4, farbe=SOFT))] for a, w, c in d["karten"]]
        z += [""] * (-len(z) % n)
        t = Table([z[i:i + n] for i in range(0, len(z), n)], colWidths=[breit / n] * n)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FLAECHE), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
        aus += [t, Spacer(1, 6)]
    if d.get("bruecke"):
        aus += [Bruecke(d["bruecke"], breit), *([p(achsentext(d["bruecke"]), S(7.4, farbe=SOFT))] if achsentext(d["bruecke"]) else []), Spacer(1, 6)]
    if d["diagramm"]:
        g = d["diagramm"]
        aus += [Gruppen(g["keys"], [(T(n), FARBEN[f - 1], w, None) for n, f, w in g["reihen"]], g["einheit"], breit, HOCH[2]) if g.get("art") == "gruppe" else Balken(g["keys"], [(n, FARBEN[f - 1], w) for n, f, w in g["reihen"]], g["einheit"], None, HOCH[2], breit, 1), Spacer(1, 6)]
    if d["tabelle"]:
        g = d["tabelle"]
        li, sp_ = g.get("links", 1), g.get("spalten")
        aus += [tabelle(g["kopf"], [[*[p(x, S(8.2)) for x in z[:li]], *map(T, z[li:])] for z in g["zeilen"]], breit=breit, links=li, breiten=[breit * x / sum(sp_) for x in sp_] if sp_ else None), Spacer(1, 5)]
    return aus + [x for t in d["hinweise"] for x in (p(t, TXT if d.get("gross") else S(8.4, farbe=SOFT)), Spacer(1, 3))]



class Bruecke(Bild):
    """Vom Vorjahr zu heute: ganze Beträge stehen auf der Grundlinie, Änderungen schweben dazwischen"""

    def __init__(self, teile, breit, hoch=46 * mm):
        super().__init__(breit, hoch)
        self.teile = teile

    def draw(self):
        c, H, l, u, o, stand, kaesten = self.canv, self.height, 34, 16, 14, 0, []
        for n, v, ganz in self.teile:
            a = 0 if ganz else stand
            stand = v if ganz else stand + v
            kaesten.append((n, v, ganz, a, stand))
        lo = grundlinie(self.teile)
        st, top = achse(max(1e-6, *[max(a, b) for *_, a, b in kaesten]) - lo)
        top += lo
        y = lambda v: u + (H - u - o) * (max(v, lo) - lo) / (top - lo)
        c.setLineWidth(0.5)
        c.setFont("T", 7.2)
        v = lo
        while v <= top + 1e-9:
            c.setStrokeColor(LINIE if v > lo else SOFT)
            c.line(l, y(v), self.width, y(v))
            c.setFillColor(SOFT)
            c.drawRightString(l - 5, y(v) - 2.5, de(v, 0 if st >= 1 else 2))
            v += st
        w = (self.width - l) / len(kaesten)
        b = min(w * 0.6, 62)
        for i, (n, v, ganz, a, e) in enumerate(kaesten):
            x = l + i * w + (w - b) / 2
            c.setFillColor(HexColor("#5e5e66" if ganz else "#c0322b" if v > 0 else "#1f8a4c"))
            c.rect(x, y(min(a, e)), b, max(0.8, abs(y(e) - y(a))), stroke=0, fill=1)
            if i < len(kaesten) - 1:
                c.setStrokeColor(SOFT)
                c.setDash([2, 2])
                c.line(x + b, y(e), x + w, y(e))
                c.setDash([])
            c.setFillColor(INK)
            c.setFont("TB", 7.6)
            c.drawCentredString(x + b / 2, y(max(a, e)) + 3, ("+" if v > 0 and not ganz else "") + f"{de(v, 2)} €")
            c.setFillColor(SOFT)
            c.setFont("T", 7.4)
            c.drawCentredString(x + b / 2, 4, n)


def detailseiten(l):
    """Auswertungen untereinander, jede Überschrift bleibt bei ihrem Inhalt"""
    aus = []
    for titel, d in l:
        aus += [CondPageBreak((92 if d["diagramm"] or d["bruecke"] else 48) * mm), p(titel, H2), *t_analyse(d, None, BREIT), Spacer(1, 8)]
    return aus


def t_zaehler(d, b, breit):
    kz = lambda t, r=True: (R if r else L)(t, True, 7.6, SOFT)
    z, stil = [[kz("Zähler", False), kz(f"Stand {d['von']}"), kz(f"Stand {d['bis']}"), kz("Verbrauch"), kz("Ermittelt durch")]], [("LINEBELOW", (0, 0), (-1, 0), 0.8, SOFT)]
    st = lambda v, e: "–" if v is None else de(v, 3 if e == "m³" else 0 if e == "km" else 1)
    for x in d["zeilen"]:
        z.append([[L(x["name"])] + ([L(f"Nr. {x['nummer']}", gr=7.4, farbe=SOFT)] if x["nummer"] else []), R(st(x["anfang"], x["einheit"])), R(st(x["ende"], x["einheit"])), R(f"{st(x['menge'], x['einheit'])} {x['einheit']}", True), R("noch nicht zugeordnet" if x["fehlt"] else x["art"], gr=7.8)])
        for t in (x["gas"], x["hinweis"]):
            if t:
                z.append([L(t, gr=7.8, farbe=SOFT), "", "", "", ""])
                stil += [("SPAN", (0, len(z) - 1), (-1, len(z) - 1)), ("TOPPADDING", (0, len(z) - 1), (-1, len(z) - 1), 0)]
        stil.append(("LINEBELOW", (0, len(z) - 1), (-1, len(z) - 1), 0.35, LINIE))
    return [gitter(z, [breit * a for a in (0.32, 0.18, 0.18, 0.17, 0.15)], stil)]


def t_angaben(d, b, breit):
    l = [x for x in d["zeilen"] if x["name"] or x["text"]]
    n = 2 if breit > 130 * mm and len(l) > 1 else 1
    zellen = [[L(x["name"], gr=7.6, farbe=SOFT), L(x["text"] or " ", True, 9.4)] for x in l] + [""] * (-len(l) % n)
    return [gitter([zellen[i:i + n] for i in range(0, len(zellen), n)], [breit / n] * n, [("LINEBELOW", (0, 0), (-1, -1), 0.35, LINIE), ("LEFTPADDING", (0, 0), (-1, -1), 0)], 0)] if l else []


def t_formel(d, b, breit):
    l = d["zeilen"]
    n = max(1, min(len(l), int(breit // (42 * mm))))
    z = [[p(x["name"], S(8, farbe=SOFT)), p("–" if x["wert"] is None else f"{de(x['wert'], x['stellen'])} {x['einheit']}".strip(), S(14, font="TB")), p(x["hinweis"], S(7.2, farbe=SOFT))] for x in l] + [""] * (-len(l) % n)
    return [gitter([z[i:i + n] for i in range(0, len(z), n)], [breit / n] * n, [("BACKGROUND", (0, 0), (-1, -1), FLAECHE), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("ROUNDEDCORNERS", [6, 6, 6, 6])], 0)] if l else []


def t_unterschrift(d, b, breit):
    l = d["zeilen"][:4]
    w = (breit - 14 * (len(l) - 1)) / len(l)
    zellen, breiten, stil = [], [], [("LEFTPADDING", (0, 0), (-1, -1), 0)]
    for i, t in enumerate(l):
        zellen += [L(t, gr=8, farbe=SOFT), ""]
        breiten += [w, 14]
        stil.append(("LINEABOVE", (2 * i, 0), (2 * i, 0), 0.7, INK))
    return [Spacer(1, 16 * mm), gitter([zellen[:-1]], breiten[:-1], stil, 0)]


def t_fotos(d, b, breit):
    from zaehler import foto_pfad
    zellen = []
    for x in d["zeilen"]:
        try:
            w, h = ImageReader(str(foto_pfad(x["foto"]))).getSize()
        except (OSError, ValueError):
            continue
        f = min((breit / 3 - 10) / w, 60 * mm / h)
        zellen.append([Image(str(foto_pfad(x["foto"])), w * f, h * f), Spacer(1, 3), L(f"{x['name']}: {de(x['stand'], 3)} {x['einheit']}", True, 8), L(x["zeit"], gr=7.4, farbe=SOFT)])
    if not zellen:
        return [p("Zu diesem Zeitraum gibt es keine Zählerfotos.", S(8, farbe=SOFT))]
    zellen += [""] * (-len(zellen) % 3)
    return [gitter([zellen[i:i + 3] for i in range(0, len(zellen), 3)], [breit / 3] * 3, (), 0)]


TEILE = {"rechnung": t_rechnung, "zaehler": t_zaehler, "angaben": t_angaben, "formel": t_formel, "unterschrift": t_unterschrift, "fotos": t_fotos, "briefkopf": t_briefkopf, "gruss": t_gruss, "klima": t_klima, "analyse": t_analyse}


def inhalt(b, D, breit):
    W = [(w["name"] or D["werte"][schluessel(w)]["name"], FARBEN[w["farbe"] - 1], D["werte"][schluessel(w)]) for w in b["werte"]]
    titel = [p(b["titel"], H2)] if b["titel"] else []
    if b["typ"] == "text":
        st = S(17, font="TB") if b["gross"] else S(11 if D.get("brief") else 9.5)
        return [*titel, *[p(z, st) if z.strip() else Spacer(1, 9) for z in fuelle(b["text"], D["k"]).split("\n")]]
    if b["typ"] in TEILE:
        return [*titel, *TEILE[b["typ"]](D["teile"][b["id"]], b, breit)]
    if b["typ"] == "fest":
        if b["teil"] == "kennzahlen":
            return [*titel, kacheln(kennzahlen("alle" if b["seite"] == "uebersicht" else b["seite"], D["_A"]), breit)]
        if b["teil"] == "abrechnung":
            return [*titel, *seite_pkw(D["_A"], D["sp"])]
        l = D["verbraucher"]["geraete"][:14 if b["hoehe"] == 2 else 8 if b["hoehe"] == 1 else 24]
        return [*(titel or [p("Wer verbraucht was?", H2)]), Rang([(g["name"], FARBEN[0], g["kwh"], "kWh") for g in l], breit) if l else p("Keine Einzelmessungen im Zeitraum", S(8, farbe=SOFT))]
    if not W:
        return [*titel, p("Kein Wert zugeordnet", S(8, farbe=SOFT))]
    if b["typ"] in ("saeulen", "linie") and all(x is None for _, _, v in W for x in v["reihe"]):
        return [*titel, p("Keine Werte im Zeitraum", S(8, farbe=SOFT))]
    hoch, keys = HOCH[b["hoehe"]], D["keys"]
    if b["typ"] == "kennzahl":
        n = max(1, min(len(W), int(breit // (38 * mm))))
        z = []
        for name, _, v in W:
            r = rechnung(b, v)
            x = v[r]
            unter = RNAME[r] + (f", Vorjahr {proz(v['neu'], v['alt'])}" if b["vergleich"] and v["alt"] is not None and r in ("summe", "mittel") else "")
            z.append([p(name, S(8, farbe=SOFT)), p(f"{de(x, stellen(x, v['einheit']))} {v['einheit']}" if x is not None else "–", S(14.5, font="TB")), p(unter, S(7.4, farbe=SOFT))])
        z += [""] * (-len(z) % n)
        t = Table([z[i:i + n] for i in range(0, len(z), n)], colWidths=[breit / n] * n)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), FLAECHE), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
        return [*titel, t]
    e = W[0][2]["einheit"]
    vj = lambda v: v["vorjahr"] if b["vergleich"] and any(x is not None for x in v["vorjahr"]) else None
    if b["typ"] == "linie":
        def auf(l):
            a, aus = 0, []
            for x in l or []:
                a += x or 0
                aus.append(None if x is None else a)
            return aus or None
        f = auf if b["summiert"] else (lambda l: l)
        return [*titel, Linien(keys, [(n, c, f(v["reihe"]), f(vj(v))) for n, c, v in W], e, breit, hoch, b["gefuellt"])]
    if b["typ"] == "saeulen":
        neg = any((x or 0) < 0 for _, _, v in W for x in v["reihe"])
        if neg or not b["gestapelt"] and len(W) > 1:
            return [*titel, Gruppen(keys, [(n, c, v["reihe"], vj(v)) for n, c, v in W], e, breit, hoch)]
        v = [None if any(x[2]["vorjahr"][i] is None for x in W) else sum(x[2]["vorjahr"][i] for x in W) for i in range(len(keys))] if b["vergleich"] else None
        su = [sum(x[2]["reihe"][i] or 0 for x in W) for i in range(len(keys))]
        d = 0 if max(su, default=0) >= 100 else 1
        kurz = [(kuerze(n, max(40, (breit - 80) / len(W) - 24)), c, w["reihe"]) for n, c, w in W]
        return [*titel, Balken(keys, kurz, e, v, hoch, breit, d)]
    if b["typ"] == "kreis":
        return [*titel, Ring([(n, c, v[rechnung(b, v)]) for n, c, v in W], e, breit, hoch)]
    if b["typ"] == "rang":
        return [*titel, Rang(sorted([(n, c, v[rechnung(b, v)] or 0, v["einheit"]) for n, c, v in W], key=lambda x: -x[2]), breit)]
    z = lambda x, ei: "–" if x is None else de(x, stellen(x, ei))
    kz = lambda t: Paragraph(T(t).replace("&", "&amp;").replace("<", "&lt;"), S(7.6, font="TB", farbe=SOFT, alignment=2))
    if b["inhalt"] == "summen":
        return [*titel, tabelle(["Wert", "Zeitraum", "Vorjahr", "Änderung"], [[p(n, S(8.2)), z(v[rechnung(b, v)], v["einheit"]) + " " + v["einheit"], z(v["alt"], v["einheit"]), proz(v["neu"], v["alt"])] for n, _, v in W], breiten=[breit * 0.43, breit * 0.21, breit * 0.18, breit * 0.18], breit=breit)]
    zeilen = [[marke(k), *[z(v["reihe"][i], v["einheit"]) for _, _, v in W]] for i, k in enumerate(keys) if D["tage"][i]]
    return [*titel, tabelle(["Tag" if D["stufe"] == "tag" else "Monat", *[kz(f"{n} in {v['einheit']}" if v["einheit"] and not n.endswith(" in " + v["einheit"]) else n) for n, _, v in W]], zeilen, ["Gesamt", *[z(v["summe"] if v["art"] == "summe" else v["mittel"], v["einheit"]) for _, _, v in W]], breit=breit, eng=len(zeilen) > 20)]


def bericht(sp, E, D):
    titel, y, briefe = f"{E['name']} {D['titel']}", E.get("pdf"), {}
    l, start = fluss(sp, E, D, briefe), vorlage0(E)
    if not y:
        return baue(l, titel, "", briefe=briefe, start=start)
    return baue(l, titel, "", fuelle(y["fuss"], D["k"]) if y["fuss"] else None, y["seitenzahl"], FARBEN[y["akzent"] - 1] if y["akzent"] else None, briefe, start)


def vorlage0(E, name="seite"):
    """Seitenvorlage, mit der ein Bericht beginnt"""
    y = E.get("pdf")
    bl = y["blaetter"][0] if y else {"bausteine": E["bausteine"], "quer": False}
    return f"{name}0" if any(b["typ"] == "briefkopf" for b in bl["bausteine"]) or y and y["kopf"] == "brief" else "quer" if bl["quer"] else "hoch"


def logo(y, breit, wo):
    if not y["logo"]:
        return []
    try:
        d = io.BytesIO(base64.b64decode(y["logo"].split(",", 1)[1]))
        w, h = ImageReader(d).getSize()
    except (OSError, ValueError):
        return []
    f = min(breit / w, 18 * mm / h)
    d.seek(0)
    return [Image(d, w * f, h * f, hAlign=wo), Spacer(1, 6)]


def fluss(sp, E, D, briefe=None, name="seite", folgt=False):
    """Alle Seiten. Jede hat ihre eigene Ausrichtung, Seiten mit Briefkopf bekommen eine eigene Vorlage, briefe nimmt sie auf. folgt: davor stehen schon andere Seiten"""
    D, y, briefe = {**D, "sp": sp}, E.get("pdf"), {} if briefe is None else briefe
    stand = f"Stand {datetime.now(sp.tz):%d.%m.%Y, %H:%M} Uhr" + (f", enthält Werte bis {datum(D['ende'])}" if D["laufend"] else "")
    aus = []
    for i, bl in enumerate(y["blaetter"] if y else [{"bausteine": E["bausteine"], "quer": False}]):
        l, r = bl["bausteine"], "quer" if bl["quer"] else "hoch"
        breit = (A4[1] if bl["quer"] else A4[0]) - 30 * mm
        b = next((x for x in l if x["typ"] == "briefkopf"), None)
        d = D["teile"][b["id"]] if b else brief_daten(y, E, D) if y and not i and y["kopf"] == "brief" else None
        if d:
            briefe[f"{name}{i}"] = din5008(d, bl["quer"])
        if i or folgt:
            aus += [NextPageTemplate(f"{name}{i}" if d else r), PageBreak()]
        if d:
            aus += [NextPageTemplate(f"folge-{r}"), *betreff(d), *ordne([x for x in l if x is not b], {**D, "brief": bool(b)}, breit - 15 * mm)]
            continue
        if not i and not y:
            aus += kopf(f"{E['name']} {D['titel']}", stand)
        elif not i:
            aus += logo(y, 60 * mm, "LEFT") + (kopf(fuelle(y["betreff"], D["k"]) or f"{E['name']} {D['titel']}", stand) if y["kopf"] != "ohne" else [])
        aus += ordne(l, D, breit)
    return aus


OHNE = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]


def ordne(bausteine, D, breit):
    aus, zeilen, akt, voll = [], [], [], 0
    for b in bausteine:
        n = 12 if b.get("teil") in ("kennzahlen", "abrechnung") or b["typ"] in ("rechnung", "fotos", "briefkopf", "klima", "analyse") or b["typ"] == "zaehler" and b["breite"] < 8 or b["typ"] == "tabelle" and b["inhalt"] == "verlauf" and len(D["keys"]) > 12 else b["breite"]
        if voll + n > 12 and akt:
            zeilen.append(akt)
            akt, voll = [], 0
        akt.append((b, n))
        voll += n
    if akt:
        zeilen.append(akt)
    for z in zeilen:
        b, n = z[0]
        if len(z) == 1 and n == 12:
            t = inhalt(b, D, breit)
            if b["typ"] in ("unterschrift", "gruss", "angaben", "formel", "zaehler") or b["typ"] == "rechnung" and len(b["zeilen"]) < 18:
                t = [KeepTogether(t)]
            elif b.get("teil") == "verbraucher":
                t = [KeepTogether(t)]
            elif b["typ"] == "text" and b["gross"] and len(bausteine) > 1:  # Kapitelüberschrift bleibt bei ihrem Inhalt
                aus.append(CondPageBreak(95 * mm))
            elif b["typ"] not in ("tabelle", "text", "fest", "rechnung", "fotos", "briefkopf", "klima", "analyse"):
                t = [Table([[t]], colWidths=[breit], style=OHNE)]
            elif b["typ"] not in ("text", "briefkopf"):  # Überschrift nicht allein am Seitenende
                aus.append(CondPageBreak((150 if b.get("teil") == "abrechnung" else 85 if b["typ"] == "fotos" and D["teile"][b["id"]]["zeilen"] else 45) * mm))
            aus += [*t, Spacer(1, 9)]
            continue
        einheit, zellen, breiten = (breit + LUECKE) / 12, [], []
        for b, n in z:
            zellen += [inhalt(b, D, einheit * n - LUECKE), ""]
            breiten += [einheit * n - LUECKE, LUECKE]
        aus += [Table([zellen[:-1]], colWidths=breiten[:-1], hAlign="LEFT", style=OHNE), Spacer(1, 9)]
    return aus
