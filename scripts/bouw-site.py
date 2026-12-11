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
import math
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kompasdata as K  # noqa: E402
import leerlab as LL  # noqa: E402

UIT = os.path.join(K.WORTEL, "site")
ASSETS = os.path.join(UIT, "assets")
HIER_FONTS = os.path.join(K.WORTEL, "scripts", "fonts")

# Mappen die dit script zelf vult. --schoon leegt alleen deze.
GEGENEREERD = ["instrument", "rol"]

# De navigatie volgt de vier ingangen van de homepage.
SITENAV = [
    ("", "index.html", "Home"),
    ("processen", "processen.html", "Processen"),
    ("rollen", "rollen.html", "Rollen"),
    ("catalogus", "catalogus.html", "Catalogus"),
    ("wegwijzer", "wegwijzer.html", "Wegwijzer"),
    ("chatbot", "chatbot.html", "AI-chatbot"),
    ("verantwoording", "verantwoording.html", "Verantwoording"),
]

# De versie van deze site zelf; de bronnen dragen hun eigen versie.
SITEVERSIE = "0.3"
SITEDATUM = "10 december 2026"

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


def eerste_zin(tekst, maxlengte=110):
    """De eerste zin van een beschrijving, voor op de tegel."""
    t = " ".join(str(tekst or "").split())
    zin = re.split(r"(?<=[.!?])\s", t)[0] if t else ""
    if len(zin) > maxlengte:
        zin = zin[:maxlengte].rsplit(" ", 1)[0] + "…"
    return zin


ACCENTEN = str.maketrans("áàâäéèêëíìîïóòôöúùûüç", "aaaaeeeeiiiioooouuuuc")


def naamslug(tekst):
    """Een leesbare bestandsnaam uit een instrument- of rolnaam."""
    s_ = str(tekst or "").lower().translate(ACCENTEN)
    s_ = s_.replace("&", " en ").replace("€", " euro ")
    s_ = re.sub(r"[^a-z0-9]+", "-", s_).strip("-")
    return (s_ or "instrument")[:70].rstrip("-")


# Iconen die de gedeelde JavaScript op elke pagina kan tekenen; die moeten
# altijd in de sprite blijven, ook als de HTML ze niet noemt.
KERNICONEN = {"i-arrow-right", "i-check", "i-info", "i-trash"}

# Iconen die een paginascript pas in de browser tekent.
SCRIPTICONEN = {
    "assets/catalogus.js": {"i-alert", "i-bookmark", "i-chevron-down", "i-close",
                            "i-link", "i-search", "i-external"},
    "assets/chatbot.js": {"i-arrow-right", "i-refresh"},
    "assets/wegwijzer.js": {"i-alert", "i-arrow-right", "i-info", "i-check"},
    "assets/processen.js": {"i-arrow-right", "i-info", "i-users"},
    "assets/routeplanner.js": {"i-arrow-right", "i-info"},
}

SPRITEPLEK = "<!--sprite-->"

SYMBOOL = re.compile(r'^\s*<g id="(i-[a-z0-9-]+)">.*</g>\s*$')


def ontleed_sprite(tekst):
    """De sprite uit elkaar: kop, de regels per icoon, staart.

    De site heeft 49 iconen, een pagina gebruikt er een stuk of vijftien. Bij
    honderden instrumentpagina's scheelt het uitdunnen enkele megabytes.
    """
    regels = tekst.split("\n")
    kop, staart, symbolen = [], [], {}
    for regel in regels:
        m = SYMBOOL.match(regel)
        if m:
            symbolen[m.group(1)] = regel
        elif symbolen:
            staart.append(regel)
        else:
            kop.append(regel)
    if not symbolen:
        sys.exit("FOUT: geen iconen gevonden in assets/sprite.html")
    return "\n".join(kop), symbolen, "\n".join(staart)


class Bouwer:
    def __init__(self, longlist, navstructuur, navinstrumenten, rollen):
        self.longlist = longlist
        self.navstructuur = navstructuur
        self.navinstrumenten = navinstrumenten
        self.rollenbron = rollen
        with open(os.path.join(ASSETS, "sprite.html"), encoding="utf-8") as fh:
            self.sprite = fh.read().strip()
        self.spritedelen = ontleed_sprite(self.sprite)
        self.geschreven = []

    # ----------------------------------------------------------------
    # Schil
    # ----------------------------------------------------------------
    def sprite_voor(self, html_tekst, scripts):
        """Alleen de iconen die deze pagina werkelijk gebruikt.

        Wat in de HTML staat vinden we terug aan <use href="#i-...">. Wat een
        paginascript pas in de browser tekent staat in SCRIPTICONEN, en de
        gedeelde kompas.js tekent altijd KERNICONEN.
        """
        kop, symbolen, staart = self.spritedelen
        nodig = set(KERNICONEN) | set(re.findall(r'href="#(i-[a-z0-9-]+)"', html_tekst))
        for naam in scripts:
            nodig |= SCRIPTICONEN.get(naam, set())
        onbekend = nodig - set(symbolen)
        if onbekend:
            sys.exit("FOUT: icoon ontbreekt in de sprite: %s" % ", ".join(sorted(onbekend)))
        regels = [regel for naam, regel in symbolen.items() if naam in nodig]
        return "\n".join([kop] + regels + [staart])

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
        html_tekst = PAGINA % {
            "titel": esc(volledig),
            "bodyattr": bodyattr,
            "beschrijving": esc(beschrijving),
            "b": b,
            "sprite": SPRITEPLEK,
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
            "versie": esc(SITEVERSIE),
            "datum": esc(SITEDATUM),
            "data": datahtml,
            "scripts": scripthtml,
        }
        html_tekst = html_tekst.replace(SPRITEPLEK, self.sprite_voor(html_tekst, scripts))
        return self.schrijf(pad, html_tekst, wortel=wortel)


    # ----------------------------------------------------------------
    # Afgeleide gegevens, één keer berekend
    # ----------------------------------------------------------------
    def bereken(self):
        """Afgeleide gegevens die meerdere pagina's nodig hebben."""
        # De catalogus draait op twee bronnen, niet op het datamodel:
        # de 628 uit de longlist en de 37 met bronlink uit het navigatiemodel.
        # Ze blijven uit elkaar te houden aan het veld `herkomst`.
        self.subthema_van = {s["code"]: s
                             for h in self.navstructuur["hoofdthemas"]
                             for s in h["subthemas"]}
        self.hoofdthema_van = {h["code"]: h for h in self.navstructuur["hoofdthemas"]}

        self.catalogus = []
        for i in self.longlist["instrumenten"]:
            rec = dict(i, herkomst="longlist")
            rec["subthemas"] = subthemas_van(i)
            rec["hoofdthemas"] = sorted({self.subthema_van[t]["hoofdthema"]
                                         for t in rec["subthemas"]})
            self.catalogus.append(rec)
        for i in self.navinstrumenten["instrumenten"]:
            rec = dict(i, herkomst="navigatiemodel",
                       omschrijving=eerste_zin(i["beschrijving"]),
                       soort=i["categorie"])
            rec.pop("categorie", None)
            rec["subthemas"] = [i["subthema"]]
            rec["hoofdthemas"] = [i["hoofdthema"]]
            self.catalogus.append(rec)

        # Een leesbaar, stabiel adres per instrument. Bij gelijke namen wint
        # de eerste; de volgende krijgt zijn code erachter.
        gebruikt = {}
        for i in self.catalogus:
            kaal = naamslug(i["naam"])
            if kaal in gebruikt:
                kaal = "%s-%s" % (kaal, i["code"].lower())
            gebruikt[kaal] = i["code"]
            i["slug"] = kaal
            i["pad"] = "instrument/%s.html" % kaal

        self.instrument_van_code = {i["code"]: i for i in self.catalogus}
        self.aantal_instrumenten = len(self.catalogus)
        self.aantal_met_bronlink = sum(1 for i in self.catalogus
                                       if i["herkomst"] == "navigatiemodel")
        self.zonder_subthema = [i for i in self.catalogus if not i["subthemas"]]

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
            if i.get("categorie"):
                self.subcategorie_van.setdefault(i["categorie"], set()).add(i["subcategorie"])

        # Welke instrumenten bij welk subthema horen; de wegwijzer telt hierop.
        self.per_subthema = {code: [] for code in self.subthema_van}
        for i in self.catalogus:
            for t in i["subthemas"]:
                self.per_subthema[t].append(i)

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
        conceptprototype versie %(versie)s (%(datum)s) · gebouwd binnen het programma
        Verduurzaming Maatschappelijk Vastgoed.</p>
      <p class="tiny muted">De inhoud komt uit bronnen die nog niet allemaal zijn
        vastgesteld. Gebruik deze site om de navigatie te beoordelen, niet om beslissingen
        op te baseren.</p>
    </div>
    <div class="sitefoot__links">
      <a href="%(b)sverantwoording.html">Verantwoording en herkomst</a>
      <a href="%(b)srollen.html">Rollen</a>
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
# Van subthema naar catalogus
# ====================================================================
# De wegwijzer vraagt naar hoofdthema en subthema uit het navigatiemodel. De
# 628 instrumenten uit de longlist kennen die indeling niet: zij hebben een
# eigen categorie, subcategorie en financieel thema. Die koppeling bestaat
# nergens in de data en is hieronder met de hand gelegd.
#
# Dat is een redactionele keuze, geen gegeven. Daarom staat deze tabel
# integraal op de verantwoordingspagina, met de aantallen erbij, zodat hij
# te lezen en te corrigeren is.
#
# Een instrument hoort bij een subthema als zijn categorie in `categorieen`
# staat, of zijn categorie+subcategorie in `subcategorieen`, of zijn
# financieel thema in `themas`. De 37 instrumenten uit het navigatiemodel
# dragen hun subthema uit de bron en lopen hier niet doorheen.
SUBTHEMA_NAAR_CATALOGUS = {
    "T01": {
        "subcategorieen": [("Beleid en sturing", "Voorzieningenbeleid"),
                           ("Beleid en sturing", "Organisatie")],
        "themas": ["Voorzieningenbeleid"],
        "toelichting": "Vastgoedbeleid is in de longlist de categorie Beleid en sturing "
                       "plus het thema Voorzieningenbeleid.",
    },
    "T02": {
        "categorieen": ["Technisch en portefeuille-instrumenten"],
        "subcategorieen": [("Gemeentelijk-financiële techniek", "MIP en programmering")],
        "themas": ["MIP"],
        "toelichting": "Portefeuillemanagement valt samen met de portefeuille-instrumenten "
                       "en het meerjareninvesteringsprogramma.",
    },
    "T03": {
        "subcategorieen": [("Afwegingsmethoden", "Financieel")],
        "themas": ["TCO"],
        "toelichting": "Life cycle costing en TCO is in de longlist een eigen thema; de "
                       "financiële afwegingsmethoden horen er direct bij.",
    },
    "T04": {
        "subcategorieen": [("Gemeentelijk-financiële techniek", "Activeren en afschrijven"),
                           ("Gemeentelijk-financiële techniek", "Reserves en voorzieningen")],
        "themas": ["Afschrijvingstermijnen", "Reserve vs. voorziening"],
        "toelichting": "De BBV-richtlijnen gaan over activeren, afschrijven en de keuze "
                       "tussen reserve en voorziening.",
    },
    "T05": {
        "subcategorieen": [("Beleid en sturing", "Organisatie")],
        "themas": ["Financiële werking gemeente"],
        "toelichting": "Kaderstelling en interne beheersing raken de organisatie en de "
                       "financiële werking van de gemeente.",
    },
    "T06": {
        "subcategorieen": [("Gemeentelijk-financiële techniek", "Begroting en sturing")],
        "themas": ["Begroting"],
        "toelichting": "De planning- en controlcyclus is in de longlist de begroting en "
                       "de sturing daarop.",
    },
    "T07": {
        "themas": ["Financiële werking gemeente"],
        "toelichting": "Besluitvorming heeft in de longlist geen eigen categorie; het "
                       "dichtstbijzijnde is het thema Financiële werking gemeente. Dit "
                       "subthema overlapt daarom sterk met Kaderstelling.",
    },
    "T08": {
        "subcategorieen": [("Afwegingsmethoden", "Maatschappelijk")],
        "themas": ["MKBA"],
        "toelichting": "Haalbaarheidsstudies zijn in de longlist de maatschappelijke "
                       "afwegingsmethoden en de MKBA.",
    },
    "T09": {
        "subcategorieen": [("Financiering en kapitaal", "Garanties en borg")],
        "toelichting": "De longlist kent geen risicomanagement als eigen onderwerp. Wat "
                       "er het dichtst bij komt zijn garanties en borgstellingen. Dit "
                       "subthema levert daarom weinig op.",
    },
    "T10": {
        "subcategorieen": [("Gemeentelijk-financiële techniek", "MIP en programmering")],
        "themas": ["MIP", "Investeringsopgave"],
        "toelichting": "Projectbeheersing loopt in de longlist via het "
                       "meerjareninvesteringsprogramma en de investeringsopgave.",
    },
    "T11": {
        "categorieen": ["Inkoop en aanbesteden"],
        "toelichting": "Eén op één: de categorie Inkoop en aanbesteden.",
    },
    "T12": {
        "categorieen": ["Fiscaal"],
        "themas": ["BTW/fiscaliteit"],
        "toelichting": "Eén op één: de categorie Fiscaal en het thema BTW/fiscaliteit.",
    },
    "T13": {
        "categorieen": ["Staatssteun en juridisch kader"],
        "toelichting": "Juridische kaders zijn in de longlist staatssteun en het "
                       "juridisch kader.",
    },
    "T14": {
        "categorieen": ["Wet- en regelgeving als driver"],
        "toelichting": "De kwaliteitskaders uit het bouwbesluit vallen in de longlist "
                       "onder wet- en regelgeving als driver.",
    },
    "T15": {
        "subcategorieen": [("Financiering en kapitaal", "Constructies")],
        "toelichting": "Samenwerkingsvormen zitten in de longlist verweven in de "
                       "financieringsconstructies; een eigen onderwerp is er niet.",
    },
    "T16": {
        "subcategorieen": [("Huur en exploitatie", "Contractvormen")],
        "categorieen": ["Staatssteun en juridisch kader"],
        "toelichting": "Samenwerkingscontracten zijn in de longlist de contractvormen, "
                       "met het juridisch kader eromheen.",
    },
    "T17": {
        "subcategorieen": [("Huur en exploitatie", "Bekostiging en subsidie"),
                           ("Huur en exploitatie", "Indexatie")],
        "themas": ["Indexatie"],
        "toelichting": "Exploitatielasten en -baten zijn de bekostiging van de "
                       "exploitatie en de indexatie daarvan.",
    },
    "T18": {
        "subcategorieen": [("Huur en exploitatie", "Huurprijsmodellen")],
        "themas": ["Kostprijsdekkende huur"],
        "toelichting": "Eén op één: de huurprijsmodellen en het thema kostprijsdekkende huur.",
    },
    "T19": {
        "subcategorieen": [("Gemeentelijk-financiële techniek", "Reserves en voorzieningen")],
        "themas": ["Reserve vs. voorziening", "Afschrijvingstermijnen"],
        "toelichting": "Meerjarenonderhoud draait in de longlist om de onderhouds"
                       "voorziening en de afschrijvingstermijnen.",
    },
    "T20": {
        "categorieen": ["Technisch en portefeuille-instrumenten"],
        "themas": ["Investeringsopgave"],
        "toelichting": "De duurzaamheidsinvesteringen zijn in de longlist de "
                       "investeringsopgave en de technische instrumenten.",
    },
    "T21": {
        "subcategorieen": [("Financiering en kapitaal", "Constructies")],
        "toelichting": "Eén op één: de financieringsconstructies.",
    },
    "T22": {
        "subcategorieen": [("Financiering en kapitaal", "Leningen"),
                           ("Financiering en kapitaal", "Garanties en borg")],
        "toelichting": "Kapitaalmarktfinanciering zijn in de longlist de leningen, met "
                       "de garanties en borgstellingen erbij.",
    },
    "T23": {
        "categorieen": ["Subsidies en regelingen"],
        "themas": ["Subsidies"],
        "toelichting": "Eén op één: de categorie Subsidies en regelingen.",
    },
    "T24": {
        "subcategorieen": [("Subsidies en regelingen", "Rijk algemeen")],
        "toelichting": "Rijksmiddelen en impulsregelingen zijn de rijkssubsidies binnen "
                       "de categorie Subsidies en regelingen.",
    },
}


