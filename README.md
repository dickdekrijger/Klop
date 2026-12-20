# Klop Watersport

Herpositionering "Vaar je vrijheid." Alles op één plek.

| Map | Inhoud |
|---|---|
| `overzicht/index.html` | **Het ene overzichtsbestand**: recap, brandbook, designsysteem, merkuitingen en de website |
| `site/index.html` | De klikbare website (213 boten), met de showroom centraal op de homepage |
| `bron/` | Ruwe bronbestanden uit de ontwerpen: recap, brandbook, merkuitingen (boards + beeld) en designsysteem (tokens, iconen, logo's, componenten) |
| `tools/` | Scripts om alles opnieuw te bouwen |
| `seo-geo/` | SEO-GEO-plan 2027 voor Klop en Maxima: zoekwoorden, posities, optimalisaties per pagina, linkbuilding en GEO (`seo-geo-plan.md`, CSV's per merk, meetdata in `data/`) en de visuele versie in JUST.LEAD.-huisstijl (`rapport/index.html`, opnieuw bouwen met `python3 tools/seo_rapport_html.py`) |
| `maxima-configurator/` | Maxima-configurator 2.0 voor alle 32 modellen, gekoppeld aan de site (zie de README in die map) |

## Opnieuw bouwen

```bash
node tools/render_boards.js          # boards en componenten naar overzicht/ov/
node tools/render_hd.js               # scherpe 2x-sheets in overzicht/hd (niet in git), nodig voor publiceren
python3 tools/build_overzicht.py     # overzicht/index.html (sectie Code staat in tools/code_sectie.html)
python3 tools/pack_overzicht.py      # publiceerbare versie in dist/ (beelden gebundeld, site en configurator erbij)
# site/index.html opnieuw opbouwen vanaf de originele site, in deze volgorde:
python3 tools/patch_showroom.py site/index.html   # showroom-uitbreiding
python3 tools/patch_maxima.py site/index.html     # Maxima-configurator 2.0 koppelen
python3 tools/patch_configurator.py site/index.html  # configurator afgemaakt: schermvullend, Mijn Klop, opties per boottype
python3 tools/patch_mobile.py site/index.html     # mobiele UX
```

Lokaal bekijken: `python3 -m http.server` in de root en open `/overzicht/`.
Site met werkende Maxima-configurator en offerte-endpoint: `php -S localhost:8080 tools/dev-router.php` in de root en open `/`.

## Pitch (versie 2)

`pitch/index.html`: compacte pitch in tien bouwblokken, elk blok schermvullend te openen.

```bash
node tools/pitch_mockups.js                 # mockups van homepage, aanbod, bootpagina, keuzehulp en configurator
python3 tools/build_pitch.py --dist dist-pitch   # pitch/index.html, plus publiceerbare map
```
