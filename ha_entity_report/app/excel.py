"""Excel-Berichte mit echten Excel-Diagrammen und Summenformeln."""
import io
import re
from datetime import date, datetime

import xlsxwriter
from xlsxwriter.worksheet import Worksheet
from xlsxwriter.utility import xl_rowcol_to_cell as zelle

from daten import PREISE, tage
from sprache import JETZT, T
from form import BEREICHE, bereich, FARBE, HINWEISE, kennzahlen

FMT = {"€": '#,##0.00 "€"', "kWh": "#,##0.0", "m³": "#,##0.000", "km": "#,##0", "Kd": "#,##0", "": "0.0000"}


class Tabellenblatt(Worksheet):
    """Übersetzt jeden Text beim Schreiben"""
    def _write_string(self, row, col, string, cell_format=None):
        return super()._write_string(row, col, T(string), cell_format)


class Mappe:
    def __init__(self):
        self.b = io.BytesIO()
        self.w = xlsxwriter.Workbook(self.b, {"in_memory": True, "nan_inf_to_errors": True})
        self.w.formats[0].set_font_name("Arial")
        self.w.formats[0].set_font_size(10)
        self._f = {}

    def f(self, **k):
        if JETZT.get() != "de" and "num_format" in k:
            k["num_format"] = "dd/mm/yyyy" if k["num_format"] == "dd.mm.yyyy" else (T(k["num_format"]) if "Vorjahr" in k["num_format"] else k["num_format"]).replace("€/Monat", T("€/Monat"))
        s = repr(sorted(k.items()))
        if s not in self._f:
            self._f[s] = self.w.add_format({"font_name": "Arial", "font_size": 10, "valign": "vcenter", **k})
        return self._f[s]

    def frei(self, name):
        """Gültiger, noch nicht vergebener Blattname"""
        name = re.sub(r"[\[\]:*?/\\]", " ", T(name))[:31].strip(" '") or "Blatt"
        da, n, k = {x.lower() for x in self.w.sheetnames}, name, 2
        while n.lower() in da:
            n, k = f"{name[:27]} {k}", k + 1
        return n

    def blatt(self, name, titel, unter=""):
        s = self.w.add_worksheet(self.frei(name), Tabellenblatt)
        s.hide_gridlines(2)
        s.write(0, 0, titel, self.f(bold=True, font_size=16))
        s.write(1, 0, unter, self.f(font_color="#5E5E66"))
        s.set_row(0, 26)
        s.set_paper(9)
        s.fit_to_pages(1, 0 if name == 'Tageswerte' else 1)
        return s

    def kopf(self, s, z, t):
        self.kopf_ab(s, z, 0, t)

    def kopf_ab(self, s, z, ab, t):
        for i, x in enumerate(t, ab):
            s.write(z, i, x, self.f(bold=True, bg_color="#1C1C1E", font_color="#FFFFFF", align="left" if i == ab else "right", text_wrap=True))
        s.set_row(z, 30)

    def fertig(self):
        self.w.close()
        return self.b.getvalue()


def tag_oder_monat(k):
    return date.fromisoformat(k if len(k) == 10 else k + "-01")


