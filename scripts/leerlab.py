#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Het financiële proces uit het leerlab 'Versneld van plan naar uitvoering'.

Bron: VMV, Leerlab Utrecht, kennisproduct 'Financiële en juridische
randvoorwaarden', versie 0.1 van 10 december 2026, door Gijs Kant en Pim
Beckers, in samenwerking met de leerpartnergemeenten Utrecht, Amsterdam,
Apeldoorn, Deventer en Eindhoven.

Het is een CONCEPT: het product moet nog getoetst worden onder gemeenten en
experts. Dat staat ook op de pagina zelf.

De inhoud staat hier als data, niet als HTML, zodat scripts/bouw-site.py hem
in de huisstijl kan tekenen en de schema's los van hun vorm te lezen zijn.
Elk blok draagt het dianummer waar het vandaan komt.

De `soort` van een blok bepaalt welke tekenaar in bouw-site.py hem oppakt.
"""

BRON = {
    "titel": "Financiële en juridische randvoorwaarden",
    "leerlab": "Leerlab ‘Versneld van plan naar uitvoering’",
    "versie": "0.1",
    "datum": "10 december 2026",
    "status": "een concept dat nog getoetst moet worden onder gemeenten en experts",
    "auteurs": ["Gijs Kant", "Pim Beckers"],
    "partners": ["Utrecht", "Amsterdam", "Apeldoorn", "Deventer", "Eindhoven"],
    "experts": ["Niek Daamen (VMV en VNG)", "Rob Wiegers (Op Naar Nul)",
                "Rein-Aart van Vugt (Deloitte, lid commissie BBV)",
                "Sander de Clerck (Republiq)"],
    "aanleiding": "Gemeenten willen versnellen in verduurzaming, maar de stap van plan "
                  "naar uitvoering blijkt lastig. Budget, capaciteit en versnipperde "
                  "verantwoordelijkheid zorgen ervoor dat plannen blijven liggen.",
    "doel": "Gemeenten helpen om de financiële en juridische randvoorwaarden rond "
            "verduurzaming vooraf goed in te richten: budget en krediet, geldstromen en "
            "verantwoording, binnen de kaders van het BBV, verrekening met huurders. "
            "Voor vastgoed, financiën en control samen.",
}

# --------------------------------------------------------------------
# De secties van het proces. Elke sectie heeft blokken; elk blok heeft een
# soort die bepaalt hoe hij getekend wordt.
# --------------------------------------------------------------------
SECTIES = [

    # ----------------------------------------------------------------
    {
        "id": "randvoorwaarden",
        "kort": "Randvoorwaarden",
        "merk": "Vooraf",
        "titel": "Drie randvoorwaarden, met het BBV eronder",
        "lead": "Het leerlab werkt drie randvoorwaarden uit het kennisproduct "
                "‘Organisatiemodellen’ verder uit. Capaciteit valt buiten scope.",
        "blokken": [
            {
                "id": "randvoorwaarden-kaarten", "soort": "kaarten", "dia": 6,
                "titel": "Wat is er nodig",
                "items": [
                    {"label": "Buiten scope", "titel": "Capaciteit", "toon": "uit",
                     "tekst": "Ruimte en mensen om een programma in te richten; "
                              "makkelijker in (middel)grote gemeenten."},
                    {"label": "Hoofdstuk 2 en 3", "titel": "Middelen",
                     "tekst": "Een eigen krediet voor verduurzaming met een duidelijk "
                              "commitment voor toekomstige jaren."},
                    {"label": "Hoofdstuk 2", "titel": "Helder mandaat",
                     "tekst": "Ambtelijk opdrachtgever en programmamanager hebben "
                              "(financiële) bevoegdheid."},
                    {"label": "Hoofdstuk 5", "titel": "Verantwoording",
                     "tekst": "Stuur financieel tijdig bij, verantwoord via de P&C-cyclus "
                              "en monitor energiebesparing en CO₂-reductie."},
                ],
                "voet": "Hieronder ligt het fundament: het Besluit begroting en "
                        "verantwoording provincies en gemeenten (BBV).",
            },
            {
                "id": "drie-vragen", "soort": "kaarten", "dia": 7,
                "titel": "Drie vragen op volgorde",
                "lead": "Dit is de ruggengraat van het hele proces.",
                "items": [
                    {"label": "Vooraf", "titel": "Hoe regel je het krediet?",
                     "tekst": "Krediet per project of programma, voorwaarden en mandaat."},
                    {"label": "Tijdens", "titel": "Hoe ga je om met de uitgaven?",
                     "tekst": "Geldstromen per project: verduurzaming, MJOP, subsidies "
                              "en overig."},
                    {"label": "Doorlopend", "titel": "Hoe leg je verantwoording af?",
                     "tekst": "Wie neem je mee, op welk niveau en waarop rapporteer je?"},
                ],
                "voet": "Juridische voorwaarden — kaders waar je je aan houdt. Spelregels "
                        "uit het BBV: investering of onderhoud, activeren, afschrijven, "
                        "dekken en financieren, rente.",
            },
        ],
    },

    # ----------------------------------------------------------------
    {
        "id": "krediet",
        "kort": "Krediet aanvragen",
        "merk": "Vooraf",
        "titel": "Het krediet aanvragen",
        "lead": "Hoe regel je de financiën voor verduurzaming, voordat de uitvoering "
                "begint?",
        "blokken": [
            {
                "id": "vijf-vragen", "soort": "genummerd", "dia": 9,
                "titel": "Vijf vragen vóór je krediet aanvraagt",
                "items": [
                    {"titel": "Vraag je aan per project of als programma?",
                     "sub": "Hangt samen met het organisatiemodel: 1a, 1b, 2a of 2b."},
                    {"titel": "Voor welke periode?",
                     "sub": "Bijvoorbeeld een meerjarig krediet tot 2030, met jaarschijven."},
                    {"titel": "Met welke onderbouwing en scope ga je naar de raad?",
                     "sub": "Routekaart en Klimaatakkoord als basis; alleen het "
                            "verduurzamingsdeel van de projecten."},
                    {"titel": "Welke voorwaarden hang je aan je kredietaanvraag?",
                     "sub": "Energetische doelen, (on)rendabiliteit, subsidies en "
                            "afschrijvingsregels."},
                    {"titel": "Wie heeft mandaat over de financiën?",
                     "sub": "Kan het programma binnen de kaders zelf uitgeven?"},
                ],
            },
            {
                "id": "krediet-vergelijking", "soort": "vergelijking", "dia": 10,
                "titel": "Krediet per project of krediet per programma",
                "koppen": ["Onderwerp", "Krediet per project", "Krediet voor het programma"],
                "rijen": [
                    ["Aanvraag", "Per project, met een eigen raadsvoorstel",
                     "Eén verzamelkrediet voor het programma (bijvoorbeeld met "
                     "jaarschijven), met een eigen raadsvoorstel"],
                    ["Voorwaarden", "Projectspecifiek: maatregelen en prestatie van het "
                     "gebouw", "Portefeuillebreed: doelen uit routekaart en Klimaatakkoord"],
                    ["Flexibiliteit", "Per project; budget per project aanvragen kost tijd",
                     "Schuiven tussen projecten mogelijk bij mee- en tegenvallers"],
                    ["Verantwoording", "Per gebouw",
                     "Op programmaniveau, met afwijkingen per gebouw"],
                    ["Past bij organisatiemodel", "1a en 1b", "2a en 2b"],
                ],
            },
            {
                "id": "krediettrechter", "soort": "keten", "dia": 11,
                "titel": "Van bestuur naar project: het krediet als trechter",
                "items": [
                    {"titel": "Raad", "toon": "diep",
                     "tekst": "Stelt het krediet en de voorwaarden vast."},
                    {"titel": "Krediet verduurzaming", "toon": "teal",
                     "merk": "€ 40 mln. tot 2033",
                     "tekst": "Voorwaarden: realistische inschatting van de "
                              "(on)rendabiliteit, energiebesparing, afschrijvingsregels."},
                    {"titel": "Programma verduurzaming", "merk": "mandaat",
                     "tekst": "Besteedt het krediet binnen de voorwaarden."},
                    {"titel": "Projecten", "merk": "+ DUMAVA per project",
                     "tekst": "Elk project langs de checklist duurzaamheidskrediet: "
                              "CO₂-besparing en energiereductie."},
                ],
                "voet": "Een krediet geldt voor investeringen, en alleen voor het "
                        "verduurzamingsdeel van de projecten. Een deel van de "
                        "verduurzaming wordt soms via onderhoud ((D)MJOP) gerealiseerd; "
                        "dat onderhoud heeft een eigen dekking via de begroting.",
            },
            {
                "id": "kredietvoorwaarden", "soort": "kolommen", "dia": 12,
                "titel": "Welke voorwaarden hang je aan het krediet?",
                "kolommen": [
                    {"titel": "Op programmaniveau",
                     "sub": "Vastgelegd bij de raad, voor een bepaalde looptijd",
                     "items": [
                         "Commitment aan het Klimaatakkoord en de eigen routekaart",
                         "Energetische doelen voor de portefeuille, zoals "
                         "energiebesparing en CO₂-reductie",
                         "Looptijd en jaarschijven, bijvoorbeeld tot 2030",
                         "Een realistische inschatting van de (on)rendabiliteit",
                         "Verwacht aandeel subsidie, zoals DUMAVA",
                         "Afschrijvingsregels: 20, 25 of 40 jaar?",
                     ]},
                    {"titel": "Op projectniveau",
                     "sub": "Getoetst per gebouw, vóór de uitgave",
                     "items": [
                         "Krediet voor het gehele project, waarbij het "
                         "verduurzamingsdeel duidelijk geallokeerd is",
                         "Checklist duurzaamheidskrediet: CO₂-besparing en "
                         "energiereductie per maatregel",
                         "Dekking vanuit MJOP, toegankelijkheid en brandveiligheid is "
                         "geregeld",
                         "Subsidiemogelijkheden zijn onderzocht",
                     ]},
                ],
            },
            {
                "id": "mandaat", "soort": "trap", "dia": 13,
                "titel": "Mandaat: wie bepaalt over de financiën?",
                "treden": [
                    {"titel": "Raad", "toon": "diep",
                     "tekst": "Stelt krediet, looptijd en voorwaarden vast (budgetrecht)."},
                    {"titel": "College van B&W", "toon": "teal",
                     "tekst": "Bestuurlijk verantwoordelijk; wordt actief betrokken bij "
                              "afwijkingen."},
                    {"titel": "Ambtelijk opdrachtgever en programmamanager", "toon": "mauve",
                     "tekst": "Hebben (financiële) bevoegdheid om binnen vastgesteld "
                              "krediet en voorwaarden vrij te besteden."},
                ],
                "zijkop": "Vooraf vastleggen",
                "zijitems": [
                    "Kan het programma zonder nieuw besluit projecten starten?",
                    "Mag je financieel schuiven tussen projecten en jaarschijven?",
                    "Bij welke afwijking ga je terug naar college of raad?",
                    "Is er één ambtelijk opdrachtgever voor de hele portefeuille?",
                ],
            },
        ],
    },

    # ----------------------------------------------------------------
    {
        "id": "geldstromen",
        "kort": "Geldstromen",
        "merk": "Tijdens",
        "titel": "Geldstromen in een project",
        "lead": "Wat betaal je waaruit? Een verduurzamingsproject bestaat uit "
                "componenten met elk hun eigen dekking.",
        "blokken": [
            {
                "id": "zes-geldstromen", "soort": "raster", "dia": 15,
                "titel": "Zes specifieke geldstromen",
                "items": [
                    {"titel": "MJOB",
                     "tekst": "Dek je het onderhoudsdeel uit een voorziening of uit een "
                              "reserve?"},
                    {"titel": "Exploitatie en overhead",
                     "tekst": "Welke kosten activeer je en welke komen ten laste van de "
                              "exploitatie?"},
                    {"titel": "Subsidies",
                     "tekst": "Welke subsidies zijn er, en breng je subsidies zoals DUMAVA "
                              "netto in mindering op de investering of het krediet?"},
                    {"titel": "Gebruikerswensen",
                     "tekst": "Wie betaalt voor wensen die geen verduurzaming of "
                              "onderhoud zijn?"},
                    {"titel": "Overige doelstellingen",
                     "tekst": "Zijn brandveiligheid, toegankelijkheid en dakveiligheid "
                              "apart gedekt?"},
                    {"titel": "Rente",
                     "tekst": "Reken je met de omslagrente of met een projectrente?"},
                ],
            },
            {
                "id": "dekkingsbalk", "soort": "balk", "dia": 16,
                "titel": "Het krediet dekt alleen het verduurzamingsdeel",
                "delen": [
                    {"pct": 60, "titel": "Verduurzaming", "toon": "teal",
                     "tekst": "Krediet verduurzaming"},
                    {"pct": 30, "titel": "Onderhoud uit het MJOB", "toon": "diep",
                     "tekst": "MJOP-voorziening of exploitatie"},
                    {"pct": 10, "titel": "Gebruikerswensen", "toon": "rood",
                     "tekst": "Gebruiker of beleidsveld"},
                ],
                "labels": ["Gedekt uit het krediet verduurzaming", "Andere dekking nodig"],
                "tekst": [
                    "Vaak wordt de verduurzaming van een gebouw gekoppeld aan een "
                    "natuurlijk onderhoudsmoment, bijvoorbeeld wanneer het dak of de "
                    "cv-ketel op de planning staat. Het is dan verstandig een integrale "
                    "aanpak op te zetten, zodat naast de verduurzaming ook het "
                    "(achterstallig) onderhoud wordt aangepakt.",
                    "Daarnaast is het handig te kijken of er gebruikerswensen of "
                    "functionele aanpassingen gelijk mee kunnen. Dat betekent wel dat de "
                    "scope breder wordt dan verduurzaming alleen, en dat er voor meer dan "
                    "verduurzaming dekking gevonden moet worden.",
                    "Ontbreekt dekking voor onderhoud of overige projectonderdelen, dan "
                    "staat de uitvoering onder druk. Hetzelfde geldt voor toegankelijkheid, "
                    "brandveiligheid, klimaatadaptatie en biodiversiteit: zorg voor dekking.",
                ],
                "percentages_zijn": "een voorbeeldverhouding uit het leerlab, geen norm",
            },
            {
                "id": "omvangroute", "soort": "niveaus", "dia": 17,
                "titel": "De route volgt de omvang van de ingreep",
                "items": [
                    {"merk": "S", "titel": "Klein: via beheer en onderhoud",
                     "tekst": "Dakisolatie, ledverlichting of pv-panelen in de reguliere "
                              "onderhoudscyclus.",
                     "rechts": "Uit het MJOB"},
                    {"merk": "M", "titel": "Middel: integrale verduurzaming",
                     "tekst": "Complexere projecten of gebouwen, te groot voor regulier "
                              "onderhoud. Als los project of als programma.",
                     "rechts": "Verduurzamingsdeel uit het krediet, onderhoudsdeel uit "
                               "het MJOB"},
                    {"merk": "L", "titel": "Groot: renovatie of sloop-nieuwbouw",
                     "tekst": "Complexe en omvangrijke projecten met eigen sturing.",
                     "rechts": "Verduurzamingsdeel uit het krediet, onderhoudsdeel uit "
                               "het MJOB"},
                ],
                "na": [
                    {"titel": "Na verduurzaming — optie A",
                     "tekst": "MJOB ongewijzigd, onderhoud is op peil."},
                    {"titel": "Na verduurzaming — optie B",
                     "tekst": "Nieuw MJOB voor het verduurzaamde gebouw."},
                ],
                "voet": "Kleine bedragen gaan ten laste van de exploitatie. De splitsing "
                        "MJOP–verduurzaming is een interne keuze, geen BBV-eis.",
            },
            {
                "id": "subsidies-overhead", "soort": "kaarten", "dia": 18,
                "titel": "Subsidies, voorbereiding en overhead",
                "items": [
                    {"titel": "Subsidies", "toon": "teal",
                     "tekst": "Subsidies die direct bij het actief horen, zoals DUMAVA, "
                              "breng je in mindering op de investering: netto activeren. "
                              "Een bestemmingsreserve mag niet in mindering; die zet je in "
                              "voor de jaarlijkse kapitaallasten."},
                    {"titel": "Voorbereiding en onderzoek", "toon": "mauve",
                     "tekst": "Voorbereidingskosten worden geactiveerd. Onderzoek alleen "
                              "voor zover het bijdraagt aan de totstandkoming van het "
                              "actief."},
                    {"titel": "Overhead", "toon": "diep",
                     "tekst": "Een redelijk deel van de indirecte kosten en de rente "
                              "tijdens de bouw mag in de investering; overhead via een "
                              "opslag. De rest komt ten laste van de exploitatie, zoals "
                              "onderzoeken die niet bijdragen aan het actief, "
                              "funderingsherstel en tijdelijke huisvesting."},
                ],
            },
        ],
    },

    # ----------------------------------------------------------------
    {
        "id": "bbv",
        "kort": "Spelregels BBV",
        "merk": "Fundament",
        "titel": "Spelregels uit het BBV",
        "lead": "De juridische kaders: investering of onderhoud, activeren, afschrijven, "
                "dekken en rente.",
        "blokken": [
            {
                "id": "beslisboom", "soort": "beslisboom", "dia": 20,
                "titel": "Investering of onderhoud? Het antwoord bepaalt de boeking",
                "start": "Kosten aan een bestaand gebouw?",
                "vraag": "Leidt het tot:",
                "criteria": ["Kwaliteitsverbetering?", "Levensduurverlenging?",
                             "Wet- en regelgeving?"],
                "criterianoot": "Hoeft niet aan alle vragen te voldoen",
                "ja": {"titel": "Investering",
                       "tekst": "Activeren en afschrijven over de gebruiksduur."},
                "nee": {"titel": "Onderhoud",
                        "tekst": "Niet activeren; onderhoud volgt zijn eigen route."},
                "vervolg": [
                    {"titel": "Klein onderhoud", "tekst": "Lasten in de exploitatie."},
                    {"titel": "Groot onderhoud",
                     "tekst": "Exploitatie óf onderhoudsvoorziening."},
                ],
            },
            {
                "id": "activeren", "soort": "staat", "dia": 21,
                "titel": "Activeren: wat telt mee in de investering?",
                "regels": [
                    {"label": "Inkoop- of aanneemsom (directe kosten)",
                     "bedrag": "€ 1.000.000"},
                    {"label": "+ bijkomende kosten en voorbereidingskosten",
                     "bedrag": "€ 200.000", "inspring": 1},
                    {"label": "+ redelijk deel indirecte kosten en rente tijdens de bouw",
                     "bedrag": "€ 250.000", "inspring": 1},
                    {"label": "− bijdragen van derden, zoals DUMAVA-subsidie",
                     "bedrag": "− € 300.000", "inspring": 1},
                ],
                "totaal": {"label": "Te activeren investering (netto)",
                           "bedrag": "€ 1.150.000"},
                "voet": "Dit bedrag schrijf je af over de gebruiksduur.",
                "letop": [
                    "Een bestemmingsreserve mag niet in mindering. Zet die in voor de "
                    "dekking van de kapitaallasten.",
                    "Onderzoekskosten activeer je alleen als het bijdraagt aan het actief.",
                    "Overhead mag je via een opslag toerekenen aan projecten.",
                    "Bedragen onder de activeringsgrens uit de eigen financiële "
                    "verordening gaan naar de exploitatie.",
                ],
                "voorbeeld": "De bedragen zijn een rekenvoorbeeld uit het leerlab.",
            },
            {
                "id": "dekken-financieren", "soort": "kolommen", "dia": 22,
                "titel": "Dekken is niet hetzelfde als financieren",
                "kolommen": [
                    {"titel": "Dekken — de begroting", "toon": "rood",
                     "sub": "Kun je de jaarlijkse lasten dragen?",
                     "items": [
                         "Kapitaallasten = afschrijving + toegerekende rente",
                         "Komen elk jaar terug in de begroting (baten en lasten)",
                         "Dekking uit structurele begrotingsruimte of uit een "
                         "kapitaaldekkingsreserve",
                     ]},
                    {"titel": "Financieren — de balans", "toon": "diep",
                     "sub": "Waar komt het vandaan om de rekening te betalen?",
                     "items": [
                         "Uit leningen of eigen vermogen (reserves)",
                         "De financiering bepaalt de rentelast, en daarmee een deel van "
                         "de kapitaallasten",
                         "Rente toerekenen: omslag of project",
                     ]},
                ],
                "voet_titel": "Kapitaaldekkingsreserve",
                "voet_items": [
                    "Groot genoeg voor de hele afschrijvingsperiode.",
                    "Saldo gelijk aan de boekwaarde, anders naar rato onttrekken.",
                    "Rente alleen onttrekken als die eerder is toegevoegd.",
                ],
            },
            {
                "id": "afschrijven", "soort": "balken", "dia": 23,
                "titel": "Afschrijven: de termijn volgt de gebruiksduur",
                "lead": "Afschrijven kan via de componentenbenadering, zoals hieronder, "
                        "of geheel op één regel, zoals op ‘verduurzaming’.",
                "items": [
                    {"label": "Grond", "jaren": 0, "toon": "uit", "toelichting": "niet afschrijven"},
                    {"label": "Gebouw", "jaren": 40},
                    {"label": "Liftinstallatie", "jaren": 20},
                    {"label": "Verduurzaming", "jaren": 25, "toon": "teal",
                     "toelichting": "20 – 25 jaar", "nadruk": True},
                    {"label": "Verwarmingsinstallatie", "jaren": 15},
                    {"label": "Vloerbedekking", "jaren": 10},
                ],
                "noten": [
                    "Consistent en resultaatonafhankelijk. Wijzigen alleen met een "
                    "gegronde reden: vooruitkijkend en via een begrotingswijziging.",
                    "Alternatief: het gebouw in zijn geheel activeren met één termijn. "
                    "Onderdelen vallen dan onder groot onderhoud, via een voorziening.",
                ],
            },
            {
                "id": "restwaarde", "soort": "kolommen", "dia": 24,
                "titel": "Restwaarde: alleen met een reële, onderbouwde schatting",
                "merk": "Opgenomen in concept-notitie Materiële Vaste Activa; "
                        "definitieve versie begin 2027",
                "kolommen": [
                    {"titel": "Algemeen", "toon": "rood", "items": [
                        "Niet toepassen om financiële redenen",
                        "Prijspeil op het moment van ingebruikname",
                        "Reëel onderbouwd, per actief of per homogene groep",
                        "Niet zo hoog dat er te weinig wordt afgeschreven",
                        "Geen vast percentage voor de hele portefeuille",
                        "Niet zonder meer de WOZ-waarde",
                        "Geen voorgenomen, nog niet besloten bestemmingswijziging",
                    ]},
                    {"titel": "Uitgangspunt: waardering circulariteit", "toon": "teal",
                     "items": [
                         "Hergebruik van het gebouw, onderdelen of materialen",
                         "Minus de kosten van demontage, transport en verwerking",
                         "Eigen methodiek mag, zoals de Circulaire Restwaarde "
                         "Methodiek, mits objectief en controleerbaar",
                         "Bestaand vastgoed: ook resterende levensduur, aantoonbaar "
                         "hergebruik en onzekerheid in de markt",
                     ]},
                ],
                "voet": "Uit het leerlab: vraagt vastlegging, bijvoorbeeld in een "
                        "gebouwenpaspoort.",
            },
            {
                "id": "voorziening", "soort": "lijst", "dia": 25,
                "titel": "Groot onderhoud via een voorziening",
                "items": [
                    "De raad stelt de voorziening in, conform de financiële verordening.",
                    "Systematisch voeden, zodat de voorziening over de hele looptijd "
                    "volstaat.",
                    "Een actueel beheerplan is verplicht: maximaal 5 jaar oud en getoetst "
                    "op actualiteit.",
                    "Toevoeging minimaal op basis van de lasten in jaar t tot en met t+3.",
                    "Te hoog: vrijval of lagere toevoeging.",
                    "Te laag: storting verhogen; eenmalig alleen als de voorziening onder "
                    "nul komt of vanuit een bestemmingsreserve.",
                    "Achterstallig onderhoud (CROW-niveau D): voorziening op grond van "
                    "artikel 44 lid 1a, herstel binnen 4 jaar.",
                ],
                "kader_titel": "Na verduurzaming verandert het onderhoud",
                "kader_tekst": "Na (grootschalige) renovatie of verduurzaming wijzigen de "
                               "installaties en onderhoudscycli. Actualiseer daarom het "
                               "beheerplan en de toevoeging aan de voorziening, zodat MJOP "
                               "en voorziening passen bij het verduurzaamde gebouw.",
            },
            {
                "id": "rente", "soort": "opties", "dia": 26,
                "titel": "Rente: omslagrente of projectrente",
                "items": [
                    {"titel": "Uitgangssituatie", "getal": "1,33%", "toon": "grijs",
                     "tekst": "€ 12 mln. rentelasten op € 900 mln. boekwaarde. Eén "
                              "omslagrente voor alle taakvelden."},
                    {"titel": "Optie 1 — omslagrente", "getal": "1,58%", "toon": "teal",
                     "tekst": "€ 19 mln. rentelasten op € 1.200 mln. boekwaarde. Alle "
                              "taakvelden betalen mee aan de nieuwe lening tegen 3,5%."},
                    {"titel": "Optie 2 — projectrente", "getal": "2,33%", "toon": "rood",
                     "tekst": "€ 7 mln. rentelasten op € 300 mln. investering. Alleen voor "
                              "de investeringen waarvoor de lening is aangetrokken; de "
                              "rest houdt 1,33%."},
                ],
                "spelregels": [
                    "Rente toerekenen is verplicht.",
                    "Omslag op basis van de boekwaarde per 1 januari, afronden binnen 0,5%.",
                    "Nacalculatie bij een afwijking van meer dan 25%.",
                    "Rente over reserves mag, maar wordt afgeraden.",
                ],
                "voorbeeld": "De bedragen zijn een rekenvoorbeeld uit het leerlab.",
            },
        ],
    },

    # ----------------------------------------------------------------
    {
        "id": "verantwoorden",
        "kort": "Verantwoorden",
        "merk": "Doorlopend",
        "titel": "Verantwoorden en rapporteren",
        "lead": "Wie neem je mee, op welk niveau en waarop rapporteer je?",
        "blokken": [
            {
                "id": "rapportageniveaus", "soort": "vergelijking", "dia": 28,
                "titel": "Drie niveaus, elk met een eigen ritme",
                "koppen": ["Wie", "Niveau", "Waarover", "Hoe vaak"],
                "rijen": [
                    ["Raad", "Gemeente-breed, programma en totale portefeuille",
                     "Doelmatigheid: gerealiseerde en verwachte CO₂-reductie of "
                     "energievraag en de totale investeringsopgave op portefeuilleniveau. "
                     "Relateren aan gemeentelijke doelstellingen.",
                     "Jaarlijks of halfjaarlijks"],
                    ["College van B&W", "Per deelportefeuille en projecten",
                     "Inzicht in verduurzamingsprojecten, stand van zaken grote "
                     "projecten. Scopewijzigingen, vertragingen en andere strategische "
                     "keuzes die significante gevolgen hebben.",
                     "Per kwartaal"],
                    ["Interne organisatie", "Per gebouw of project",
                     "Planning, subsidies, MJOP, gebruikerswensen, tijdelijke huisvesting, "
                     "energiecontract en status. Belangrijk is de projectenpijplijn en "
                     "verwachtingen over de uitgaven in relatie tot het krediet.",
                     "Per kwartaal of maandelijks"],
                ],
                "voet": "Bij een krediet voor het programma rapporteer je de raad op "
                        "programmaniveau; bij krediet per gebouw komt elk project apart "
                        "terug.",
            },
            {
                "id": "waarop", "soort": "kaarten", "dia": 29,
                "titel": "Waarop rapporteer je?",
                "items": [
                    {"titel": "Energieprestatie", "toon": "teal", "lijst": [
                        "Werkelijk energieverbruik",
                        "CO₂-reductie werkelijk",
                        "CO₂-reductie theoretisch",
                        "Resultaat: op wat precies? Bepaal per niveau waar je op "
                        "rapporteert",
                    ]},
                    {"titel": "Financiën", "toon": "mauve", "lijst": [
                        "Jaarschijven en kasritme",
                        "Prognose: hoe ver kijk je vooruit?",
                        "Bijstelling ten opzichte van het krediet",
                        "Investeringskosten per project en per deel (verduurzaming, "
                        "onderhoud, gebruikerswensen, indirecte kosten)",
                    ]},
                    {"titel": "Randvoorwaarden", "toon": "diep", "lijst": [
                        "MJOP en onderhoud", "Subsidies", "Gebruikerswensen",
                        "Tijdelijke huisvesting", "Overige doelstellingen",
                        "Akkoord op delen energiedata",
                    ]},
                ],
                "voet": "Theoretische CO₂-reductie is direct na oplevering bekend; "
                        "werkelijk verbruik pas na een jaar meten. Rapporteer je één van "
                        "beide, of allebei?",
            },
            {
                "id": "projectlijn", "soort": "keten", "dia": 30,
                "titel": "Per project: van prognose naar resultaat",
                "items": [
                    {"titel": "Initiatief", "toon": "grijs",
                     "tekst": "Krediet gereserveerd; prognose van kosten en CO₂-reductie "
                              "of besparing op energieverbruik."},
                    {"titel": "Ontwerp", "toon": "teal",
                     "tekst": "Raming bijgesteld, voorbereidingskosten (onderzoek, "
                              "overhead, interne kosten) en subsidie aangevraagd."},
                    {"titel": "Realisatie", "toon": "teal",
                     "tekst": "Uitgaven monitoren en rapporteren op maand- of "
                              "kwartaalniveau. Planning wordt bewaakt."},
                    {"titel": "Oplevering", "toon": "teal",
                     "tekst": "Eindafrekening op basis van theoretische CO₂-besparing; "
                              "geeft ruimte voor verhoging huur. Afspraken uit allonge of "
                              "huurovereenkomst."},
                    {"titel": "Na 1 tot 3 jaar", "toon": "mauve",
                     "tekst": "Werkelijk energieverbruik en CO₂-reductie gemeten. Inzicht "
                              "in werkelijke besparing en bijdrage aan de "
                              "duurzaamheidsdoelstelling van de gemeente."},
                ],
                "voet": "Prognose – bijstelling – resultaat. Elke statuswijziging stelt de "
                        "prognose van het programma bij. Zo houdt de raad zicht op tempo, "
                        "geld en CO₂.",
            },
        ],
    },

    # ----------------------------------------------------------------
    {
        "id": "aandeslag",
        "kort": "Checklist",
        "merk": "Aan de slag",
        "titel": "Checklist voor financiële randvoorwaarden",
        "lead": "Wat je geregeld wilt hebben, in de volgorde van het proces.",
        "blokken": [
            {
                "id": "checklist", "soort": "checklist", "dia": 32,
                "titel": "Checklist",
                "kolommen": [
                    {"titel": "Vooraf — krediet", "toon": "teal", "items": [
                        "Keuze gemaakt: krediet per project of per programma",
                        "Onderbouwing rond routekaart, doelen en scope (alleen "
                        "verduurzaming)",
                        "Voorwaarden vastgelegd: energie, CO₂-besparing, rendabiliteit, "
                        "subsidies en afschrijvingen",
                        "Indien gekozen voor programma: mandaat belegd bij ambtelijk "
                        "opdrachtgever en programmamanager",
                    ]},
                    {"titel": "Tijdens — geldstromen", "toon": "mauve", "items": [
                        "Dekking geregeld voor MJOP, gebruikerswensen en overige "
                        "functionele aanpassingen",
                        "Begrotingen aannemer indien gewenst gesplitst naar componenten",
                        "Subsidies netto verwerkt; activeren volgens BBV-regels",
                        "Keuze gemaakt tussen omslagrente en projectrente",
                    ]},
                    {"titel": "Doorlopend — verantwoorden", "toon": "diep", "items": [
                        "Per doelgroep vastgelegd: wat, op welk niveau en hoe vaak",
                        "Prestatie gemeten: theoretisch én werkelijk",
                        "MJOP en voorziening na oplevering geactualiseerd",
                        "Rapportage zo veel mogelijk geautomatiseerd",
                    ]},
                ],
            },
        ],
    },
]
