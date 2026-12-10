#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bouwt de website van het Financieel Vastgoedkompas uit het datamodel.

  python3 scripts/bouw-site.py                bouw site/
  python3 scripts/bouw-site.py --controleer   alleen de data nakijken
  python3 scripts/bouw-site.py --links        interne links nakijken na de bouw
  python3 scripts/bouw-site.py --schoon       gegenereerde pagina's eerst weg

Alles is pure Python zonder afhankelijkheden: templates zijn functies die
HTML-tekst teruggeven. De stijl en de gedeelde JavaScript staan in
site/assets/ en worden niet door dit script aangeraakt.

De site moet vanaf schijf werken. Dat sluit twee gebruikelijke oplossingen
uit: vanaf file:// weigert de browser fetch() en ES-modules op CORS, en een
externe SVG-sprite via <use href="sprite.svg#id"> wordt ook geweigerd. Data
komt dus binnen als klassiek <script src> dat een globale zet, en de sprite
wordt in elke pagina ingevoegd.
"""

import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kompasdata as K  # noqa: E402

UIT = os.path.join(K.WORTEL, "site")
ASSETS = os.path.join(UIT, "assets")
HIER_FONTS = os.path.join(K.WORTEL, "scripts", "fonts")

# Mappen die dit script zelf vult. --schoon leegt alleen deze.
GEGENEREERD = ["beslismoment"]

# De navigatie volgt de vier ingangen van de homepage.
SITENAV = [
    ("", "index.html", "Home"),
    ("processen", "processen.html", "Processen"),
    ("catalogus", "catalogus.html", "Catalogus"),
    ("wegwijzer", "wegwijzer.html", "Wegwijzer"),
    ("chatbot", "chatbot.html", "AI-chatbot"),
    ("verantwoording", "verantwoording.html", "Verantwoording"),
]

CONCEPTTEKST = ("Conceptprototype – bedoeld voor dialoog, niet voor besluitvorming. "
                "De instrumenten zijn nog niet geverifieerd.")

# Deze zin hoort bij alles wat uit de longlist komt, en staat op meer dan
# één plek: boven de catalogus, bij elk instrument en in de verantwoording.
LONGLISTWAARSCHUWING = (
    "Deze lijst is opgesteld op basis van vakkennis en is niet online gecontroleerd. "
    "Elk instrument heeft de status 'te verifiëren': controleer naam, openstelling, "
    "doelgroep en voorwaarden bij de bron voordat je er iets op baseert.")

HERKOMSTTEKST = (
    "Instrumentnamen, omschrijvingen, bronnen en beheerders komen uit catalogus v0.1. "
    "Alle koppelingen en classificaties — met rollen, fasen, beslismomenten, opgaven, "
    "vragen, effecten en voorwaarden — zijn dummy en alleen bedoeld om de navigatie te tonen.")


def esc(v):
    return html.escape("" if v is None else str(v), quote=True)


def icon(naam, maat=16, dikte=1.7):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<use href="#%s"/></svg>' % (maat, maat, dikte, naam))


def chip(tekst, soort=None, extra=""):
    kl = "chip" + (" chip--" + soort if soort else "")
    return '<span class="%s"%s>%s</span>' % (kl, extra, esc(tekst))


def js_globaal(naam, data):
    """Een klassiek script dat een globale zet; werkt wel vanaf file://."""
    ruw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return "window.%s=%s;\n" % (naam, ruw)


def slug(code):
    """Codes uit het model zijn al bestandsveilig, maar we nemen geen risico."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(code))


class Bouwer:
    def __init__(self, model, meta, longlist, domein=None, aantal_verwijzingen=0):
        self.m = model
        self.meta = meta
        self.longlist = longlist
        self.domein = domein or {}
        self.aantal_verwijzingen = aantal_verwijzingen
        with open(os.path.join(ASSETS, "sprite.html"), encoding="utf-8") as fh:
            self.sprite = fh.read().strip()
        self.geschreven = []

    # ----------------------------------------------------------------
    # Schil
    # ----------------------------------------------------------------
    def schrijf(self, pad, inhoud, wortel=False):
        vol = os.path.join(K.WORTEL if wortel else UIT, pad)
        os.makedirs(os.path.dirname(vol), exist_ok=True)
        with open(vol, "w", encoding="utf-8") as fh:
            fh.write(inhoud)
        self.geschreven.append(pad)

    def pagina(self, pad, titel, beschrijving, hoofd, nav="", kruimels=None,
               subnav=None, hero=None, contextstrip=False, scripts=None,
               databloks=None, bodyattr="", basis=None, wortel=False):
        diepte = pad.count("/")
        b = basis if basis is not None else "../" * diepte

        navlinks = "".join(
            '<a class="sitenav__link" href="%s%s"%s>%s</a>'
            % (b, doel, ' aria-current="page"' if sleutel == nav else "", esc(label))
            for sleutel, doel, label in SITENAV)

        return self._schrijf_pagina(pad, titel, beschrijving, hoofd, b, navlinks,
                                    kruimels or [], subnav, hero, contextstrip,
                                    scripts or [], databloks or [], bodyattr, wortel)

    def _schrijf_pagina(self, pad, titel, beschrijving, hoofd, b, navlinks,
                        kruimels, subnav, hero, contextstrip, scripts, databloks,
                        bodyattr="", wortel=False):
        kruimelhtml = ""
        if kruimels:
            delen = ['<a href="%sindex.html">%s Kompas</a>' % (b, icon("i-home", 13, 1.9))]
            for i, (label, doel) in enumerate(kruimels):
                laatste = i == len(kruimels) - 1
                if laatste:
                    delen.append('<span aria-current="page">%s</span>' % esc(label))
                elif doel:
                    delen.append('<a href="%s%s">%s</a>' % (b, doel, esc(label)))
                else:
                    delen.append('<span>%s</span>' % esc(label))
            kruimelhtml = (
                '<nav class="kruimel" aria-label="Kruimelspoor"><div class="kruimel__inner">'
                + '<span class="kruimel__scheiding" aria-hidden="true">›</span>'.join(delen)
                + "</div></nav>")

        contexthtml = ""
        if contextstrip:
            contexthtml = (
                '<div class="contextstrip" id="contextstrip" hidden>'
                '<div class="contextstrip__inner">'
                '<span class="contextstrip__label">Je zocht voor:</span>'
                '<span class="chip-row" id="contextstrip-labels"></span>'
                '<a class="contextstrip__terug" id="contextstrip-terug" href="%scatalogus.html">'
                '%s Terug naar je selectie</a>'
                "</div></div>" % (b, icon("i-arrow-left", 15, 1.9)))

        subnavhtml = ""
        if subnav:
            subnavhtml = ('<nav class="subnav" id="subnav" aria-label="Op deze pagina">'
                          '<div class="subnav__inner">'
                          + "".join('<a class="subnav__link" href="#%s">%s</a>' % (anker, esc(label))
                                    for anker, label in subnav)
                          + "</div></nav>")

        scripthtml = "".join('<script src="%s%s"></script>' % (b, s) for s in scripts)
        datahtml = "".join(
            '<script id="%s" type="application/json">%s</script>'
            % (naam, json.dumps(data, ensure_ascii=False, separators=(",", ":"))
               .replace("\\", "\\\\").replace("</", "<\\/"))
            for naam, data in databloks)

        MERK = "Financieel Vastgoedkompas"
        volledig = titel if titel == MERK else "%s · %s" % (titel, MERK)
        return self.schrijf(pad, PAGINA % {
            "titel": esc(volledig),
            "bodyattr": bodyattr,
            "beschrijving": esc(beschrijving),
            "b": b,
            "sprite": self.sprite,
            "navlinks": navlinks,
            "kruimel": kruimelhtml,
            "context": contexthtml,
            "subnav": subnavhtml,
            "hero": hero or "",
            "hoofd": hoofd,
            "hoofd_klasse": "shell",
            "concept": esc(CONCEPTTEKST),
            "icoon_info": icon("i-info", 15),
            "icoon_zoek": icon("i-search", 15),
            "icoon_bookmark": icon("i-bookmark", 15, 1.9),
            "icoon_close": icon("i-close", 17, 1.8),
            "icoon_copy": icon("i-copy", 15, 1.8),
            "icoon_trash": icon("i-trash", 15, 1.8),
            "icoon_compass": icon("i-compass", 26, 1.6),
            "versie": esc(self.meta["versie"]),
            "datum": esc(self.meta["datum"]),
            "data": datahtml,
            "scripts": scripthtml,
        }, wortel=wortel)


    # ----------------------------------------------------------------
    # Afgeleide gegevens, één keer berekend
    # ----------------------------------------------------------------
    def bereken(self):
        """Afgeleide gegevens die meerdere pagina's nodig hebben."""
        self.fasen = self.m.fasen_op_rij()

        # De catalogus draait op de longlist, niet op het datamodel.
        self.catalogus = self.longlist["instrumenten"]
        self.aantal_instrumenten = len(self.catalogus)

        # Keuzelijsten voor de filters, in de volgorde van het Overzicht-tabblad.
        self.facetten = {}
        for sleutel in ("categorie", "subcategorie", "bestuurslaag", "thema", "zekerheid"):
            telling = {}
            for i in self.catalogus:
                w = i.get(sleutel)
                if w:
                    telling[w] = telling.get(w, 0) + 1
            self.facetten[sleutel] = telling

        # Welke subcategorie onder welke categorie hangt; de filterlijst toont
        # ze genest, zoals in de bron.
        self.subcategorie_van = {}
        for i in self.catalogus:
            self.subcategorie_van.setdefault(i["categorie"], set()).add(i["subcategorie"])

    # Bron-titels zijn een mengsel: soms een kale URL, soms een
    # literatuurverwijzing. Alleen het eerste maken we klikbaar.
    DOMEIN = re.compile(r"^([a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)+(?:/[^\s;,()]*)?)")

    def url_van_bron(self, titel):
        t = str(titel or "").strip()
        if t.startswith("http://") or t.startswith("https://"):
            return t
        m = self.DOMEIN.match(t)
        return "https://" + m.group(1) if m else None

    def bronlink(self, titel):
        url = self.url_van_bron(titel)
        if not url:
            return esc(titel)
        return ('<a href="%s" target="_blank" rel="noopener">%s %s</a>'
                % (esc(url), esc(titel), icon("i-external", 12, 2)))

    def clusterkleur(self, code):
        return CLUSTERKLEUR.get(code, "var(--vmv-grey-400)")