def bericht(sp, A, bereiche, tarife=True, eigen=None, details=None):
    import entwurf_excel  # baut auf dieser Datei auf
    eigen, details = eigen or {}, details or {}
    m = Mappe()
    stand = f"Stand {datetime.now(sp.tz):%d.%m.%Y, %H:%M} Uhr" + (", laufender Zeitraum" if A["laufend"] else "")
    n = [i for i, t in enumerate(A["tage"]) if t]
    df = m.f(num_format="dd.mm.yyyy" if A["stufe"] == "tag" else "mmm yyyy", align="left")
    neben = [b for b in bereiche if b != "pkw"]
    for b in (["alle"] if len(neben) > 1 else []) + bereiche:
        B = bereich(b, A)
        name = {"alle": "Übersicht", "pkw": "Firmenwagen"}.get(b, B["name"])
        k = "uebersicht" if b == "alle" else b
        if k in eigen:
            entwurf_excel.schreibe(m, sp, *eigen[k], name)
            entwurf_excel.detailblatt(m, sp, name, A["titel"], stand, details.get(k))
            continue
        s = m.blatt(name, f"{'Ladestrom ' if b == 'pkw' else ''}{B['name']} {A['titel']}", stand)
        for i, (a, w, z) in enumerate(kennzahlen(b, A)):
            c = i * 2
            for r, (t, fo) in enumerate(((a, dict(font_color="#5E5E66")), (w, dict(bold=True, font_size=14)), (z, dict(font_color="#5E5E66", font_size=9)))):
                s.merge_range(3 + r, c, 3 + r, c + 1, t, m.f(bg_color="#F2F2F7", indent=1, **fo))
        s.set_row(4, 22)
        k0 = 8
        # Tabelle: Werte, dahinter Vorjahr des Hauptwerts
        sp_ = [x for x in B["spalten"] if x[1] != "kwh_hgt"]
        vj = any(A["vorjahr"][B["haupt"]][i] is not None for i in n)
        m.kopf(s, k0, ["Tag" if A["stufe"] == "tag" else "Monat", *[f"{t}\n{e}" for t, _, e, _ in sp_], *(["Vorjahr\n€"] if vj else [])])
        for r, i in enumerate(n, k0 + 1):
            s.write_datetime(r, 0, datetime.combine(tag_oder_monat(A["keys"][i]), datetime.min.time()), df)
            for c, (_, feld, e, _) in enumerate(sp_, 1):
                v = A["werte"][feld][i]
                s.write(r, c, v if v is not None else "", m.f(num_format=FMT[e]))
            if vj:
                v = A["vorjahr"][B["haupt"]][i]
                s.write(r, len(sp_) + 1, v if v is not None else "", m.f(num_format=FMT["€"], font_color="#5E5E66"))
        e0, e1 = k0 + 1, k0 + len(n)
        su = dict(bold=True, bg_color="#F2F2F7", top=1)
        s.write(e1 + 1, 0, "Summe", m.f(**su))
        for c, (_, feld, e, _) in enumerate(sp_, 1):
            s.write_formula(e1 + 1, c, f"=SUM({zelle(e0, c)}:{zelle(e1, c)})", m.f(num_format=FMT[e], **su), sum(A["werte"][feld][i] or 0 for i in n))
        if vj and any(A["vorjahr"][B["haupt"]][i] is None for i in n):
            s.write(e1 + 1, len(sp_) + 1, "unvollständig", m.f(align="right", font_color="#5E5E66", **{k: v for k, v in su.items() if k != "bold"}))
        elif vj:
            c = len(sp_) + 1
            s.write_formula(e1 + 1, c, f"=SUM({zelle(e0, c)}:{zelle(e1, c)})", m.f(num_format=FMT["€"], **su), sum(A["vorjahr"][B["haupt"]][i] or 0 for i in n))
        s.set_column(0, 0, 16)
        s.set_column(1, 9, 14)
        s.freeze_panes(k0 + 1, 1)
        # Diagramme mit den Zellen der Tabelle, bei Bedarf Hilfsspalten auf eigenem Blatt
        feldspalte = {f: c for c, (_, f, _, _) in enumerate(sp_, 1)}
        z = e1 + 4
        for titel, reihen, einheit in (("Kosten in €" if b != "pkw" else "Erstattung in €", B["kosten"], "€"), *([(f"Verbrauch in {B['menge'][0]}", B["menge"][2], B["menge"][0])] if B["menge"] else [])):
            if b == "alle":
                reihen = [("Strom", "strom", "strom_eur"), ("Gas", "gas", "gas_eur"), ("Wasser", "wasser", "wasser_eur")]
            d = m.w.add_chart({"type": "column", "subtype": "stacked"})
            for t, farbe, feld in reihen:
                c = feldspalte.get(feld)
                if c is not None and n:
                    d.add_series({"name": T(t), "categories": [s.get_name(), e0, 0, e1, 0], "values": [s.get_name(), e0, c, e1, c], "fill": {"color": FARBE[farbe]}, "gap": 50})
            if vj and einheit == "€" and n:
                l = m.w.add_chart({"type": "line"})
                c = len(sp_) + 1
                l.add_series({"name": T("Vorjahr"), "categories": [s.get_name(), e0, 0, e1, 0], "values": [s.get_name(), e0, c, e1, c], "line": {"color": "#1C1C1E", "width": 1.75, "dash_type": "dash"}})
                d.combine(l)
            if not d.series:
                continue
            d.set_title({"name": T(titel), "name_font": {"name": "Arial", "size": 12}, "overlay": False})
            d.set_x_axis({"num_format": ("dd.mm." if JETZT.get() == "de" else "dd/mm") if A["stufe"] == "tag" else "mmm yy", "num_font": {"name": "Arial", "size": 9}, "text_axis": True})
            d.set_y_axis({"num_format": "#,##0", "major_gridlines": {"visible": True, "line": {"color": "#DCDCE2"}}, "line": {"none": True}, "num_font": {"name": "Arial", "size": 9}})
            d.set_legend({"position": "bottom", "font": {"name": "Arial", "size": 9}})
            d.set_size({"width": 900, "height": 300})
            s.insert_chart(z, 0, d)
            z += 16
        if b == "pkw":
            info = [("Kennzeichen", sp.text("kennzeichen")), ("Ladepunkt", ", ".join(x for x in (sp.text("ladepunkt_strasse"), sp.text("ladepunkt_ort")) if x)), ("Erstattungspreis je kWh", sp.P(date.fromisoformat(A["ende"]))["p_ap"]), ("Hinweis", sp.text("bestaetigung"))]
            for r, (a, v) in enumerate(info, z):
                s.write(r, 0, a, m.f(bold=True))
                s.write(r, 2, v, m.f(num_format='0.0000 "€"', align="left"))
        elif b in HINWEISE and not (b == "strom" and "pkw_kwh" in (A.get("weg") or [])):
            s.write(z, 0, HINWEISE["garten" if b == "wasser" and A["summe"].get("garten_m3") else b], m.f(font_color="#5E5E66"))
        entwurf_excel.detailblatt(m, sp, name, A["titel"], stand, details.get(k))
    entwurf_excel.detailblatt(m, sp, "Messwerte", A["titel"], stand, details.get("daten"))
    tl = [d for d in tage(date.fromisoformat(A["von"]), date.fromisoformat(A["ende"])) if d in sp.satz]
    if A["stufe"] == "monat" and tl:
        s = m.blatt("Tageswerte", f"Tageswerte {A['titel']}", "Mit Filter, zum Weiterrechnen")
        sp_ = [x for b in bereiche for x in bereich(b, A)["spalten"] if x[1] != "kwh_hgt"]
        sp_ = list({x[1]: x for x in sp_}.values())
        namen = {"strom_kwh": "Netzbezug", "haus_eur": "Haushalt", "pkw_eur": "Ladestrom", "strom_eur": "Strom gesamt", "gas_m3": "Gas", "gas_kwh": "Gas", "gas_eur": "Gas", "wasser_m3": "Wasser", "wasser_eur": "Wasser gesamt"}
        m.kopf(s, 3, ["Tag", *[f"{namen.get(f, t)}\n{e}" for t, f, e, _ in sp_]])
        for r, d in enumerate(tl, 4):
            s.write_datetime(r, 0, datetime(d.year, d.month, d.day), m.f(num_format="dd.mm.yyyy", align="left"))
            for c, (_, f, e, _) in enumerate(sp_, 1):
                if f in sp.satz[d]:
                    s.write(r, c, sp.satz[d][f], m.f(num_format=FMT[e]))
        s.autofilter(3, 0, 3 + len(tl), len(sp_))
        s.freeze_panes(4, 1)
        s.repeat_rows(3)
        s.set_landscape()
        s.set_column(0, len(sp_), 14)
    if tarife:
        s = m.blatt("Preise", "Preise und Hinweise", f"Gültig am {date.fromisoformat(A['ende']):%d.%m.%Y}")
        m.kopf(s, 3, ["Bereich", "Preis", "Wert", "Einheit"])
        P = sp.P(date.fromisoformat(A["ende"]))
        preise = [x for x in PREISE.items() if sp.aktiv(x[1][2]) and P[x[0]]]
        for r, (f, (_, _, g, n_, e)) in enumerate(preise, 4):
            for c, x in enumerate(({"strom": "Strom", "gas": "Gas", "wasser": "Wasser", "pkw": "Firmenwagen", "pv": "Solaranlage", "wp": "Wärmepumpe", "oel": "Heizöl", "fluessig": "Flüssiggas", "pellets": "Pellets", "fern": "Fernwärme"}.get(g, g), n_, P[f], e)):
                s.write(r, c, x, m.f(num_format="#,##0.0000") if c == 2 else m.f(align="right") if c else m.f())
        r = 5 + len(preise)
        for t in (HINWEISE["allg"], *A["luecken"]):
            s.merge_range(r, 0, r, 5, t, m.f(font_color="#5E5E66", text_wrap=True, valign="top"))
            s.set_row(r, 70 if t == HINWEISE["allg"] else 16)
            r += 1
        s.set_column(0, 0, 16)
        s.set_column(1, 1, 26)
        s.set_column(2, 5, 14)
    return m.fertig()


def zaehlerstaende(sp, d):
    m = Mappe()
    s = m.blatt("Zählerstände", f"Zählerstände am {d:%d.%m.%Y}", "Letzter Messwert des Tages aus Home Assistant")
    m.kopf(s, 3, ["Zähler", "Stand", "Einheit", "Messtag", "Gerät", "Entität"])
    for r, x in enumerate(sp.zaehlerstaende(d), 4):
        s.write(r, 0, x["name"])
        s.write(r, 1, x["stand"] if x["stand"] is not None else "", m.f(num_format="#,##0.000", bold=True))
        s.write(r, 2, x["einheit"], m.f(align="right"))
        if x["tag"]:
            s.write_datetime(r, 3, datetime.fromisoformat(x["tag"]), m.f(num_format="dd.mm.yyyy", align="right"))
        s.write(r, 4, x["geraet"], m.f(align="right"))
        s.write(r, 5, x["id"], m.f(align="right"))
    s.set_column(0, 0, 28)
    s.set_column(1, 3, 15)
    s.set_column(4, 5, 48)
    return m.fertig()