def subthemas_van(instrument):
    """Welke subthema's uit het navigatiemodel bij een longlist-instrument horen."""
    cat = instrument.get("categorie")
    sub = (cat, instrument.get("subcategorie"))
    thema = instrument.get("thema")
    uit = []
    for code, regel in SUBTHEMA_NAAR_CATALOGUS.items():
        if (cat in regel.get("categorieen", ())
                or sub in regel.get("subcategorieen", ())
                or thema in regel.get("themas", ())):
            uit.append(code)
    return uit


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

    Twee bronnen in één lijst. Alles wat ze hebben gaat mee; er wordt niets
    bij verzonnen. Het zoekveld `hooi` is de samengevoegde tekst waar het
    zoeken op draait.
    """
    instrumenten = []
    for i in bouwer.catalogus:
        hooi = " ".join(str(x) for x in [
            i.get("naam"), i.get("omschrijving"), i.get("beschrijving"),
            i.get("uitvoerder"), i.get("bron"), i.get("categorie"),
            i.get("subcategorie"), i.get("thema"), i.get("soort"),
        ] if x).lower()
        rec = {
            "code": i["code"],
            "naam": i["naam"],
            "omschrijving": i.get("omschrijving", ""),
            "pad": i["pad"],
            "herkomst": i["herkomst"],
            "hoofdthema": i["hoofdthemas"],
            "subthema": i["subthemas"],
            "hooi": hooi,
        }
        for veld in ("categorie", "subcategorie", "bestuurslaag", "thema",
                     "zekerheid", "uitvoerder", "soort", "bron"):
            if i.get(veld):
                rec[veld] = i[veld]
        if i.get("eigenaartypen"):
            rec["eigenaar"] = i["eigenaartypen"]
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

    # Hoofdthema's en subthema's uit het navigatiemodel.
    hoofd = [{"code": h["code"], "label": "%s. %s" % (h["code"], h["naam"])}
             for h in bouwer.navstructuur["hoofdthemas"]]
    subthemas = [{"code": s_["code"], "label": "%d. %s" % (s_["nr"], s_["naam"]),
                  "sub": bouwer.hoofdthema_van[s_["hoofdthema"]]["naam"]}
                 for h in bouwer.navstructuur["hoofdthemas"] for s_ in h["subthemas"]]

    soorten = sorted({i["soort"] for i in bouwer.catalogus if i.get("soort")})

    EIGENAARLABEL = {
        "gemeente": "Gemeente",
        "met_subsidierelatie": "Eigenaar met subsidierelatie",
        "zonder_subsidierelatie": "Eigenaar zonder subsidierelatie",
    }

    groepen = [
        {"id": "herkomst", "titel": "Herkomst", "open": True, "opties": [
            {"code": "navigatiemodel", "label": "Navigatiemodel, met bronlink"},
            {"code": "longlist", "label": "Longlist, te verifiëren"},
        ]},
        {"id": "hoofdthema", "titel": "Hoofdthema", "open": True, "opties": hoofd},
        {"id": "subthema", "titel": "Subthema", "open": False, "opties": subthemas},
        {"id": "categorie", "titel": "Categorie", "open": True,
         "opties": opties("categorie")},
        {"id": "thema", "titel": "Financieel thema", "open": False,
         "opties": opties("thema")},
        {"id": "bestuurslaag", "titel": "Bestuurslaag", "open": False,
         "opties": opties("bestuurslaag",
                          ["EU", "Rijk", "Provincie", "Regio", "Gemeente", "Privaat"])},
        {"id": "eigenaar", "titel": "Voor welke eigenaar", "open": False,
         "opties": [{"code": k, "label": v} for k, v in EIGENAARLABEL.items()]},
        {"id": "soort", "titel": "Soort instrument", "open": False,
         "opties": [{"code": n, "label": n} for n in soorten]},
        {"id": "subcategorie", "titel": "Subcategorie", "open": False, "opties": sub},
        {"id": "zekerheid", "titel": "Zekerheid van de opsteller", "open": False,
         "opties": opties("zekerheid", ["Hoog", "Midden", "Laag"])},
    ]

    # Velden die bij een instrument een lijst zijn in plaats van één waarde.
    return js_globaal("KOMPAS_CATALOGUS", {
        "instrumenten": instrumenten,
        "groepen": groepen,
        "meervoud": ["eigenaar", "hoofdthema", "subthema"],
        "waarschuwing": LONGLISTWAARSCHUWING,
    })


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
  <p class="viewhead__sub">%(totaal)d instrumenten uit twee bronnen, van subsidies en
    leningen tot boekhoudkundige keuzes, contractvormen en rekenmethoden. Filter op
    thema, categorie, bestuurslaag en voor welk type eigenaar het geldt. Elke tegel
    opent de pagina van dat instrument in een nieuw tabblad.</p>
</div>

<div class="verifieer">%(icoon_alert)s
  <span><strong>Twee bronnen, twee statussen.</strong> %(metbron)d instrumenten komen uit
  het navigatiemodel en hebben een officiële bronlink. De overige %(zonderbron)d komen uit
  de longlist, zijn opgesteld op basis van vakkennis en niet online gecontroleerd:
  controleer naam, openstelling, doelgroep en voorwaarden bij de bron voordat je er iets
  op baseert. Het filter <em>Herkomst</em> houdt ze uit elkaar.</span>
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
        "metbron": b.aantal_met_bronlink,
        "zonderbron": totaal - b.aantal_met_bronlink,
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
# Een pagina per instrument
# ====================================================================
EIGENAARLABEL = {
    "gemeente": "Gemeente",
    "met_subsidierelatie": "Eigenaar met subsidierelatie",
    "zonder_subsidierelatie": "Eigenaar zonder subsidierelatie",
}

# Hoeveel punten een overeenkomst waard is bij het zoeken naar verwanten.
# Hoe specifieker het veld, hoe zwaarder het telt.
VERWANTGEWICHT = [("subcategorie", 4), ("thema", 3), ("bron", 3),
                  ("categorie", 1), ("soort", 1)]


def verwante_instrumenten(b, instrument, hoeveel=6):
    """Instrumenten die dicht bij dit instrument staan.

    Er is geen expliciete relatie tussen instrumenten in de bronnen; dit is
    puur overlap in kenmerken. Dat zeggen we er op de pagina ook bij.
    """
    mijn_sub = set(instrument["subthemas"])
    gescoord = []
    for ander in b.catalogus:
        if ander["code"] == instrument["code"]:
            continue
        punten = 2 * len(mijn_sub & set(ander["subthemas"]))
        for veld, gewicht in VERWANTGEWICHT:
            if instrument.get(veld) and instrument.get(veld) == ander.get(veld):
                punten += gewicht
        if punten:
            gescoord.append((punten, ander["naam"], ander))
    gescoord.sort(key=lambda r: (-r[0], r[1]))
    return [r[2] for r in gescoord[:hoeveel]]


def instrument_kenmerken(b, i):
    """De definitielijst: alleen velden die deze bron werkelijk heeft."""
    rijen = []
    if i["herkomst"] == "navigatiemodel":
        rijen += [
            ("Soort instrument", i.get("soort")),
            ("Bron of uitgever", i.get("bron")),
            ("Hoofdthema", b.hoofdthema_van[i["hoofdthemas"][0]]["naam"]),
            ("Subthema", b.subthema_van[i["subthemas"][0]]["naam"]),
            ("Indeling in de bron", "%s · %s"
             % (i.get("hoofdonderwerp_bron", ""), i.get("subonderwerp_bron", ""))),
        ]
    else:
        rijen += [
            ("Categorie", i.get("categorie")),
            ("Subcategorie", i.get("subcategorie")),
            ("Bestuurslaag", i.get("bestuurslaag")),
            ("Financieel thema", i.get("thema")),
            ("Uitvoerder of bron", i.get("uitvoerder")),
            ("Voor welke eigenaar", ", ".join(
                EIGENAARLABEL.get(e, e) for e in i.get("eigenaartypen", [])) or None),
            ("Zekerheid", (i["zekerheid"].lower() +
                           " — inschatting van de opsteller, geen controle bij de bron")
             if i.get("zekerheid") else None),
        ]
    rijen.append(("Code", i["code"]))
    return ('<dl class="deflist">'
            + "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (esc(k), esc(v))
                      for k, v in rijen if v)
            + "</dl>")


def bouw_instrumentpagina(b, i):
    verwant = verwante_instrumenten(b, i)
    uit_nav = i["herkomst"] == "navigatiemodel"

    if uit_nav:
        band = ('<div class="bronband">%s<span><strong>Met officiële bronlink.</strong> '
                "Dit instrument komt uit het navigatiemodel en verwijst naar een bron van "
                "%s. De verwijzing is overgenomen uit de werkversie van 7 december 2026 en "
                "niet opnieuw gecontroleerd.</span></div>"
                % (icon("i-link", 18, 1.8), esc(i.get("bron", "de uitgever"))))
    else:
        band = ('<div class="verifieer">%s<span><strong>Nog niet geverifieerd.</strong> '
                "Dit instrument komt uit de longlist en heeft geen bronlink. %s</span></div>"
                % (icon("i-alert", 18, 1.8), esc(LONGLISTWAARSCHUWING)))

    themachips = "".join(
        '<a class="chip chip--teal" href="../catalogus.html?subthema=%s">%s</a>'
        % (esc(t), esc(b.subthema_van[t]["naam"]))
        for t in i["subthemas"])
    if themachips:
        themablok = (
            '<p class="blok__uitleg">%s</p><div class="chip-row">%s</div>'
            % (esc("Dit instrument hoort bij deze thema's uit het navigatiemodel."
                   if uit_nav else
                   "Deze thema's zijn redactioneel afgeleid uit de categorie, subcategorie "
                   "en het financiële thema van de longlist; zie de verantwoording."),
               themachips))
    else:
        themablok = ('<p class="leeg">%s<span>Dit instrument valt onder geen van de 24 '
                     "subthema's van het navigatiemodel; het is een kennisplatform of "
                     "ondersteuningspunt in plaats van een thematisch instrument.</span></p>"
                     % icon("i-info", 15))

    bronknop = ""
    if uit_nav and i.get("url"):
        bronknop = ('<a class="btn btn--teal btn--block" href="%s" target="_blank" '
                    'rel="noopener">%s Naar de officiële bron</a>'
                    '<p class="tiny muted" style="margin:-4px 0 2px">bij %s · opent in een '
                    "nieuw tabblad</p>"
                    % (esc(i["url"]), icon("i-external", 15, 1.9), esc(i.get("bron", ""))))

    verwanthtml = "".join(
        '<li><a class="lijstlink" href="%s.html"><span class="lijstlink__naam">%s</span>'
        '<span class="lijstlink__zin">%s</span></a></li>'
        % (esc(v["slug"]), esc(v["naam"]), esc(v.get("omschrijving", "")))
        for v in verwant)

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">%(eyebrow)s</span>
  <h1 class="viewhead__title">%(naam)s</h1>
  <p class="viewhead__sub">%(zin)s</p>
</div>

%(band)s

<div class="layout layout--2r">
  <div class="stack">
    <section class="blok" aria-labelledby="k-kop">
      <div class="blok__kop"><h2 id="k-kop">Wat we van dit instrument weten</h2></div>
      <div class="card"><div class="card__body">%(kenmerken)s</div></div>
    </section>

    <section class="blok" aria-labelledby="t-kop">
      <div class="blok__kop"><h2 id="t-kop">Waar het bij hoort</h2></div>
      <div class="card"><div class="card__body">%(themablok)s</div></div>
    </section>

    <section class="blok" aria-labelledby="v-kop">
      <div class="blok__kop"><h2 id="v-kop">Instrumenten die hierop lijken</h2></div>
      <p class="blok__uitleg">Niet door iemand aan elkaar gekoppeld: deze instrumenten
        delen hun thema, categorie of bron met dit instrument.</p>
      <div class="card"><div class="card__body">%(verwant)s</div></div>
    </section>
  </div>

  <aside class="stack">
    <section class="card">
      <div class="card__head">%(icoon_bookmark)s<h2>Meenemen</h2></div>
      <div class="card__body stack stack--tight">
        %(bronknop)s
        <button type="button" class="btn btn--block" data-selectie="%(code)s"
          data-selectienaam="%(naam)s" aria-pressed="false">%(icoon_bookmark2)s
          <span class="selectie-label">Zet in mijn selectie</span></button>
        <button type="button" class="btn btn--block" data-action="print">%(icoon_print)s Printen</button>
        <a class="btn btn--ghost btn--block" href="../catalogus.html">%(icoon_terug)s Terug naar de catalogus</a>
      </div>
    </section>
    <section class="card">
      <div class="card__head">%(icoon_info)s<h2>Herkomst</h2></div>
      <div class="card__body"><p class="small muted">%(herkomsttekst)s</p>
        <p class="tiny muted" style="margin-top:8px"><a href="../verantwoording.html">Lees de volledige verantwoording</a></p></div>
    </section>
  </aside>
</div>
""" % {
        "eyebrow": esc("Instrument uit het navigatiemodel" if uit_nav
                       else "Instrument uit de longlist"),
        "naam": esc(i["naam"]),
        "zin": esc(i.get("beschrijving") if uit_nav else i.get("omschrijving", "")),
        "band": band,
        "kenmerken": instrument_kenmerken(b, i),
        "themablok": themablok,
        "verwant": ('<ul class="lijstlinks">%s</ul>' % verwanthtml) if verwanthtml
                   else ('<p class="leeg">%s<span>Geen instrument in de catalogus deelt '
                         "kenmerken met dit instrument.</span></p>" % icon("i-info", 15)),
        "bronknop": bronknop,
        "code": esc(i["code"]),
        "icoon_bookmark": icon("i-bookmark", 17, 1.8),
        "icoon_bookmark2": icon("i-bookmark", 15, 1.9),
        "icoon_print": icon("i-printer", 15, 1.8),
        "icoon_terug": icon("i-arrow-left", 15, 1.9),
        "icoon_info": icon("i-info", 17, 1.8),
        "herkomsttekst": esc(
            "Navigatiemodel Maatschappelijk Vastgoed, werkversie 7 december 2026, "
            "tabblad 'herindeling'. De bronverwijzing komt uit die werkversie."
            if uit_nav else
            "Longlist instrumenten CONCEPT v0.1. Opgesteld op basis van vakkennis, "
            "niet online gecontroleerd; elk instrument heeft de status 'te verifiëren'."),
    }

    b.pagina(i["pad"], i["naam"],
             "%s — %s" % (i["naam"], i.get("omschrijving", "instrument uit de catalogus "
                                           "van het Financieel Vastgoedkompas")),
             hoofd, nav="catalogus", contextstrip=True,
             kruimels=[("Catalogus", "catalogus.html"), (i["naam"], None)])