PAGINA = """<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(titel)s</title>
<meta name="description" content="%(beschrijving)s">
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="%(b)sassets/kompas-fonts.css">
<link rel="stylesheet" href="%(b)sassets/kompas.css">
</head>
<body%(bodyattr)s>
<a class="skiplink" href="#hoofdinhoud">Naar de inhoud</a>

%(sprite)s

<header class="topbar">
  <div class="topbar__inner">
    <a class="brand" href="%(b)sindex.html">
      <span class="brand__mark">%(icoon_compass)s</span>
      <span class="brand__name">Financieel Vastgoedkompas<span>Verduurzaming Maatschappelijk Vastgoed</span></span>
    </a>
    <div class="zoekveld">
      <span class="zoekveld__icoon">%(icoon_zoek)s</span>
      <label class="visually-hidden" for="topzoek">Zoek in de instrumenten</label>
      <input type="search" id="topzoek" placeholder="Zoek een instrument…">
    </div>
    <div class="topbar__actions">
      <button type="button" class="btn btn--small" data-action="open-selectie" aria-haspopup="dialog">
        %(icoon_bookmark)s Mijn selectie <span class="mijnlijst__telling" id="selectie-telling" data-leeg="ja"></span>
      </button>
      <button type="button" class="btn btn--small" data-action="open-reflection" aria-expanded="false" aria-controls="reflectiepaneel">
        Reflectie
      </button>
    </div>
  </div>
</header>

<div class="conceptbar"><div class="conceptbar__inner">%(icoon_info)s<span>%(concept)s</span></div></div>

<nav class="sitenav" aria-label="Hoofdnavigatie"><div class="sitenav__inner">%(navlinks)s</div></nav>

%(kruimel)s
%(context)s
%(hero)s
%(subnav)s

<main class="%(hoofd_klasse)s" id="hoofdinhoud" tabindex="-1">
%(hoofd)s
</main>

<footer class="sitefoot">
  <div class="sitefoot__inner">
    <div>
      <p class="small muted" style="margin-bottom:8px"><strong>Financieel Vastgoedkompas</strong> ·
        conceptprototype op datamodel %(versie)s (%(datum)s) · gebouwd binnen het programma
        Verduurzaming Maatschappelijk Vastgoed.</p>
      <p class="tiny muted">De inhoud is deels dummy en niet vastgesteld door het kernteam.
        Gebruik deze site om de navigatie te beoordelen, niet om beslissingen op te baseren.</p>
    </div>
    <div class="sitefoot__links">
      <a href="%(b)sverantwoording.html">Verantwoording en herkomst</a>
      <a href="%(b)scatalogus.html">Catalogus</a>
      <a href="%(b)sindex.html">Home</a>
    </div>
  </div>
</footer>

<div class="modal-backdrop" id="modal-backdrop" hidden>
  <div class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-titel" id="modal" tabindex="-1">
    <div class="modal__head">
      <div>
        <span class="viewhead__eyebrow" id="modal-eyebrow"></span>
        <h2 id="modal-titel"></h2>
      </div>
      <button type="button" class="iconbtn" data-action="close-modal" aria-label="Sluit venster">%(icoon_close)s</button>
    </div>
    <div class="modal__body" id="modal-body"></div>
    <div class="modal__foot" id="modal-foot"></div>
  </div>
</div>

<aside class="drawer" id="reflectiepaneel" role="dialog" aria-modal="false" aria-labelledby="reflectie-titel" hidden>
  <div class="drawer__head">
    <div>
      <span class="viewhead__eyebrow">Dialoog</span>
      <h2 id="reflectie-titel">Reflectievragen</h2>
    </div>
    <button type="button" class="iconbtn" data-action="close-reflection" aria-label="Sluit reflectiepaneel">%(icoon_close)s</button>
  </div>
  <div class="drawer__body">
    <p class="notice notice--neutral small" style="margin-bottom:16px">%(icoon_info)s
      <span>Je aantekeningen blijven alleen in deze browser bewaard. Dit is geen formele
      onderzoeksregistratie; kopieer je tekst als je die wilt delen.</span></p>
    <div class="stack stack--tight" id="reflectie-velden"></div>
  </div>
  <div class="drawer__foot">
    <button type="button" class="btn btn--primary" data-action="reflectie-kopieer">%(icoon_copy)s Kopieer reflecties</button>
    <button type="button" class="btn" data-action="reflectie-wis">%(icoon_trash)s Wis reflecties</button>
    <span class="tiny muted" id="reflectie-status" aria-live="polite" style="flex-basis:100%%"></span>
  </div>
</aside>

<div class="toasts" id="toasts" role="status" aria-live="polite" aria-atomic="false"></div>

%(data)s
<script>window.KOMPAS={basis:"%(b)s"};</script>
<script src="%(b)sassets/kompas-namen.js"></script>
<script src="%(b)sassets/kompas.js"></script>
%(scripts)s
</body>
</html>
"""

# ====================================================================
# Kenmerken per instrument
# ====================================================================
KOPPELING = [
    ("rol", "instrument_rol", "rol_id"),
    ("fase", "instrument_procesfase", "procesfase_id"),
    ("moment", "instrument_beslismoment", "beslismoment_id"),
    ("opgave", "instrument_opgave", "opgave_id"),
    ("vraag", "instrument_financiele_vraag", "financiele_vraag_id"),
    ("objecttype", "instrument_objecttype", "objecttype_id"),
    ("eigenaar", "instrument_eigenaartype", "eigenaartype_id"),
    ("route", "instrument_financiele_route", "financiele_route_id"),
    ("gebied", "instrument_werkingsgebied", "werkingsgebied_id"),
]

# Vaste kleur per rolcluster, gelijk aan de JavaScript in de browser.
CLUSTERKLEUR = {
    "RC-01": "#1f6fb2", "RC-02": "#3e9b62", "RC-03": "#12a3a0", "RC-04": "#b0566a",
    "RC-05": "#d98f2f", "RC-06": "#5a6fb8", "RC-07": "#9462a6", "RC-08": "#e2833c",
    "RC-09": "#57b6a4",
}

STATUSKLEUR = {
    "open": "success", "doorlopend": "teal", "verwacht": "blue",
    "gesloten": "critical", "onbekend": "",
}

MAANDEN = ["januari", "februari", "maart", "april", "mei", "juni", "juli",
           "augustus", "september", "oktober", "november", "december"]


def datum_nl(iso):
    """2026-10-16 -> 16 oktober 2026. Onbekende vorm gaat ongewijzigd terug."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return str(iso or "")
    return "%d %s %s" % (int(m.group(3)), MAANDEN[int(m.group(2)) - 1], m.group(1))


# ====================================================================
# Gedeelde data-assets
# ====================================================================
FONTS = [
    ("IBM Plex Sans", "ibm-plex-sans.woff2", "koppen"),
    ("Open Sans", "open-sans.woff2", "lopende tekst"),
]


def bouw_fonts_css():
    """De twee huisstijlfonts, ingesloten als base64.

    De site moet vanaf schijf werken. Losse .woff2-bestanden laden in
    Chromium wel vanaf file://, maar Firefox is strenger over fonts van het
    bestandssysteem. Ingesloten is er geen herkomst in het spel en dus geen
    twijfel. Het zijn variabele fonts, dus één bestand dekt 400 tot 700.
    """
    import base64
    regels = [
        "/* Huisstijlfonts van het Financieel Vastgoedkompas.",
        " * Dezelfde twee families als vmv-kenniskompas.nl.",
        " * SIL Open Font License 1.1 - zie scripts/fonts/OFL.txt en HERKOMST.md.",
        " * Gegenereerd door scripts/bouw-site.py; niet met de hand bewerken.",
        " */",
    ]
    for familie, bestand, waarvoor in FONTS:
        pad = os.path.join(HIER_FONTS, bestand)
        if not os.path.exists(pad):
            sys.exit("FOUT: lettertype %s ontbreekt; zie scripts/fonts/HERKOMST.md" % bestand)
        with open(pad, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode("ascii")
        regels.append("/* %s - %s */" % (familie, waarvoor))
        regels.append("@font-face{font-family:'%s';font-style:normal;"
                      "font-weight:400 700;font-display:swap;"
                      "src:url(data:font/woff2;base64,%s) format('woff2')}" % (familie, b64))
    return "\n".join(regels) + "\n"


def bouw_namen_js(bouwer):
    """Instrumentnamen voor het selectievenster, op elke pagina nodig."""
    namen = {i["code"]: i["naam"] for i in bouwer.catalogus}
    return js_globaal("KOMPAS_NAMEN", namen)


def bouw_catalogus_js(bouwer):
    """De catalogus: alle instrumenten plus de filterlijsten.

    Alles wat de longlist heeft gaat mee; er wordt niets bij verzonnen. Het
    zoekveld `hooi` is de samengevoegde tekst waar het zoeken op draait.
    """
    instrumenten = []
    for i in bouwer.catalogus:
        hooi = " ".join(str(x) for x in [
            i.get("naam"), i.get("omschrijving"), i.get("uitvoerder"),
            i.get("categorie"), i.get("subcategorie"), i.get("thema"),
        ] if x).lower()
        rec = {
            "code": i["code"],
            "naam": i["naam"],
            "omschrijving": i.get("omschrijving", ""),
            "categorie": i.get("categorie", ""),
            "subcategorie": i.get("subcategorie", ""),
            "bestuurslaag": i.get("bestuurslaag", ""),
            "thema": i.get("thema", ""),
            "zekerheid": i.get("zekerheid", ""),
            "eigenaar": i.get("eigenaartypen", []),
            "hooi": hooi,
        }
        if i.get("uitvoerder"):
            rec["uitvoerder"] = i["uitvoerder"]
        instrumenten.append(rec)

    def opties(sleutel, volgorde=None):
        telling = bouwer.facetten[sleutel]
        namen = volgorde or sorted(telling, key=lambda k: (-telling[k], k))
        return [{"code": n, "label": n} for n in namen if n in telling]

    # Subcategorieën genest onder hun categorie, zoals in de bron.
    sub = []
    for cat in sorted(bouwer.facetten["categorie"],
                      key=lambda k: -bouwer.facetten["categorie"][k]):
        for s_ in sorted(bouwer.subcategorie_van.get(cat, [])):
            sub.append({"code": s_, "label": s_, "sub": cat})

    EIGENAARLABEL = {
        "gemeente": "Gemeente",
        "met_subsidierelatie": "Eigenaar met subsidierelatie",
        "zonder_subsidierelatie": "Eigenaar zonder subsidierelatie",
    }

    groepen = [
        {"id": "categorie", "titel": "Categorie", "open": True,
         "opties": opties("categorie")},
        {"id": "thema", "titel": "Financieel thema", "open": True,
         "opties": opties("thema")},
        {"id": "bestuurslaag", "titel": "Bestuurslaag", "open": True,
         "opties": opties("bestuurslaag",
                          ["EU", "Rijk", "Provincie", "Regio", "Gemeente", "Privaat"])},
        {"id": "eigenaar", "titel": "Voor welke eigenaar", "open": True,
         "opties": [{"code": k, "label": v} for k, v in EIGENAARLABEL.items()]},
        {"id": "subcategorie", "titel": "Subcategorie", "open": False, "opties": sub},
        {"id": "zekerheid", "titel": "Zekerheid van de opsteller", "open": False,
         "opties": opties("zekerheid", ["Hoog", "Midden", "Laag"])},
    ]

    return js_globaal("KOMPAS_CATALOGUS", {
        "instrumenten": instrumenten,
        "groepen": groepen,
        "waarschuwing": LONGLISTWAARSCHUWING,
    })


def bouw_model_js(bouwer):
    """De procestabellen die de routeplanner nodig heeft.

    Zonder de instrumenttabellen: de catalogus draait op de longlist en die
    kent geen beslismomenten, rollen of fasen.
    """
    m = bouwer.m
    nodig = [
        "procesniveau", "procesfase", "beslismoment", "besluittype",
        "rol", "rolcluster", "opgave", "objecttype", "eigenaartype",
        "financiele_vraag", "financieel_thema", "informatiebehoefte",
        "handelingsperspectief", "knelpunt", "beslisproduct",
        "beslismoment_rol", "beslismoment_informatiebehoefte",
        "beslismoment_financiele_vraag", "beslismoment_beslisproduct",
        "beslismoment_handelingsperspectief", "beslismoment_knelpunt",
        "informatieoverdracht", "pc_moment",
    ]
    return js_globaal("KOMPAS_MODEL", {t: m.tab(t) for t in nodig})


# ====================================================================
# De catalogus
# ====================================================================
def bouw_catalogus(b):
    totaal = b.aantal_instrumenten
    cats = len(b.facetten["categorie"])
    themas = len(b.facetten["thema"])

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">De instrumentencatalogus</span>
  <h1 class="viewhead__title">Welk instrument heb je nodig?</h1>
  <p class="viewhead__sub">%(totaal)d instrumenten, van subsidies en leningen tot
    boekhoudkundige keuzes, contractvormen en rekenmethoden. Filter op categorie,
    financieel thema, bestuurslaag en voor welk type eigenaar het geldt. Elke regel
    klapt uit en toont alles wat er over dat instrument bekend is.</p>
</div>

<div class="verifieer">%(icoon_alert)s
  <span><strong>Nog niet geverifieerd.</strong> %(waarschuwing)s</span>
</div>

<div class="layout layout--2l">
  <section class="card" aria-labelledby="f-titel">
    <div class="card__head">%(icoon_filter)s<h2 id="f-titel">Filters</h2>
      <button type="button" class="btn btn--ghost btn--small" data-wis="1" style="margin-left:auto">Wis alles</button>
    </div>
    <div class="card__body" style="padding:6px 10px 10px" id="c-filters"></div>
  </section>

  <div class="stack">
    <div class="searchbar">
      <div class="searchbar__field">
        <label class="visually-hidden" for="c-zoek">Zoek in de catalogus</label>
        <input type="search" id="c-zoek" placeholder="Zoek op naam, omschrijving of uitvoerder…">
      </div>
      <button type="button" class="btn btn--teal" id="c-zoek-knop">%(icoon_zoek)s Zoek</button>
    </div>
    <div class="filterchips" id="c-chips"></div>
    <div class="results-head">
      <strong id="c-telling" aria-live="polite">—</strong>
      <span class="small muted" style="margin-left:auto">%(cats)d categorieën · %(themas)d thema's</span>
    </div>
    <div id="c-lijst"></div>
    <div id="c-meer"></div>
  </div>
</div>
""" % {
        "totaal": totaal,
        "cats": cats,
        "themas": themas,
        "waarschuwing": esc(LONGLISTWAARSCHUWING),
        "icoon_filter": icon("i-filter", 17, 1.8),
        "icoon_zoek": icon("i-search", 15, 1.9),
        "icoon_alert": icon("i-alert", 18, 1.8),
    }

    b.pagina("catalogus.html", "Catalogus",
             "%d financiële instrumenten voor verduurzaming van maatschappelijk vastgoed, "
             "te filteren op categorie, thema, bestuurslaag en eigenaartype." % totaal,
             hoofd, nav="catalogus", kruimels=[("Catalogus", None)],
             scripts=["assets/kompas-catalogus.js", "assets/catalogus.js"])
