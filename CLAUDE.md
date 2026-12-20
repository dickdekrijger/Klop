# CLAUDE.md: Klop Watersport en Maxima Boats

## Klant en project
- **Klop Watersport** (klopwatersport.nl): bootdealer met showroom in Hardinxveld-Giessendam, sinds 1966.
- **Maxima Boats** (maximaboats.nl): merk voor sloepen, tenders en kajuitboten, ook in Hardinxveld-Giessendam (Rivierdijk 34); ongeveer 40 dealers in 13 landen, site in 6 talen.
- Werk van JUST.LEAD.: merkstrategie ("Vaar je vrijheid."), designsysteem, pitch, klikbare site, Maxima-configurator en het SEO-GEO-plan.

## Waar staat wat
- `overzicht/`, `pitch/`, `site/`, `bron/`: merk, designsysteem en website (zie README).
- `maxima-configurator/`: configurator 2.0 met offerte-endpoint (PHP).
- `seo-geo/`: SEO-GEO-plan 2027, vastgestelde zoekwoorden (CSV) en meetdata in `seo-geo/data/`.
  - Plan opnieuw opbouwen: `python3 tools/seo_zoekwoorden.py` (tekst in `tools/seo_plan_bron.md`, zoekwoorden in het script,
    tabellen uit `seo-geo/data/`).
  - On-site scores: `python3 tools/seo_onsite_score.py <crawl-klop.json> <crawl-maxima.json>` (crawl met volledige tekst nodig).
  - Linkprofielen: `python3 tools/seo_links.py <map met Common Crawl-uitsneden> <uitvoer.json>`; de autoriteitsscore (AS) is
    een open alternatief voor Moz DA, geen DA zelf.
  - Visuele rapportpagina (JUST.LEAD.-ontwerpsysteem: Archivo, wit/zwart/oranje, boogmotief):
    `python3 tools/seo_rapport_html.py` schrijft `seo-geo/rapport/index.html` (vereist pandoc).

## Werkwijze
- Zelfstandig uitvoeren; alleen vragen bij echte twijfel, allow-lists, budgetten, MCC-instellingen,
  onomkeerbare zaken (verwijderen, live zetten bij de klant, iets naar de klant sturen) of kosten buiten budget.
- Altijd een eigen branch en pull request, nooit direct op main.
- Geen geheimen in code, logs, commits of pull requests (offerte-endpoint: mailinstellingen via de server, niet in git).
- Geen echte klantgegevens in tests; aanvragen in `maxima-configurator/aanvragen/` blijven buiten git.
- Uitleg en pull requests in gewone Nederlandse taal.

## Testen
- Lokaal bekijken: `python3 -m http.server` in de root, open `/overzicht/` of `/pitch/`.
- Site met configurator en offerte-endpoint: `php -S localhost:8080 tools/dev-router.php`.
- SEO-data: Search Console (`sc-domain:klopwatersport.nl`, `sc-domain:maximaboats.nl`) en Keyword Planner via de Google Ads-koppeling
  van JUST.LEAD.; cijfers in het plan zijn een momentopname van 20-12-2026.