def bouw_instrumentpaginas(b):
    for i in b.catalogus:
        bouw_instrumentpagina(b, i)


# ====================================================================
# De cyclus van zeven stappen, als tekening
# ====================================================================
# Eigen vormtaal in de tokens van de huisstijl. De figuur uit de
# publicatie nemen we niet over; het model erachter wel.
CYCLUS_BREED, CYCLUS_HOOG = 920, 560
CYCLUS_MIDDEN = (460, 272)
CYCLUS_STRAAL = 168


def _punt(hoek, straal, midden=None):
    mx, my = midden or CYCLUS_MIDDEN
    r = math.radians(hoek)
    return mx + straal * math.cos(r), my + straal * math.sin(r)


def _boog(van, tot, straal, midden=None):
    x1, y1 = _punt(van, straal, midden)
    x2, y2 = _punt(tot, straal, midden)
    groot = 1 if (tot - van) % 360 > 180 else 0
    return "M %.1f %.1f A %.1f %.1f 0 %d 1 %.1f %.1f" % (x1, y1, straal, straal, groot, x2, y2)


def cyclus_svg(b, doelbasis=""):
    """De zeven stappen op een gesloten ring, met de twee bogen eromheen.

    `doelbasis` staat voor de pagina waar de stapkaarten staan; op de
    rollenpagina zelf is dat leeg, elders 'rollen.html'.
    """
    stappen = stappenlijst(b)
    n = len(stappen)
    stap_hoek = 360.0 / n
    hoeken = [-90 + i * stap_hoek for i in range(n)]
    grens_voor_1 = hoeken[0] - stap_hoek / 2
    grens_4_5 = hoeken[3] + stap_hoek / 2

    delen = ['<svg class="cyclus" viewBox="0 0 %d %d" role="img" '
             'aria-labelledby="cyclus-titel cyclus-uitleg">' % (CYCLUS_BREED, CYCLUS_HOOG),
             '<title id="cyclus-titel">De cyclus van zeven stappen</title>',
             '<desc id="cyclus-uitleg">%s</desc>'
             % esc(" → ".join("%d. %s" % (s_["nr"], s_["naam"]) for s_ in stappen)
                   + " → terug naar stap 1."),
             '<g aria-hidden="true">']

    # De twee bogen: strategie (stap 1 tot en met 4), uitvoering (5 tot en met 7).
    delen.append('<path class="cyclus__boog cyclus__boog--strategie" d="%s"/>'
                 % _boog(grens_voor_1, grens_4_5, CYCLUS_STRAAL))
    delen.append('<path class="cyclus__boog cyclus__boog--uitvoering" d="%s"/>'
                 % _boog(grens_4_5, grens_voor_1 + 360, CYCLUS_STRAAL))

    # De kern.
    kern = ["Emissievrij en toekomstbestendig", "maatschappelijk vastgoed", "in 2050"]
    for i, regel in enumerate(kern):
        delen.append('<text class="cyclus__kern" x="%d" y="%d" text-anchor="middle">%s</text>'
                     % (CYCLUS_MIDDEN[0], CYCLUS_MIDDEN[1] - 14 + i * 21, esc(regel)))
    delen.append("</g>")

    # De zeven knopen, elk een link naar zijn kaart.
    for s_, hoek in zip(stappen, hoeken):
        x, y = _punt(hoek, CYCLUS_STRAAL)
        lx, ly = _punt(hoek, CYCLUS_STRAAL + 40)
        cos = math.cos(math.radians(hoek))
        anker = "middle" if abs(cos) < 0.25 else ("start" if cos > 0 else "end")
        klasse = "cyclus__knoop cyclus__knoop--%s" % s_["boog"].lower()
        delen.append(
            '<a href="%s#stap-%d" class="%s"><title>%s</title>'
            '<circle cx="%.1f" cy="%.1f" r="21"/>'
            '<text class="cyclus__nr" x="%.1f" y="%.1f" text-anchor="middle">%d</text>'
            '<text class="cyclus__label" x="%.1f" y="%.1f" text-anchor="%s">%s</text></a>'
            % (doelbasis, s_["nr"], klasse, esc("Stap %d: %s" % (s_["nr"], s_["naam"])),
               x, y, x, y + 5, s_["nr"], lx, ly + 5, anker, esc(s_["naam"])))

    delen.append("</svg>")

    # De twee bogen krijgen hun naam in een legenda onder de tekening: in de
    # ring zelf botst zo'n label onvermijdelijk met een knoop of met de kern.
    legenda = ('<p class="cycluslegenda">'
               '<span class="cycluslegenda__item"><span class="cycluslegenda__vlak '
               'cycluslegenda__vlak--strategie"></span>Strategie · stap 1 tot en met 4</span>'
               '<span class="cycluslegenda__item"><span class="cycluslegenda__vlak '
               'cycluslegenda__vlak--uitvoering"></span>Uitvoering · stap 5 tot en met 7</span>'
               "</p>")
    return '<div class="cycluswrap">%s%s</div>' % ("".join(delen), legenda)


