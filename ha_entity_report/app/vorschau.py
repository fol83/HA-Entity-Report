"""Vorschau fertiger Berichte: PDF-Seiten als Bild, Excel-Blätter als einfache Tabelle."""
import functools
import io
import re
import threading
import zipfile
from datetime import datetime, timedelta
from xml.etree import ElementTree as ET

import pypdfium2 as pdfium

SPERRE = threading.Lock()  # PDFium verträgt immer nur einen Aufruf zur gleichen Zeit
N = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
ZEILEN, SPALTEN = 60, 14


def seiten(pfad):
    with SPERRE:
        d = pdfium.PdfDocument(pfad)
        try:
            return len(d)
        finally:
            d.close()


@functools.lru_cache(maxsize=80)
def bild(pfad, stand, nummer, breite):
    """Eine Seite als JPEG. stand gehört zum Schlüssel, damit eine neu erstellte Datei neu gezeichnet wird"""
    with SPERRE:
        d = pdfium.PdfDocument(pfad)
        try:
            if not 0 <= nummer < len(d):
                return None
            s = d[nummer]
            b = s.render(scale=breite / s.get_width()).to_pil().convert("RGB")
        finally:
            d.close()
    aus = io.BytesIO()
    b.save(aus, "JPEG", quality=86)
    return aus.getvalue()


def _xml(z, name):
    return ET.fromstring(z.read(name))


def _formate(z):
    """Zahlenformat je Zellstil, dazu ob er fett ist"""
    if "xl/styles.xml" not in z.namelist():
        return []
    s = _xml(z, "xl/styles.xml")
    eigen = {int(x.get("numFmtId")): x.get("formatCode") for x in s.findall(".//m:numFmt", N)}
    fett = [f.find("m:b", N) is not None for f in s.findall("m:fonts/m:font", N)]
    fest = {9: "0%", 10: "0.00%", 14: "dd.mm.yyyy", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00"}
    return [(eigen.get(i := int(x.get("numFmtId") or 0)) or fest.get(i, ""), fett[int(x.get("fontId") or 0)] if fett else False) for x in s.findall("m:cellXfs/m:xf", N)]


def _zahl(w, f, komma):
    try:
        x = float(w)
    except ValueError:
        return w
    ohne = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", f)
    if re.search(r"[dmy]", ohne, re.I) and "0" not in ohne:
        t = datetime(1899, 12, 30) + timedelta(days=x)
        if not re.search(r"d", ohne, re.I):
            return f"{t:%m.%Y}"
        return f"{t:%d.%m.%Y %H:%M}" if "h" in ohne.lower() else f"{t:%d.%m.%Y}"
    art = f.split(";")[0]
    st = len(m[1]) if (m := re.search(r"\.([0#]+)", art)) else 0 if re.search("0", art) else 2 if x % 1 else 0
    t = f"{x * 100 if '%' in ohne else x:,.{st}f}"
    if komma == ",":
        t = t.translate(str.maketrans(",.", ".,"))
    ende = re.search(r'0((?:"[^"]*"|\\.|[€%\s])+)$', art)
    return t + (re.sub(r'["\\]', "", ende[1]) if ende else "")


def _spalte(ref):
    n = 0
    for c in re.match(r"[A-Z]+", ref)[0]:
        n = n * 26 + ord(c) - 64
    return n - 1


def blaetter(pfad, komma=","):
    """[{name, zeilen: [[{t, r, f}]], mehr, bilder}]: r rechtsbündig, f fett"""
    aus = []
    with zipfile.ZipFile(pfad) as z:
        if sum(i.file_size for i in z.infolist()) > 60_000_000:
            raise ValueError("zu groß")
        texte = ["".join(t.text or "" for t in s.iter(f"{{{N['m']}}}t")) for s in _xml(z, "xl/sharedStrings.xml").findall("m:si", N)] if "xl/sharedStrings.xml" in z.namelist() else []
        formate = _formate(z)
        ziel = {r.get("Id"): r.get("Target") for r in _xml(z, "xl/_rels/workbook.xml.rels")}
        for b in _xml(z, "xl/workbook.xml").findall("m:sheets/m:sheet", N):
            if b.get("state") in ("hidden", "veryHidden"):
                continue
            s = _xml(z, "xl/" + ziel[b.get(REL)].removeprefix("/xl/"))
            zeilen, mehr = [], 0
            for r in s.findall("m:sheetData/m:row", N):
                felder = {}
                for c in r.findall("m:c", N):
                    v, i = c.find("m:v", N), _spalte(c.get("r"))
                    w = v.text if v is not None else "".join(t.text or "" for t in c.iter(f"{{{N['m']}}}t"))
                    if not w or i >= SPALTEN:
                        continue
                    f, fett = formate[int(c.get("s") or 0)] if formate else ("", False)
                    zahl = c.get("t") in (None, "n")
                    felder[i] = {"t": texte[int(w)] if c.get("t") == "s" else _zahl(w, f, komma) if zahl else w, "r": zahl, "f": fett}
                if not felder:
                    continue
                if len(zeilen) >= ZEILEN:
                    mehr += 1
                    continue
                zeilen.append([felder.get(i) for i in range(max(felder) + 1)])
            voll = [i for i in range(SPALTEN) if any(len(z) > i and z[i] for z in zeilen)]  # leere Spalten aus dem Layout weglassen
            zeilen = [[z[i] if i < len(z) else None for i in voll] for z in zeilen]
            aus.append({"name": b.get("name"), "zeilen": zeilen, "mehr": mehr, "bilder": s.find("m:drawing", N) is not None})
    return aus
