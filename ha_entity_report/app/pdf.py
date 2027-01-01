"""PDF-Berichte in A4 hochkant, Diagramme als Vektorgrafik."""
import glob
import io
import math
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import NextPageTemplate, BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle

from sprache import T
from form import BEREICHE, bereich, FARBE, HINWEISE, datum, de, eur, kennzahlen, marke, mit, proz, tariftext

for n, d in (("T", "Regular"), ("TB", "Bold")):
    pdfmetrics.registerFont(TTFont(n, glob.glob(f"/usr/share/fonts/**/LiberationSans-{d}.ttf", recursive=True)[0]))
pdfmetrics.registerFontFamily("T", normal="T", bold="TB", italic="T", boldItalic="TB")

INK, SOFT, LINIE, FLAECHE = HexColor("#1c1c1e"), HexColor("#5e5e66"), HexColor("#dcdce2"), HexColor("#f2f2f7")
BREIT = A4[0] - 30 * mm
S = lambda gr, **k: ParagraphStyle("x", fontName=k.pop("font", "T"), fontSize=gr, leading=gr * 1.35, textColor=k.pop("farbe", INK), **k)
H1, H2, TXT, KLEIN, ZELLE, ZELLER = S(20, font="TB"), S(12, font="TB", spaceBefore=10, spaceAfter=4), S(9.5), S(8, farbe=SOFT), S(8.6), S(8.6, alignment=2)
p = lambda t, st=TXT: Paragraph(escape(T(str(t))), st)


class Leinwand(Canvas):
    """Übersetzt, was Diagramme und Tabellen direkt auf die Seite schreiben"""
    def drawString(self, x, y, text, *a, **k):
        return super().drawString(x, y, T(text), *a, **k)

    def drawRightString(self, x, y, text, *a, **k):
        return super().drawRightString(x, y, T(text), *a, **k)

    def drawCentredString(self, x, y, text, *a, **k):
        return super().drawCentredString(x, y, T(text), *a, **k)


def achse(m):
    roh = max(m, 1e-6) / 4
    g = 10 ** math.floor(math.log10(roh))
    f = roh / g
    st = (1 if f <= 1 else 2 if f <= 2 else 2.5 if f <= 2.5 else 5 if f <= 5 else 10) * g
    return st, math.ceil(m / st - 1e-9) * st


