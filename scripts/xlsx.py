#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Het minimum aan xlsx dat de inleesscripts nodig hebben.

Een xlsx is een zip met XML, dus zipfile en ElementTree volstaan. Dat scheelt
een installatiestap bij elke nieuwe versie van een bronbestand.

Gebruikt door scripts/lees-longlist.py en scripts/lees-navigatiemodel.py.
"""

import zipfile
from xml.etree import ElementTree as ET

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


class Werkboek:
    """Bladen bij naam, rijen als {kolomletter: tekst}; lege cellen vallen weg."""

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
