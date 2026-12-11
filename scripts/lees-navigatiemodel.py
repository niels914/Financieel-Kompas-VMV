#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Leest het navigatiemodel uit de xlsx en schrijft het als JSON.

  python3 scripts/lees-navigatiemodel.py              lezen en schrijven
  python3 scripts/lees-navigatiemodel.py --controleer alleen nakijken

Twee dingen komen uit dit werkboek:

1. De navigatiestructuur: kolom E van het tabblad 'varianten'. Dat is de
   variant die de opdrachtgever heeft gekozen: 8 hoofdthema's met samen 24
   subthema's. Die worden de eerste twee vragen van de wegwijzer.

2. De 37 ingevulde rijen van het tabblad 'herindeling': instrumenten mét een
   officiële bronlink. Dat maakt ze fundamenteel anders dan de 628 uit de
   longlist, die geen enkele bronlink hebben.

Wat we NIET gebruiken: kolom H ('koppeling met elementen uit Brainstorm') is
een parallelle lijst, geen koppeling per rij -- de waarde op rij n hoort niet
bij het instrument op rij n. Die kolom laten we dus liggen.

De 37 zijn ingedeeld op variant A (18 subonderwerpen), niet op de gekozen
variant E. Die vertaling staat hieronder in NAAR_SUBTHEMA, met de hand gelegd
en per regel verantwoord.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsx import Werkboek  # noqa: E402

HIER = os.path.dirname(os.path.abspath(__file__))
WORTEL = os.path.dirname(HIER)
BRON = os.path.join(WORTEL, "data",
                    "Navigatiemodel_Maatschappelijk_Vastgoed_Werkversie_7_december_2026.xlsx")
DOEL_STRUCTUUR = os.path.join(WORTEL, "data", "navigatiestructuur.json")
DOEL_INSTRUMENTEN = os.path.join(WORTEL, "data", "navigatiemodel_instrumenten.json")

BLAD_VARIANTEN = "varianten"
KOLOM_VARIANT = "E"
BLAD_INSTRUMENTEN = "herindeling"

# Typefouten in de bron. Links staat wat er staat, rechts wat we tonen.
# Dit staat ook op de verantwoordingspagina van de site.
CORRECTIES = {
    "Jurische kaders": "Juridische kaders",
    "(Alternatieve) fianciering(sconstructies)": "(Alternatieve) financiering(sconstructies)",
    "Kapitaalmartkfinanciering": "Kapitaalmarktfinanciering",
    "(Duurzaamheids)subisdies": "(Duurzaamheids)subsidies",
}

# Het subonderwerp uit variant A -> het subthema uit variant E (de gekozen variant).
# Bijna alles is 1 op 1 dezelfde naam. Drie regels zijn een oordeel:
#   - 'Haalbaarheidstudies, Risicomanagement & control' is in E gesplitst in
#     drie subthema's; beide instrumenten eronder gaan over risico, dus T09.
#   - 'Life cycle costing & TCO' verhuist in E van Financien naar Beleid (T03).
#   - 'juridische contracten' zit in A onder Samenwerking; de twee modellen
#     eronder zijn contracten, dus T16 Samenwerkingscontracten.
NAAR_SUBTHEMA = {
    "1. Portefeuillemanagement": "T02",
    "2. BBV-richtlijnen vastgoed": "T04",
    "3. Kaderstelling & interne beheersing": "T05",
    "4. Planning & Controlcyclus": "T06",
    "5. Haalbaarheidstudies, Risicomanagement & control": "T09",
    "6. Aanbestedingsplicht & inkoop": "T11",
    "7. Fiscaal & btw": "T12",
    "8. Kwaliteitskaders": "T14",
    "9. juridische contracten": "T16",
    "10. Exploitatie": "T17",
    "11. Huurprijsbeleid": "T18",
    "12. Life cycle costing & TCO": "T03",
    "13. Meerjarenonderhoud": "T19",
    "14. Duurzaamheidsinvesteringen": "T20",
    "15. (Alternatieve) fianciering(sconstructies)": "T21",
    "16. Kapitaalmartkfinanciering": "T22",
    "17. (Duurzaamheids)subisdies": "T23",
    "18. Rijksmiddelen en impulsregelingen": "T24",
}

VELDEN = {
    "A": "hoofdonderwerp_bron",
    "B": "subonderwerp_bron",
    "C": "naam",
    "D": "categorie",
    "E": "beschrijving",
    "F": "bron",
    "G": "url",
}


def toon(naam):
    """De naam zoals we hem tonen: zonder nummer, met de typefout hersteld."""
    kaal = naam.split(". ", 1)[-1] if ". " in naam[:4] else naam
    return CORRECTIES.get(kaal, kaal)


def lees_structuur(wb):
    """Kolom E van 'varianten': A..H zijn hoofdthema's, 1..24 zijn subthema's."""
    hoofdthemas, huidig, nr = [], None, 0
    for rij in wb.rijen(BLAD_VARIANTEN):
        waarde = rij.get(KOLOM_VARIANT, "").strip()
        if not waarde or waarde in ("Rijlabels", "Eindtotaal"):
            continue
        kop, rest = (waarde.split(". ", 1) + [""])[:2]
        if len(kop) == 1 and kop.isalpha():
            huidig = {"code": kop, "naam": toon(waarde), "bron_naam": waarde,
                      "subthemas": []}
            hoofdthemas.append(huidig)
        elif kop.isdigit():
            nr += 1
            if huidig is None:
                sys.exit("FOUT: subthema %r zonder hoofdthema erboven" % waarde)
            if int(kop) != nr:
                sys.exit("FOUT: subthema %r staat op plek %d" % (waarde, nr))
            huidig["subthemas"].append({
                "code": "T%02d" % nr, "nr": nr, "naam": toon(waarde),
                "bron_naam": waarde, "hoofdthema": huidig["code"],
            })
        else:
            sys.exit("FOUT: onbegrepen regel in kolom %s: %r" % (KOLOM_VARIANT, waarde))
    return hoofdthemas