class Balken(Flowable):
    """Gestapelte Säulen, das Vorjahr als Strich darüber."""

    def __init__(self, keys, reihen, einheit, vorjahr=None, hoch=52 * mm, breit=BREIT, stellen=0):
        super().__init__()
        self.keys, self.reihen, self.einheit, self.vj, self.width, self.height, self.st = keys, reihen, einheit, vorjahr, breit, hoch, stellen

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c, B, H = self.canv, self.width, self.height
        l, u, o = 34, 16, 20
        ges = [sum(r[2][i] or 0 for r in self.reihen) for i in range(len(self.keys))]
        vj = self.vj if self.vj and any(x is not None for x in self.vj) else None
        st, top = achse(max([1e-6, *ges, *[x or 0 for x in (vj or [])]]))
        y = lambda v: u + (H - u - o) * v / top
        c.setFont("T", 7.2)
        v = 0
        while v <= top + 1e-9:
            c.setStrokeColor(LINIE if v else SOFT)
            c.setLineWidth(0.5)
            c.line(l, y(v), B, y(v))
            c.setFillColor(SOFT)
            c.drawRightString(l - 5, y(v) - 2.5, de(v, 0 if abs(st - round(st)) < 1e-9 else 1 if abs(st * 10 - round(st * 10)) < 1e-9 else 2))
            v += st
        w = (B - l) / len(self.keys)
        bb = min(w * 0.66, 34)
        for i, k in enumerate(self.keys):
            x, basis = l + i * w + (w - bb) / 2, 0
            for _, f, werte in self.reihen:
                a = werte[i] or 0
                if a <= 0:
                    continue
                c.setFillColor(HexColor(FARBE.get(f, f)))
                hh = y(basis + a) - y(basis)
                c.rect(x, y(basis), bb, max(0.4, hh - (0.8 if basis + a < ges[i] - 1e-9 else 0)), stroke=0, fill=1)
                basis += a
            if vj and vj[i] is not None:
                c.setStrokeColor(INK)
                c.setLineWidth(1.3)
                c.line(x - 1.5, y(vj[i]), x + bb + 1.5, y(vj[i]))
            c.setFillColor(SOFT)
            if len(self.keys) <= 14 and ges[i] > 0:
                yy = y(ges[i]) + 2.5
                if vj and vj[i] is not None and -1 < y(vj[i]) - y(ges[i]) < 10:
                    yy = y(vj[i]) + 2.5
                c.drawCentredString(x + bb / 2, yy, de(ges[i], self.st))
            if i % max(1, math.ceil((12 if len(k) == 10 else 21) / w)) == 0:
                c.drawCentredString(x + bb / 2, 4, marke(k, True))
        # Legende
        x = l
        for n, f, _ in self.reihen:
            c.setFillColor(HexColor(FARBE.get(f, f)))
            c.roundRect(x, H - 9, 8, 8, 2, stroke=0, fill=1)
            c.setFillColor(INK)
            c.drawString(x + 11, H - 8, n)
            x += 24 + pdfmetrics.stringWidth(T(n), "T", 7.2)
        if vj:
            c.setStrokeColor(INK)
            c.line(x, H - 5, x + 9, H - 5)
            c.setFillColor(INK)
            c.drawString(x + 13, H - 8, "Vorjahr")
        c.setFillColor(SOFT)
        c.drawRightString(B, H - 8, self.einheit)