# ====================================================================
# De rollen en de cyclus van zeven stappen
# ====================================================================
# Bron: 'Rollen in de verduurzaming van maatschappelijk vastgoed',
# VMV / TwynstraGudde, 31 oktober 2026. Dit is de rolindeling die binnen
# het hele VMV-programma wordt gehanteerd; de site gebruikt deze en
# alleen deze.

KETENGROEP = [
    ("koers", "Koers", "Vertaalt ambities en behoeften naar keuzes voor vastgoed."),
    ("eigendom", "Eigendom", "Zorgt dat de portefeuille doet wat die moet doen."),
    ("gebruik", "Gebruik", "Zorgt dat het gebouw in het dagelijks gebruik werkt."),
]

ROLHERKOMST = ("Rollen in de verduurzaming van maatschappelijk vastgoed, "
               "VMV en TwynstraGudde, 31 oktober 2026, versie 1.")


def rolpad(rol, vanuit_submap=False):
    return ("../" if vanuit_submap else "") + "rol/%s.html" % rol["slug"]


def rollenlijst(b):
    return b.rollenbron["rollen"]


def stappenlijst(b):
    return b.rollenbron["stappen"]


def bouw_rolmatrix(b):
    """Welke rol in welke stap op de voorgrond staat, precies zoals in de bron."""
    stappen = stappenlijst(b)
    rijen = []
    for rol in rollenlijst(b):
        cellen = []
        for s_ in stappen:
            aan = rol["naam"] in s_["rollen"]
            cellen.append(
                '<td class="matrixcel%s"><span class="visually-hidden">%s</span>%s</td>'
                % (" is-aan" if aan else "",
                   esc("%s in stap %s" % ("wel" if aan else "niet", s_["naam"])),
                   '<span class="matrixstip" aria-hidden="true"></span>' if aan else ""))
        rijen.append(
            '<tr><th scope="row"><a href="%s">%s</a></th>%s<td class="matrixtotaal">%d</td></tr>'
            % (esc(rolpad(rol)), esc(rol["naam"]), "".join(cellen), len(rol["stappen"])))

    koppen = "".join(
        '<th scope="col"><span class="matrixnr">%d</span>%s</th>' % (s_["nr"], esc(s_["naam"]))
        for s_ in stappen)
    return ('<div class="tabelwrap"><table class="datatabel matrix">'
            '<caption class="visually-hidden">Per stap van de cyclus de rollen die op de '
            'voorgrond staan</caption>'
            '<thead><tr><th scope="col">Rol</th>%s<th scope="col">Stappen</th></tr></thead>'
            "<tbody>%s</tbody></table></div>" % (koppen, "".join(rijen)))


def bouw_keten(b):
    """De waardeketen uit de figuur in de publicatie, in eigen vormtaal."""
    per_groep = {}
    for rol in rollenlijst(b):
        per_groep.setdefault(rol["keten"], []).append(rol)

    kolommen = []
    for sleutel, titel, uitleg in KETENGROEP:
        kaarten = "".join(
            '<a class="rolkaart" href="%s"><span><span class="rolkaart__naam">%s</span>'
            '<span class="rolkaart__sub">%s</span></span>%s</a>'
            % (esc(rolpad(r)), esc(r["naam"]), esc(eerste_zin(r["doel"][0], 70)),
               icon("i-arrow-right", 15, 1.8))
            for r in per_groep.get(sleutel, []))
        kolommen.append(
            '<div class="keten__kolom"><p class="keten__label">%s</p>'
            '<p class="keten__uitleg">%s</p>%s</div>'
            % (esc(titel), esc(uitleg), kaarten))

    ondersteunend = "".join(
        '<a class="rolkaart" href="%s"><span><span class="rolkaart__naam">%s</span>'
        '<span class="rolkaart__sub">%s</span></span>%s</a>'
        % (esc(rolpad(r)), esc(r["naam"]), esc(eerste_zin(r["doel"][0], 70)),
           icon("i-arrow-right", 15, 1.8))
        for r in per_groep.get("ondersteunend", []))

    return ('<div class="keten">%s'
            '<div class="keten__doel"><span class="keten__pijl" aria-hidden="true">%s</span>'
            "<p>Maatschappelijke waardecreatie</p></div></div>"
            '<p class="blok__uitleg" style="margin-top:18px">De tien andere rollen maken dit '
            "mogelijk: ze leveren kennis, geld, recht, data, contracten en organisatie.</p>"
            '<div class="rolraster">%s</div>'
            % ("".join(kolommen), icon("i-arrow-right", 22, 1.8), ondersteunend))


def bouw_rollen(b):
    stappen = stappenlijst(b)
    rollen = rollenlijst(b)
    meta = b.rollenbron["_meta"]

    stapkaarten = "".join(
        '<article class="stapkaart stapkaart--%s" id="stap-%d"><div class="stapkaart__kop">'
        '<span class="stapkaart__nr">%d</span><h3>%s</h3>'
        '<span class="chip chip--%s">%s</span></div>'
        '<p class="stapkaart__tekst">%s</p>'
        '<p class="label">Rollen op de voorgrond</p><div class="chip-row">%s</div></article>'
        % (esc(s_["boog"].lower()), s_["nr"], s_["nr"], esc(s_["naam"]),
           "teal" if s_["boog"] == "Strategie" else "purple", esc(s_["boog"]),
           esc(eerste_zin(" ".join(s_["tekst"]), 240)),
           "".join('<a class="chip chip--teal" href="%s">%s</a>'
                   % (esc("rol/%s.html" % r["slug"]), esc(r["naam"]))
                   for r in rollen if r["naam"] in s_["rollen"]))
        for s_ in stappen)

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Rollen in de verduurzaming</span>
  <h1 class="viewhead__title">Wie doet wat, en wanneer?</h1>
  <p class="viewhead__sub">Verduurzaming raakt de hele vastgoedorganisatie. Het
    VMV-programma onderscheidt %(aantal)d rollen en zeven stappen. Deze pagina laat zien
    welke rol wanneer op de voorgrond staat, en wat elke rol bijdraagt.</p>
</div>

<div class="bronband">%(icoon_book)s
  <span><strong>Eén bron, en alleen deze.</strong> %(herkomst)s Het bouwt voort op
  ‘Rollen in vastgoedmanagement’ van Bouwstenen voor Sociaal (2017); drie rollen gericht
  op verduurzaming zijn toegevoegd.</span>
</div>

<section class="blok" id="cyclus" aria-labelledby="c-kop">
  <div class="blok__kop"><h2 id="c-kop">De cyclus van zeven stappen</h2></div>
  <p class="blok__uitleg">Van het scherp krijgen van de opgave tot het monitoren van de
    resultaten. De route is cyclisch: wat uit stap 7 komt voedt stap 1. Stap 1 tot en met 4
    vormen de strategie, 5 tot en met 7 de uitvoering.</p>
  %(cyclus)s
  <div class="stapkaarten">%(stapkaarten)s</div>
  <p class="blok__uitleg" style="margin-top:14px">Het financiële proces binnen deze cyclus
    staat uitgewerkt op <a href="processen.html">de pagina Processen</a>.</p>
</section>

<section class="blok" id="matrix" aria-labelledby="m-kop">
  <div class="blok__kop"><h2 id="m-kop">Wie is wanneer aan zet?</h2></div>
  <p class="blok__uitleg">Deze tabel komt rechtstreeks uit de publicatie: per stap staan
    daar de rollen die op de voorgrond staan. Een lege cel betekent niet dat een rol niets
    doet — alleen dat de publicatie hem daar niet noemt.</p>
  <div class="card"><div class="card__body">%(matrix)s</div></div>
</section>

<section class="blok" id="keten" aria-labelledby="k-kop">
  <div class="blok__kop"><h2 id="k-kop">De waardeketen</h2></div>
  <p class="blok__uitleg">Vijf rollen vormen de keten van koers naar maatschappelijke
    waarde: één bepaalt de koers, drie gaan over het eigendom en één over het gebruik.
    Deze indeling komt uit de figuur in de publicatie.</p>
  <div class="card"><div class="card__body">%(keten)s</div></div>
</section>
""" % {
        "aantal": len(rollen),
        "herkomst": esc(ROLHERKOMST),
        "icoon_book": icon("i-book", 18, 1.8),
        "cyclus": cyclus_svg(b),
        "stapkaarten": stapkaarten,
        "matrix": bouw_rolmatrix(b),
        "keten": bouw_keten(b),
    }

    b.pagina("rollen.html", "Rollen",
             "De %d rollen in de verduurzaming van maatschappelijk vastgoed en de zeven "
             "stappen van de VMV-cyclus: wie is wanneer aan zet?" % len(rollen),
             hoofd, nav="rollen", kruimels=[("Rollen", None)],
             subnav=[("cyclus", "De zeven stappen"), ("matrix", "Wie wanneer"),
                     ("keten", "De waardeketen")])


def bouw_rolpaginas(b):
    rollen = rollenlijst(b)
    stappen = stappenlijst(b)
    for n, rol in enumerate(rollen):
        mijn = [s_ for s_ in stappen if rol["naam"] in s_["rollen"]]
        samen = []
        for s_ in mijn:
            for naam in s_["rollen"]:
                if naam != rol["naam"] and naam not in samen:
                    samen.append(naam)
        anderen = {r["naam"]: r for r in rollen}

        def lijstje(regels):
            return "<ul class=\"bullets\">%s</ul>" % "".join(
                "<li>%s</li>" % esc(x) for x in regels)

        stapblok = ("".join(
            '<a class="rolkaart" href="../rollen.html#cyclus">'
            '<span><span class="rolkaart__naam">%d. %s</span>'
            '<span class="rolkaart__sub">%s</span></span>%s</a>'
            % (s_["nr"], esc(s_["naam"]), esc(s_["boog"]), icon("i-arrow-right", 15, 1.8))
            for s_ in mijn)
            or '<p class="leeg">%s<span>De publicatie noemt deze rol bij geen van de zeven '
               "stappen expliciet op de voorgrond.</span></p>" % icon("i-info", 15))

        samenblok = ("".join(
            '<a class="chip chip--teal" href="%s.html">%s</a>'
            % (esc(anderen[naam]["slug"]), esc(naam)) for naam in sorted(samen))
            or '<span class="small muted">—</span>')

        vorige = rollen[n - 1] if n else rollen[-1]
        volgende = rollen[(n + 1) % len(rollen)]

        hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Rol %(nr)d van %(totaal)d · %(keten)s</span>
  <h1 class="viewhead__title">%(naam)s</h1>
  <p class="viewhead__sub">%(inleiding)s</p>
</div>

<div class="layout layout--2r">
  <div class="stack">
    <section class="blok" aria-labelledby="d-kop">
      <div class="blok__kop"><h2 id="d-kop">Doel van de rol</h2></div>
      <div class="card"><div class="card__body">%(doel)s</div></div>
    </section>

    <section class="blok" aria-labelledby="v-kop">
      <div class="blok__kop"><h2 id="v-kop">Verantwoordelijkheden</h2></div>
      <div class="card"><div class="card__body">%(verantwoordelijkheden)s</div></div>
    </section>

    <section class="blok" aria-labelledby="o-kop">
      <div class="blok__kop"><h2 id="o-kop">De opgave verduurzaming</h2></div>
      <p class="blok__uitleg">Wat deze rol bijdraagt aan het versnellen van de
        verduurzaming van maatschappelijk vastgoed.</p>
      <div class="card"><div class="card__body">%(opgave)s</div></div>
    </section>
  </div>

  <aside class="stack">
    <section class="card">
      <div class="card__head">%(icoon_route)s<h2>In de cyclus</h2></div>
      <div class="card__body">%(stappen)s</div>
    </section>
    <section class="card">
      <div class="card__head">%(icoon_users)s<h2>Samen met</h2></div>
      <div class="card__body">
        <p class="small muted" style="margin-bottom:10px">Rollen die in dezelfde stappen op
          de voorgrond staan.</p>
        <div class="chip-row">%(samen)s</div>
      </div>
    </section>
    <section class="card">
      <div class="card__head">%(icoon_pin)s<h2>Voorbeelden van functies</h2></div>
      <div class="card__body">
        <p class="small muted" style="margin-bottom:10px">Een rol is geen functie. Gemeenten
          beleggen rollen verschillend; één persoon kan er meerdere vervullen.</p>
        %(functies)s
      </div>
    </section>
    <section class="card">
      <div class="card__head">%(icoon_info)s<h2>Herkomst</h2></div>
      <div class="card__body"><p class="small muted">%(herkomst)s</p></div>
    </section>
  </aside>
</div>

<nav class="rolnav" aria-label="Andere rollen">
  <a class="btn btn--ghost" href="%(vorige)s.html">%(icoon_links)s %(vorigenaam)s</a>
  <a class="btn btn--ghost" href="../rollen.html">%(icoon_grid)s Alle rollen</a>
  <a class="btn btn--ghost" href="%(volgende)s.html">%(volgendenaam)s %(icoon_rechts)s</a>
</nav>
""" % {
            "nr": n + 1,
            "totaal": len(rollen),
            "keten": esc({"koers": "koersrol", "eigendom": "eigendomsrol",
                          "gebruik": "gebruiksrol"}.get(rol["keten"],
                                                        "ondersteunende rol")),
            "naam": esc(rol["naam"]),
            "inleiding": esc(" ".join(rol["inleiding"])),
            "doel": "".join("<p>%s</p>" % esc(x) for x in rol["doel"]),
            "verantwoordelijkheden": lijstje(rol["verantwoordelijkheden"]),
            "opgave": "".join("<p>%s</p>" % esc(x) for x in rol["opgave"]),
            "stappen": stapblok,
            "samen": samenblok,
            "functies": lijstje(rol["functies"]),
            "herkomst": esc(ROLHERKOMST),
            "vorige": esc(vorige["slug"]), "vorigenaam": esc(vorige["naam"]),
            "volgende": esc(volgende["slug"]), "volgendenaam": esc(volgende["naam"]),
            "icoon_route": icon("i-route", 17, 1.8),
            "icoon_users": icon("i-users", 17, 1.8),
            "icoon_pin": icon("i-pin", 17, 1.8),
            "icoon_info": icon("i-info", 17, 1.8),
            "icoon_grid": icon("i-grid", 15, 1.8),
            "icoon_links": icon("i-arrow-left", 15, 1.9),
            "icoon_rechts": icon("i-arrow-right", 15, 1.9),
        }

        b.pagina("rol/%s.html" % rol["slug"], rol["naam"],
                 "%s — %s" % (rol["naam"], eerste_zin(rol["doel"][0], 150)),
                 hoofd, nav="rollen",
                 kruimels=[("Rollen", "rollen.html"), (rol["naam"], None)])


