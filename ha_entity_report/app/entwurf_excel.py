"""Selbst entworfene Berichte als Excel: eigene Blätter mit echten Diagrammen und Formeln, die auf die Datenblätter zeigen."""
from sprache import JETZT, T
from datetime import datetime

from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell as zelle

from entwurf import FARBEN, RNAME, rechnung, schluessel
from excel import Mappe, tag_oder_monat
from abrechnung import fuelle
from einblick import achsentext, grundlinie
from form import de, kennzahlen, marke

MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
SPALTE = {"summe": 2, "mittel": 3, "min": 4, "max": 5, "stand": 6, "alt": 7}
GRAU, HELL = "#5E5E66", "#F2F2F7"
SCHRIFT = {"name": "Arial", "size": 9}
PX, ZEILE = 86, 20


def zf(e):
    return '#,##0.00 "€"' if e == "€" else "#,##0" if e == "km" else "#,##0.00"


def zf_mit(e):
    e = e.replace('"', "")
    return zf(e) if e == "€" else f'{zf(e)} "{e}"' if e else zf(e)


def bericht(sp, E, D):
    m = Mappe()
    schreibe(m, sp, E, D)
    return m.fertig()


def schreibe(m, sp, E, D, seite=""):
    """Alle Blätter eines Berichts in die Mappe. seite: Name der Standardseite im Sammelbericht"""
    ex = E.get("excel")
    blaetter = ex["blaetter"] if ex else [{"name": seite or "Bericht", "quer": False, "bausteine": E["bausteine"]}]
    stand = f"{D['titel']}, Stand {datetime.now(sp.tz):%d.%m.%Y, %H:%M} Uhr"
    s_ = [m.blatt(b["name"], E["name"] if len(blaetter) == 1 else f"{E['name']}: {b['name']}", stand) for b in blaetter]
    x = Daten(m, D, [b for bl in blaetter for b in bl["bausteine"]], stand, seite, not ex or ex["daten"])
    for s, bl in zip(s_, blaetter):
        if bl["quer"]:
            s.set_landscape()
        s.set_column(0, 11, 11.5)
        ordne(m, sp, s, bl["bausteine"], x, D)


class Daten:
    """Blätter „Werte“ und „Kennzahlen“, auf die sich alle Diagramme und Formeln beziehen"""

    def __init__(self, m, D, bausteine, stand, seite, zeigen):
        self.m, self.D = m, D
        self.n = n = [i for i, t in enumerate(D["tage"]) if t]
        self.df = m.f(num_format="dd.mm.yyyy" if D["stufe"] == "tag" else "mmm yyyy", align="left")
        self.zeit = "Tag" if D["stufe"] == "tag" else "Monat"
        self.alle, self.name, self.auf, self.frei_spalte = {}, {}, {}, 10
        for b in bausteine:
            for w in b["werte"]:
                k = schluessel(w)
                self.alle.setdefault(k, D["werte"][k])
                self.name.setdefault(k, w["name"] or D["werte"][k]["name"])
        self.pos = {k: i for i, k in enumerate(self.alle)}
        self.e0, self.e1 = 4, 3 + len(n)
        self.t = self.g = None
        if not self.alle:
            return
        zu = f" {seite}" if seite else ""
        self.t = t = m.blatt(f"Werte{zu}", f"Werte{zu}", stand)
        self.g = g = m.blatt(f"Kennzahlen{zu}", f"Kennzahlen{zu}", stand)
        self.tn, self.gn = t.get_name(), g.get_name()
        a = self.alle
        m.kopf(t, 3, [self.zeit, *[f"{self.name[k]}\n{v['einheit']}" for k, v in a.items()], *[f"{self.name[k]}\nVorjahr" for k in a]])
        t.set_row(3, 44)
        for r, i in enumerate(n, 4):
            t.write_datetime(r, 0, self.datum(i), self.df)
            for c, v in enumerate(a.values(), 1):
                for y, sp in ((v["reihe"][i], c), (v["vorjahr"][i], c + len(a))):
                    if y is not None:
                        t.write(r, sp, y, m.f(num_format=zf(v["einheit"])))
        # Aufsummierte Linien brauchen eigene Spalten
        for k in dict.fromkeys(schluessel(w) for b in bausteine if b["typ"] == "linie" and b["summiert"] for w in b["werte"]):
            c = self.auf[k] = 1 + 2 * len(a) + len(self.auf)
            m.kopf_ab(t, 3, c, [f"{self.name[k]}\naufsummiert"])
            q, su = self.pos[k] + 1, 0
            for r, i in enumerate(n, 4):
                su += a[k]["reihe"][i] or 0
                t.write_formula(r, c, f"=SUM({zelle(4, q, True)}:{zelle(r, q)})", m.f(num_format=zf(a[k]["einheit"])), su)
        t.set_row(3, 44)
        t.freeze_panes(4, 1)
        t.repeat_rows(3)
        t.set_column(0, 0, 14)
        t.set_column(1, 2 * len(a) + len(self.auf), 16)
        if n:
            t.autofilter(3, 0, self.e1, 2 * len(a) + len(self.auf))
        m.kopf(g, 3, ["Wert", "Einheit", "Summe", "Mittelwert je Tag", "Minimum", "Maximum", "Zählerstand", "Vorjahr"])
        for r, (k, v) in enumerate(a.items(), 4):
            g.write(r, 0, self.name[k])
            g.write(r, 1, v["einheit"], m.f(align="right"))
            fo = m.f(num_format=zf(v["einheit"]))
            if v["art"] == "summe" and v["summe"] is not None and n:
                c = self.pos[k] + 1
                g.write_formula(r, 2, f"=SUM('{self.tn}'!{zelle(4, c)}:{zelle(self.e1, c)})", fo, sum(v["reihe"][i] or 0 for i in n))
            for f in ("mittel", "min", "max", "stand", "alt"):
                if v[f] is not None:
                    g.write(r, SPALTE[f], v[f], fo)
        g.set_column(0, 0, 42)
        g.set_column(1, 7, 15)
        if not zeigen:
            t.hide()
            g.hide()

    def datum(self, i):
        return datetime.combine(tag_oder_monat(self.D["keys"][i]), datetime.min.time())

    def kz(self, k, q):
        """Formel auf eine Kennzahl"""
        return f"='{self.gn}'!{zelle(4 + self.pos[k], SPALTE[q])}"

    def reihe(self, c):
        return {"categories": [self.tn, self.e0, 0, self.e1, 0], "values": [self.tn, self.e0, c, self.e1, c]}

    def hilfstabelle(self, titel, l):
        """Kleine Tabelle neben den Kennzahlen, damit ein Diagramm nur die gewählten Werte zeigt. l: [(Name, Formel oder Zahl, Wert, Format)]"""
        c, self.frei_spalte = self.frei_spalte, self.frei_spalte + 3
        self.g.write(3, c, titel or "Diagramm", self.m.f(bold=True))
        self.g.set_column(c, c, 30)
        for r, (n, f, v, fo) in enumerate(l, 4):
            self.g.write(r, c, n)
            self.g.write_formula(r, c + 1, f, self.m.f(num_format=fo), v or 0)
        return {"categories": [self.gn, 4, c, 3 + len(l), c], "values": [self.gn, 4, c + 1, 3 + len(l), c + 1]}


