#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Leest de longlist met instrumenten uit de xlsx en schrijft hem als JSON.

  python3 scripts/lees-longlist.py              lezen en schrijven
  python3 scripts/lees-longlist.py --controleer alleen nakijken

Zonder afhankelijkheden: een xlsx is een zip met XML, en meer dan zipfile en
ElementTree is er niet nodig. Dat scheelt een installatiestap bij elke nieuwe
versie van de lijst.

Het tabblad Overzicht bevat de aantallen per categorie en per thema. Dat is de
controlesom: tellen de rijen die wij eruit halen niet op tot diezelfde
aantallen, dan klopt er iets niet en stopt het script.
"""

import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

HIER = os.path.dirname(os.path.abspath(__file__))
WORTEL = os.path.dirname(HIER)
BRON = os.path.join(WORTEL, "data", "Longlist_instrumenten_CONCEPT_v0.1.xlsx")
DOEL = os.path.join(WORTEL, "data", "longlist_instrumenten.json")

# Kolomkop in de xlsx -> veldnaam in de JSON.
VELDEN = {
    "Nr": "nr",
    "Categorie": "categorie",
    "Subcategorie": "subcategorie",
    "Instrument": "naam",
    "Omschrijving": "omschrijving",
    "Uitvoerder / bron": "uitvoerder",
    "Bestuurslaag": "bestuurslaag",
    "Thema projectplan": "thema",
    "Zekerheid": "zekerheid",
    "Status": "status",
    "Bronlink": "bronlink",
    "Opmerking": "opmerking",
}

# De drie eigenaartypen staan als kruisjes in aparte kolommen.
EIGENAAR = {
    "Gemeente": "gemeente",
    "Met subsidierelatie": "met_subsidierelatie",
    "Zonder subsidierelatie": "zonder_subsidierelatie",
}

EIGENAAR_TERUG = {v: k for k, v in EIGENAAR.items()}

VERPLICHT = ["naam", "omschrijving", "categorie", "subcategorie",
             "bestuurslaag", "thema", "zekerheid"]


class Werkboek:
    """Het minimum aan xlsx dat we nodig hebben."""

    def __init__(self, pad):
        self.z = zipfile.ZipFile(pad)
        self.gedeeld = []
        if "xl/sharedStrings.xml" in self.z.namelist():
            wortel = ET.fromstring(self.z.read("xl/sharedStrings.xml"))
            for si in wortel.iter(NS + "si"):
                self.gedeeld.append("".join(t.text or "" for t in si.iter(NS + "t")))
        rels = {r.get("Id"): r.get("Target")
                for r in ET.fromstring(self.z.read("xl/_rels/workbook.xml.rels"))}
        self.bladen = {}
        for s in ET.fromstring(self.z.read("xl/workbook.xml")).iter(NS + "sheet"):
            rid = [v for k, v in s.attrib.items() if k.endswith("}id")][0]
            self.bladen[s.get("name")] = "xl/" + rels[rid].lstrip("/").replace("xl/", "", 1)

    def rijen(self, blad):
        wortel = ET.fromstring(self.z.read(self.bladen[blad]))
        for r in wortel.iter(NS + "row"):
            rij = {}
            for c in r.iter(NS + "c"):
                kolom = "".join(ch for ch in c.get("r", "") if ch.isalpha())
                v = c.find(NS + "v")
                inline = c.find(NS + "is")
                if c.get("t") == "s" and v is not None:
                    waarde = self.gedeeld[int(v.text)]
                elif inline is not None:
                    waarde = "".join(t.text or "" for t in inline.iter(NS + "t"))
                elif v is not None:
                    waarde = v.text
                else:
                    continue
                waarde = (waarde or "").strip()
                if waarde:
                    rij[kolom] = waarde
            yield rij


def lees_leeswijzer(wb):
    """De leeswijzer gaat mee de site in; hij zegt wat deze lijst wel en niet is."""
    regels = []
    for rij in wb.rijen("Leeswijzer"):
        tekst = " ".join(rij[k] for k in sorted(rij))
        if tekst.strip():
            regels.append(tekst.strip())
    return regels


def lees_overzicht(wb):
    """De aantallen uit het tabblad Overzicht, per sectie.

    Elke sectie begint met een rij waarvan de tweede cel "Aantal" is; de naam
    van de sectie staat in de eerste cel. De rij "Totaal" slaan we over.
    """
    secties, waar = {}, None
    for rij in wb.rijen("Overzicht"):
        waarden = [rij[k] for k in sorted(rij)]
        if len(waarden) >= 2 and waarden[1] == "Aantal":
            waar = secties.setdefault(waarden[0].split(" (")[0], {})
            continue
        if waar is None or len(waarden) < 2 or waarden[0] == "Totaal":
            continue
        try:
            waar[waarden[0]] = int(float(waarden[1]))
        except ValueError:
            pass
    return secties


def lees_instrumenten(wb):
    rijen = list(wb.rijen("Instrumenten"))
    kop = rijen[0]
    kolom_van = {}
    for letter, titel in kop.items():
        if titel in VELDEN:
            kolom_van[VELDEN[titel]] = letter
        elif titel in EIGENAAR:
            kolom_van["eig_" + EIGENAAR[titel]] = letter

    ontbreekt = [v for v in VERPLICHT if v not in kolom_van]
    if ontbreekt:
        sys.exit("FOUT: kolommen ontbreken in de xlsx: %s" % ", ".join(ontbreekt))

    uit = []
    for n, rij in enumerate(rijen[1:], start=1):
        rec = {}
        for veld, letter in kolom_van.items():
            waarde = rij.get(letter)
            if waarde:
                rec[veld] = waarde
        if not rec.get("naam"):
            continue
        # De kruisjes worden booleans; welke drie eigenaartypen gelden.
        eigenaren = [sleutel for naam, sleutel in EIGENAAR.items()
                     if rec.pop("eig_" + sleutel, None)]
        rec["eigenaartypen"] = eigenaren
        # Een eigen, stabiele code: de site linkt erop.
        rec["code"] = "L-%04d" % int(re.sub(r"\D", "", rec.get("nr") or str(n)) or n)
        rec.pop("nr", None)
        uit.append(rec)
    return uit


def controleer(instrumenten, secties):
    """Elke sectie van het Overzicht moet kloppen met wat wij eruit halen."""
    # Sectienaam in het Overzicht -> hoe wij die waarde uit een instrument halen.
    AFLEIDING = {
        "Categorie": lambda i: [i.get("categorie")],
        "Thema projectplan": lambda i: [i.get("thema")],
        "Bestuurslaag": lambda i: [i.get("bestuurslaag")],
        "Zekerheid": lambda i: [i.get("zekerheid")],
        "Eigenaartype": lambda i: [EIGENAAR_TERUG[e] for e in i.get("eigenaartypen", [])],
    }

    fouten = []
    for naam, verwacht in secties.items():
        pak = AFLEIDING.get(naam)
        if pak is None:
            fouten.append("onbekende sectie %r in het Overzicht" % naam)
            continue
        geteld = {}
        for i in instrumenten:
            for w in pak(i):
                if w:
                    geteld[w] = geteld.get(w, 0) + 1
        for sleutel, aantal in verwacht.items():
            if geteld.get(sleutel, 0) != aantal:
                fouten.append("%s %r: Overzicht zegt %d, wij tellen %d"
                              % (naam, sleutel, aantal, geteld.get(sleutel, 0)))
        for sleutel in geteld:
            if sleutel not in verwacht:
                fouten.append("%s %r staat niet in het Overzicht" % (naam, sleutel))

    for i in instrumenten:
        leeg = [v for v in VERPLICHT if not i.get(v)]
        if leeg:
            fouten.append("%s %r mist %s" % (i["code"], i.get("naam", "?"), ", ".join(leeg)))
    codes = [i["code"] for i in instrumenten]
    if len(set(codes)) != len(codes):
        fouten.append("dubbele codes in de lijst")
    return fouten


def main():
    if not os.path.exists(BRON):
        sys.exit("FOUT: %s niet gevonden" % BRON)
    wb = Werkboek(BRON)

    instrumenten = lees_instrumenten(wb)
    secties = lees_overzicht(wb)
    leeswijzer = lees_leeswijzer(wb)

    print("bron        : %s" % os.path.basename(BRON))
    print("instrumenten: %d" % len(instrumenten))
    print("categorieën : %d" % len({i["categorie"] for i in instrumenten}))
    print("thema's     : %d" % len({i["thema"] for i in instrumenten}))
    print("bestuurslaag: %d" % len({i["bestuurslaag"] for i in instrumenten}))

    fouten = controleer(instrumenten, secties)
    print("controlesom : %s"
          % ", ".join("%s (%d)" % (n, len(v)) for n, v in secties.items()))
    if fouten:
        print("AFWIJKINGEN: %d" % len(fouten))
        for f in fouten[:25]:
            print("   " + f)
        return 1
    print("              alle secties kloppen met het Overzicht-tabblad")

    zonder_bron = sum(1 for i in instrumenten if not i.get("bronlink"))
    zonder_uitvoerder = sum(1 for i in instrumenten if not i.get("uitvoerder"))
    print("zonder bronlink   : %d van %d" % (zonder_bron, len(instrumenten)))
    print("zonder uitvoerder : %d van %d" % (zonder_uitvoerder, len(instrumenten)))

    if "--controleer" in sys.argv:
        return 0

    bundel = {
        "_meta": {
            "bron": os.path.basename(BRON),
            "status": "CONCEPT – niet geverifieerd, elk instrument heeft de status "
                      "'Te verifiëren'",
            "aantal": len(instrumenten),
            "zonder_bronlink": zonder_bron,
            "leeswijzer": leeswijzer,
        },
        "instrumenten": instrumenten,
    }
    with open(DOEL, "w", encoding="utf-8") as fh:
        json.dump(bundel, fh, ensure_ascii=False, separators=(",", ":"))
    print("geschreven  : %s (%.1f kB)"
          % (os.path.basename(DOEL), os.path.getsize(DOEL) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