# ====================================================================
# Het Leerlab-proces tekenen
# ====================================================================
# De inhoud staat in scripts/leerlab.py; hier staat alleen de vorm.
# Elk blok heeft een `soort`; TEKENAARS wijst die toe aan een functie.

def ll_kop(blok):
    """Kop en inleiding van een blok, met het dianummer als herkomst."""
    return ('<div class="blok__kop"><h3 id="%s-kop">%s</h3>'
            '<span class="ll__dia" title="Dianummer in het kennisproduct">dia %d</span></div>'
            % (esc(blok["id"]), esc(blok["titel"]), blok["dia"])
            + ('<p class="blok__uitleg">%s</p>' % esc(blok["lead"])
               if blok.get("lead") else ""))


def ll_voet(blok, sleutel="voet"):
    tekst = blok.get(sleutel)
    if not tekst:
        return ""
    return '<p class="ll__voet">%s<span>%s</span></p>' % (icon("i-info", 15), esc(tekst))


def ll_toon(item):
    return " ll--%s" % item["toon"] if item.get("toon") else ""


def ll_lijstje(items):
    return ('<ul class="bullets">%s</ul>'
            % "".join("<li>%s</li>" % esc(x) for x in items))


def teken_kaarten(blok):
    kaarten = "".join(
        '<article class="llkaart%s">%s<h4>%s</h4>%s%s</article>'
        % (ll_toon(k),
           '<span class="llkaart__label">%s</span>' % esc(k["label"]) if k.get("label") else "",
           esc(k["titel"]),
           '<p>%s</p>' % esc(k["tekst"]) if k.get("tekst") else "",
           ll_lijstje(k["lijst"]) if k.get("lijst") else "")
        for k in blok["items"])
    return '<div class="llkaarten">%s</div>' % kaarten + ll_voet(blok)


def teken_genummerd(blok):
    regels = "".join(
        '<li><span class="llnr">%d</span><span><span class="llnr__titel">%s</span>'
        '<span class="llnr__sub">%s</span></span></li>' % (n, esc(x["titel"]), esc(x["sub"]))
        for n, x in enumerate(blok["items"], 1))
    return '<ol class="llgenummerd">%s</ol>' % regels + ll_voet(blok)


def teken_vergelijking(blok):
    koppen = "".join('<th scope="col">%s</th>' % esc(k) for k in blok["koppen"])
    rijen = "".join(
        '<tr><th scope="row">%s</th>%s</tr>'
        % (esc(r[0]), "".join("<td>%s</td>" % esc(c) for c in r[1:]))
        for r in blok["rijen"])
    return ('<div class="tabelwrap"><table class="datatabel lltabel">'
            "<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>" % (koppen, rijen)
            + ll_voet(blok))


def teken_keten(blok):
    schakels = []
    for n, s_ in enumerate(blok["items"]):
        if n:
            schakels.append('<span class="llketen__pijl" aria-hidden="true">%s</span>'
                            % icon("i-arrow-right", 20, 2))
        schakels.append(
            '<div class="llketen__stap%s"><div class="llketen__kop">%s%s</div>%s</div>'
            % (ll_toon(s_), '<span class="llketen__titel">%s</span>' % esc(s_["titel"]),
               '<span class="llketen__merk">%s</span>' % esc(s_["merk"]) if s_.get("merk") else "",
               '<p>%s</p>' % esc(s_["tekst"]) if s_.get("tekst") else ""))
    return '<div class="llketen">%s</div>' % "".join(schakels) + ll_voet(blok)


def teken_kolommen(blok):
    kolommen = "".join(
        '<div class="llkolom%s"><h4>%s</h4>%s%s</div>'
        % (ll_toon(k), esc(k["titel"]),
           '<p class="llkolom__sub">%s</p>' % esc(k["sub"]) if k.get("sub") else "",
           ll_lijstje(k["items"]))
        for k in blok["kolommen"])
    voet = ""
    if blok.get("voet_titel"):
        voet = ('<div class="llkader"><h4>%s</h4>%s</div>'
                % (esc(blok["voet_titel"]), ll_lijstje(blok["voet_items"])))
    merk = ('<p class="llmerk">%s</p>' % esc(blok["merk"])) if blok.get("merk") else ""
    return merk + '<div class="llkolommen">%s</div>' % kolommen + voet + ll_voet(blok)


def teken_trap(blok):
    treden = "".join(
        '<div class="lltrap__trede%s" style="margin-left:%dpx"><strong>%s</strong>'
        "<span>%s</span></div>" % (ll_toon(t), n * 48, esc(t["titel"]), esc(t["tekst"]))
        for n, t in enumerate(blok["treden"]))
    return ('<div class="lltrapwrap"><div class="lltrap">%s</div>'
            '<aside class="llkader"><h4>%s</h4>%s</aside></div>'
            % (treden, esc(blok["zijkop"]), ll_lijstje(blok["zijitems"])) + ll_voet(blok))


def teken_raster(blok):
    cellen = "".join(
        '<article class="llcel"><span class="llcel__nr">%d</span><h4>%s</h4><p>%s</p></article>'
        % (n, esc(x["titel"]), esc(x["tekst"]))
        for n, x in enumerate(blok["items"], 1))
    return '<div class="llraster">%s</div>' % cellen + ll_voet(blok)


def teken_balk(blok):
    delen = "".join(
        '<span class="llbalk__deel%s" style="flex:%d">%d%%</span>' % (ll_toon(d), d["pct"], d["pct"])
        for d in blok["delen"])
    legenda = "".join(
        '<span class="llbalk__item"><span class="llbalk__vlak%s"></span>'
        "<span><strong>%s</strong><span>%s</span></span></span>"
        % (ll_toon(d), esc(d["titel"]), esc(d["tekst"]))
        for d in blok["delen"])
    koppen = ('<div class="llbalk__koppen"><span>%s</span><span>%s</span></div>'
              % (esc(blok["labels"][0]), esc(blok["labels"][1])))
    tekst = "".join('<p class="ll__tekst">%s</p>' % esc(t) for t in blok["tekst"])
    return (koppen + '<div class="llbalk">%s</div>' % delen
            + '<div class="llbalk__legenda">%s</div>' % legenda
            + '<p class="ll__voet">%s<span>De percentages zijn %s.</span></p>'
            % (icon("i-info", 15), esc(blok["percentages_zijn"]))
            + tekst)


def teken_niveaus(blok):
    rijen = "".join(
        '<div class="llniveau"><span class="llniveau__merk llniveau__merk--%d">%s</span>'
        '<div class="llniveau__tekst"><strong>%s</strong><span>%s</span></div>'
        '<div class="llniveau__rechts">%s</div></div>'
        % (n, esc(x["merk"]), esc(x["titel"]), esc(x["tekst"]), esc(x["rechts"]))
        for n, x in enumerate(blok["items"], 1))
    na = "".join(
        '<div class="llkader llkader--roze"><h4>%s</h4><p>%s</p></div>'
        % (esc(x["titel"]), esc(x["tekst"])) for x in blok["na"])
    return (rijen + '<div class="llkolommen" style="margin-top:14px">%s</div>' % na
            + ll_voet(blok))


def teken_beslisboom(blok):
    criteria = "".join('<li>%s</li>' % esc(c) for c in blok["criteria"])
    vervolg = "".join(
        '<div class="llboom__blad"><strong>%s</strong><span>%s</span></div>'
        % (esc(x["titel"]), esc(x["tekst"])) for x in blok["vervolg"])
    return ('<div class="llboom">'
            '<div class="llboom__start">%s</div>'
            '<span class="llboom__pijl" aria-hidden="true">%s</span>'
            '<div class="llboom__vraag"><strong>%s</strong><ul>%s</ul>'
            '<span class="llboom__noot">%s</span></div>'
            '<div class="llboom__takken">'
            '<div class="llboom__tak"><span class="llboom__label">Ja</span>'
            '<div class="llboom__uitkomst ll--teal"><strong>%s</strong><span>%s</span></div></div>'
            '<div class="llboom__tak"><span class="llboom__label">Nee</span>'
            '<div class="llboom__uitkomst"><strong>%s</strong><span>%s</span>'
            '<div class="llboom__bladen">%s</div></div></div>'
            "</div></div>"
            % (esc(blok["start"]), icon("i-arrow-right", 20, 2), esc(blok["vraag"]), criteria,
               esc(blok["criterianoot"]),
               esc(blok["ja"]["titel"]), esc(blok["ja"]["tekst"]),
               esc(blok["nee"]["titel"]), esc(blok["nee"]["tekst"]), vervolg)
            + ll_voet(blok))