# ====================================================================
# Beslismomentpagina
# ====================================================================
class Beslismomentpagina:

    SUBNAV = [
        ("besluit", "Het besluit"),
        ("wie", "Wie aan tafel"),
        ("informatie", "Welke informatie"),
        ("vragen", "Financiële vragen"),
        ("overdracht", "Overdracht"),
        ("knelpunten", "Knelpunten"),
        ("handelen", "Wat je kunt doen"),
        ("producten", "Producten"),
        ("instrumenten", "Instrumenten"),
    ]

    def __init__(self, bouwer, code):
        self.b = bouwer
        self.m = bouwer.m
        self.code = code
        self.bm = self.m.rec("beslismoment", code)

    def leeg(self, tekst):
        return '<p class="leeg">%s<span>%s</span></p>' % (icon("i-info", 15), esc(tekst))

    def blok(self, anker, titel, uitleg, inhoud):
        return ('<section class="blok" id="%s" aria-labelledby="%s-kop">'
                '<div class="blok__kop"><h2 id="%s-kop">%s</h2></div>'
                "%s"
                '<div class="card"><div class="card__body">%s</div></div></section>'
                % (anker, anker, anker, esc(titel),
                   '<p class="blok__uitleg">%s</p>' % esc(uitleg) if uitleg else "",
                   inhoud))

    # -- hero -------------------------------------------------------
    def hero(self):
        bm = self.bm
        fase = self.m.rec("procesfase", bm.get("procesfase_id")) or {}
        niveau = self.m.naam("procesniveau", fase.get("procesniveau_id"))

        eyebrow = [esc(self.code),
                   esc("%s · %s" % (bm.get("procesfase_id", ""), fase.get("naam", ""))),
                   esc(niveau)]

        chips = []
        if bm.get("besluittype_id"):
            chips.append(chip("besluittype: " + self.m.naam("besluittype", bm["besluittype_id"]), "purple"))
        if bm.get("formaliteitsniveau"):
            chips.append(chip(bm["formaliteitsniveau"],
                              "critical" if bm["formaliteitsniveau"] == "bestuurlijk" else "blue"))
        if bm.get("voorbereidend_of_definitief"):
            chips.append(chip(bm["voorbereidend_of_definitief"]))
        if bm.get("pc_moment_id"):
            pc = self.m.rec("pc_moment", bm["pc_moment_id"]) or {}
            chips.append(chip("P&C: %s (%s)" % (pc.get("naam", ""), pc.get("periodiciteit", "")), "teal"))
        if bm.get("mandaat_lokaal_bepaald") == "ja":
            chips.append(chip("mandaat lokaal bepaald", "warning"))

        return ('<div class="hero"><div class="hero__inner">'
                '<p class="hero__eyebrow">%s</p>'
                '<h1 class="hero__titel">%s</h1>'
                "%s%s"
                '<div class="hero__status">%s</div>'
                '<div class="hero__acties">%s'
                '<button type="button" class="btn" data-action="print">%s Printen</button>'
                "</div></div></div>"
                % ('<span class="kruimel__scheiding">·</span>'.join(eyebrow),
                   esc(bm.get("naam", self.code)),
                   '<p class="hero__belofte">%s</p>' % esc(bm["centrale_vraag"])
                   if bm.get("centrale_vraag") else "",
                   '<p class="hero__lead">%s</p>' % esc(bm["omschrijving"])
                   if bm.get("omschrijving") else "",
                   "".join(chips),
                   '<a class="btn btn--teal" href="../processen.html#%s">%s In de routeplanner</a>'
                   % (esc(self.code), icon("i-map", 15, 1.8)),
                   icon("i-printer", 15, 1.8)))

    # -- blokken ----------------------------------------------------
    def blok_besluit(self):
        bm = self.bm
        stappen = [("Wat gaat erin", bm.get("benodigde_input_samenvatting")),
                   ("Wat wordt besloten", bm.get("verwacht_besluit")),
                   ("Wat komt eruit", bm.get("verwachte_output"))]
        cellen = []
        for n, (label, waarde) in enumerate(stappen):
            if n:
                cellen.append('<div class="flow__pijl">%s</div>' % icon("i-arrow-right", 18, 2))
            cellen.append('<div class="flow__stap"><span class="label">%s</span><p>%s</p></div>'
                          % (esc(label), esc(waarde or "niet vastgelegd")))
        volgende = ('<p class="bron-noot" style="margin-top:14px">%s<span><strong>Daarna:</strong> %s</span></p>'
                    % (icon("i-arrow-right", 15, 2), esc(bm["volgende_stap"]))
                    if bm.get("volgende_stap") else "")
        return self.blok("besluit", "Wat hier besloten wordt", None,
                         '<div class="flow">%s</div>%s' % ("".join(cellen), volgende))

    def blok_wie(self):
        rollen = sorted(self.m.bij("beslismoment_rol", "beslismoment_id", self.code),
                        key=lambda r: int(r.get("volgorde") or 99))
        if not rollen:
            return self.blok("wie", "Wie aan tafel zit", None,
                             self.leeg("Er zijn nog geen rollen aan dit beslismoment gekoppeld."))
        regels = []
        for r in rollen:
            rol = self.m.rec("rol", r["rol_id"]) or {}
            raci = r.get("raci_type", "")
            sub = " · ".join(x for x in [
                r.get("betrokkenheidstype"),
                rol.get("informatie_detailniveau") and "informatie op %s niveau" % rol["informatie_detailniveau"],
                "extern" if rol.get("externe_rol") == "ja" else None,
            ] if x)
            regels.append(
                '<div class="rolkaart rolkaart--moment">'
                '<span class="raci raci--%s" title="RACI: %s">%s</span>'
                '<span><span class="rolkaart__naam">%s</span>'
                '<span class="rolkaart__sub">%s</span></span>'
                '<span style="width:16px;height:4px;border-radius:2px;background:%s"></span></div>'
                % (esc(raci), esc(raci), esc(raci),
                   esc(rol.get("naam", r["rol_id"])), esc(sub),
                   esc(self.b.clusterkleur(rol.get("rolcluster_id")))))
        legenda = ('<p class="tiny muted" style="margin-top:10px">RACI: '
                   "<strong>R</strong> doet het werk, <strong>A</strong> is eindverantwoordelijk, "
                   "<strong>C</strong> wordt geraadpleegd, <strong>I</strong> wordt geïnformeerd. "
                   "Het streepje rechts is de kleur van het rolcluster in de routeplanner.</p>")
        return self.blok("wie", "Wie aan tafel zit",
                         "Op volgorde van betrokkenheid zoals het model die vastlegt.",
                         "".join(regels) + legenda)

    def blok_informatie(self):
        lijst = self.m.bij("beslismoment_informatiebehoefte", "beslismoment_id", self.code)
        if not lijst:
            return self.blok("informatie", "Welke informatie je nodig hebt", None,
                             self.leeg("Er zijn nog geen informatiebehoeften vastgelegd."))
        volgorde = {"hoog": 0, "middel": 1, "laag": 2}
        lijst = sorted(lijst, key=lambda r: volgorde.get(r.get("prioriteit"), 3))
        kaarten = []
        for r in lijst:
            ib = self.m.rec("informatiebehoefte", r["informatiebehoefte_id"]) or {}
            ontbreekt = ib.get("vaak_ontbrekend") == "ja"
            meta = " · ".join(x for x in [
                r.get("prioriteit") and "prioriteit %s" % r["prioriteit"],
                "verplicht" if r.get("verplicht") == "ja" else "niet verplicht",
                r.get("beschikbaar_vanaf"),
            ] if x)
            feiten = " · ".join(x for x in [
                ib.get("vereist_detailniveau") and "niveau: %s" % ib["vereist_detailniveau"],
                ib.get("vormvoorkeur") and "vorm: %s" % ib["vormvoorkeur"],
                ib.get("actualiteitseis"),
            ] if x)
            kaarten.append(
                '<div class="detailkaart%s">'
                '<div class="detailkaart__kop"><span class="detailkaart__titel">%s</span>'
                '<span class="detailkaart__meta">%s</span></div>'
                '<p class="muted">%s</p>%s%s</div>'
                % (" detailkaart--ontbreekt" if ontbreekt else "",
                   esc(ib.get("naam", r["informatiebehoefte_id"])), esc(meta),
                   esc(ib.get("vraagstelling", "")),
                   '<p class="tiny muted">%s</p>' % esc(feiten) if feiten else "",
                   '<div class="detailkaart__waarschuwing">%s<span>Ontbreekt in de '
                   "praktijk vaak — reken erop dat je dit eerst moet ophalen.</span></div>"
                   % icon("i-alert", 14, 1.9) if ontbreekt else ""))
        return self.blok("informatie", "Welke informatie je nodig hebt",
                         "Op prioriteit. Een oranje rand betekent: dit ontbreekt in de "
                         "praktijk vaak.", "".join(kaarten))

    def blok_vragen(self):
        lijst = self.m.bij("beslismoment_financiele_vraag", "beslismoment_id", self.code)
        if not lijst:
            return self.blok("vragen", "Welke financiële vragen hier spelen", None,
                             self.leeg("Er zijn nog geen financiële vragen gekoppeld."))
        volgorde = {"hoog": 0, "middel": 1, "laag": 2}
        items = []
        for r in sorted(lijst, key=lambda x: volgorde.get(x.get("prioriteit"), 3)):
            v = self.m.rec("financiele_vraag", r["financiele_vraag_id"]) or {}
            items.append(
                '<li><div class="linklist__btn" style="cursor:default">%s'
                '<span class="linklist__meta">%s</span></div></li>'
                % (esc(v.get("vraagtekst", "")),
                   esc(" · ".join(x for x in [
                       r.get("prioriteit") and "prioriteit %s" % r["prioriteit"],
                       v.get("verwacht_antwoordtype") and "antwoord: %s" % v["verwacht_antwoordtype"],
                       self.m.naam("financieel_thema", v.get("financieel_thema_id"))
                       if v.get("financieel_thema_id") else None] if x))))
        return self.blok("vragen", "Welke financiële vragen hier spelen", None,
                         '<ul class="linklist">%s</ul>' % "".join(items))

    def blok_overdracht(self):
        lijst = [r for r in self.m.tab("informatieoverdracht")
                 if r.get("beslismoment_id") == self.code]
        if not lijst:
            return self.blok(
                "overdracht", "Wie levert wat aan wie",
                None,
                self.leeg("Voor dit beslismoment is nog geen informatieoverdracht "
                          "vastgelegd. Het model beschrijft er in v0.1 %d, verdeeld over "
                          "een paar momenten." % len(self.m.tab("informatieoverdracht"))))
        rijen = []
        for r in lijst:
            product = (self.m.naam("beslisproduct", r["beslisproduct_id"])
                       if r.get("beslisproduct_id") else "")
            behoefte = (self.m.naam("informatiebehoefte", r["informatiebehoefte_id"])
                        if r.get("informatiebehoefte_id") else "")
            rijen.append(
                '<div class="overdracht">'
                "<div><strong>%s</strong><br><span class=\"tiny muted\">levert</span></div>"
                '<span class="overdracht__pijl">%s</span>'
                "<div><strong>%s</strong><br><span class=\"tiny muted\">%s</span></div>"
                '<div class="overdracht__risico" style="grid-column:1/-1">%s %s</div>'
                "</div>"
                % (esc(self.m.naam("rol", r.get("van_rol_id"))),
                   icon("i-arrow-right", 15, 2),
                   esc(self.m.naam("rol", r.get("naar_rol_id"))),
                   esc(" · ".join(x for x in [product or behoefte, r.get("vereist_formaat"),
                                              r.get("moment_binnen_fase")] if x)),
                   icon("i-alert", 13, 2),
                   esc("risico: %s" % r["overdrachtsrisico"]) if r.get("overdrachtsrisico")
                   else "kwaliteitseis: %s" % esc(r.get("kwaliteitseis", "niet vastgelegd"))))
        return self.blok("overdracht", "Wie levert wat aan wie",
                         "De overdracht tussen rollen is waar het in de praktijk misgaat: "
                         "te laat, of in een formaat waar de ontvanger niets mee kan.",
                         "".join(rijen))

    def blok_knelpunten(self):
        lijst = self.m.bij("beslismoment_knelpunt", "beslismoment_id", self.code)
        if not lijst:
            return self.blok("knelpunten", "Waar het vaak misgaat", None,
                             self.leeg("Er zijn nog geen knelpunten aan dit moment gekoppeld."))
        kaarten = []
        for r in sorted(lijst, key=lambda x: 0 if x.get("impact") == "hoog" else 1):
            k = self.m.rec("knelpunt", r["knelpunt_id"]) or {}
            kaarten.append(
                '<div class="detailkaart%s">'
                '<div class="detailkaart__kop"><span class="detailkaart__titel">%s</span>'
                '<span class="detailkaart__meta">%s</span></div><p class="muted">%s</p></div>'
                % (" detailkaart--hoog" if r.get("impact") == "hoog" else "",
                   esc(k.get("naam", r["knelpunt_id"])),
                   esc(" · ".join(x for x in [
                       r.get("impact") and "impact %s" % r["impact"],
                       k.get("ernst") and "ernst %s" % k["ernst"],
                       k.get("frequentie") and "komt %s voor" % k["frequentie"],
                       k.get("knelpunttype")] if x)),
                   esc(k.get("omschrijving", ""))))
        return self.blok("knelpunten", "Waar het vaak misgaat", None, "".join(kaarten))

    def blok_handelen(self):
        lijst = sorted(self.m.bij("beslismoment_handelingsperspectief", "beslismoment_id", self.code),
                       key=lambda r: int(r.get("sort_order") or 99))
        if not lijst:
            return self.blok("handelen", "Wat je kunt doen", None,
                             self.leeg("Er zijn nog geen handelingsperspectieven gekoppeld."))
        kaarten = []
        for r in lijst:
            hp = self.m.rec("handelingsperspectief", r["handelingsperspectief_id"]) or {}
            kaarten.append(
                '<div class="detailkaart">'
                '<div class="detailkaart__kop"><span class="detailkaart__titel">%s</span></div>'
                "%s%s%s%s</div>"
                % (esc(hp.get("titel", "")),
                   '<p class="muted">%s</p>' % esc(hp["samenvatting"]) if hp.get("samenvatting") else "",
                   '<p><strong>Doe dit:</strong> %s</p>' % esc(hp["aanbevolen_actie"])
                   if hp.get("aanbevolen_actie") else "",
                   '<p class="small muted"><strong>Levert op:</strong> %s</p>' % esc(hp["verwacht_resultaat"])
                   if hp.get("verwacht_resultaat") else "",
                   '<div class="detailkaart__waarschuwing">%s<span>%s</span></div>'
                   % (icon("i-alert", 14, 1.9), esc(hp["waarschuwing"]))
                   if hp.get("waarschuwing") else ""))
        return self.blok("handelen", "Wat je kunt doen",
                         "Handelingsperspectieven: concrete acties die dit besluit "
                         "vooruithelpen, met wat ze opleveren en waar je op moet letten.",
                         "".join(kaarten))

    def blok_producten(self):
        lijst = self.m.bij("beslismoment_beslisproduct", "beslismoment_id", self.code)
        if not lijst:
            return self.blok("producten", "Welke producten erbij horen", None,
                             self.leeg("Er zijn nog geen beslisproducten gekoppeld."))
        items = []
        for r in lijst:
            bp = self.m.rec("beslisproduct", r["beslisproduct_id"]) or {}
            meta = " · ".join(x for x in [
                r.get("productrol"),
                "verplicht" if r.get("verplicht") == "ja" else None,
                bp.get("producttype"),
                "formeel document" if bp.get("is_formeel_document") == "ja" else None,
            ] if x)
            items.append('<li><div class="linklist__btn" style="cursor:default">%s'
                         '<span class="linklist__meta">%s</span></div></li>'
                         % (esc(bp.get("naam", "")), esc(meta)))
        return self.blok("producten", "Welke producten erbij horen", None,
                         '<ul class="linklist">%s</ul>' % "".join(items))

    def blok_instrumenten(self):
        """De koppeling tussen processen en de catalogus bestaat nog niet.

        Die lag er alleen voor de 77 instrumenten uit het datamodel. De
        catalogus draait nu op de longlist, en daar is geen beslismoment aan
        gekoppeld. Dat verzinnen we niet; we zeggen het.
        """
        return self.blok(
            "instrumenten", "Instrumenten bij dit besluit", None,
            self.leeg("De koppeling tussen de processen en de %d instrumenten in de "
                      "catalogus is nog niet gelegd. Tot die er is, zoek je zelf in de "
                      "catalogus op thema of categorie." % self.b.aantal_instrumenten)
            + '<a class="btn btn--block" style="margin-top:12px" '
              'href="../catalogus.html">Naar de catalogus %s</a>'
              % icon("i-arrow-right", 15, 1.9))

    # -- zijkolom ---------------------------------------------------
    def zijkolom(self):
        bm = self.bm
        fase = self.m.rec("procesfase", bm.get("procesfase_id")) or {}
        feiten = [
            ("Fase", "%s · %s" % (bm.get("procesfase_id", ""), fase.get("naam", ""))),
            ("Procesniveau", self.m.naam("procesniveau", fase.get("procesniveau_id"))),
            ("Besluittype", self.m.naam("besluittype", bm["besluittype_id"]) if bm.get("besluittype_id") else None),
            ("Formaliteit", bm.get("formaliteitsniveau")),
            ("Karakter", bm.get("voorbereidend_of_definitief")),
            ("P&C-moment", self.m.naam("pc_moment", bm["pc_moment_id"]) if bm.get("pc_moment_id") else None),
            ("Mandaat", "lokaal bepaald" if bm.get("mandaat_lokaal_bepaald") == "ja" else "landelijk gelijk"),
            ("Generiek", "ja, geldt voor elke gemeente" if bm.get("is_generic") == "ja" else None),
        ]
        kaarten = ['<section class="card" aria-labelledby="oog-kop">'
                   '<div class="card__head"><h2 id="oog-kop">In één oogopslag</h2></div>'
                   '<div class="card__body"><dl class="deflist">%s</dl></div></section>'
                   % "".join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(k), esc(v))
                             for k, v in feiten if v)]

        # De fase waarin dit moment ligt, met zijn centrale vraag
        if fase:
            kaarten.append(
                '<section class="card" aria-labelledby="fase-kop">'
                '<div class="card__head">%s<h2 id="fase-kop">De fase eromheen</h2></div>'
                '<div class="card__body">%s%s%s'
                '<a class="btn btn--block" href="../processen.html" '
                'style="margin-top:12px">Deze fase in de processenkaart %s</a></div></section>'
                % (icon("i-route", 16, 1.8),
                   '<p class="small" style="color:var(--vmv-teal-dark);font-weight:600">%s</p>'
                   % esc(fase["centrale_vraag"]) if fase.get("centrale_vraag") else "",
                   '<p class="small muted">Start: %s</p>' % esc(fase["startcriterium"])
                   if fase.get("startcriterium") else "",
                   '<p class="small muted">Klaar als: %s</p>' % esc(fase["eindcriterium"])
                   if fase.get("eindcriterium") else "",
                   icon("i-arrow-right", 15, 1.9)))

        # Andere momenten in dezelfde fase
        buren = [b for b in self.m.tab("beslismoment")
                 if b.get("procesfase_id") == bm.get("procesfase_id")
                 and b["beslismoment_code"] != self.code]
        if buren:
            kaarten.append(
                '<section class="card" aria-labelledby="buren-kop">'
                '<div class="card__head">%s<h2 id="buren-kop">Ook in deze fase</h2></div>'
                '<div class="card__body"><ul class="linklist">%s</ul></div></section>'
                % (icon("i-list", 16, 1.8),
                   "".join('<li><a class="linklist__btn" href="%s.html">%s'
                           '<span class="arrow">%s</span></a></li>'
                           % (slug(b["beslismoment_code"]), esc(b.get("naam", "")),
                              icon("i-arrow-right", 16, 1.8)) for b in buren)))

        return '<aside class="zijkolom">%s</aside>' % "".join(kaarten)

    def bouw(self):
        bm = self.bm
        fase = self.m.rec("procesfase", bm.get("procesfase_id")) or {}
        hoofd = ('<div class="paginalayout"><div>%s%s%s%s%s%s%s%s%s</div>%s</div>'
                 % (self.blok_besluit(), self.blok_wie(), self.blok_informatie(),
                    self.blok_vragen(), self.blok_overdracht(), self.blok_knelpunten(),
                    self.blok_handelen(), self.blok_producten(), self.blok_instrumenten(),
                    self.zijkolom()))
        self.b.pagina(
            "beslismoment/%s.html" % slug(self.code),
            bm.get("naam", self.code),
            (bm.get("centrale_vraag") or "")[:180],
            hoofd,
            nav="beslismomenten",
            kruimels=[("Beslismomenten", "beslismomenten.html"),
                      ("%s · %s" % (bm.get("procesfase_id", ""), fase.get("naam", "")), None),
                      (bm.get("naam", self.code), None)],
            subnav=self.SUBNAV,
            hero=self.hero(),
            contextstrip=True,
        )