def lees_instrumenten(wb, subthema_van):
    rijen = list(wb.rijen(BLAD_INSTRUMENTEN))
    kop = rijen[0]
    for letter, titel in VELDEN.items():
        if letter not in kop:
            sys.exit("FOUT: kolom %s ontbreekt op tabblad %s" % (letter, BLAD_INSTRUMENTEN))
    uit = []
    for rij in rijen[1:]:
        if not rij.get("C"):
            continue
        rec = {veld: rij.get(letter, "") for letter, veld in VELDEN.items()}
        sub = NAAR_SUBTHEMA.get(rec["subonderwerp_bron"])
        if sub is None:
            sys.exit("FOUT: subonderwerp %r staat niet in NAAR_SUBTHEMA"
                     % rec["subonderwerp_bron"])
        rec["subthema"] = sub
        rec["hoofdthema"] = subthema_van[sub]["hoofdthema"]
        rec["categorie"] = toon(rec["categorie"])
        rec["code"] = "N-%02d" % (len(uit) + 1)
        uit.append(rec)
    return uit


def controleer(hoofdthemas, instrumenten):
    fouten = []
    subs = [s for h in hoofdthemas for s in h["subthemas"]]
    if len(hoofdthemas) != 8:
        fouten.append("%d hoofdthema's in plaats van 8" % len(hoofdthemas))
    if len(subs) != 24:
        fouten.append("%d subthema's in plaats van 24" % len(subs))
    for i in instrumenten:
        for veld in ("naam", "categorie", "beschrijving", "bron", "url"):
            if not i.get(veld):
                fouten.append("%s %r mist %s" % (i["code"], i["naam"], veld))
        if not i["url"].startswith("http"):
            fouten.append("%s heeft geen bruikbare URL: %r" % (i["code"], i["url"]))
    gebruikt = {i["subthema"] for i in instrumenten}
    leeg = [s["code"] + " " + s["naam"] for s in subs if s["code"] not in gebruikt]
    return fouten, leeg


def main():
    if not os.path.exists(BRON):
        sys.exit("FOUT: %s niet gevonden" % BRON)
    wb = Werkboek(BRON)

    hoofdthemas = lees_structuur(wb)
    subthema_van = {s["code"]: s for h in hoofdthemas for s in h["subthemas"]}
    instrumenten = lees_instrumenten(wb, subthema_van)

    print("bron        : %s" % os.path.basename(BRON))
    print("structuur   : %d hoofdthema's, %d subthema's (kolom %s van '%s')"
          % (len(hoofdthemas), len(subthema_van), KOLOM_VARIANT, BLAD_VARIANTEN))
    print("instrumenten: %d met bronlink (tabblad '%s')"
          % (len(instrumenten), BLAD_INSTRUMENTEN))
    print("categorieën : %s" % ", ".join(sorted({i["categorie"] for i in instrumenten})))
    print("uitgevers   : %d uniek" % len({i["bron"] for i in instrumenten}))

    fouten, leeg = controleer(hoofdthemas, instrumenten)
    if fouten:
        print("AFWIJKINGEN: %d" % len(fouten))
        for f in fouten[:25]:
            print("   " + f)
        return 1
    print("zonder instrument uit deze bron: %d van 24 subthema's" % len(leeg))
    for s in leeg:
        print("   " + s)

    if "--controleer" in sys.argv:
        return 0

    meta = {
        "bron": os.path.basename(BRON),
        "status": "WERKVERSIE 7 december 2026 – structuur vastgesteld in overleg, "
                  "instrumenten met officiële bronlink maar nog niet geverifieerd",
        "variant": "kolom %s van het tabblad '%s'" % (KOLOM_VARIANT, BLAD_VARIANTEN),
        "correcties": [[k, v] for k, v in sorted(CORRECTIES.items())],
        "niet_gebruikt": "Kolom H ('koppeling met elementen uit Brainstorm') is een "
                         "parallelle lijst en geen koppeling per rij; die is niet gebruikt.",
    }
    with open(DOEL_STRUCTUUR, "w", encoding="utf-8") as fh:
        json.dump({"_meta": meta, "hoofdthemas": hoofdthemas}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    with open(DOEL_INSTRUMENTEN, "w", encoding="utf-8") as fh:
        json.dump({"_meta": dict(meta, aantal=len(instrumenten),
                                 vertaling="variant A -> variant E, zie NAAR_SUBTHEMA "
                                           "in scripts/lees-navigatiemodel.py"),
                   "instrumenten": instrumenten}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    for pad in (DOEL_STRUCTUUR, DOEL_INSTRUMENTEN):
        print("geschreven  : %s (%.1f kB)"
              % (os.path.basename(pad), os.path.getsize(pad) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