def teken_staat(blok):
    regels = "".join(
        '<div class="llstaat__regel%s"><span>%s</span><span class="llstaat__bedrag">%s</span></div>'
        % (" is-ingesprongen" if r.get("inspring") else "", esc(r["label"]), esc(r["bedrag"]))
        for r in blok["regels"])
    return ('<div class="llstaat">%s'
            '<div class="llstaat__regel llstaat__totaal"><span>%s</span>'
            '<span class="llstaat__bedrag">%s</span></div></div>'
            '<p class="ll__voet">%s<span>%s %s</span></p>'
            '<div class="llkader llkader--roze"><h4>Let op</h4>%s</div>'
            % (regels, esc(blok["totaal"]["label"]), esc(blok["totaal"]["bedrag"]),
               icon("i-info", 15), esc(blok["voet"]), esc(blok["voorbeeld"]),
               ll_lijstje(blok["letop"])))


def teken_balken(blok):
    maximum = max(x["jaren"] for x in blok["items"]) or 1
    rijen = "".join(
        '<div class="llbalken__rij"><span class="llbalken__label%s">%s</span>'
        '<span class="llbalken__spoor">%s</span>'
        '<span class="llbalken__jaren">%s</span></div>'
        % (" is-nadruk" if x.get("nadruk") else "", esc(x["label"]),
           ('<span class="llbalken__staaf%s" style="width:%.1f%%"></span>'
            % (ll_toon(x), 100.0 * x["jaren"] / maximum)) if x["jaren"] else
           '<em class="llbalken__geen">%s</em>' % esc(x.get("toelichting", "")),
           esc(x.get("toelichting") if x["jaren"] and x.get("toelichting")
               else ("%d jaar" % x["jaren"] if x["jaren"] else "—")))
        for x in blok["items"])
    noten = "".join('<div class="llnoot">%s</div>' % esc(n) for n in blok["noten"])
    return ('<div class="llbalken">%s</div><div class="llkolommen">%s</div>'
            % (rijen, noten) + ll_voet(blok))


def teken_lijst(blok):
    return (ll_lijstje(blok["items"])
            + '<div class="llkader llkader--diep"><h4>%s</h4><p>%s</p></div>'
            % (esc(blok["kader_titel"]), esc(blok["kader_tekst"])) + ll_voet(blok))


def teken_opties(blok):
    kaarten = "".join(
        '<article class="lloptie%s"><h4>%s</h4><p class="lloptie__getal">%s</p>'
        "<p>%s</p></article>" % (ll_toon(x), esc(x["titel"]), esc(x["getal"]), esc(x["tekst"]))
        for x in blok["items"])
    return ('<div class="llopties">%s</div>'
            '<div class="llkader"><h4>Spelregels</h4>%s</div>'
            '<p class="ll__voet">%s<span>%s</span></p>'
            % (kaarten, ll_lijstje(blok["spelregels"]), icon("i-info", 15),
               esc(blok["voorbeeld"])))


def teken_checklist(blok):
    kolommen = "".join(
        '<div class="llkolom%s"><h4>%s</h4><ul class="llcheck">%s</ul></div>'
        % (ll_toon(k), esc(k["titel"]),
           "".join('<li>%s<span>%s</span></li>' % (icon("i-check", 15, 2.4), esc(x))
                   for x in k["items"]))
        for k in blok["kolommen"])
    return '<div class="llkolommen">%s</div>' % kolommen + ll_voet(blok)


TEKENAARS = {
    "kaarten": teken_kaarten, "genummerd": teken_genummerd,
    "vergelijking": teken_vergelijking, "keten": teken_keten,
    "kolommen": teken_kolommen, "trap": teken_trap, "raster": teken_raster,
    "balk": teken_balk, "niveaus": teken_niveaus, "beslisboom": teken_beslisboom,
    "staat": teken_staat, "balken": teken_balken, "lijst": teken_lijst,
    "opties": teken_opties, "checklist": teken_checklist,
}


def teken_leerlab():
    """Alle secties van het Leerlab-proces als HTML."""
    uit = []
    for sectie in LL.SECTIES:
        blokken = []
        for blok in sectie["blokken"]:
            tekenaar = TEKENAARS.get(blok["soort"])
            if tekenaar is None:
                sys.exit("FOUT: geen tekenaar voor soort %r" % blok["soort"])
            blokken.append(
                '<section class="llblok" id="%s" aria-labelledby="%s-kop">%s%s</section>'
                % (esc(blok["id"]), esc(blok["id"]), ll_kop(blok), tekenaar(blok)))
        uit.append(
            '<section class="blok" id="%s" aria-labelledby="%s-kop">'
            '<div class="blok__kop"><span class="llmerk__band">%s</span>'
            '<h2 id="%s-kop">%s</h2></div>'
            '<p class="blok__uitleg">%s</p>%s</section>'
            % (esc(sectie["id"]), esc(sectie["id"]), esc(sectie["merk"]),
               esc(sectie["id"]), esc(sectie["titel"]), esc(sectie["lead"]),
               "".join(blokken)))
    return "".join(uit)




# ====================================================================
# Routeplanner en adviseur
# ====================================================================
def bouw_processen(b):
    """De cyclus van zeven stappen, met het Leerlab-proces erin.

    De zeven stappen komen uit de rollenpublicatie van VMV; het financiële
    proces uit het leerlab in Utrecht. Dat proces hangt aan stap 4 (business
    case), 6 (realisatie) en 7 (monitoring): daar wordt het krediet geregeld,
    uitgegeven en verantwoord.
    """
    stappen = stappenlijst(b)
    rollen = rollenlijst(b)
    bron = LL.BRON

    verankerd = ["Business case", "Realisatie", "Monitoring"]
    ankerchips = "".join(
        '<a class="chip chip--teal" href="rollen.html#stap-%d">%d. %s</a>'
        % (s_["nr"], s_["nr"], esc(s_["naam"]))
        for s_ in stappen if s_["naam"] in verankerd)

    stapstrip = "".join(
        '<a class="stapstrip__cel stapstrip__cel--%s%s" href="rollen.html#stap-%d">'
        '<span class="stapstrip__nr">%d</span><span class="stapstrip__naam">%s</span>'
        '<span class="stapstrip__rollen">%d rollen</span></a>'
        % (esc(s_["boog"].lower()), " is-verankerd" if s_["naam"] in verankerd else "",
           s_["nr"], s_["nr"], esc(s_["naam"]), len(s_["rollen"]))
        for s_ in stappen)

    secties = LL.SECTIES
    subnav = [("cyclus", "De cyclus")] + [(s_["id"], s_["kort"]) for s_ in secties]

    inhoud = "".join(
        '<li><a href="#%s"><span class="llinhoud__merk">%s</span>'
        '<span class="llinhoud__titel">%s</span>'
        '<span class="llinhoud__tekst">%s</span></a></li>'
        % (esc(s_["id"]), esc(s_["merk"]), esc(s_["titel"]), esc(s_["lead"]))
        for s_ in secties)

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Processen organiseren</span>
  <h1 class="viewhead__title">Hoe organiseer je de financiën rond verduurzaming?</h1>
  <p class="viewhead__sub">Twee lagen. De cyclus van zeven stappen laat zien hoe de hele
    opgave loopt, van opgave tot monitoring. Daarbinnen staat het financiële proces
    uitgewerkt: hoe je vooraf het krediet regelt, tijdens de uitvoering met de geldstromen
    omgaat en doorlopend verantwoording aflegt.</p>
</div>

<section class="blok" id="cyclus" aria-labelledby="cy-kop">
  <div class="blok__kop"><h2 id="cy-kop">De cyclus van zeven stappen</h2></div>
  <p class="blok__uitleg">De route van het VMV-programma: van het scherp krijgen van de
    opgave tot het monitoren van de resultaten, en dan weer van voren af aan. Per stap staan
    bepaalde rollen op de voorgrond; die staan op <a href="rollen.html">de pagina Rollen</a>.</p>
  %(cyclus)s
  <div class="stapstrip">%(stapstrip)s</div>
  <p class="ll__voet">%(icoon_info)s<span>Het financiële proces hieronder hangt vooral aan
    deze drie stappen: %(ankerchips)s</span></p>
</section>

<section class="blok" aria-labelledby="ll-kop">
  <div class="blok__kop"><h2 id="ll-kop">Het financiële proces, uitgewerkt</h2></div>
  <div class="bronband">%(icoon_book)s
    <span><strong>%(bron_titel)s.</strong> %(leerlab_naam)s, met gemeente Utrecht en de
    leerpartners %(partners)s. Versie %(versie)s van %(datum)s — <strong>%(status)s</strong>.
    Auteurs: %(auteurs)s. De schema's hieronder volgen dit kennisproduct; het dianummer
    staat bij elk schema.</span>
  </div>
  <p class="blok__uitleg">%(doel)s</p>
  <ol class="llinhoud">%(inhoud)s</ol>
</section>

%(leerlabhtml)s

<section class="blok" aria-labelledby="h-kop">
  <div class="blok__kop"><h2 id="h-kop">Herkomst en status</h2></div>
  <div class="card"><div class="card__body">
    <dl class="deflist">
      <div><dt>Kennisproduct</dt><dd>%(bron_titel)s, versie %(versie)s, %(datum)s</dd></div>
      <div><dt>Leerlab</dt><dd>%(leerlab_naam)s</dd></div>
      <div><dt>Auteurs</dt><dd>%(auteurs)s</dd></div>
      <div><dt>Leerpartners</dt><dd>Gemeente Utrecht, %(partners)s</dd></div>
      <div><dt>Betrokken experts</dt><dd>%(experts)s</dd></div>
      <div><dt>Status</dt><dd>%(status)s</dd></div>
      <div><dt>Cyclus van zeven stappen</dt><dd>%(rolbron)s</dd></div>
    </dl>
    <p class="ll__voet" style="margin-top:12px">%(icoon_alert)s<span><strong>Aanleiding.</strong>
      %(aanleiding)s</span></p>
  </div></div>