# ====================================================================
# Overzichtspagina's
# ====================================================================
def bouw_beslismomenten_index(b):
    m = b.m
    delen = []
    for niveau in m.sorteer(m.tab("procesniveau")):
        fasen = [f for f in b.fasen if f.get("procesniveau_id") == niveau["code"]]
        momenten_in_niveau = [x for f in fasen for x in m.tab("beslismoment")
                              if x.get("procesfase_id") == f["fase_code"]]
        if not momenten_in_niveau:
            continue
        delen.append('<div class="groepkop"><h2>%s</h2>'
                     '<span class="groepkop__sub">%s · %d beslismomenten</span></div>'
                     % (esc(niveau.get("naam", "")), esc(niveau.get("omschrijving", "")),
                        len(momenten_in_niveau)))
        for f in fasen:
            momenten = [x for x in m.tab("beslismoment") if x.get("procesfase_id") == f["fase_code"]]
            if not momenten:
                continue
            delen.append('<p class="effect__categorie">%s · %s — %s</p>'
                         % (esc(f["fase_code"]), esc(f.get("naam", "")),
                            esc(f.get("centrale_vraag", ""))))
            kaarten = []
            for bm in momenten:
                rollen = len(m.bij("beslismoment_rol", "beslismoment_id", bm["beslismoment_code"]))
                instr = len(m.bij("instrument_beslismoment", "beslismoment_id", bm["beslismoment_code"]))
                kaarten.append(
                    '<a class="momentkaart" href="beslismoment/%s.html">'
                    '<span class="momentkaart__code">%s</span>'
                    '<span class="momentkaart__naam">%s</span>'
                    '<span class="momentkaart__vraag">%s</span>'
                    '<span class="momentkaart__foot">%s%s%s</span></a>'
                    % (slug(bm["beslismoment_code"]), esc(bm["beslismoment_code"]),
                       esc(bm.get("naam", "")), esc(bm.get("centrale_vraag", "")),
                       chip(bm.get("formaliteitsniveau", ""),
                            "critical" if bm.get("formaliteitsniveau") == "bestuurlijk" else "blue"),
                       chip("%d rollen" % rollen),
                       chip("%d instrumenten" % instr, "teal")))
            delen.append('<div class="momentgrid">%s</div>' % "".join(kaarten))

    hoofd = ('<div class="viewhead"><span class="viewhead__eyebrow">Beslismomenten</span>'
             '<h1 class="viewhead__title">Welk besluit ligt er voor?</h1>'
             '<p class="viewhead__sub">De %d beslismomenten die het model onderscheidt, in de '
             "volgorde van de vastgoedcyclus. Per moment staat wie aan tafel zit, welke "
             "informatie nodig is, welke financiële vragen spelen en waar het meestal "
             "misgaat.</p></div>%s" % (len(m.tab("beslismoment")), "".join(delen)))

    b.pagina("beslismomenten.html", "Beslismomenten",
             "De %d beslismomenten in de vastgoedcyclus." % len(m.tab("beslismoment")),
             hoofd, nav="beslismomenten", kruimels=[("Beslismomenten", None)])




