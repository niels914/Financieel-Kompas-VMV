#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Leest de rollenpublicatie uit de docx en schrijft hem als JSON.

  python3 scripts/lees-rollen.py              lezen en schrijven
  python3 scripts/lees-rollen.py --controleer alleen nakijken

Bron: 'Rollen in de verduurzaming van maatschappelijk vastgoed', VMV /
TwynstraGudde, 31 oktober 2026, versie 1. Dit is de rolindeling die binnen het
hele VMV-programma wordt gehanteerd; de site gebruikt deze en alleen deze.

Een docx is een zip met XML, dus zipfile en ElementTree volstaan. De tekst
draagt geen stijlen die we kunnen vertrouwen, maar de opbouw is volkomen
regelmatig: een rol begint met zijn naam en bevat daarna vier vaste kopjes.
Daar sturen we op.

Twee structuren komen eruit:

1. De 15 rollen, elk met inleiding, doel, verantwoordelijkheden, de opgave
   verduurzaming en voorbeelden van functies.
2. De cyclus van 7 stappen, met per stap welke rollen op de voorgrond staan.
"""

import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

HIER = os.path.dirname(os.path.abspath(__file__))
WORTEL = os.path.dirname(HIER)
BRON = os.path.join(WORTEL, "data", "Rollen_verduurzaming_vastgoed_v1.docx")
DOEL = os.path.join(WORTEL, "data", "rollen.json")

# De 15 rollen, in de volgorde van de publicatie. Dit is tegelijk de controle:
# vindt het script er meer of minder, dan is de bron veranderd.
ROLLEN = [
    "Koers bepalen", "Portefeuille managen", "Accounts managen",
    "Organisatie sturen en verbinden", "Technische levenscyclus beheren",
    "Vastgoedinformatie managen", "Opgave programmeren en verbinden",
    "Verduurzaming aanjagen", "Financieel adviseren", "Juridisch adviseren",
    "Makelen", "Locaties managen", "Energie managen",
    "Inkoop en contracten managen", "Bedrijfsvoering ondersteunen",
]

# De vier vaste kopjes binnen een rol -> veldnaam.
KOPJES = {
    "Doel van de rol": "doel",
    "Verantwoordelijkheden": "verantwoordelijkheden",
    "Opgave verduurzaming": "opgave",
    "Voorbeelden van functies": "functies",
}
LIJSTVELDEN = {"verantwoordelijkheden", "functies"}

# De kop boven een stap -> de naam zoals de inleiding van de publicatie hem
# schrijft ("...Opgave, Inventarisatie, Aanpak, Business case,
# Uitvoeringsstrategie, Realisatie en Monitoring").
STAPNAAM = {
    "De opgave": "Opgave",
    "Uitvoering strategie": "Uitvoeringsstrategie",
}

# Stap 1 tot en met 4 vormen de boog 'Strategie', 5 tot en met 7 'Uitvoering'.
# Zo staat het in de cyclusfiguur van de publicatie.
BOOG = {1: "Strategie", 2: "Strategie", 3: "Strategie", 4: "Strategie",
        5: "Uitvoering", 6: "Uitvoering", 7: "Uitvoering"}

# De waardeketen uit de figuur in de publicatie: vijf rollen staan in de keten
# van koers naar maatschappelijke waardecreatie, de tien andere ondersteunen
# die keten. Dit staat in de figuur en niet in de lopende tekst, dus het wordt
# hier vastgelegd in plaats van gelezen.
KETEN = {
    "Koers bepalen": "koers",
    "Portefeuille managen": "eigendom",
    "Accounts managen": "eigendom",
    "Technische levenscyclus beheren": "eigendom",
    "Locaties managen": "gebruik",
}

KOP_STAPPEN = "Verduurzamen in zeven stappen met de rollen"
KOP_ROLLEN = "De rollen"


def slug(tekst):
    s = tekst.lower()
    for a, b in (("á", "a"), ("é", "e"), ("ë", "e"), ("í", "i"), ("ó", "o"),
                 ("ö", "o"), ("ú", "u"), ("ü", "u"), ("ï", "i")):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


# Redactionele aanwijzingen voor de opmaker, geen inhoud voor de lezer.
AANWIJZING = re.compile(r"\s*\[(afbeelding|figuur|plaatje)[^\]]*\]")


def alinea(p):
    tekst = "".join(t.text or "" for t in p.iter(W + "t"))
    tekst = AANWIJZING.sub("", tekst)
    return re.sub(r"\s+", " ", tekst).strip()


def lees_alineas(pad):
    z = zipfile.ZipFile(pad)
    body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
    uit = []
    for el in body:
        if el.tag != W + "p":
            continue
        tekst = alinea(el)
        if tekst:
            uit.append(tekst)
    return uit


def lees_stappen(regels):
    """Alles tussen de kop 'Verduurzamen in zeven stappen' en 'De rollen'.

    Elke stap is herkenbaar aan de regel 'Rollen' of 'Rollen:' eronder; de
    regel daarboven is de kop van de stap. Daarna volgen eerst de rolnamen en
    daarna de toelichting.
    """
    begin = regels.index(KOP_STAPPEN) + 1
    eind = len(regels) - 1 - regels[::-1].index(KOP_ROLLEN)
    blok = regels[begin:eind]

    merk = [i for i, r in enumerate(blok) if r.rstrip(":") == "Rollen"]
    stappen = []
    for n, i in enumerate(merk, start=1):
        kop = blok[i - 1]
        slot = merk[n] - 1 if n < len(merk) else len(blok)
        rollen, tekst = [], []
        for regel in blok[i + 1:slot]:
            if regel in ROLLEN and not tekst:
                rollen.append(regel)
            else:
                tekst.append(regel)
        stappen.append({
            "nr": n, "code": "S%d" % n, "naam": STAPNAAM.get(kop, kop),
            "bron_naam": kop, "slug": slug(STAPNAAM.get(kop, kop)),
            "boog": BOOG.get(n, ""), "rollen": rollen, "tekst": tekst,
        })
    return stappen


def lees_rollen(regels):
    """Alles vanaf de tweede 'De rollen'; elke rol heeft vier vaste kopjes."""
    begin = len(regels) - 1 - regels[::-1].index(KOP_ROLLEN) + 1
    rollen, rol, veld = [], None, None
    for regel in regels[begin:]:
        if regel in ROLLEN and (rol is None or veld == "functies"):
            rol = {"naam": regel, "code": "R%02d" % (len(rollen) + 1),
                   "slug": slug(regel), "inleiding": [], "doel": [],
                   "verantwoordelijkheden": [], "opgave": [], "functies": [],
                   "keten": KETEN.get(regel, "ondersteunend")}
            rollen.append(rol)
            veld = "inleiding"
            continue
        if rol is None:
            continue
        if regel in KOPJES:
            veld = KOPJES[regel]
            continue
        rol[veld].append(regel)
    return rollen


def controleer(rollen, stappen):
    fouten = []
    namen = [r["naam"] for r in rollen]
    if namen != ROLLEN:
        fouten.append("rollen wijken af: %r" % (namen,))
    for r in rollen:
        for veld in ("doel", "verantwoordelijkheden", "opgave", "functies"):
            if not r[veld]:
                fouten.append("%s mist %s" % (r["naam"], veld))
    if len(stappen) != 7:
        fouten.append("%d stappen in plaats van 7" % len(stappen))
    for s in stappen:
        if not s["rollen"]:
            fouten.append("stap %s heeft geen rollen" % s["naam"])
        if not s["tekst"]:
            fouten.append("stap %s heeft geen toelichting" % s["naam"])
        onbekend = [n for n in s["rollen"] if n not in ROLLEN]
        if onbekend:
            fouten.append("stap %s noemt onbekende rol %r" % (s["naam"], onbekend))
    zonder = [r["naam"] for r in rollen
              if not any(r["naam"] in s["rollen"] for s in stappen)]
    return fouten, zonder


def main():
    if not os.path.exists(BRON):
        sys.exit("FOUT: %s niet gevonden" % BRON)
    regels = lees_alineas(BRON)
    stappen = lees_stappen(regels)
    rollen = lees_rollen(regels)

    # De stappen noemen rollen; leg de verwijzing ook de andere kant op.
    code_van = {r["naam"]: r["code"] for r in rollen}
    for s in stappen:
        s["rolcodes"] = [code_van[n] for n in s["rollen"] if n in code_van]
    for r in rollen:
        r["stappen"] = [s["code"] for s in stappen if r["naam"] in s["rollen"]]

    print("bron    : %s" % os.path.basename(BRON))
    print("rollen  : %d" % len(rollen))
    print("stappen : %d (%s)" % (len(stappen), " → ".join(s["naam"] for s in stappen)))

    fouten, zonder = controleer(rollen, stappen)
    if fouten:
        print("AFWIJKINGEN: %d" % len(fouten))
        for f in fouten[:25]:
            print("   " + f)
        return 1
    print("        : alle 15 rollen compleet, elke stap heeft rollen en tekst")
    if zonder:
        print("rollen zonder stap: %s" % ", ".join(zonder))

    if "--controleer" in sys.argv:
        return 0

    bundel = {
        "_meta": {
            "titel": "Rollen in de verduurzaming van maatschappelijk vastgoed",
            "auteur": "Nanette Bijleveld, VMV / TwynstraGudde",
            "datum": "31 oktober 2026",
            "versie": "1",
            "herkomst": "Bouwt voort op 'Rollen in vastgoedmanagement' van Bouwstenen "
                        "voor Sociaal (2017); drie rollen gericht op verduurzaming zijn "
                        "toegevoegd en de bestaande rollen zijn aangescherpt.",
            "opdracht": "Programma Verduurzamingsaanpak Maatschappelijk Vastgoed (VMV) "
                        "en kennisplatform Bouwstenen voor Sociaal",
            "keten_uit_figuur": "De indeling in kernrollen (koers, eigendom, gebruik) en "
                                "ondersteunende rollen komt uit de figuur in de "
                                "publicatie, niet uit de lopende tekst.",
        },
        "rollen": rollen,
        "stappen": stappen,
    }
    with open(DOEL, "w", encoding="utf-8") as fh:
        json.dump(bundel, fh, ensure_ascii=False, separators=(",", ":"))
    print("geschreven: %s (%.1f kB)"
          % (os.path.basename(DOEL), os.path.getsize(DOEL) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