</section>
""" % {
        "cyclus": cyclus_svg(b, "rollen.html"),
        "stapstrip": stapstrip,
        "ankerchips": ankerchips,
        "inhoud": inhoud,
        "leerlabhtml": teken_leerlab(),
        "bron_titel": esc(bron["titel"]),
        "leerlab_naam": esc(bron["leerlab"]),
        "versie": esc(bron["versie"]),
        "datum": esc(bron["datum"]),
        "status": esc(bron["status"]),
        "auteurs": esc(" en ".join(bron["auteurs"])),
        "partners": esc(", ".join(bron["partners"][1:-1]) + " en " + bron["partners"][-1]),
        "experts": esc(", ".join(bron["experts"])),
        "doel": esc(bron["doel"]),
        "aanleiding": esc(bron["aanleiding"]),
        "rolbron": esc(ROLHERKOMST),
        "icoon_info": icon("i-info", 15),
        "icoon_book": icon("i-book", 18, 1.8),
        "icoon_alert": icon("i-alert", 15, 1.9),
    }

    b.pagina("processen.html", "Processen",
             "De cyclus van zeven stappen en het financiële proces eromheen: krediet "
             "aanvragen, geldstromen beheersen en verantwoording afleggen.",
             hoofd, nav="processen", kruimels=[("Processen", None)], subnav=subnav)


def bouw_verantwoording(b):
    """Waar alles vandaan komt, en wat er nog niet klopt.

    Drie bronnen, één redactionele vertaaltabel en een paar eerlijke gaten.
    De vertaaltabel staat hier integraal, met de aantallen erbij, zodat hij
    te lezen en te corrigeren is.
    """
    ll = b.longlist["_meta"]
    nav = b.navstructuur["_meta"]
    rol = b.rollenbron["_meta"]
    leer = LL.BRON

    bronnen = [
        ("Longlist instrumenten", ll["bron"],
         "%d instrumenten in de catalogus" % (b.aantal_instrumenten - b.aantal_met_bronlink),
         "Concept. Opgesteld op basis van vakkennis, niet online gecontroleerd; "
         "elk instrument heeft de status ‘te verifiëren’ en geen bronlink.",
         "scripts/lees-longlist.py"),
        ("Navigatiemodel Maatschappelijk Vastgoed", nav["bron"],
         "8 hoofdthema's, 24 subthema's en %d instrumenten met officiële bronlink"
         % b.aantal_met_bronlink,
         "Werkversie 7 december 2026. De structuur is %s. De bronlinks zijn overgenomen "
         "uit de werkversie en niet opnieuw gecontroleerd." % nav["variant"],
         "scripts/lees-navigatiemodel.py"),
        ("Rollen in de verduurzaming van maatschappelijk vastgoed",
         "%s, %s, versie %s" % (rol["auteur"], rol["datum"], rol["versie"]),
         "15 rollen en de cyclus van 7 stappen",
         "Vastgestelde publicatie binnen het programma VMV. %s" % rol["herkomst"],
         "scripts/lees-rollen.py"),
        ("Financiële en juridische randvoorwaarden",
         "%s, versie %s, %s" % (leer["leerlab"], leer["versie"], leer["datum"]),
         "Het financiële proces op de pagina Processen, 22 schema's",
         "Nog niet vastgesteld: %s." % leer["status"],
         "scripts/leerlab.py"),
    ]
    bronrijen = "".join(
        "<tr><th scope=\"row\">%s</th><td>%s</td><td>%s</td><td>%s</td>"
        "<td><code>%s</code></td></tr>"
        % (esc(a), esc(c), esc(d), esc(e), esc(f)) for a, c, d, e, f in bronnen)

    # De redactionele vertaaltabel, integraal en met de aantallen erbij.
    vertaalrijen = []
    for h in b.navstructuur["hoofdthemas"]:
        for s_ in h["subthemas"]:
            regel = SUBTHEMA_NAAR_CATALOGUS.get(s_["code"], {})
            waaruit = []
            for cat in regel.get("categorieen", ()):
                waaruit.append("categorie <em>%s</em>" % esc(cat))
            for cat, sub in regel.get("subcategorieen", ()):
                waaruit.append("<em>%s / %s</em>" % (esc(cat), esc(sub)))
            for t in regel.get("themas", ()):
                waaruit.append("thema <em>%s</em>" % esc(t))
            lijst = b.per_subthema[s_["code"]]
            metbron = sum(1 for i in lijst if i["herkomst"] == "navigatiemodel")
            vertaalrijen.append(
                '<tr><th scope="row">%s. %s<span class="tiny muted"> · %s</span></th>'
                "<td>%s</td><td>%s</td><td>%d</td><td>%d</td></tr>"
                % (s_["nr"], esc(s_["naam"]), esc(h["naam"]),
                   "; ".join(waaruit) or "<span class=\"muted\">—</span>",
                   esc(regel.get("toelichting", "")),
                   metbron, len(lijst) - metbron))

    zonder = "".join(
        "<li>%s <span class=\"tiny muted\">· %s</span></li>"
        % (esc(i["naam"]), esc(i.get("categorie", "")))
        for i in b.zonder_subthema)

    correcties = "".join(
        "<tr><td><em>%s</em></td><td>%s</td></tr>" % (esc(a), esc(c))
        for a, c in nav["correcties"])

    cijfers = [
        (b.aantal_instrumenten, "instrumenten"),
        (b.aantal_met_bronlink, "met bronlink"),
        (len(b.subthema_van), "subthema's"),
        (len(rollenlijst(b)), "rollen"),
    ]

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">Verantwoording</span>
  <h1 class="viewhead__title">Waar komt dit vandaan, en wat klopt er nog niet?</h1>
  <p class="viewhead__sub">Deze site is een conceptprototype. Hij is gemaakt om te
    oordelen over de manier van navigeren, niet om beslissingen op te baseren. Hieronder
    staat per onderdeel welke bron eronder ligt, wat die bron wel en niet zegt, en welke
    keuzes wij er zelf bovenop hebben gemaakt.</p>
</div>

<div class="verifieer">%(icoon_alert)s
  <span><strong>Niets op deze site is vastgesteld.</strong> De instrumenten uit de
  longlist zijn niet geverifieerd, het financiële proces is een concept dat nog getoetst
  moet worden, en de koppeling tussen de thema's en de catalogus is redactioneel.
  Controleer alles bij de bron voordat je er iets op baseert.</span>
</div>

<div class="cijferstrip" style="grid-template-columns:repeat(4,minmax(0,1fr));margin-bottom:24px">%(cijfers)s</div>

<section class="blok" id="bronnen" aria-labelledby="b-kop">
  <div class="blok__kop"><h2 id="b-kop">De vier bronnen</h2></div>
  <p class="blok__uitleg">Alles op deze site komt uit een van deze vier. Er is geen
    inhoud die wij zelf hebben bedacht, behalve de vertaaltabel verderop en de vormgeving
    van de schema's.</p>
  <div class="card"><div class="card__body"><div class="tabelwrap">
    <table class="datatabel lltabel">
      <thead><tr><th scope="col">Bron</th><th scope="col">Bestand of uitgave</th>
        <th scope="col">Wat eruit komt</th><th scope="col">Status</th>
        <th scope="col">Inleesscript</th></tr></thead>
      <tbody>%(bronrijen)s</tbody>
    </table>
  </div></div></div>
</section>

<section class="blok" id="vertaling" aria-labelledby="v-kop">
  <div class="blok__kop"><h2 id="v-kop">De vertaaltabel: van subthema naar catalogus</h2></div>
  <p class="blok__uitleg">De wegwijzer vraagt naar hoofdthema en subthema uit het
    navigatiemodel. De %(zonderbron)d instrumenten uit de longlist kennen die indeling
    niet — zij hebben een eigen categorie, subcategorie en financieel thema. Die koppeling
    bestaat nergens in de data; wij hebben hem met de hand gelegd. <strong>Dit is de
    belangrijkste redactionele keuze op deze site.</strong> Hij staat hier integraal zodat
    hij te lezen en te corrigeren is.</p>
  <div class="card"><div class="card__body"><div class="tabelwrap">
    <table class="datatabel lltabel">
      <thead><tr><th scope="col">Subthema</th><th scope="col">Komt uit de longlist via</th>
        <th scope="col">Waarom</th><th scope="col">Met bronlink</th>
        <th scope="col">Uit longlist</th></tr></thead>
      <tbody>%(vertaalrijen)s</tbody>
    </table>
  </div>
  <p class="ll__voet">%(icoon_info)s<span>Een instrument kan bij meerdere subthema's horen;
    de aantallen tellen daarom op tot meer dan %(aantal)d.</span></p>
  </div></div>
</section>

<section class="blok" id="gaten" aria-labelledby="g-kop">
  <div class="blok__kop"><h2 id="g-kop">Wat er niet uitkomt</h2></div>
  <div class="llkolommen">
    <div class="llkolom ll--rood">
      <h3>%(aantalzonder)d instrumenten vallen buiten elk subthema</h3>
      <p class="llkolom__sub">Het zijn kennisplatforms en ondersteuningspunten, geen
        thematische instrumenten. Ze staan wel in de catalogus.</p>
      <ul class="bullets">%(zonder)s</ul>
    </div>
    <div class="llkolom">
      <h3>Zes subthema's zonder instrument met bronlink</h3>
      <p class="llkolom__sub">Het navigatiemodel levert voor deze zes geen instrument;
        de longlist wel. Dat is een gat in de bron, niet in de site.</p>
      <ul class="bullets">%(leeg)s</ul>
    </div>
    <div class="llkolom ll--mauve">
      <h3>Correcties in het navigatiemodel</h3>
      <p class="llkolom__sub">Vier typefouten in de bron; wij tonen de rechterkolom.</p>
      <div class="tabelwrap"><table class="datatabel">
        <thead><tr><th scope="col">In de bron</th><th scope="col">Getoond</th></tr></thead>
        <tbody>%(correcties)s</tbody></table></div>
    </div>
  </div>
</section>

<section class="blok" id="niet" aria-labelledby="n-kop">
  <div class="blok__kop"><h2 id="n-kop">Wat we bewust niet gebruiken</h2></div>
  <div class="card"><div class="card__body">
    <dl class="deflist">
      <div><dt>Het dummy-datamodel</dt><dd>Een eerdere versie van deze site draaide op
        <code>kompas_dummy_data.json</code>: 12 procesfasen, 16 beslismomenten en 22 rollen
        in 9 clusters. De leeswijzer van dat bestand zegt zelf dat het niet gecontroleerd en
        niet vastgesteld is en niet als inhoud van het Kompas gepubliceerd mag worden. Nu er
        drie gecontroleerde bronnen liggen, is het van de site gehaald. Het bestand staat nog
        in <code>data/</code>, dus deze stap is terug te draaien.</dd></div>
      <div><dt>Kolom H van het navigatiemodel</dt><dd>%(kolomh)s</dd></div>
      <div><dt>Een koppeling tussen processen en instrumenten</dt><dd>Die bestaat in geen
        van de bronnen. Het financiële proces en de catalogus staan dus naast elkaar en niet
        in elkaar. Wij verzinnen die koppeling niet.</dd></div>
      <div><dt>Het echte VMV-logo</dt><dd>De site draagt een eigen kompasmerk. Dit is een
        prototype en geen publicatie van het programma; het moet er ook niet uitzien als
        een publicatie die het programma heeft vastgesteld.</dd></div>
    </dl>
  </div></div>
</section>

<section class="blok" id="eigenaartype" aria-labelledby="e-kop">
  <div class="blok__kop"><h2 id="e-kop">Twee dingen die we zelf hebben besloten</h2></div>
  <div class="llkolommen">
    <div class="llkolom">
      <h3>De 37 met bronlink dragen geen eigenaartype</h3>
      <p class="llkolom__sub">In de wegwijzer worden ze daarom niet weggefilterd door de
        vraag ‘van wie is het vastgoed?’, maar apart getoond. Het zijn handreikingen,
        normen en rekentools die niet aan één eigenaar hangen. Dat is ons oordeel, niet
        iets wat de bron zegt.</p>
    </div>
    <div class="llkolom">
      <h3>Verwante instrumenten zijn berekend, niet gelegd</h3>
      <p class="llkolom__sub">Op een instrumentpagina staat ‘instrumenten die hierop
        lijken’. Niemand heeft die aan elkaar gekoppeld: ze delen een subthema, een
        categorie, een subcategorie of een uitgever. Dat staat er ook bij.</p>
    </div>
  </div>
</section>

<section class="blok" id="leeswijzer" aria-labelledby="l-kop">
  <div class="blok__kop"><h2 id="l-kop">De leeswijzer van de longlist, letterlijk</h2></div>
  <div class="card"><div class="card__body">%(leeswijzer)s</div></div>
</section>

<section class="blok" id="gemaakt" aria-labelledby="h-kop">
  <div class="blok__kop"><h2 id="h-kop">Hoe deze site gemaakt is</h2></div>
  <div class="card"><div class="card__body">
    <p class="small">De site wordt gegenereerd door <code>scripts/bouw-site.py</code>, in
      pure Python zonder afhankelijkheden. De bronbestanden worden eerst omgezet naar JSON
      door de inleesscripts in de tabel hierboven; elk script controleert zijn eigen bron
      en stopt bij een afwijking. De longlist wordt bijvoorbeeld geteld tegen het
      Overzicht-tabblad van de xlsx zelf.</p>
    <p class="small">De site moet ook vanaf schijf werken. Dat sluit twee gebruikelijke
      oplossingen uit: vanaf <code>file://</code> weigert de browser <code>fetch()</code> en
      ES-modules, en een externe SVG-sprite wordt ook geweigerd. Data komt dus binnen als
      klassiek script dat een globale zet, en de iconen staan in elke pagina — alleen die
      iconen die de pagina werkelijk gebruikt.</p>
    <p class="small">De twee huisstijlfonts (IBM Plex Sans en Open Sans, beide SIL Open
      Font License 1.1) zijn als base64 in de stylesheet ingesloten, zodat ze ook vanaf
      schijf laden.</p>
  </div></div>
</section>
""" % {
        "icoon_alert": icon("i-alert", 18, 1.8),
        "icoon_info": icon("i-info", 15),
        "cijfers": "".join(
            '<div class="cijfer"><span class="cijfer__getal">%s</span>'
            '<span class="cijfer__label">%s</span></div>' % (getal, esc(label))
            for getal, label in cijfers),
        "bronrijen": bronrijen,
        "vertaalrijen": "".join(vertaalrijen),
        "aantal": b.aantal_instrumenten,
        "zonderbron": b.aantal_instrumenten - b.aantal_met_bronlink,
        "aantalzonder": len(b.zonder_subthema),
        "zonder": zonder,
        "leeg": "".join(
            "<li>%d. %s</li>" % (s_["nr"], esc(s_["naam"]))
            for h in b.navstructuur["hoofdthemas"] for s_ in h["subthemas"]
            if not any(i["herkomst"] == "navigatiemodel"
                       for i in b.per_subthema[s_["code"]])),
        "correcties": correcties,
        "kolomh": esc(nav["niet_gebruikt"]),
        "leeswijzer": "".join("<p class=\"small\">%s</p>" % esc(r)
                              for r in ll.get("leeswijzer", [])),
    }

    b.pagina("verantwoording.html", "Verantwoording",
             "Waar de inhoud van het Financieel Vastgoedkompas vandaan komt, welke keuzes "
             "redactioneel zijn en wat er nog niet klopt.",
             hoofd, nav="verantwoording", kruimels=[("Verantwoording", None)],
             subnav=[("bronnen", "De bronnen"), ("vertaling", "De vertaaltabel"),
                     ("gaten", "Wat er niet uitkomt"), ("niet", "Niet gebruikt"),
                     ("eigenaartype", "Eigen keuzes"), ("leeswijzer", "Leeswijzer"),
                     ("gemaakt", "Hoe gemaakt")])