# ====================================================================
# Routeplanner en adviseur
# ====================================================================
def bouw_processen(b):
    m = b.m
    hoofd = """
<div class="viewhead">
  <div class="viewhead__row">
    <div>
      <span class="viewhead__eyebrow">Processen organiseren</span>
      <h1 class="viewhead__title">Wie zit waar aan tafel?</h1>
      <p class="viewhead__sub">Ieder rolcluster heeft een eigen lijn door de vastgoedcyclus.
        De ruiten zijn de %(momenten)d beslismomenten: daar komen rollen samen. Klik op een
        ruit voor het besluit, op een lijn voor het cluster.</p>
    </div>
    <p class="notice notice--purple small" style="flex:0 1 400px;margin:0">%(icoon_route)s
      <span>%(clusters)d rolclusters met %(rollen)d rollen, door %(fasen)d procesfasen.
        Portefeuille en object staan naast elkaar op één rij, maar lopen niet in elkaar over.</span>
    </p>
  </div>
</div>

<section class="card" aria-labelledby="c2-kaart-titel" style="margin-bottom:16px">
  <div class="card__head">
    <h2 id="c2-kaart-titel">Rolclusters door de procesfasen</h2>
    <span class="small muted" style="margin-left:auto" id="c2-status" aria-live="polite"></span>
  </div>
  <div class="card__body">
    <div class="c2-map" id="c2-map"></div>
    <div class="c2-legenda" style="margin-top:14px">
      <span><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="5" fill="#fff" stroke="var(--vmv-grey-400)" stroke-width="2.5"/></svg> Station: cluster actief in die fase</span>
      <span><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 3.5 16.5 10 10 16.5 3.5 10z" fill="#fff" stroke="var(--c2-violet)" stroke-width="2.5"/></svg> Beslismoment</span>
      <span><svg width="26" height="10" viewBox="0 0 26 10" aria-hidden="true"><path d="M2 5h22" stroke="var(--c2-violet)" stroke-width="1.8" stroke-dasharray="4 3" fill="none"/></svg> Verbindt de clusters aan tafel</span>
    </div>
  </div>
</section>

<div class="layout c2-onder">
  <div class="stack">
    <section class="card" aria-labelledby="c2-clusters-titel">
      <div class="card__head"><h2 id="c2-clusters-titel">Kies een rolcluster</h2></div>
      <div class="card__body">
        <p class="small muted" style="margin-bottom:12px">De gekozen lijn licht op, de andere
          vervagen. Beslismomenten blijven altijd zichtbaar.</p>
        <div class="c2-rollen" id="c2-clusters"></div>
        <button type="button" class="btn btn--block" style="margin-top:12px" data-action="c2-alle">Toon alle clusters</button>
      </div>
    </section>
    <section class="card" aria-labelledby="c2-uitleg-titel">
      <div class="card__body">
        <h2 id="c2-uitleg-titel" class="panel-title">%(icoon_info)s Wat zie je hier?</h2>
        <p class="small muted">De lijnen tonen in welke fasen een rolcluster aan tafel zit.
          Een ruit is een beslismoment; de stippellijn verbindt de clusters die daar samenkomen.</p>
        <hr class="divider">
        <p class="tiny muted">Een gekozen beslismoment staat in de adresbalk, dus je kunt
          deze weergave delen. Voor de volledige inhoud van een besluit — RACI,
          actualiteitseisen, knelpunten — ga je door naar de beslismomentpagina.</p>
      </div>
    </section>
  </div>

  <section class="card" aria-labelledby="c2-moment-titel">
    <div class="card__head">
      <h2 id="c2-moment-titel">Beslismomenten</h2>
      <a class="small" style="margin-left:auto" href="beslismomenten.html">Alle %(momenten)d op een rij</a>
    </div>
    <div class="card__body"><ul class="linklist" id="c2-momentenlijst"></ul></div>
  </section>

  <section class="card detailpanel" aria-labelledby="c2-detail-titel" aria-live="polite">
    <div class="card__head"><h2 id="c2-detail-titel">Detail</h2></div>
    <div class="card__body" id="c2-detail"></div>
  </section>
</div>
""" % {
        "momenten": len(m.tab("beslismoment")),
        "clusters": len(m.tab("rolcluster")),
        "rollen": len(m.tab("rol")),
        "fasen": len(b.fasen),
        "icoon_route": icon("i-route", 16),
        "icoon_info": icon("i-info", 16),
    }

    b.pagina("processen.html", "Processen",
             "Negen rolclusters door twaalf procesfasen, met de zestien beslismomenten "
             "waar ze samenkomen.",
             hoofd, nav="processen", kruimels=[("Processen", None)],
             scripts=["assets/kompas-model.js", "assets/model.js", "assets/routeplanner.js"])


def bouw_verantwoording(b):
    m = b.m
    lw = b.longlist["_meta"]

    def kaarten(items):
        return "".join(
            '<div class="detailkaart"><div class="detailkaart__kop">'
            '<span class="detailkaart__titel">%s</span>%s</div>'
            '<p class="muted">%s</p></div>'
            % (esc(titel),
               '<span class="detailkaart__meta">%s</span>' % esc(meta) if meta else "",
               esc(tekst))
            for titel, meta, tekst in items)

    # -- de instrumenten --------------------------------------------
    zonder_bron = lw.get("zonder_bronlink", 0)
    zonder_uitvoerder = sum(1 for i in b.catalogus if not i.get("uitvoerder"))
    instrumenten_kaarten = kaarten([
        ("Wat erin staat", "%d instrumenten" % b.aantal_instrumenten,
         "Naam, één regel omschrijving, categorie en subcategorie, bestuurslaag, financieel "
         "thema, een inschatting van de zekerheid, en voor welk van de drie eigenaartypen "
         "het instrument relevant is."),
        ("Wat er niet in staat", "%d zonder bronlink" % zonder_bron,
         "Geen enkel instrument heeft een bronlink. Voor %d van de %d ontbreekt ook de "
         "uitvoerder. Er staan geen voorwaarden, bedragen, openstellingsdata of "
         "aanvraagprocedures in."
         % (zonder_uitvoerder, b.aantal_instrumenten)),
        ("Hoe het is opgesteld", "niet online gecontroleerd",
         "Op basis van vakkennis, in één keer opgeschreven. De opsteller geeft per "
         "instrument zelf aan hoe zeker hij is dat het onder die naam bestaat en nog "
         "actueel is. Dat is een inschatting, geen controle."),
        ("Wat dat betekent", "status: te verifiëren",
         "Elk instrument moet bij de bron worden nagekeken op naam, openstelling, doelgroep "
         "en voorwaarden voordat het in een handboek of advies terechtkomt."),
    ])

    # -- de processen -----------------------------------------------
    proces_kaarten = kaarten([
        ("Procesfasen en beslismomenten", "werkhypothese",
         "De %d fasen en %d beslismomenten zijn bedacht door het ontwerpteam om de cyclus "
         "navigeerbaar te maken. Ze zijn niet vastgesteld door het kernteam."
         % (len(b.fasen), len(m.tab("beslismoment")))),
        ("Rollen en wie aan tafel zit", "%d betrokkenheden" % len(m.tab("beslismoment_rol")),
         "De %d rollen in %d clusters, hun RACI-positie per besluit en hun "
         "informatiebehoefte: allemaal dummy, bedoeld om het patroon te kunnen beoordelen."
         % (len(m.tab("rol")), len(m.tab("rolcluster")))),
        ("Knelpunten en handelingsperspectieven",
         "%d en %d" % (len(m.tab("knelpunt")), len(m.tab("handelingsperspectief"))),
         "Herkenbaar geformuleerd, maar verzonnen. Ze laten zien wélke soort informatie het "
         "Kompas zou moeten dragen, niet wat er feitelijk speelt."),
        ("Informatieoverdracht", "%d overdrachten" % len(m.tab("informatieoverdracht")),
         "Wie levert wat aan wie, in welk formaat en met welk risico. Het rijkste deel van "
         "het model, en volledig dummy."),
    ])

    # -- de witte vlekken -------------------------------------------
    per_type = {}
    for ka in m.tab("kennisanalyse"):
        per_type.setdefault(ka.get("analysetype", "overig"), []).append(ka)
    vlekken = []
    for soort in sorted(per_type):
        vlekken.append('<p class="effect__categorie">%s (%d)</p>'
                       % (esc(soort), len(per_type[soort])))
        for ka in sorted(per_type[soort], key=lambda x: 0 if x.get("prioriteit") == "hoog" else 1):
            vlekken.append(
                '<div class="detailkaart%s"><div class="detailkaart__kop">'
                '<span class="detailkaart__titel">%s</span>'
                '<span class="detailkaart__meta">%s</span></div>'
                '<p class="muted">%s</p>%s</div>'
                % (" detailkaart--hoog" if ka.get("prioriteit") == "hoog" else "",
                   esc(ka.get("titel", "")),
                   esc(" · ".join(x for x in [
                       ka.get("prioriteit") and "prioriteit %s" % ka["prioriteit"],
                       ka.get("status")] if x)),
                   esc(ka.get("omschrijving", "")),
                   '<p><strong>Voorstel:</strong> %s</p>' % esc(ka["aanbevolen_actie"])
                   if ka.get("aanbevolen_actie") else ""))

    # -- verdeling van de catalogus ---------------------------------
    def verdeling(sleutel, titel):
        telling = b.facetten[sleutel]
        grootste = max(telling.values()) if telling else 1
        rijen = "".join(
            '<div style="margin-bottom:9px">'
            '<div class="tiny" style="display:flex;justify-content:space-between;gap:10px">'
            "<span>%s</span><span class=\"muted\">%d</span></div>"
            '<div style="height:6px;border-radius:3px;background:var(--vmv-grey-100);margin-top:3px">'
            '<div style="height:6px;border-radius:3px;background:var(--vmv-teal);width:%d%%"></div>'
            "</div></div>"
            % (esc(k), telling[k], round(telling[k] / grootste * 100))
            for k in sorted(telling, key=lambda k: -telling[k]))
        return ('<section class="card" aria-labelledby="v-%s"><div class="card__head">'
                '<h2 id="v-%s">%s</h2></div><div class="card__body">%s</div></section>'
                % (sleutel, sleutel, esc(titel), rijen))

    # -- tabellen ---------------------------------------------------
    rijen = "".join(
        "<tr><td>%s</td><td>%s</td><td>%d</td></tr>"
        % (esc(naam_t), esc(DOMEIN.get(b.domein.get(naam_t, ""), "")), len(records))
        for naam_t, records in sorted(m.data.items()))

    leeswijzer = "".join("<li>%s</li>" % esc(r) for r in lw.get("leeswijzer", [])[2:8])

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Verantwoording</span>
  <h1 class="viewhead__title">Waar komt dit vandaan?</h1>
  <p class="viewhead__sub">Deze site draait op twee bronnen die los van elkaar staan: een
    <strong>longlist</strong> met %(aantal)d instrumenten, en een <strong>datamodel</strong>
    met de processen eromheen. Allebei zijn ze concept. Hieronder staat per onderdeel wat
    het is, wat het niet is, en wat je ermee kunt.</p>