def ordne(m, sp, s, bausteine, x, D):
    """Zwölf Spalten wie auf dem Bildschirm, Diagramme schweben über den Zellen"""
    zeile, spalte, hoch = 3, 0, 0
    for b in bausteine:
        br = b["breite"]
        if b["typ"] == "tabelle":
            br = max(br, 1 + len(b["werte"]) * (2 if b["vergleich"] else 1) if b["inhalt"] == "verlauf" else 5 + b["verlauf_klein"])
        if b["typ"] in ("rechnung", "zaehler", "fotos", "briefkopf", "klima", "analyse"):
            br = 12
        if b["typ"] == "fest":
            br = 12 if b["teil"] != "verbraucher" else max(6, br)
        if spalte and spalte + br > 12:
            zeile, spalte, hoch = zeile + hoch + 1, 0, 0
        r = zeile
        titel = b["titel"] or ("Wer verbraucht was?" if b.get("teil") == "verbraucher" else "")
        if titel:
            s.write(r, spalte, titel, m.f(bold=True, font_size=13))
            s.set_row(r, 22)
            r += 1
        h = {"text": text, "kennzahl": kennzahl, "tabelle": tabelle, "fest": fest, "rechnung": rechnung_, "zaehler": zaehler, "angaben": angaben, "formel": formel, "unterschrift": unterschrift, "fotos": fotos, "briefkopf": briefkopf, "gruss": gruss, "klima": klima, "analyse": analyse}.get(b["typ"], diagramm)(m, sp, s, b, r, spalte, br, x, D)
        hoch = max(hoch, r - zeile + h)
        spalte += br


def text(m, sp, s, b, r, c, br, x, D):
    l = fuelle(b["text"], D["k"]).split("\n")
    for i, t in enumerate(l):
        s.write_string(r + i, c, t, m.f(bold=b["gross"], font_size=16 if b["gross"] else 10))
    return len(l)


def leer(m, s, r, c):
    s.write(r, c, "Kein Wert zugeordnet", m.f(font_color=GRAU))
    return 1