# ====================================================================
TEGELS = [
    ("i-route", "processen.html", "processen", "Processen organiseren",
     "Help mij bij het inzichtelijk krijgen welke processen er zijn om financiën "
     "rondom verduurzaming vastgoed goed te organiseren.",
     "Bekijk de processen"),
    ("i-users", "rollen.html", "rollen", "Rollen en verantwoordelijkheden",
     "Wie is waarvoor aan zet? De vijftien rollen uit het VMV-programma, met per stap "
     "van de cyclus wie op de voorgrond staat en wat die rol bijdraagt.",
     "Bekijk de rollen"),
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
    stappen = stappenlijst(b)
    feiten = [
        "%d stappen, %d schema's" % (len(stappen),
                                     sum(len(x["blokken"]) for x in LL.SECTIES)),
        "%d rollen" % len(rollenlijst(b)),
        "%d instrumenten" % b.aantal_instrumenten,
        "%d subthema's" % len(b.subthema_van),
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
      je eigen vraag naar het proces en de rol die aan zet is, en pas daarna naar de
      instrumenten die daarbij horen. Kies hieronder waar je wilt beginnen.</p>
  </div>
</div>

<div class="tegels tegels--vijf" style="margin-bottom:32px">%(tegels)s</div>

<div class="layout layout--2r">
  <section class="card" aria-labelledby="wat-kop">
    <div class="card__head">%(icoon_compass)s<h2 id="wat-kop">Hoe het Kompas denkt</h2></div>
    <div class="card__body">
      <div class="flow" style="margin-bottom:14px">
        <div class="flow__stap"><span class="label">1. Je situatie</span>
          <p>Waar je in de cyclus staat, en over welk financieel thema je vraag gaat.</p></div>
        <div class="flow__pijl">%(icoon_pijl)s</div>
        <div class="flow__stap"><span class="label">2. Het proces en de rol</span>
          <p>Wat er geregeld moet worden, wie daarvoor aan zet is en welke keuze voorligt.</p></div>
        <div class="flow__pijl">%(icoon_pijl)s</div>
        <div class="flow__stap"><span class="label">3. Het instrument</span>
          <p>Pas dán wat je kunt gebruiken, en waarom dat bij jouw vraag past.</p></div>
      </div>
      <p class="small muted">Die volgorde is het verschil met een lijst met regelingen. Een
        instrument zonder proces eromheen helpt niemand verder.</p>
    </div>
  </section>

  <section class="card" aria-labelledby="stand-kop">
    <div class="card__head">%(icoon_chart)s<h2 id="stand-kop">De stand van zaken</h2></div>
    <div class="card__body">
      <div class="cijferstrip" style="grid-template-columns:repeat(2,minmax(0,1fr))">%(cijfers)s</div>
      <p class="tiny muted" style="margin-top:14px">De processen en rollen komen uit
        publicaties van het programma VMV, de instrumenten uit de longlist en het
        navigatiemodel. Niet alles is vastgesteld.</p>
      <a class="btn btn--block" style="margin-top:10px" href="verantwoording.html">
        Wat is echt en wat is concept? %(icoon_pijl_klein)s</a>
    </div>
  </section>
</div>

<div class="verifieer" style="margin-top:24px">%(icoon_alert)s
  <span><strong>Dit is een conceptprototype.</strong> Van de %(aantal)d instrumenten in de
  catalogus hebben er %(metbron)d een officiële bronlink; de overige %(zonderbron)d zijn
  opgesteld op basis van vakkennis en nog niet geverifieerd. Het financiële proces is een
  concept dat nog getoetst moet worden. Gebruik deze site om te oordelen over de manier van
  navigeren, niet over de inhoud.</span>
</div>
""" % {
        "tegels": "".join(tegels),
        "cijfers": "".join(
            '<div class="cijfer"><span class="cijfer__getal">%s</span>'
            '<span class="cijfer__label">%s</span></div>' % (getal, esc(label))
            for getal, label in [
                (b.aantal_instrumenten, "instrumenten"),
                (b.aantal_met_bronlink, "met officiële bronlink"),
                (len(b.subthema_van), "subthema's"),
                (len(rollenlijst(b)), "rollen"),
            ]),
        "aantal": b.aantal_instrumenten,
        "metbron": b.aantal_met_bronlink,
        "zonderbron": b.aantal_instrumenten - b.aantal_met_bronlink,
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
# De dertien thema's van het projectplan, gebundeld tot vijf richtingen.
# Deze bundeling is redactioneel: hij vertaalt de vraag zoals iemand hem
# stelt naar het thema zoals het model hem noemt.
def bouw_wegwijzer(b):
    """De wegwijzer loopt langs het navigatiemodel: hoofdthema, dan subthema.

    De derde vraag blijft het eigenaartype, want dat filtert hard. Die vraag
    geldt alleen voor de longlist: de 37 instrumenten uit het navigatiemodel
    dragen geen eigenaartype en worden apart getoond.
    """
    hoofdthemas = []
    for h in b.navstructuur["hoofdthemas"]:
        subs = []
        for s_ in h["subthemas"]:
            lijst = b.per_subthema[s_["code"]]
            regel = SUBTHEMA_NAAR_CATALOGUS.get(s_["code"], {})
            subs.append({
                "code": s_["code"], "nr": s_["nr"], "naam": s_["naam"],
                "aantal": len(lijst),
                "metbron": sum(1 for i in lijst if i["herkomst"] == "navigatiemodel"),
                "toelichting": regel.get("toelichting", ""),
            })
        codes = {i["code"] for s_ in h["subthemas"] for i in b.per_subthema[s_["code"]]}
        hoofdthemas.append({
            "code": h["code"], "naam": h["naam"], "aantal": len(codes),
            "subthemas": subs,
        })

    hoofd = """
<div class="viewhead">
  <span class="viewhead__eyebrow">De financiële wegwijzer</span>
  <h1 class="viewhead__title">Waar gaat je vraag eigenlijk over?</h1>
  <p class="viewhead__sub">Weet je nog niet goed over welk financieel thema je vraag gaat,
    of waar je hulp bij kunt gebruiken? Drie vragen brengen je van het hoofdthema naar het
    subthema uit het navigatiemodel, en daarna naar de instrumenten die daarbij horen.</p>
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
        <p class="small muted">Het navigatiemodel deelt het financiële domein in acht
          hoofdthema's en vierentwintig subthema's. Dat is de indeling waarop het Kompas
          wordt gebouwd. De %(metbron)d instrumenten met bronlink dragen die indeling zelf;
          bij de %(zonderbron)d uit de longlist is hij redactioneel gelegd. De wegwijzer
          laat per subthema zien hoe die vertaalslag is gemaakt.</p>
        <p class="tiny muted" style="margin-top:8px"><a href="verantwoording.html">De
          volledige vertaaltabel staat in de verantwoording</a></p>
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
        "metbron": b.aantal_met_bronlink,
        "zonderbron": b.aantal_instrumenten - b.aantal_met_bronlink,
    }

    b.pagina("wegwijzer.html", "Wegwijzer",
             "Drie vragen brengen je van het hoofdthema naar het subthema uit het "
             "navigatiemodel, en naar de instrumenten die daarbij horen.",
             hoofd, nav="wegwijzer", kruimels=[("Wegwijzer", None)],
             scripts=["assets/kompas-catalogus.js", "assets/wegwijzer.js"],
             databloks=[("wegwijzerdata", {
                 "hoofdthemas": hoofdthemas,
                 "bron": b.navstructuur["_meta"]["bron"],
             })])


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
        "pad": op_code[c]["pad"],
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
  <p class="tegel__tekst">Vijf ingangen: het financiële proces rond verduurzaming, de
    vijftien rollen uit het VMV-programma, een catalogus van %(aantal)d instrumenten, een
    financiële wegwijzer langs de thema's van het navigatiemodel, en een demo van een
    AI-chatbot.</p>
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

    longlist = K.lees_longlist()
    navstructuur = K.lees_navigatiestructuur()
    navinstrumenten = K.lees_navigatie_instrumenten()
    rollen = K.lees_rollen()
    print("longlist    : %d instrumenten uit %s"
          % (len(longlist["instrumenten"]), longlist["_meta"]["bron"]))
    print("navigatie   : %d hoofdthema's, %d subthema's, %d instrumenten met bronlink"
          % (len(navstructuur["hoofdthemas"]),
             sum(len(h["subthemas"]) for h in navstructuur["hoofdthemas"]),
             len(navinstrumenten["instrumenten"])))
    print("rollen      : %d rollen, %d stappen uit de VMV-publicatie van %s"
          % (len(rollen["rollen"]), len(rollen["stappen"]), rollen["_meta"]["datum"]))
    print("leerlab     : %d secties met %d schema's uit %s %s"
          % (len(LL.SECTIES), sum(len(x["blokken"]) for x in LL.SECTIES),
             LL.BRON["titel"], LL.BRON["versie"]))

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

    b = Bouwer(longlist, navstructuur, navinstrumenten, rollen)
    b.bereken()

    # Data-assets eerst: de pagina's verwijzen ernaar.
    for naam, inhoud in [("kompas-fonts.css", bouw_fonts_css()),
                         ("kompas-namen.js", bouw_namen_js(b)),
                         ("kompas-catalogus.js", bouw_catalogus_js(b))]:
        with open(os.path.join(ASSETS, naam), "w", encoding="utf-8") as fh:
            fh.write(inhoud)
        print("asset       : %-18s %6.1f kB" % (naam, len(inhoud.encode()) / 1024))

    for maker in PAGINAMAKERS:
        maker(b)

    print("pagina's    : %d" % len(b.geschreven))
    bytes_totaal = sum(os.path.getsize(os.path.join(UIT, p)) for p in b.geschreven)
    print("omvang      : %.1f MB totaal, gemiddeld %.1f kB per pagina"
          % (bytes_totaal / 1024 / 1024, bytes_totaal / 1024 / len(b.geschreven)))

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


PAGINAMAKERS = [bouw_home, bouw_processen, bouw_rollen, bouw_rolpaginas,
                bouw_catalogus, bouw_instrumentpaginas, bouw_wegwijzer,
                bouw_chatbot, bouw_verantwoording, bouw_keuzepagina]


if __name__ == "__main__":
    sys.exit(main())