</div>

<div class="verifieer">%(icoon_alert)s
  <span><strong>Niets op deze site is vastgesteld.</strong> De instrumenten zijn niet
  geverifieerd en hebben geen bronlink; de processen, rollen en beslismomenten zijn een
  werkhypothese van het ontwerpteam. Gebruik de site om te oordelen over de manier van
  navigeren, niet over de inhoud.</span>
</div>

<div class="layout layout--2r">
  <div>
    <section class="blok" id="instrumenten" aria-labelledby="i-kop">
      <div class="blok__kop">%(icoon_grid)s<h2 id="i-kop">De instrumenten: de longlist</h2>
        <span class="chip chip--warning">niet geverifieerd</span></div>
      <p class="blok__uitleg">De catalogus komt uit één bestand: %(bron)s. Dit is wat de
        opsteller er zelf over zegt.</p>
      <div class="card"><div class="card__body">
        <ul class="small" style="display:grid;gap:7px;margin:0 0 16px">%(leeswijzer)s</ul>
        %(instrumenten)s
      </div></div>
    </section>

    <section class="blok" id="processen" aria-labelledby="p-kop">
      <div class="blok__kop">%(icoon_route)s<h2 id="p-kop">De processen: het datamodel</h2>
        <span class="chip chip--purple">werkhypothese</span></div>
      <p class="blok__uitleg">Datamodel %(versie)s van %(datum)s, %(tabellen)d tabellen met
        %(records)d records. Het is niet vastgesteld door het kernteam.</p>
      <div class="card"><div class="card__body">%(processen)s</div></div>
    </section>

    <section class="blok" id="gat" aria-labelledby="g-kop">
      <div class="blok__kop">%(icoon_link)s<h2 id="g-kop">Wat nog niet gekoppeld is</h2></div>
      <p class="blok__uitleg">Dit is de belangrijkste openstaande vraag, en we verbergen
        hem niet achter een verzonnen koppeling.</p>
      <div class="card"><div class="card__body">
        <p class="small">De processen weten welke beslismomenten er zijn, wie daar aan tafel
          zit en welke informatie daarvoor nodig is. De catalogus weet welke instrumenten er
          bestaan. <strong>Tussen die twee ligt nog geen verbinding.</strong></p>
        <p class="small">Een eerdere versie van het model legde die koppeling wél, maar voor
          een andere, veel kleinere set van 77 instrumenten — waarvan er maar tien ook in
          deze longlist staan. Die koppeling doortrekken naar %(aantal)d instrumenten is
          handwerk dat inhoudelijke keuzes vraagt, geen klusje voor een script.</p>
        <p class="small muted">Tot die er is, zegt de site op de plekken waar je een
          koppeling zou verwachten dat hij er niet is. Dat is vervelender om te lezen dan een
          lijstje, en een stuk bruikbaarder dan een verzonnen lijstje.</p>
      </div></div>
    </section>

    <section class="blok" id="vlekken" aria-labelledby="w-kop">
      <div class="blok__kop">%(icoon_bulb)s<h2 id="w-kop">Wat het model zelf nog mist</h2></div>
      <p class="blok__uitleg">De kennisanalyse in het datamodel benoemt %(vlekken)d punten
        waar het beeld nog niet compleet is. Dat is de agenda voor een volgende versie.</p>
      <div class="card"><div class="card__body">%(vlekkenlijst)s</div></div>
    </section>

    <section class="blok" id="tabellen" aria-labelledby="t-kop">
      <div class="blok__kop">%(icoon_layers)s<h2 id="t-kop">De tabellen van het datamodel</h2></div>
      <p class="blok__uitleg">%(tabellen)d van de 65 tabellen zitten in deze site. De
        beheerdomeinen en de instrumenttabellen blijven eruit: de catalogus komt immers uit
        de longlist.</p>
      <div class="card"><div class="card__body"><div class="tabelwrap">
        <table class="datatabel">
          <thead><tr><th>Tabel</th><th>Domein</th><th>Records</th></tr></thead>
          <tbody>%(rijen)s</tbody>
        </table>
      </div></div></div>
    </section>
  </div>

  <aside class="zijkolom">
    <section class="card" aria-labelledby="gebruik-kop">
      <div class="card__head">%(icoon_help)s<h2 id="gebruik-kop">Wat kun je hiermee?</h2></div>
      <div class="card__body">
        <p class="small"><strong>Wel:</strong> beoordelen of de manier van navigeren klopt.
          Kom je uit bij het instrument dat je zoekt? Staan de goede vragen op de goede plek?
          Mis je een categorie, een thema of een ingang?</p>
        <p class="small"><strong>Niet:</strong> een instrument kiezen, een subsidie aanvragen
          of een raadsvoorstel onderbouwen. Daarvoor is geen enkel instrument hier
          gecontroleerd.</p>
      </div>
    </section>
    %(verdeling_cat)s
    %(verdeling_laag)s
    <section class="card" aria-labelledby="bouw-kop">
      <div class="card__head">%(icoon_doc)s<h2 id="bouw-kop">Hoe dit gebouwd is</h2></div>
      <div class="card__body">
        <p class="small muted">De site wordt uit de twee bronbestanden gegenereerd. Komt er
          een nieuwe versie van de longlist of het model, dan is het één commando. Bij elke
          bouw worden de aantallen uit de longlist vergeleken met het Overzicht-tabblad en
          alle %(verwijzingen)d verwijzingen in het datamodel gecontroleerd; klopt er iets
          niet, dan stopt de bouw in plaats van stilletjes een leeg paneel op te leveren.</p>
        <p class="small muted">Geen framework, geen externe bronnen, lettertypen ingesloten.
          De site werkt vanaf een USB-stick zonder internet.</p>
      </div>
    </section>
  </aside>
</div>
""" % {
        "aantal": b.aantal_instrumenten,
        "bron": esc(lw.get("bron", "de longlist")),
        "leeswijzer": leeswijzer,
        "instrumenten": instrumenten_kaarten,
        "processen": proces_kaarten,
        "vlekken": len(m.tab("kennisanalyse")),
        "vlekkenlijst": "".join(vlekken),
        "versie": esc(b.meta["versie"]),
        "datum": esc(datum_nl(b.meta["datum"])),
        "tabellen": len(m.data),
        "records": sum(len(v) for v in m.data.values()),
        "verwijzingen": b.aantal_verwijzingen,
        "rijen": rijen,
        "verdeling_cat": verdeling("categorie", "Instrumenten per categorie"),
        "verdeling_laag": verdeling("bestuurslaag", "Instrumenten per bestuurslaag"),
        "icoon_alert": icon("i-alert", 18, 1.8),
        "icoon_grid": icon("i-grid", 17, 1.7),
        "icoon_route": icon("i-route", 17, 1.7),
        "icoon_link": icon("i-link", 17, 1.7),
        "icoon_bulb": icon("i-bulb", 17, 1.7),
        "icoon_layers": icon("i-layers", 17, 1.7),
        "icoon_help": icon("i-help", 17, 1.7),
        "icoon_doc": icon("i-doc", 17, 1.7),
    }

    b.pagina("verantwoording.html", "Verantwoording",
             "Waar de instrumenten en de processen op deze site vandaan komen, en wat "
             "er wel en niet mee kan.",
             hoofd, nav="verantwoording", kruimels=[("Verantwoording", None)])


# De vier domeinen van het model, zoals de bron ze noemt.
DOMEIN = {
    "A": "A · Navigatie", "B": "B · Besluitondersteuning",
    "C": "C · Instrumenten", "D": "D · Beheer",
}




# ====================================================================
# Homepage
# ====================================================================
TEGELS = [
    ("i-route", "processen.html", "processen", "Processen organiseren",
     "Help mij bij het inzichtelijk krijgen welke processen er zijn om financiën "
     "rondom verduurzaming vastgoed goed te organiseren.",
     "Bekijk de processen"),
    ("i-grid", "catalogus.html", "catalogus", "De instrumentencatalogus",
     "Wil jij gewoon snel zoeken welk instrument je nodig hebt? Ga naar de catalogus "
     "en filter op de juiste onderdelen zodat je het instrument vindt dat je zoekt.",
     "Naar de catalogus"),
    ("i-compass", "wegwijzer.html", "wegwijzer", "De financiële wegwijzer",
     "Weet jij nog niet goed over welk financieel thema je vraag gaat of waar je hulp "
     "bij kunt gebruiken? Door middel van slimme vragen aan de hand van financiële "
     "thema's helpen we je inzicht te krijgen in je vraagstuk en reiken we (financiële) "
     "instrumenten aan bij dat thema.",
     "Start de wegwijzer"),
    ("i-chat", "chatbot.html", "chatbot", "De AI-chatbot",
     "Ga in gesprek met een AI-chatbot die je helpt om tot het juiste (financiële) "
     "instrument te komen.",
     "Bekijk de demo"),
]


def bouw_home(b):
    m = b.m
    feiten = [
        "%d beslismomenten" % len(m.tab("beslismoment")),
        "%d instrumenten" % b.aantal_instrumenten,
        "%d financiële thema's" % len([t for t in b.facetten["thema"]
                                        if not t.startswith("Buiten de 13")]),
        "nog een demo",
    ]

    tegels = []
    for n, (ico, doel, sleutel, titel, tekst, meer) in enumerate(TEGELS, start=1):
        demo = sleutel == "chatbot"
        tegels.append(
            '<a class="tegel%s" href="%s">'
            '<span class="tegel__kop"><span class="tegel__icoon">%s</span>'
            '<span class="tegel__nummer" aria-hidden="true">%d</span></span>'
            '<span class="tegel__titel">%s</span>'
            '<p class="tegel__tekst">%s</p>'
            '<span class="tegel__voet">%s<span class="tegel__meer">%s %s</span></span>'
            "</a>"
            % (" tegel--demo" if demo else "", esc(doel), icon(ico, 24, 1.7), n,
               esc(titel), esc(tekst),
               chip(feiten[n - 1], "demo" if demo else "teal"),
               esc(meer), icon("i-arrow-right", 15, 1.9)))

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Verduurzaming Maatschappelijk Vastgoed</span>
  <h1 class="viewhead__title">Het Financieel Vastgoedkompas</h1>
  <div class="uitleg">
    <p>Verduurzamen van maatschappelijk vastgoed loopt zelden vast op techniek. Het loopt
      vast op geld: wie betaalt, uit welke pot, op welk moment in de begroting, en wie moet
      daar ja tegen zeggen. Het Kompas is gemaakt om dat navigeerbaar te maken.</p>
    <p>Het is een <strong>navigatie-instrument, geen kennisbank</strong>. Het brengt je van
      je eigen vraag naar het besluit dat voorligt, en pas daarna naar de instrumenten die
      daarbij horen. Kies hieronder waar je wilt beginnen.</p>
  </div>
</div>

<div class="tegels" style="margin-bottom:32px">%(tegels)s</div>

<div class="layout layout--2r">
  <section class="card" aria-labelledby="wat-kop">
    <div class="card__head">%(icoon_compass)s<h2 id="wat-kop">Hoe het Kompas denkt</h2></div>
    <div class="card__body">
      <div class="flow" style="margin-bottom:14px">
        <div class="flow__stap"><span class="label">1. Je situatie</span>
          <p>Waar je in het proces staat, en over welk financieel thema je vraag gaat.</p></div>
        <div class="flow__pijl">%(icoon_pijl)s</div>
        <div class="flow__stap"><span class="label">2. Het besluit</span>
          <p>Welk beslismoment voorligt, wie aan tafel zit en welke informatie je nodig hebt.</p></div>
        <div class="flow__pijl">%(icoon_pijl)s</div>
        <div class="flow__stap"><span class="label">3. Het instrument</span>
          <p>Pas dán wat je kunt gebruiken, en waarom dat bij jouw vraag past.</p></div>
      </div>
      <p class="small muted">Die volgorde is het verschil met een lijst met regelingen. Een
        instrument zonder besluit eromheen helpt niemand verder.</p>
    </div>
  </section>

  <section class="card" aria-labelledby="stand-kop">
    <div class="card__head">%(icoon_chart)s<h2 id="stand-kop">De stand van zaken</h2></div>
    <div class="card__body">
      <div class="cijferstrip" style="grid-template-columns:repeat(2,minmax(0,1fr))">%(cijfers)s</div>
      <p class="tiny muted" style="margin-top:14px">De processen komen uit datamodel
        %(versie)s, de instrumenten uit de longlist. Beide zijn concept.</p>
      <a class="btn btn--block" style="margin-top:10px" href="verantwoording.html">
        Wat is echt en wat is concept? %(icoon_pijl_klein)s</a>
    </div>
  </section>
</div>

<div class="verifieer" style="margin-top:24px">%(icoon_alert)s
  <span><strong>Dit is een conceptprototype.</strong> De %(aantal)d instrumenten in de
  catalogus zijn opgesteld op basis van vakkennis en nog niet geverifieerd; de processen,
  rollen en beslismomenten zijn een werkhypothese en niet vastgesteld. Gebruik deze site om
  te oordelen over de manier van navigeren, niet over de inhoud.</span>
</div>
""" % {
        "tegels": "".join(tegels),
        "cijfers": "".join(
            '<div class="cijfer"><span class="cijfer__getal">%s</span>'
            '<span class="cijfer__label">%s</span></div>' % (getal, esc(label))
            for getal, label in [
                (b.aantal_instrumenten, "instrumenten"),
                (len(b.facetten["categorie"]), "categorieën"),
                (len(m.tab("beslismoment")), "beslismomenten"),
                (len(b.fasen), "procesfasen"),
            ]),
        "aantal": b.aantal_instrumenten,
        "versie": esc(b.meta["versie"]),
        "icoon_compass": icon("i-compass", 17, 1.7),
        "icoon_chart": icon("i-chart", 17, 1.7),
        "icoon_pijl": icon("i-arrow-right", 18, 2),
        "icoon_pijl_klein": icon("i-arrow-right", 15, 1.9),
        "icoon_alert": icon("i-alert", 18, 1.8),
    }

    b.pagina("index.html", "Home",
             "Navigatie-instrument voor financiële besluitvorming rond de verduurzaming "
             "van maatschappelijk vastgoed.",
             hoofd, nav="")