def kennzahl(m, sp, s, b, r, c, br, x, D):
    if not b["werte"]:
        return leer(m, s, r, c)
    je = max(1, min(len(b["werte"]), br // 3))  # so viele nebeneinander
    w = br // je
    hell = dict(bg_color=HELL, indent=1, align="left")
    for i, y in enumerate(b["werte"]):
        k = schluessel(y)
        v, q = x.alle[k], rechnung(b, x.alle[k])
        z, a = r + 4 * (i // je), c + w * (i % je)
        s.merge_range(z, a, z, a + w - 1, y["name"] or v["name"], m.f(font_color=GRAU, **hell))
        f = m.f(num_format=zf_mit(v["einheit"]), bold=True, font_size=14, **hell)
        s.merge_range(z + 1, a, z + 1, a + w - 1, "", f)
        if v[q] is not None:
            s.write_formula(z + 1, a, x.kz(k, q), f, v[q])
        else:
            s.write(z + 1, a, "–", f)
        fu = m.f(font_color=GRAU, font_size=9, num_format=f'"{RNAME[q]}, Vorjahr "+0.0 %;"{RNAME[q]}, Vorjahr "-0.0 %;"{RNAME[q]}, wie im Vorjahr"', **hell)
        s.merge_range(z + 2, a, z + 2, a + w - 1, RNAME[q], fu)
        if b["vergleich"] and v["alt"] and q in ("summe", "mittel"):
            j, p = x.kz(k, q)[1:], x.kz(k, "alt")[1:]
            s.write_formula(z + 2, a, f"={j}/{p}-1", fu, (v[q] or 0) / v["alt"] - 1)
    return 4 * ((len(b["werte"]) - 1) // je + 1) - 1


def zeile(m, s, r, c, l, **f):
    """Eine Zeile aus [(Spalten, Wert, Format)], breite Zellen verbunden"""
    for n, w, fo in l:
        fmt = m.f(**{**f, **fo})
        if n > 1:
            s.merge_range(r, c, r, c + n - 1, "", fmt)
        if isinstance(w, tuple):
            s.write_formula(r, c, w[0], fmt, w[1])
        elif w is not None:
            s.write(r, c, w, fmt)
        c += n


KOPF = dict(bold=True, bg_color="#1C1C1E", font_color="#FFFFFF")


def rechnung_(m, sp, s, b, r, c, br, x, D):
    d, re_, eu = D["teile"][b["id"]], dict(align="right"), dict(align="right", num_format=zf("€"))
    if d["leer"]:
        s.write(r, c, "Noch keine Beträge eingetragen.", m.f(font_color=GRAU))
        return 1
    an = d["anteile"]
    zeile(m, s, r, c, [(4, "Position", {}), (2, "Menge", re_), (2, "Preis", re_), *([(1, "Gesamt", re_), (2, "Verteilung", re_)] if an else [(3, None, {})]), (1, "Betrag", re_)], **KOPF)
    z = r
    for y in d["zeilen"]:
        z += 1
        me, pr = zelle(z, c + 4), zelle(z, c + 6)
        einfach = y["menge"] is not None and y["preis"] is not None and y["gesamt"] is not None
        vz = "-" if einfach and y["gesamt"] < 0 < y["menge"] * y["preis"] else ""
        ges = (f"={vz}ROUND({me}*{pr},2)", y["gesamt"]) if einfach else y["gesamt"]
        teil, _, ganz = y["schluessel"].partition(" von ")
        zeile(m, s, z, c, [(4, y["name"] + (f", {y['zusatz']}" if y["zusatz"] else ""), dict(text_wrap=True)), (2, y["menge"], dict(align="right", num_format=f'#,##0.0## "{y["einheit"]}"')), (2, y["preis"], dict(align="right", num_format=f'#,##0.00## "{y.get("preiseinheit", "€")}"')),
                           *([(1, ges, eu), (2, y["schluessel"], re_), (1, y["betrag"], eu)] if an else [(3, None, {}), (1, ges, eu)])], bottom=4, bottom_color="#DCDCE2")
    b_ = c + 11
    summe = (f"=SUM({zelle(r + 1, b_)}:{zelle(z, b_)})", d["summe"])
    if d["rest"] is not None:
        zeile(m, s, z + 1, c, [(11, "Summe", {}), (1, summe, eu)], bold=True)
        zeile(m, s, z + 2, c, [(11, "abzüglich Vorauszahlungen" + (f" ({d['voraus_text']})" if d["voraus_text"] else ""), {}), (1, -d["voraus"], eu)])
        z += 2
        summe = (f"=ABS({zelle(z - 1, b_)}+{zelle(z, b_)})", d["betrag"])
    zeile(m, s, z + 1, c, [(11, d["ergebnis"], {}), (1, summe, eu)], bold=True, font_size=12, bg_color=HELL, top=1)
    if d["mwst"]:
        z += 1
        s.write(z + 1, c, f"Darin enthalten: {d['mwst_satz']:g} % Mehrwertsteuer, {de(d['mwst'])} €", m.f(font_color=GRAU))
    if d.get("alle"):
        z += 3
        zeile(m, s, z, c, [(4, "Alle Wohnungen", {}), (3, "Mieter", {}), (2, "Anteil", dict(align="right")), (2, "Vorauszahlung", dict(align="right")), (1, "Differenz", dict(align="right"))], **KOPF)
        for y in d["alle"]:
            z += 1
            zeile(m, s, z, c, [(4, y["name"], {}), (3, y["wer"], {}), (2, y["betrag"], eu), (2, y["voraus"], eu), (1, (f"={zelle(z, c + 7)}-{zelle(z, c + 9)}", round(y["betrag"] - y["voraus"], 2)), eu)])
    return z + 2 - r


def zaehler(m, sp, s, b, r, c, br, x, D):
    d, re_ = D["teile"][b["id"]], dict(align="right")
    zeile(m, s, r, c, [(4, "Zähler", {}), (2, f"Stand {d['von']}", re_), (2, f"Stand {d['bis']}", re_), (2, "Verbrauch", re_), (2, "Ermittelt durch", re_)], **KOPF)
    z = r
    for y in d["zeilen"]:
        z += 1
        f = dict(align="right", num_format=f'{"#,##0.000" if y["einheit"] == "m³" else "#,##0" if y["einheit"] == "km" else "#,##0.0"} "{y["einheit"]}"')
        zeile(m, s, z, c, [(4, y["name"] + (f", Nr. {y['nummer']}" if y["nummer"] else ""), {}), (2, y["anfang"], f), (2, y["ende"], f), (2, y["menge"], {**f, "bold": True}), (2, "noch nicht zugeordnet" if y["fehlt"] else y["art"], re_)])
        for t in (y["gas"], y["hinweis"]):
            if t:
                z += 1
                s.write(z, c, t, m.f(font_color=GRAU, font_size=9))
    return z + 1 - r


def briefkopf(m, sp, s, b, r, c, br, x, D):
    d = D["teile"][b["id"]]
    for i, t in enumerate([*d["absender"], *d["kontakt"]]):
        s.write_string(r + i, c + 8, t, m.f(bold=i == 0))
    for i, t in enumerate(d["an"]):
        s.write_string(r + i, c, t, m.f())
    n = r + max(len(d["absender"]) + len(d["kontakt"]), len(d["an"])) + 1
    s.write_string(n, c + 8, d["ort"], m.f())
    s.write_string(n + 1, c, d["betreff"], m.f(bold=True, font_size=13))
    return n + 2 - r


def gruss(m, sp, s, b, r, c, br, x, D):
    d = D["teile"][b["id"]]
    s.write_string(r, c, d["gruss"], m.f())
    s.write_string(r + 4, c, d["name"], m.f(top=1))
    s.write_string(r + 5, c, d["ort"], m.f(font_color=GRAU))
    return 6


def klima(m, sp, s, b, r, c, br, x, D):
    wort, re_ = {"gut": "gut", "achtung": "beobachten", "schlecht": "handeln", "leer": "ohne Werte"}, dict(align="right")
    zeile(m, s, r, c, [(3, "Raum", {}), (2, "Luftfeuchte", re_), (2, "Temperatur", re_), (2, "Lüften je Tag", re_), (2, "Minuten je Tag", re_), (1, "Bewertung", re_)], **KOPF)
    z = r
    f = lambda v, n: (v if v is not None else "–", {**re_, "num_format": n})
    for y in D["teile"][b["id"]]["raeume"]:
        z += 1
        zeile(m, s, z, c, [(3, y["name"], {"bold": True}), (2, *f(y["feuchte"], '0 "%"')), (2, *f(y["temperatur"], '0.0 "°C"')), (2, *f(y["n"], "0.0")), (2, *f(y["min"], "0")), (1, wort[y["urteil"]], re_)])
        z += 1
        s.write_string(z, c, " ".join(y["rat"]), m.f(font_color=GRAU))
    return z + 1 - r


def zahl(t, f):
    """Zahlen aus Auswertungen bleiben in Excel Zahlen, mit Einheit und Vorzeichen im Zellenformat"""
    if not hasattr(t, "zahl"):
        return t, f
    n = t.split(" ")[0]
    st = len(n) - max(n.rfind("."), n.rfind(",")) - 1 if t.einheit in ("€", "%") or "/" in t.einheit or abs(t.zahl) < 1000 and max(n.rfind("."), n.rfind(",")) > 0 else 0
    st = st if max(n.rfind("."), n.rfind(",")) > 0 and not (st == 3 and t.einheit != "m³") else 0
    z = "#,##0" + ("." + "0" * st if st else "") + f' "{t.einheit}"'
    return t.zahl, {**f, "num_format": f"+{z};-{z};{z}" if t[:1] in "+-" else z}


def setze(s, d, r, c, br, einheit, legende, ab=0):
    d.set_title({"none": True})
    d.set_x_axis({"num_font": SCHRIFT, "text_axis": True})
    d.set_y_axis({**({"min": ab} if ab else {}), "name": einheit, "name_font": {**SCHRIFT, "bold": False}, "num_format": "General", "major_gridlines": {"visible": True, "line": {"color": "#DCDCE2"}}, "line": {"none": True}, "num_font": SCHRIFT})
    d.set_legend({"position": "bottom", "font": SCHRIFT} if legende else {"none": True})
    d.show_hidden_data()
    d.set_size({"width": br * PX - 10, "height": 14 * ZEILE - 6})
    s.insert_chart(r, c, d, {"y_offset": 4})


def bruecke(m, s, l, z, c, br):
    """Vom Vorjahr zu heute als schwebende Säulen. Die Hilfswerte stehen in ausgeblendeten Spalten."""
    h, stand = 30, 0
    for i, (n, v, ganz) in enumerate(l):
        unten = 0 if ganz else min(stand, stand + v)
        stand = v if ganz else stand + v
        for k, w in enumerate((T(n), unten, v if ganz else 0, v if not ganz and v > 0 else 0, -v if not ganz and v < 0 else 0)):
            s.write(z + i, h + k, round(w, 2) if k else w)
    s.set_column(h, h + 4, None, None, {"hidden": True})
    d = m.w.add_chart({"type": "column", "subtype": "stacked"})
    for k, n, f in ((1, "", None), (2, "Gesamt", GRAU), (3, "Mehr", "#C0322B"), (4, "Weniger", "#1F8A4C")):
        d.add_series({"name": T(n) or " ", "categories": [s.get_name(), z, h, z + len(l) - 1, h], "values": [s.get_name(), z, h + k, z + len(l) - 1, h + k], "fill": {"color": f} if f else {"none": True}, "gap": 60, **({"data_labels": {"value": True, "num_format": '#,##0.00 "€";;', "font": {**SCHRIFT, "bold": True, "color": "#FFFFFF"}}} if f else {})})
    setze(s, d, z, c, br, "€", False, grundlinie(l))
    if achsentext(l):
        s.write_string(z + 14, c, achsentext(l), m.f(font_color=GRAU, font_size=9))
    return z + 15 + bool(achsentext(l))


def detailblatt(m, sp, name, zeitraum, stand, l):
    """Alle Detailauswertungen eines Bereichs auf einem Blatt"""
    if not l:
        return
    s = m.blatt(f"{name} Details", f"{name} im Detail {zeitraum}", stand)
    s.set_column(0, 11, 12.5)
    s.fit_to_pages(1, 0)
    z = 3
    for i, (titel, d) in enumerate(l):
        s.write(z, 0, titel, m.f(bold=True, font_size=13))
        s.set_row(z, 22)
        z += 2 + analyse(m, sp, s, {"id": i}, z + 1, 0, 12, None, {"teile": {i: d}})


def analyse(m, sp, s, b, r, c, br, x, D):
    d, z = D["teile"][b["id"]], r
    if d["fehlt"]:
        s.write_string(z, c, d["fehlt"], m.f(font_color=GRAU))
        return 1
    for a, w, u in d["karten"]:
        zeile(m, s, z, c, [(4, a, {}), (3, *zahl(w, {"bold": True, "align": "right"})), (5, u, {"font_color": GRAU, "indent": 1})])
        z += 1
    g = d["diagramm"]
    if g:
        n = len(g["reihen"])
        je = 3 if n < 4 else max(1, 9 // n)
        art = "Stunde" if g["keys"][0][0] == "h" else "Wochentag" if g["keys"][0][0] == "w" else "Jahr" if len(g["keys"][0]) == 4 else "Monat"
        name = lambda k: f"{int(k[1:])} Uhr" if k[0] == "h" else marke(k) if k[0] == "w" or len(k) == 4 else MONATE[int(k[5:]) - 1]
        zeile(m, s, z, c, [(3, art, {}), *[(je, f"{t} in {g['einheit']}", {"align": "right"}) for t, _, _ in g["reihen"]]], **KOPF)
        a = z + 1
        for i, k in enumerate(g["keys"]):
            z += 1
            zeile(m, s, z, c, [(3, name(k), {}), *[(je, w[i], {"num_format": "#,##0.00"}) for _, _, w in g["reihen"]]])
        # Versprochen und gemessen stehen nebeneinander, Teile eines Ganzen übereinander
        d_ = m.w.add_chart({"type": "column", **({} if g.get("art") == "gruppe" else {"subtype": "stacked"})})
        for i, (t, f, _) in enumerate(g["reihen"]):
            d_.add_series({"name": T(t), "categories": [s.get_name(), a, c, z, c], "values": [s.get_name(), a, c + 3 + i * je, z, c + 3 + i * je], "fill": {"color": FARBEN[f - 1]}, "gap": 50})
        setze(s, d_, z + 1, c, br, g["einheit"], n > 1)
        z += 15
    if d.get("bruecke"):
        z = bruecke(m, s, d["bruecke"], z, c, br)
    g = d["tabelle"]
    if g:
        n = len(g["kopf"])
        li, teil = g.get("links", 1), g.get("spalten") or [max(1, 12 // n)] * n
        teil = [teil[0] + max(0, 12 - sum(teil)), *teil[1:]]
        zeile(m, s, z, c, [(teil[i], t, {"align": "right"} if i >= li else {}) for i, t in enumerate(g["kopf"])], **KOPF, **({"text_wrap": True} if any("\n" in t for t in g["kopf"]) else {}))
        if any("\n" in t for t in g["kopf"]):
            s.set_row(z, 30)
        for w in g["zeilen"]:
            z += 1
            zeile(m, s, z, c, [(teil[i], *zahl(t, {"align": "right"} if i >= li else {})) for i, t in enumerate(w)])
        z += 1
    for t in d["hinweise"]:
        s.write_string(z, c, t, m.f(font_color=GRAU))
        z += 1
    return max(1, z - r)


def angaben(m, sp, s, b, r, c, br, x, D):
    l = [y for y in D["teile"][b["id"]]["zeilen"] if y["name"] or y["text"]]
    for i, y in enumerate(l, r):
        s.write(i, c, y["name"], m.f(font_color=GRAU))
        s.write_string(i, c + min(3, br - 1), y["text"], m.f(bold=True))
    return max(1, len(l))


def formel(m, sp, s, b, r, c, br, x, D):
    l = D["teile"][b["id"]]["zeilen"]
    for i, y in enumerate(l, r):
        zeile(m, s, i, c, [(max(1, br // 2), y["name"], {}), (max(1, br - br // 2 - (br > 6)), y["wert"] if y["wert"] is not None else "–", dict(bold=True, align="right", num_format=f'{"#,##0" + ("." + "0" * y["stellen"] if y["stellen"] else "")} "{y["einheit"]}"'))], bg_color=HELL)
    return max(1, len(l))


def unterschrift(m, sp, s, b, r, c, br, x, D):
    l = D["teile"][b["id"]]["zeilen"][:4]
    w = max(1, br // len(l))
    for i, t in enumerate(l):
        for k in range(w - (w > 1)):
            s.write(r + 3, c + i * w + k, t if k == 0 else "", m.f(top=1, font_color=GRAU, font_size=9))
    return 4


def fotos(m, sp, s, b, r, c, br, x, D):
    l = D["teile"][b["id"]]["zeilen"]
    for i, y in enumerate(l, r):
        zeile(m, s, i, c, [(4, y["name"], {}), (2, y["stand"], dict(num_format=f'#,##0.000 "{y["einheit"]}"')), (3, y["zeit"], {}), (3, "Foto im PDF und in Home Assistant", dict(font_color=GRAU))])
    if not l:
        s.write(r, c, "Zu diesem Zeitraum gibt es keine Zählerfotos.", m.f(font_color=GRAU))
    return max(1, len(l))


def bedingt(m, s, art, r0, c, r1, farbe):
    if art == "balken":
        farbe = "#" + "".join(f"{int(int(farbe[i:i + 2], 16) * 0.45 + 255 * 0.55):02X}" for i in (1, 3, 5))  # hell, damit die Zahl lesbar bleibt
        s.conditional_format(r0, c, r1, c, {"type": "data_bar", "bar_color": farbe, "bar_solid": True, "data_bar_2010": True})
    elif art == "farben":
        s.conditional_format(r0, c, r1, c, {"type": "3_color_scale", "min_color": "#CDEBD6", "mid_color": "#FFFFFF", "max_color": "#F9C9BF"})
    elif art == "pfeile":
        s.conditional_format(r0, c, r1, c, {"type": "icon_set", "icon_style": "3_arrows", "reverse_icons": False})


def tabelle(m, sp, s, b, r, c, br, x, D):
    if not b["werte"]:
        return leer(m, s, r, c)
    W = [(schluessel(w), w["name"] or x.alle[schluessel(w)]["name"], FARBEN[w["farbe"] - 1]) for w in b["werte"]]
    if b["inhalt"] == "summen":
        klein = b["verlauf_klein"] and x.n
        m.kopf_ab(s, r, c, ["Wert", "", "Zeitraum", "Vorjahr", "Änderung", *(["Verlauf"] if klein else [])])
        for i, (k, na, farbe) in enumerate(W, r + 1):
            v = x.alle[k]
            q = rechnung(b, v)
            f = m.f(num_format=zf_mit(v["einheit"]), align="right")
            s.merge_range(i, c, i, c + 1, na, m.f())
            if v[q] is not None:
                s.write_formula(i, c + 2, x.kz(k, q), f, v[q])
            else:
                s.write(i, c + 2, "–", f)
            gut = v["alt"] and q in ("summe", "mittel") and v[q] is not None
            s.write_formula(i, c + 3, x.kz(k, "alt"), f, v["alt"]) if gut else s.write(i, c + 3, "–", f)
            pf = m.f(num_format="+0.0 %;-0.0 %;0.0 %", align="right")
            s.write_formula(i, c + 4, f"={zelle(i, c + 2)}/{zelle(i, c + 3)}-1", pf, v[q] / v["alt"] - 1) if gut else s.write(i, c + 4, "–", pf)
            if klein:
                a = xl_col_to_name(x.pos[k] + 1)
                s.add_sparkline(i, c + 5, {"range": f"'{x.tn}'!{a}{x.e0 + 1}:{a}{x.e1 + 1}", "type": "column", "series_color": farbe})
        bedingt(m, s, b["bedingt"], r + 1, c + 2, r + len(W), W[0][2])
        return len(W) + 1
    sp_ = [(k, na, f, 0) for k, na, f in W] + ([(k, f"{na} Vorjahr", "#9A9AA2", len(x.alle)) for k, na, _ in W] if b["vergleich"] else [])
    if b["vergleich"]:  # Vorjahr direkt neben den Wert
        sp_ = [y for i in range(len(W)) for y in (sp_[i], sp_[i + len(W)])]
    m.kopf_ab(s, r, c, [x.zeit, *[f"{na}\n{x.alle[k]['einheit']}" for k, na, *_ in sp_]])
    s.set_row(r, 44)
    r0, r1 = r + 1, r + len(x.n)
    for z, i in enumerate(x.n, r0):
        s.write_datetime(z, c, x.datum(i), x.df)
        for a, (k, _, _, zu) in enumerate(sp_, c + 1):
            v = x.alle[k]["vorjahr" if zu else "reihe"][i]
            if v is not None:
                s.write_formula(z, a, f"='{x.tn}'!{zelle(4 + z - r0, x.pos[k] + 1 + zu)}", m.f(num_format=zf(x.alle[k]["einheit"]), **({"font_color": GRAU} if zu else {})), v)
    if not x.n:
        return 1
    for a, (k, _, f, zu) in enumerate(sp_, c + 1):
        if not zu:
            bedingt(m, s, b["bedingt"], r0, a, r1, f)
    if b["filter"]:
        try:
            s.autofilter(r, c, r1, c + len(sp_))  # Excel erlaubt einen Filter je Blatt
        except Exception:  # noqa: BLE001
            pass
    if b["summenzeile"]:
        fu = dict(bold=True, bg_color=HELL, top=1)
        s.write(r1 + 1, c, "Gesamt", m.f(**fu))
        for a, (k, _, _, zu) in enumerate(sp_, c + 1):
            v = x.alle[k]
            l = [y for y in (v["vorjahr" if zu else "reihe"][i] for i in x.n) if y is not None]
            fn = "SUM" if v["art"] == "summe" else "AVERAGE"
            if l:
                s.write_formula(r1 + 1, a, f"={fn}({zelle(r0, a)}:{zelle(r1, a)})", m.f(num_format=zf(v["einheit"]), **fu), sum(l) / (1 if v["art"] == "summe" else len(l)))
            else:
                s.write(r1 + 1, a, "", m.f(**fu))
    return len(x.n) + 1 + b["summenzeile"]


def fest(m, sp, s, b, r, c, br, x, D):
    A = D["_A"]
    if b["teil"] == "kennzahlen":
        for i, (a, w, z) in enumerate(kennzahlen("alle" if b["seite"] == "uebersicht" else b["seite"], A)):
            for j, (t, f) in enumerate(((a, dict(font_color=GRAU)), (w, dict(bold=True, font_size=14)), (z, dict(font_color=GRAU, font_size=9)))):
                s.merge_range(r + j, i * 3, r + j, i * 3 + 2, t, m.f(bg_color=HELL, indent=1, **f))
        return 3
    if b["teil"] == "abrechnung":
        info = [("Kennzeichen", sp.text("kennzeichen")), ("Ladepunkt", ", ".join(t for t in (sp.text("ladepunkt_strasse"), sp.text("ladepunkt_ort")) if t)), ("Erstattungspreis je kWh", sp.P(datetime.fromisoformat(A["ende"]).date())["p_ap"]), ("Betrag", A["summe"].get("erst_eur") or 0), ("Hinweis", sp.text("bestaetigung"))]
        for i, (a, v) in enumerate(info, r):
            s.write(i, c, a, m.f(bold=True))
            s.write(i, c + 2, v, m.f(num_format='0.0000 "€"' if a.startswith("Erst") else zf("€"), align="left"))
        return len(info)
    l = D["verbraucher"]["geraete"][:30]
    if not l:
        return leer(m, s, r, c)
    s.merge_range(r, c, r, c + 3, "Gerät", m.f(bold=True, bg_color="#1C1C1E", font_color="#FFFFFF"))
    s.merge_range(r, c + 4, r, c + 5, "Verbrauch in kWh", m.f(bold=True, bg_color="#1C1C1E", font_color="#FFFFFF", align="right"))
    for i, g in enumerate(l, r + 1):
        s.merge_range(i, c, i, c + 3, g["name"], m.f())
        s.merge_range(i, c + 4, i, c + 5, g["kwh"], m.f(num_format="#,##0.0"))
    bedingt(m, s, "balken", r + 1, c + 4, r + len(l), FARBEN[0])
    return len(l) + 1


def diagramm(m, sp, s, b, r, c, br, x, D):
    if not b["werte"] or not x.n:
        return leer(m, s, r, c)
    W = [(schluessel(w), w["name"] or x.alle[schluessel(w)]["name"], FARBEN[w["farbe"] - 1], w["linie"]) for w in b["werte"]]
    art, zh = b["typ"], {1: 9, 2: 15, 3: 22}[b["hoehe"]]
    ort = {"unten": "bottom", "rechts": "right", "oben": "top"}.get(b["legende"])
    e = x.alle[W[0][0]]["einheit"]
    if art in ("saeulen", "linie") and all(v is None for k, *_ in W for v in x.alle[k]["reihe"]):
        s.write(r, c, "Keine Werte im Zeitraum", m.f(font_color=GRAU))
        return 1
    if art in ("kreis", "rang"):
        d = m.w.add_chart({"type": "bar"} if art == "rang" else {"type": "pie" if b["voll"] else "doughnut"})
        l = sorted(W, key=lambda w: x.alle[w[0]][rechnung(b, x.alle[w[0]])] or 0, reverse=art == "kreis")
        hilf = [(na, x.kz(k, rechnung(b, x.alle[k])), x.alle[k][rechnung(b, x.alle[k])], zf_mit(x.alle[k]["einheit"])) for k, na, *_ in l]
        werte = {"value": True, "font": SCHRIFT} if art == "rang" else {"percentage": True, "value": b["beschriftung"], "separator": "\n", "font": SCHRIFT}
        d.add_series({"name": T(b["titel"] or "Werte"), **x.hilfstabelle(b["titel"], hilf), "points": [{"fill": {"color": w[2]}} for w in l], "gap": 40, "data_labels": werte})
        d.set_legend({"none": True} if art == "rang" or not ort else {"position": "right" if b["legende"] == "unten" and br > 4 else ort, "font": SCHRIFT})
        if art == "rang":
            d.set_x_axis({"visible": False, "major_gridlines": {"visible": False}})
            d.set_y_axis({"num_font": SCHRIFT, "line": {"none": True}, "major_gridlines": {"visible": False}})
    else:
        flaeche = art == "linie" and b["gefuellt"] and len(W) == 1
        stapel = art == "saeulen" and (b["gestapelt"] or b["prozent"]) and len([w for w in W if not w[3]]) > 1
        haupt = {"type": "area"} if flaeche else {"type": "line"} if art == "linie" else {"type": "column", **({"subtype": "percent_stacked" if b["prozent"] else "stacked"} if stapel else {})}
        d, l = m.w.add_chart(haupt), None  # l: Linien über den Säulen
        def linie():
            nonlocal l
            if art == "linie" and not flaeche:
                return d
            l = l or m.w.add_chart({"type": "line"})
            return l
        for k, na, f, alslinie in W:
            alslinie = alslinie and art == "saeulen" and len(W) > 1
            strich = art == "linie" and not flaeche or alslinie
            ziel = linie() if alslinie else d
            stil = {"line": {"color": f, "width": 2.25}, "smooth": b["glatt"], "marker": {"type": "circle", "size": 5, "fill": {"color": f}, "border": {"color": f}} if b["punkte"] else {"type": "none"}} if strich else {"fill": {"color": f, "transparency": 65 if flaeche else 0}, "gap": 50}
            if b["trend"] and not stapel and x.alle[k]["reihe"]:
                stil["trendline"] = {"type": "linear", "name": T(f"Trend {na}"), "line": {"color": GRAU, "width": 1.25, "dash_type": "round_dot"}}
            if b["beschriftung"]:
                stil["data_labels"] = {"value": True, "num_format": "#,##0", "font": {"name": "Arial", "size": 8}, **({"position": "above"} if strich else {})}
            ziel.add_series({"name": T(na), **x.reihe(x.auf[k] if art == "linie" and b["summiert"] else x.pos[k] + 1), **stil})
        if b["vergleich"] and not b["prozent"] and not (art == "linie" and b["summiert"]):
            da = [w for w in W if any(x.alle[w[0]]["vorjahr"][i] is not None for i in x.n)]
            if stapel and da:  # gestapelt: Summe des Vorjahrs als eine Linie
                g = [None if any(x.alle[w[0]]["vorjahr"][i] is None for w in W) else sum(x.alle[w[0]]["vorjahr"][i] for w in W) for i in x.n]
                if any(v is not None for v in g):
                    c0 = 40 + x.frei_spalte
                    x.frei_spalte += 3
                    x.g.write(3, c0, f"{b['titel'] or 'Diagramm'} Vorjahr", m.f(bold=True))
                    for i, v in enumerate(g, 4):
                        if v is not None:
                            x.g.write_formula(i, c0, "=" + "+".join(f"'{x.tn}'!{zelle(i, x.pos[w[0]] + 1 + len(x.alle))}" for w in W), m.f(num_format=zf(e)), v)
                    linie().add_series({"name": T("Vorjahr"), "categories": [x.tn, x.e0, 0, x.e1, 0], "values": [x.gn, 4, c0, 3 + len(g), c0], "line": {"color": "#1C1C1E", "width": 1.5, "dash_type": "dash"}, "marker": {"type": "none"}})
            elif not stapel:
                for k, na, f, _ in da:
                    linie().add_series({"name": T(f"{na} Vorjahr" if len(W) > 1 else "Vorjahr"), **x.reihe(x.pos[k] + 1 + len(x.alle)), "line": {"color": f if len(W) > 1 else "#1C1C1E", "width": 1.5, "dash_type": "dash"}, "marker": {"type": "none"}})
        if l:
            d.combine(l)
        null = (art == "saeulen" or b["gefuellt"]) and all((v or 0) >= 0 for k, *_ in W for v in x.alle[k]["reihe"])
        d.set_x_axis({"num_format": ("dd.mm." if JETZT.get() == "de" else "dd/mm") if D["stufe"] == "tag" else "mmm yy", "text_axis": True, "num_font": SCHRIFT, "label_position": "low"})
        d.set_y_axis({**({"min": 0} if null else {}), "name": T("Anteil") if stapel and b["prozent"] else e, "name_font": {**SCHRIFT, "bold": False}, "num_format": "0%" if stapel and b["prozent"] else "General", "major_gridlines": {"visible": True, "line": {"color": "#DCDCE2"}}, "line": {"none": True}, "num_font": SCHRIFT})
        d.set_legend({"position": ort, "font": SCHRIFT} if ort and (len(W) > 1 or b["vergleich"] or b["trend"]) else {"none": True})
    d.set_title({"none": True})
    d.show_hidden_data()
    d.set_size({"width": br * PX - 10, "height": zh * ZEILE - 6})
    s.insert_chart(r, c, d)
    return zh
