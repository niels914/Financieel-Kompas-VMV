# Lettertypen

De site moet vanaf schijf werken, zonder internet. Daarom reizen deze twee
lettertypen mee in plaats van dat er naar Google Fonts wordt gelinkt.
`scripts/bouw-site.py` sluit ze als base64 in in `site/assets/kompas-fonts.css`.

| Bestand | Familie | Gebruik | Licentie |
|---|---|---|---|
| `ibm-plex-sans.woff2` | IBM Plex Sans (variabel, 400–700, latijns) | koppen | SIL Open Font License 1.1 |
| `open-sans.woff2` | Open Sans (variabel, 400–700, latijns) | lopende tekst | SIL Open Font License 1.1 |

Beide zijn opgehaald via de Google Fonts API en zijn de latijnse subset van de
variabele versie, dus één bestand dekt het hele gewichtsbereik.

Copyright © 2017 IBM Corp., gereserveerde fontnaam "Plex".
Copyright © Steve Matteson, gereserveerde fontnaam "Open Sans".

De volledige licentietekst staat in `OFL.txt`. De SIL Open Font License staat
insluiten in een website uitdrukkelijk toe; de fonts mogen niet los worden
verkocht en de gereserveerde namen mogen niet voor afgeleiden worden gebruikt.

Deze keuze volgt de huisstijl van vmv-kenniskompas.nl, dat dezelfde twee
families gebruikt: IBM Plex Sans voor koppen, Open Sans voor tekst.