# ====================================================================
# De financiële wegwijzer
# ====================================================================
# De dertien thema's van het projectplan, gebundeld tot vijf richtingen.
# Deze bundeling is redactioneel: hij vertaalt de vraag zoals iemand hem
# stelt naar het thema zoals het model hem noemt.
RICHTINGEN = [
    ("kosten", "i-chart", "Wat gaat het kosten, en wat levert het op?",
     "Je wilt weten wat de opgave kost over de levensduur, wat uitstel kost, "
     "of hoe varianten zich tot elkaar verhouden.",
     ["TCO", "Investeringsopgave", "MKBA", "Indexatie"]),
    ("betalen", "i-euro", "Hoe gaan we het betalen?",
     "Je zoekt dekking: een subsidie, een lening, een fonds of een constructie "
     "waarmee de investering rond komt.",
     ["Subsidies", "Buiten de 13 thema's (financiering, constructies, overig)"]),
    ("begroting", "i-doc", "Hoe verwerk ik het in de begroting?",
     "Je vraag gaat over de gemeentelijke huishouding: activeren, afschrijven, "
     "reserves en voorzieningen, het investeringsplan of de kadernota.",
     ["Begroting", "MIP", "Reserve vs. voorziening", "Afschrijvingstermijnen",
      "Voorzieningenbeleid", "Financiële werking gemeente"]),
    ("huur", "i-building", "Wat vragen we aan de gebruiker van het pand?",
     "Je vraag gaat over de huurprijs, de doorbelasting of de relatie met de "
     "vereniging, school of instelling die het gebouw gebruikt.",
     ["Kostprijsdekkende huur"]),
    ("fiscaal", "i-scale", "Wat betekent dit fiscaal?",
     "Je vraag gaat over btw, compensatie, vennootschapsbelasting of andere "
     "heffingen die de businesscase raken.",
     ["BTW/fiscaliteit"]),
]


def bouw_wegwijzer(b):
    # Alleen richtingen waarvan de thema's ook echt in de catalogus staan.
    aanwezig = set(b.facetten["thema"])
    richtingen = []
    for sleutel, ico, vraag, uitleg, themas in RICHTINGEN:
        echt = [t for t in themas if t in aanwezig]
        if not echt:
            continue
        richtingen.append({
            "code": sleutel, "icoon": ico, "titel": vraag, "uitleg": uitleg,
            "themas": echt,
            "aantal": sum(b.facetten["thema"][t] for t in echt),
        })
    ontbrekend = aanwezig - {t for r in richtingen for t in r["themas"]}
    if ontbrekend:
        print("  waarschuwing: thema's zonder richting: %s" % ", ".join(sorted(ontbrekend)))

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">De financiële wegwijzer</span>
  <h1 class="viewhead__title">Waar gaat je vraag eigenlijk over?</h1>
  <p class="viewhead__sub">Weet je nog niet goed over welk financieel thema je vraag gaat,
    of waar je hulp bij kunt gebruiken? Een paar vragen brengen je naar het thema dat erbij
    hoort, en daarna naar de instrumenten die bij dat thema horen.</p>
</div>

<div class="layout layout--3">
  <div class="stack">
    <section class="card" aria-labelledby="w-profiel-titel">
      <div class="card__body">
        <h2 id="w-profiel-titel" class="panel-title">%(icoon_pin)s Jouw vraag</h2>
        <dl class="deflist" id="w-profiel"></dl>
        <hr class="divider">
        <button type="button" class="btn btn--block" data-action="w-reset">%(icoon_refresh)s Opnieuw beginnen</button>
      </div>
    </section>
    <section class="card" aria-labelledby="w-waarom-titel">
      <div class="card__body">
        <h2 id="w-waarom-titel" class="panel-title">%(icoon_info)s Waarom deze vragen?</h2>
        <p class="small muted">Het projectplan onderscheidt dertien financiële thema's. Die
          termen gebruikt niemand als hij een vraag stelt. Deze wegwijzer vertaalt de vraag
          zoals je hem stelt naar het thema zoals het model hem noemt — en laat zien welke
          vertaalslag hij maakt.</p>
      </div>
    </section>
  </div>

  <section class="card" aria-labelledby="w-vraag-titel">
    <div class="card__head">
      <h2 id="w-vraag-titel">Wegwijzer</h2>
      <span class="small muted" style="margin-left:auto" id="w-voortgang" aria-live="polite"></span>
    </div>
    <div class="card__body">
      <div class="d-stappen" id="w-stappen"></div>
      <div id="w-vraag"></div>
      <div id="w-resultaat"></div>
    </div>
  </section>

  <div class="stack">
    <section class="card detailpanel" aria-labelledby="w-zij-titel" aria-live="polite">
      <div class="card__head"><h2 id="w-zij-titel">Wat dit oplevert</h2></div>
      <div class="card__body" id="w-zijpaneel"></div>
    </section>
  </div>
</div>
""" % {
        "icoon_pin": icon("i-pin", 16),
        "icoon_refresh": icon("i-refresh", 15, 1.8),
        "icoon_info": icon("i-info", 16),
    }

    b.pagina("wegwijzer.html", "Wegwijzer",
             "Een paar vragen brengen je naar het financiële thema waar je vraag over gaat, "
             "en naar de instrumenten die daarbij horen.",
             hoofd, nav="wegwijzer", kruimels=[("Wegwijzer", None)],
             scripts=["assets/kompas-catalogus.js", "assets/wegwijzer.js"],
             databloks=[("wegwijzerdata", {"richtingen": richtingen})])


# ====================================================================
# De AI-chatbot – demo
# ====================================================================
# Het gesprek is geschreven, niet gegenereerd. Het eindigt bij echte
# instrumenten uit de catalogus; hun codes worden bij het bouwen
# gecontroleerd, zodat de demo niet naar iets wijst dat niet bestaat.
CHATGESPREK = [
    ("bot", "Hoi. Vertel in je eigen woorden waar je tegenaan loopt — ik zoek uit "
            "welk financieel instrument daarbij hoort."),
    ("ik", "We willen de sporthal verduurzamen, maar er is geen budget voor in de begroting."),
    ("bot", "Helder. Twee dingen bepalen wat er kan. Ten eerste: van wie is het pand? "
            "En ten tweede: zit je al in een project, of nog in de verkenning?"),
    ("ik", "Het pand is van een stichting die subsidie van ons krijgt. We zijn aan het verkennen."),
    ("bot", "Dan val je onder <strong>eigenaar met subsidierelatie</strong>. Dat scheelt: een "
            "deel van de gemeentelijke technieken valt af, maar er komen sportspecifieke "
            "regelingen bij. Gaat je vraag over dekking vinden, of over hoe je het in de "
            "begroting verwerkt?"),
    ("ik", "Dekking vinden."),
    ("bot", "Dan is je thema <strong>Subsidies</strong>. In de catalogus staan daar %(aantal)d "
            "instrumenten onder die voor sportvastgoed relevant zijn. Deze zou ik eerst "
            "bekijken:"),
]

# De instrumenten waar het gesprek op uitkomt.
CHATINSTRUMENTEN = ["L-0057", "L-0058", "L-0062", "L-0061"]


def bouw_chatbot(b):
    op_code = {i["code"]: i for i in b.catalogus}
    ontbreekt = [c for c in CHATINSTRUMENTEN if c not in op_code]
    if ontbreekt:
        sys.exit("FOUT: de chatbotdemo verwijst naar onbekende instrumenten: %s"
                 % ", ".join(ontbreekt))

    sport = [i for i in b.catalogus if i.get("subcategorie") == "Sport"]
    gesprek = []
    for wie, tekst in CHATGESPREK:
        gesprek.append({"wie": wie, "tekst": tekst % {"aantal": len(sport)}})

    instrumenten = [{
        "code": c,
        "naam": op_code[c]["naam"],
        "omschrijving": op_code[c].get("omschrijving", ""),
        "uitvoerder": op_code[c].get("uitvoerder", ""),
    } for c in CHATINSTRUMENTEN]

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">De AI-chatbot</span>
  <h1 class="viewhead__title">Ga in gesprek over je vraagstuk</h1>
  <p class="viewhead__sub">Een chatbot die je in gewone taal naar het juiste financiële
    instrument brengt — je hoeft niet te weten hoe het model de dingen noemt.</p>
</div>

<div class="verifieer" style="border-color:#ddc9da;background:var(--vmv-purple-light)">
  %(icoon_info)s
  <span><strong>Dit is een demo, nog geen werkende chatbot.</strong> Er zit nog geen
  taalmodel achter: het gesprek hieronder is geschreven. Het laat zien hoe het zou werken
  en waar het op uit zou komen, zodat we eerst de vraag kunnen beantwoorden of we dit
  willen — voordat er een API-sleutel, een server en kosten aan te pas komen.</span>
</div>

<div class="layout layout--2r">
  <section class="card" aria-labelledby="chat-kop">
    <div class="card__head">%(icoon_chat)s<h2 id="chat-kop">Voorbeeldgesprek</h2>
      <span class="chip chip--demo" style="margin-left:auto">demo</span>
    </div>
    <div class="card__body">
      <div class="chatvenster">
        <div class="conversation" id="chat-verloop" aria-live="polite"></div>
        <div class="chat-suggestie" id="chat-suggestie"></div>
        <div class="chat-klaar" id="chat-klaar"></div>
      </div>
    </div>
  </section>

  <div class="stack">
    <section class="card" aria-labelledby="nodig-kop">
      <div class="card__head">%(icoon_bulb)s<h2 id="nodig-kop">Wat is hiervoor nodig?</h2></div>
      <div class="card__body">
        <p class="small">Een echte chatbot kan niet op deze site draaien. Een statische site
          kan geen sleutel bewaren zonder hem weg te geven aan iedere bezoeker. Er is dus
          een kleine server bij nodig die de sleutel vasthoudt en het taalmodel aanroept.</p>
        <hr class="divider">
        <dl class="deflist">
          <div><dt>Hosting</dt><dd>Een plek met serverfuncties, bijvoorbeeld Netlify of
            Azure. De site verhuist dan van GitHub Pages.</dd></div>
          <div><dt>Sleutel</dt><dd>Een API-sleutel bij een aanbieder van taalmodellen, die
            op de server blijft en nooit in de pagina komt.</dd></div>
          <div><dt>Kosten</dt><dd>Per gesprek, niet per maand. Een paar cent per vraag,
            afhankelijk van het model en de lengte van het antwoord.</dd></div>
          <div><dt>Inhoud</dt><dd>De catalogus als bron, zodat de bot alleen antwoorden geeft
            die uit deze %(aantal)d instrumenten komen en niets verzint.</dd></div>
          <div><dt>Gevolg</dt><dd>De offline versie werkt dan niet meer: zonder internet
            geen gesprek.</dd></div>
        </dl>
      </div>
    </section>

    <section class="card" aria-labelledby="alt-kop">
      <div class="card__head">%(icoon_compass)s<h2 id="alt-kop">Kan het ook zonder?</h2></div>
      <div class="card__body">
        <p class="small muted">Ja. De <a href="wegwijzer.html">financiële wegwijzer</a> doet
          hetzelfde werk met vaste vragen in plaats van vrije tekst: hij brengt je van je
          vraag naar een thema en daarna naar instrumenten. Hij kost niets, werkt offline en
          verzint nooit iets. Wat hij mist is dat je je vraag in je eigen woorden kunt
          stellen.</p>
      </div>
    </section>
  </div>
</div>
""" % {
        "aantal": b.aantal_instrumenten,
        "icoon_chat": icon("i-chat", 17, 1.7),
        "icoon_info": icon("i-info", 18, 1.8),
        "icoon_bulb": icon("i-bulb", 17, 1.7),
        "icoon_compass": icon("i-compass", 17, 1.7),
    }

    b.pagina("chatbot.html", "AI-chatbot",
             "Een uitgewerkte demo van een chatbot die naar het juiste financiële "
             "instrument leidt. Nog geen werkend taalmodel.",
             hoofd, nav="chatbot", kruimels=[("AI-chatbot", None)],
             scripts=["assets/chatbot.js"],
             databloks=[("chatdata", {"gesprek": gesprek, "instrumenten": instrumenten})])