def tabelle(kopf, zeilen, fuss=None, breiten=None, eng=False, breit=BREIT, links=1):
    breit = breit or BREIT
    d = [kopf, *zeilen] + ([fuss] if fuss else [])
    t = Table(d, colWidths=breiten or [breit * 0.2] + [breit * 0.8 / (len(kopf) - 1)] * (len(kopf) - 1), repeatRows=1)
    pad = 0.75 if eng else 3.2
    st = [("FONT", (0, 0), (-1, -1), "T", 7.5 if eng else 8.8), ("FONT", (0, 0), (-1, 0), "TB", 7.6), ("LEADING", (0, 0), (-1, -1), 9.0 if eng else 9.6), ("TEXTCOLOR", (0, 0), (-1, 0), SOFT), ("TEXTCOLOR", (0, 1), (-1, -1), INK),
          ("ALIGN", (links, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, SOFT), ("LINEBELOW", (0, 1), (-1, -1), 0.35, LINIE),
          ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if fuss:
        st += [("FONT", (0, -1), (-1, -1), "TB", 8.4 if eng else 8.8), ("BACKGROUND", (0, -1), (-1, -1), FLAECHE)]
    t.setStyle(TableStyle(st))
    return t


def kacheln(k, breit=None):
    breit = breit or BREIT
    z = [[p(a, S(8, farbe=SOFT)), Paragraph(escape(b), S(14.5, font="TB")), p(c, S(7.4, farbe=SOFT))] for a, b, c in k]
    lu, w = 6, (breit - 3 * 6) / 4
    t = Table([[z[0], "", z[1], "", z[2], "", z[3]]], colWidths=[w, lu, w, lu, w, lu, w])
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]
    st += [("BACKGROUND", (i, 0), (i, 0), FLAECHE) for i in (0, 2, 4, 6)] + [("ROUNDEDCORNERS", [6, 6, 6, 6])]
    t.setStyle(TableStyle(st))
    return t


def kopf(titel, unter):
    return [p(titel, H1), Spacer(1, 2), p(unter, S(9, farbe=SOFT)), Spacer(1, 9)]


def diagramm(titel, A, reihen, einheit, stellen=0, hoch=50 * mm, breit=BREIT, vj=True):
    r = [(n, f, A["werte"][k]) for n, f, k in reihen]
    v = None
    if vj:
        v = [None if any(A["vorjahr"][k][i] is None for _, _, k in reihen) else sum(A["vorjahr"][k][i] for _, _, k in reihen) for i in range(len(A["keys"]))]
    return KeepTogether([p(titel, H2), Balken(A["keys"], r, einheit, v, hoch, breit, stellen)])


def werte_tabelle(b, A):
    sp = bereich(b, A)["spalten"]
    if A["stufe"] == "tag":
        sp = [s for s in sp if s[1] not in ("kwh_hgt",)]
    f = lambda v, e, d: "–" if v is None else de(v, d)
    z = [[marke(k), *[f(A["werte"][s[1]][i], s[2], s[3]) for s in sp]] for i, k in enumerate(A["keys"]) if A["tage"][i]]
    return tabelle(["Tag" if A["stufe"] == "tag" else "Monat", *[f"{n}\n{e}" for n, _, e, _ in sp]], z, ["Summe", *[f(A["summe"].get(s[1]), s[2], s[3]) for s in sp]], eng=len(z) > 20)


def seite_alle(A, _):
    s, v, vj = A["summe"], A["vergleich"], A["vor"]
    def zeile(n, m, e, d, k):
        x = v.get(k)
        return [n, mit(s.get(m), e, d), eur(s.get(k)), *([eur(vj.get(k))] if A["vorname"] else []), (eur(x["alt"]) + (f" (ab {datum(x['ab'])[:6]})" if x["ab"] else "")) if x else "–", proz(x["neu"], x["alt"]) if x else "–"]
    z = [zeile("Strom", "strom_kwh", "kWh", 0, "strom_eur"), zeile("   davon Ladestrom", "pkw_kwh", "kWh", 0, "pkw_eur"), zeile("Gas", "gas_m3", "m³", 1, "gas_eur"), zeile("Frischwasser", "wasser_m3", "m³", 1, "fw_eur"), zeile("Abwasser", "wasser_m3", "m³", 1, "aw_eur")]
    z = [x for x, k in zip(z, ("strom_eur", "pkw_eur", "gas_eur", "fw_eur", "aw_eur")) if k not in (A.get("weg") or [])]
    f = zeile("Summe", "x", "", 0, "summe_eur")
    f[1] = ""
    anders = sorted({x["ab"] for k, x in v.items() if x["ab"] and k in ("strom_eur", "fw_eur", "gas_eur", "summe_eur", "pkw_eur")})
    aus = [kacheln(kennzahlen("alle", A)), Spacer(1, 10), tabelle(["", "Verbrauch", "Kosten", *([A["vorname"]] if A["vorname"] else []), "Vorjahr", "Änderung"], z, f)]
    if anders:
        aus.extend((Spacer(1, 3), p("„ab“: Der Vergleich beginnt erst an diesem Tag, weil vorher Messwerte aus dem Vorjahr fehlen. Auch die Änderung bezieht sich nur auf diese Tage.", KLEIN)))
    if s.get("erst_eur"):
        aus += [Spacer(1, 5), p(f"Nach Abzug der Erstattung für den Ladestrom ({eur(s['erst_eur'])}) bleiben {eur(s['netto_eur'])}.", TXT)]
    return aus + [diagramm("Kosten im Verlauf", A, bereich("alle", A)["kosten"], "€", 0, (35 if len(A["keys"]) > 20 else 50) * mm), Spacer(1, 6), werte_tabelle("alle", A)]


def seite(b, A, sp):
    B = bereich(b, A)
    e, d, r = B["menge"]
    h = (31 if len(A["keys"]) > 20 else 42) * mm
    aus = [kacheln(kennzahlen(b, A)), Spacer(1, 4), diagramm("Verbrauch", A, r, e, d if A["stufe"] == "monat" else 1, h), diagramm("Kosten", A, B["kosten"], "€", 0, h), Spacer(1, 6), werte_tabelle(b, A), Spacer(1, 4)]
    if b == "strom" and A["summe"].get("eigen_kwh"):
        aus.append(p(f"Balkonkraftwerk: {mit(A['summe'].get('pv_kwh'), 'kWh')} erzeugt, davon {mit(A['summe']['eigen_kwh'], 'kWh')} selbst genutzt. Das entspricht {eur(A['summe']['eigen_eur'])} weniger Strombezug.", KLEIN))
    if b == "wasser" and A["summe"].get("garten_m3"):
        aus.append(p(f"Gartenwasser: {mit(A['summe']['garten_m3'], 'm³', 1)}, das spart {eur(A['summe']['garten_eur'])} Abwasser. {HINWEISE['garten']}", KLEIN))
    elif b in HINWEISE and not (b == "strom" and "pkw_kwh" in (A.get("weg") or [])):
        aus.append(p(HINWEISE[b], KLEIN))
    return aus


def seite_pkw(A, sp):
    """Ladestrom-Abrechnung für den Arbeitgeber, zum Unterschreiben."""
    erst = {k: sp.P(datetime.fromisoformat(k + ("-01" if len(k) == 7 else "")).date())["p_ap"] for k in A["keys"]}
    da = [i for i, k in enumerate(A["keys"]) if A["werte"]["pkw_kwh"][i] is not None]
    s = A["summe"]
    pr = sorted({round(sp.P(datetime.fromisoformat(d).date())["p_ap"], 4) for d in (A["keys"] if A["stufe"] == "tag" else [k + "-01" for k in A["keys"]] + [k + "-28" for k in A["keys"]])})
    preis = " / ".join(de(x, 4) for x in pr) + " € je kWh brutto"
    kz = sp.text("kennzeichen") or "Firmenwagen"
    links = tabelle(["Datum" if A["stufe"] == "tag" else "Monat", "Ladestrom", "Betrag brutto"], [[marke(A["keys"][i]), mit(A["werte"]["pkw_kwh"][i], "kWh", 2), eur(A["werte"]["erst_eur"][i])] for i in da], ["Summe", mit(s.get("pkw_kwh", 0), "kWh", 2), eur(s.get("erst_eur", 0))], [27 * mm, 24 * mm, 25 * mm], eng=len(da) > 14)
    rb = BREIT - 84 * mm
    r = [p(f"Ladestrom {A['titel']}", H2), Balken(A["keys"], [("Ladestrom", "pkw", A["werte"]["pkw_kwh"])], "kWh", None, 58 * mm, rb)]
    r += [Spacer(1, 8), p(sp.text("bestaetigung"), S(9)), Spacer(1, 10), tabelle(["Abrechnung", ""], [["Verbrauch", mit(s.get("pkw_kwh", 0), "kWh", 2)], ["Preis", preis]], ["Betrag", eur(s.get("erst_eur", 0)) + " brutto"], [rb * 0.35, rb * 0.65])]
    unter = Table([["Ort", "", "Datum", "", "Unterschrift"]], colWidths=[rb * 0.26, 5, rb * 0.24, 5, rb * 0.5 - 10], style=[("LINEABOVE", (0, 0), (0, 0), 0.7, INK), ("LINEABOVE", (2, 0), (2, 0), 0.7, INK), ("LINEABOVE", (4, 0), (4, 0), 0.7, INK), ("FONT", (0, 0), (-1, -1), "T", 8), ("TEXTCOLOR", (0, 0), (-1, -1), SOFT), ("LEFTPADDING", (0, 0), (-1, -1), 0)])
    r += [Spacer(1, 34), unter]
    info = Table([[p("Kennzeichen", KLEIN), p("Ladepunkt", KLEIN), p("Erstattungspreis", KLEIN)], [p(kz, S(10, font="TB")), p(", ".join(x for x in (sp.text("ladepunkt_strasse"), sp.text("ladepunkt_ort")) if x) or "–"), p(preis)]], colWidths=[BREIT * 0.2, BREIT * 0.45, BREIT * 0.35], style=[("LINEABOVE", (0, 0), (-1, 0), 1.6, HexColor(FARBE["pkw"])), ("LINEBELOW", (0, 1), (-1, 1), 0.5, LINIE), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 1), (-1, 1), 7)])
    aus = [info, Spacer(1, 8), Table([[links, "", r]], colWidths=[76 * mm, 8 * mm, rb], style=[("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0)])] if len(da) <= 40 else [info, Spacer(1, 8), links, Spacer(1, 8), *r]
    return aus + [Spacer(1, 6), p(f"Zähler: {sp.e['quellen']['pkw']}, {'Tageswerte' if A['stufe'] == 'tag' else 'Monatswerte'} der Langzeitstatistik von Home Assistant.", KLEIN)]


def seite_tarife(A, sp):
    P = sp.P(min(datetime.fromisoformat(A["bis"]).date(), sp.heute()))
    aus = [tabelle(["", f"Preise am {datum(A['ende'])}"], [[n, p(tariftext(P, g), ZELLER)] for g, n in (("strom", "Strom"), ("gas", "Gas"), ("wasser", "Wasser"), ("pkw", "Erstattung")) if sp.aktiv(g)], breiten=[BREIT * 0.16, BREIT * 0.84]), Spacer(1, 8), p(HINWEISE["allg"], KLEIN)]
    if A["luecken"]:
        aus += [Spacer(1, 4), p("Datenlücken: " + "; ".join(A["luecken"]) + ".", KLEIN)]
    return aus


def bericht(sp, A, bereiche, tarife=True, eigen=None, details=None):
    import entwurf_pdf  # baut auf dieser Datei auf
    eigen, details = eigen or {}, details or {}
    stand = f"Stand {datetime.now(sp.tz):%d.%m.%Y, %H:%M} Uhr" + (f", enthält Werte bis {datum(A['ende'])}" if A["laufend"] else "")
    fluss, briefe, start = [], {}, "hoch"
    neben = [b for b in bereiche if b != "pkw"]
    if neben and (e0 := eigen.get("uebersicht" if len(neben) > 1 else neben[0] if bereiche[0] == neben[0] else "")):
        start = entwurf_pdf.vorlage0(e0[0], "uebersicht" if len(neben) > 1 else neben[0])
    if len(neben) > 1:
        fluss += [*entwurf_pdf.fluss(sp, *eigen["uebersicht"], briefe, "uebersicht"), NextPageTemplate("hoch")] if "uebersicht" in eigen else kopf(f"Nebenkosten {A['titel']}", stand) + seite_alle(A, sp)
    def mehr(b, name):
        return [PageBreak(), *kopf(f"{name} im Detail {A['titel']}", stand), *entwurf_pdf.detailseiten(details[b])] if details.get(b) else []
    fluss += mehr("uebersicht", "Nebenkosten")
    for b in bereiche:
        if fluss and b not in eigen:
            fluss.append(PageBreak())
        if b == "pkw" and BEREICHE["pkw"]["haupt"] == "erst_eur":
            fluss += kopf(f"Ladestrom Firmenwagen {A['titel']}", sp.text("untertitel") or stand) + seite_pkw(A, sp)
        elif b in eigen:
            fluss += [*entwurf_pdf.fluss(sp, *eigen[b], briefe, b, bool(fluss)), NextPageTemplate("hoch")]
        else:
            fluss += kopf(f"{BEREICHE[b]['name']} {A['titel']}", stand) + seite(b, A, sp)
        fluss += mehr(b, BEREICHE[b]["name"])
    if tarife and neben:
        fluss += [KeepTogether([p("Preise und Hinweise", H2), *seite_tarife(A, sp)])]
    fluss += entwurf_pdf.detailseiten(details.get("daten") or [])
    return baue(fluss, f"Auswertung {A['titel']}", stand, briefe=briefe, start=start)


def zaehlerstaende(sp, d):
    z = sp.zaehlerstaende(d)
    zeilen = [[p(x["name"], S(10, font="TB")), p(x["geraet"], ZELLE), Paragraph(mit(x["stand"], x["einheit"], 0 if x["einheit"] == "km" else 3) if x["stand"] is not None else "kein Wert", S(11.5, font="TB", alignment=2)), datum(x["tag"]) if x["tag"] else "–"] for x in z]
    f = kopf(f"Zählerstände am {d:%d.%m.%Y}", f"Letzter Messwert des Tages aus Home Assistant, erstellt am {datetime.now(sp.tz):%d.%m.%Y um %H:%M} Uhr")
    f += [tabelle(["Zähler", "Gerät", "Zählerstand", "Messtag"], zeilen, breiten=[BREIT * 0.28, BREIT * 0.32, BREIT * 0.24, BREIT * 0.16], links=2), Spacer(1, 12), p("Vergleiche die Werte bei der Abrechnung mit den geeichten Hauptzählern. Nach einem Zählertausch oder Neuanlernen können die Stände abweichen.", KLEIN), Spacer(1, 60),
          Table([["Ort, Datum", "", "Unterschrift"]], colWidths=[BREIT * 0.45, BREIT * 0.1, BREIT * 0.45], style=[("LINEABOVE", (0, 0), (0, 0), 0.7, INK), ("LINEABOVE", (2, 0), (2, 0), 0.7, INK), ("FONT", (0, 0), (-1, -1), "T", 8), ("TEXTCOLOR", (0, 0), (-1, -1), SOFT)])]
    return baue(f, f"Zählerstände {d:%d.%m.%Y}", "")


def baue(fluss, titel, fuss, links=None, seitenzahl=True, akzent=None, briefe=None, start="hoch"):
    """start: Vorlage der ersten Seite. briefe: {Vorlagenname: (Anfang des Textes in mm, Zeichenfunktion, quer)} für Seiten im Briefformat"""
    def rahmen(b, h, rand, mal=None):
        def zeichne(c, doc):
            c.saveState()
            c.setFont("T", 7.5)
            c.setFillColor(SOFT)
            if not mal:
                c.drawString(rand * mm, 9 * mm, titel if links is None else links)
            if seitenzahl:
                c.drawRightString(b - (20 if rand == 25 else rand) * mm, 9 * mm, f"Seite {doc.page}")
            if akzent:
                c.setFillColor(HexColor(akzent))
                c.rect(0, h - 2.2 * mm, b, 2.2 * mm, stroke=0, fill=1)
            c.restoreState()
            if mal:
                c.saveState()
                mal(c)
                c.restoreState()
        return zeichne
    b = io.BytesIO()
    mass = lambda q: (A4[1], A4[0]) if q else A4
    B, H = A4
    doc = BaseDocTemplate(b, pagesize=(B, H), title=T(titel), author="HA Entity Report", leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=15 * mm)
    def vorlage(name, q, links_, unten, rechts, oben, rand, mal=None):
        b_, h_ = mass(q)
        return PageTemplate(id=name, frames=[Frame(links_ * mm, unten * mm, b_ - (links_ + rechts) * mm, h_ - (oben + unten) * mm, 0, 0, 0, 0)], onPage=rahmen(b_, h_, rand, mal), pagesize=(b_, h_))
    normal = [vorlage(n, q, 15, 15, 15, 14, 15) for n, q in (("hoch", False), ("quer", True))]
    seiten = [vorlage(n, q, 25, 28, 20, oben, 25, mal) for n, (oben, mal, q) in (briefe or {}).items()]
    folge = [vorlage(f"folge-{n}", q, 25, 20, 20, 25, 25) for n, q in (("hoch", False), ("quer", True))] if briefe else []
    doc.addPageTemplates(sorted([*normal, *seiten, *folge], key=lambda v: v.id != start))  # die Vorlage der ersten Seite steht vorn
    doc.build(fluss, canvasmaker=Leinwand)
    return b.getvalue()