# ====================================================================
# De keuzepagina op de root van de Pages-site
# ====================================================================
EERDERE_VERSIES = [
    ("archetypen-vijf.html", "Vijf archetypen",
     "De eerste verkenning: opgavekompas, instrumentenbibliotheek, routeplanner, "
     "persoonlijke adviseur en financiële controlekamer naast elkaar.",
     "september 2026"),
    ("navigatieconcepten.html", "Drie navigatieconcepten",
     "Routeplanner, metrokaart door rollen en beslismomentenkaart, met een gedeelde "
     "context die tussen de drie meereist.",
     "september 2026"),
    ("archetypen-datamodel.html", "Archetypen op het datamodel",
     "Dezelfde archetypen, maar gevuld uit het datamodel in plaats van met "
     "hand-verzonnen voorbeelden.",
     "oktober 2026"),
]


def bouw_keuzepagina(b):
    """De voorpagina van de Pages-site.

    GitHub Pages serveert hier vanaf de repo-root, en daar staan ook de drie
    eerdere prototypes. Deze pagina wijst de weg in plaats van bezoekers op de
    oudste versie te laten landen.
    """
    versies = "".join(
        '<a class="linklist__btn" href="%s"><span>%s</span>'
        '<span class="linklist__meta">%s · %s</span>'
        '<span class="arrow">%s</span></a>'
        % (esc(doel), esc(titel), esc(tekst), esc(wanneer), icon("i-arrow-right", 16, 1.8))
        for doel, titel, tekst, wanneer in EERDERE_VERSIES)

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Verduurzaming Maatschappelijk Vastgoed</span>
  <h1 class="viewhead__title">Financieel Vastgoedkompas</h1>
  <p class="viewhead__sub">Een werkplaats met prototypes van het Kompas. De huidige versie
    staat hieronder; daaronder staan de eerdere, die onveranderd blijven zodat je kunt
    vergelijken hoe het idee zich ontwikkeld heeft.</p>
</div>

<a class="tegel" href="site/index.html" style="margin-bottom:28px">
  <span class="tegel__kop"><span class="tegel__icoon">%(icoon_compass)s</span>
    <span class="chip chip--teal" style="margin-left:auto">huidige versie</span></span>
  <span class="tegel__titel">Het Financieel Vastgoedkompas</span>
  <p class="tegel__tekst">Vier ingangen: de processen rond financiële besluitvorming, een
    catalogus van %(aantal)d instrumenten, een financiële wegwijzer langs de thema's, en een
    demo van een AI-chatbot.</p>
  <span class="tegel__voet"><span class="tegel__meer">Open de site %(icoon_pijl)s</span></span>
</a>

<section class="card" aria-labelledby="eerder-kop">
  <div class="card__head">%(icoon_doc)s<h2 id="eerder-kop">Eerdere versies</h2></div>
  <div class="card__body">
    <div class="linklist">%(versies)s</div>
    <p class="tiny muted" style="margin-top:12px">Elk van deze prototypes is één
      zelfstandig HTML-bestand dat ook zonder internet werkt. Ze zijn bevroren: ze
      veranderen niet meer mee met de huidige versie.</p>
  </div>
</section>

<div class="verifieer" style="margin-top:24px">%(icoon_alert)s
  <span><strong>Conceptprototypes.</strong> De inhoud is deels verzonnen en deels nog niet
  geverifieerd, en het onderliggende model is niet vastgesteld. Bedoeld om de manier van
  navigeren te beoordelen, niet om beslissingen op te baseren.</span>
</div>
""" % {
        "aantal": b.aantal_instrumenten,
        "versies": versies,
        "icoon_compass": icon("i-compass", 24, 1.7),
        "icoon_doc": icon("i-doc", 17, 1.7),
        "icoon_pijl": icon("i-arrow-right", 15, 1.9),
        "icoon_alert": icon("i-alert", 18, 1.8),
    }

    # Deze pagina staat náást site/, dus de assets zitten één map dieper
    # en de hoofdnavigatie wijst de site in.
    b.pagina("index.html", "Financieel Vastgoedkompas",
             "Prototypes van het Financieel Vastgoedkompas, gebouwd binnen het programma "
             "Verduurzaming Maatschappelijk Vastgoed.",
             hoofd, nav="", basis="site/", wortel=True)


# ====================================================================
# Linkcontrole: een multipaginasite faalt vooral op doodlopende links
# ====================================================================
LINKPAT = re.compile(r'(?:href|src)="([^"]+)"')

# Pagina's waar het anker door JavaScript wordt afgehandeld in plaats van
# naar een element te wijzen.
DYNAMISCHE_ANKERS = {"processen.html"}


def controleer_links():
    """Elke interne link moet een bestaand bestand en anker raken.

    Alleen HTML wordt doorzocht: in de JavaScript staan href-waarden als
    losse stukjes string, die hier niets betekenen. Het gedrag daarvan
    toetsen we in de browser.
    """
    paginas = []
    for wortel, _, bestanden in os.walk(UIT):
        for naam in bestanden:
            if naam.endswith(".html"):
                paginas.append(os.path.join(wortel, naam))

    ankers = {}
    for pad in paginas:
        with open(pad, encoding="utf-8") as fh:
            ankers[pad] = set(re.findall(r'\sid="([^"]+)"', fh.read()))

    fouten, gecontroleerd = [], 0
    for pad in paginas:
        with open(pad, encoding="utf-8") as fh:
            tekst = fh.read()
        rel = os.path.relpath(pad, UIT)
        for doel in LINKPAT.findall(tekst):
            if doel.startswith(("http://", "https://", "mailto:", "data:")):
                continue
            if doel.startswith("#"):
                gecontroleerd += 1
                if len(doel) > 1 and doel[1:] not in ankers[pad]:
                    fouten.append("%s: anker %s bestaat niet" % (rel, doel))
                continue
            gecontroleerd += 1
            bestand = doel.split("?")[0].split("#")[0]
            anker = doel.split("#")[1] if "#" in doel else ""
            if not bestand:
                continue
            vol = os.path.normpath(os.path.join(os.path.dirname(pad), bestand))
            if not os.path.exists(vol):
                fouten.append("%s: %s bestaat niet" % (rel, doel))
            elif (anker and vol in ankers
                  and os.path.basename(vol) not in DYNAMISCHE_ANKERS
                  and anker not in ankers[vol]):
                fouten.append("%s: %s heeft geen anker %s" % (rel, bestand, anker))
    return gecontroleerd, fouten


# ====================================================================
# Hoofdprogramma
# ====================================================================
def main():
    args = sys.argv[1:]

    ruw = K.lees_bron()
    data = K.kleed_uit(ruw, K.TABELLEN_SITE)
    print("bron        : %s (v%s, %s)"
          % (os.path.basename(K.BRON), ruw["_meta"]["versie"].lstrip("v"), ruw["_meta"]["datum"]))
    print("tabellen    : %d" % len(data))
    print("records     : %d" % sum(len(v) for v in data.values()))

    gecontroleerd, fouten = K.controleer(data)
    print("verwijzingen: %d gecontroleerd" % gecontroleerd)
    if fouten:
        print("GEBROKEN VERWIJZINGEN: %d" % len(fouten))
        for f in fouten[:25]:
            print("   " + f)
        return 1
    print("              alle verwijzingen kloppen")

    if "--controleer" in args:
        return 0

    if "--schoon" in args:
        for map_ in GEGENEREERD:
            pad = os.path.join(UIT, map_)
            if os.path.isdir(pad):
                shutil.rmtree(pad)
        for naam in os.listdir(UIT):
            if naam.endswith(".html"):
                os.remove(os.path.join(UIT, naam))
        print("schoon      : gegenereerde pagina's verwijderd")

    model = K.Model(data)
    domein = {t: ruw["tabellen"][t].get("domein", "")
              for t in data if t in ruw["tabellen"]}
    longlist = K.lees_longlist()
    print("catalogus   : %d instrumenten uit %s"
          % (len(longlist["instrumenten"]), longlist["_meta"]["bron"]))
    b = Bouwer(model, ruw["_meta"], longlist, domein, gecontroleerd)
    b.bereken()

    # Data-assets eerst: de pagina's verwijzen ernaar.
    for naam, inhoud in [("kompas-fonts.css", bouw_fonts_css()),
                         ("kompas-namen.js", bouw_namen_js(b)),
                         ("kompas-catalogus.js", bouw_catalogus_js(b)),
                         ("kompas-model.js", bouw_model_js(b))]:
        with open(os.path.join(ASSETS, naam), "w", encoding="utf-8") as fh:
            fh.write(inhoud)
        print("asset       : %-18s %6.1f kB" % (naam, len(inhoud.encode()) / 1024))

    # Pagina's
    for code in [x["beslismoment_code"] for x in model.tab("beslismoment")]:
        Beslismomentpagina(b, code).bouw()
    for maker in PAGINAMAKERS:
        maker(b)

    print("pagina's    : %d" % len(b.geschreven))
    bytes_totaal = sum(os.path.getsize(os.path.join(UIT, p)) for p in b.geschreven)
    print("omvang      : %.1f kB totaal, gemiddeld %.1f kB per pagina"
          % (bytes_totaal / 1024, bytes_totaal / 1024 / len(b.geschreven)))

    if "--links" in args:
        n, linkfouten = controleer_links()
        print("links       : %d gecontroleerd" % n)
        if linkfouten:
            print("GEBROKEN LINKS: %d" % len(linkfouten))
            for f in linkfouten[:40]:
                print("   " + f)
            return 1
        print("              alle links kloppen")
    return 0


PAGINAMAKERS = [bouw_home, bouw_processen, bouw_catalogus, bouw_wegwijzer,
                bouw_chatbot, bouw_beslismomenten_index, bouw_verantwoording,
                bouw_keuzepagina]


if __name__ == "__main__":
    sys.exit(main())
