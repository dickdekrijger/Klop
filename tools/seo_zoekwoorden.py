"""Bouwt de zoekwoordtabellen (CSV + Markdown) voor het SEO-GEO-plan.

Bronnen (opgehaald 20-12-2026):
- volume en concurrentie-index: Google Keyword Planner, NL (DE waar aangegeven), gemiddelde laatste 12 maanden
- huidige positie: Google Search Console, 1-6-2026 t/m 15-12-2026, Nederland (DE-termen: Duitsland), beste rankende pagina
KEI = volume^2 / (concurrentie-index + 1).  Prioriteitsscore = 50% KEI (log-schaal) + 50% relevantie.
"""
import csv, json, math, pathlib, re

OUT = pathlib.Path(__file__).resolve().parent.parent / "seo-geo"

# zoekwoord, volume/mnd, concurrentie-index (0-100), relevantie (3=moet, 2=belangrijk, 1=extra),
# landingspagina, status pagina, huidige positie (tekst), doelpositie dec 2027 (getal), varianten
KLOP = [
 ("boten te koop", 14800, 63, 3, "/boot-kopen/", "bestaand", "43 (/boot-kopen/); 3,6 via Google Bedrijfsprofiel", 5, "boot te koop"),
 ("boot kopen", 8100, 97, 3, "/boot-kopen/", "bestaand", "29 (/boot-kopen/); 41 (/motorboot-kopen/)", 5, "boten kopen"),
 ("motorboot", 5400, 24, 3, "/motorboot-kopen/", "bestaand", "7,1", 3, "motorboten"),
 ("rubberboot", 4400, 100, 3, "/rubberboten/", "bestaand", "30,5", 5, "rubberboten"),
 ("sloep kopen", 4400, 99, 3, "/sloepen/", "bestaand", "11,6 (/sloepen/?pag=3); 21 (/sloepen/)", 3, "sloepen kopen"),
 ("buitenboordmotor", 3600, 99, 2, "/buitenboordmotoren/", "bestaand", "30,9", 10, "buitenboordmotoren"),
 ("speedboot", 2400, 24, 3, "/speedboten/", "bestaand", "2,0", 1, "speedboten (2.400)"),
 ("rib boot", 2400, 52, 3, "/ribs/", "nieuw (typepagina)", "8,4 (/grand-ribs/); 19,5 (/rubberboten/)", 3, "rib boten, rib kopen"),
 ("zodiac boot", 1900, 100, 3, "/zodiac/", "bestaand", "6,9", 3, "zodiac rubberboot"),
 ("rubberboot met motor", 1300, 100, 3, "/rubberboten/", "bestaand", "11,4", 3, "rubberboot met stuur (260)"),
 ("motorboot kopen", 1000, 97, 3, "/motorboot-kopen/", "bestaand", "4,0", 2, "motorboot te koop (1.000)"),
 ("speedboot kopen", 880, 78, 3, "/speedboten/", "bestaand", "3,9", 1, "speedboot te koop (260)"),
 ("sloep te koop", 880, 87, 3, "/sloepen/", "bestaand", "13,3 (12 mnd)", 3, "sloepen te koop"),
 ("boot verkopen", 880, 70, 2, "/diensten/boot-inruilen-of-verkopen/", "nieuw (dienstpagina)", "4,9 (homepage, 24 vertoningen)", 5, "boot inruilen (50), boot inkoop (90)"),
 ("console boot", 720, 69, 2, "/open-en-console-boten/", "bestaand", "11,9", 5, "consoleboot (480), consoleboot te koop (260)"),
 ("antaris sloep", 590, 49, 3, "/antaris/", "bestaand", "14,7", 3, "antaris fifty5 (390), antaris sixty6 (320)"),
 ("tweedehands boot kopen", 590, 79, 3, "/occasions/", "bestaand", "niet in top 100", 5, "boot occasion (140)"),
 ("buitenboordmotor onderhoud", 590, 50, 2, "/yachtservice/", "bestaand", "17 (/buitenboordmotoren/)", 5, "boot reparatie (260), boot onderhoud (210)"),
 ("tweedehands sloep", 390, 77, 3, "/occasions/sloepen/", "nieuw (filterpagina)", "4,2 (/sloepen/?pag=3)", 3, "tweedehands sloep kopen (210), sloep occasion (210)"),
 ("elektrische sloep kopen", 260, 100, 3, "/elektrische-sloepen/", "bestaand", "15,0", 5, "elektrische sloep te koop (40)"),
 ("kajuitboot kopen", 320, 65, 3, "/kajuitboten/", "bestaand", "12,3", 5, "kajuitboot te koop (320)"),
 ("quicksilver boot", 480, 84, 2, "/quicksilver/", "bestaand", "9,2", 3, "quicksilver activ"),
 ("van vossen sloep", 390, 56, 2, "/van-vossen/", "bestaand", "12,8", 3, "van vossen tender"),
 ("maril 7nxt", 390, 48, 2, "/maril/maril-7nxt/", "bestaand", "4,3", 2, "maril 6nxt (210)"),
 ("boot zonder vaarbewijs", 210, 66, 2, "/kennisbank/vaarbewijs-nodig/", "nieuw (kennisbank)", "niet in top 100", 5, "vaarbewijs nodig (90), sloep zonder vaarbewijs (30)"),
 ("boot financieren", 140, 75, 2, "/diensten/financiering/", "bestaand", "16,1", 3, "boot op afbetaling (30): nu 6,2"),
 ("wat kost een sloep", 140, 85, 2, "/kennisbank/wat-kost-een-sloep/", "nieuw (kennisbank)", "14,4 (/elektrische-sloepen/)", 3, "sloep prijs, wat kost een speedboot (30)"),
]

MAXIMA = [
 ("sloep", 6600, 72, 3, "/sloepen/", "bestaand", "7,8", 3, "sloepen"),
 ("kajuitboot", 1300, 30, 3, "/kajuitboten/", "bestaand", "7,0", 3, "kajuit boot (170), boot met kajuit (140)"),
 ("tender boot", 720, 97, 3, "/sloepen-en-tenders/", "bestaand", "5,1", 3, "tender kopen (90), tender boot kopen (50)"),
 ("tender sloep", 590, 99, 3, "/sloepen-en-tenders/", "bestaand", "6,1", 3, "tender met kajuit (20)"),
 ("elektrische sloep", 590, 96, 3, "/elektrische-sloepen/", "bestaand", "10,0", 3, "sloep elektrisch (70), elektrische tender (50)"),
 ("elektrische boot", 480, 100, 2, "/elektrische-sloepen/", "bestaand", "17,7", 5, "elektrische boot kopen (140), fluisterboot kopen (140)"),
 ("maxima sloep", 480, 60, 3, "/sloepen/", "bestaand", "1,7 (homepage); 6,3 (/sloepen/)", 1, "maxima sloepen, maxima sloep kopen"),
 ("maxima boats", 390, 50, 3, "/", "bestaand", "1,2-1,7 (diverse URL's); homepage gem. 9,0", 1, "maximaboats, maxima boten"),
 ("maxima boot", 390, 41, 3, "/", "bestaand", "5,4 (homepage); 2,6 (/sloepen-en-tenders/)", 1, "boot maxima"),
 ("luxe sloep", 320, 88, 2, "/sloepen-en-tenders/", "bestaand", "35,7 (/sloepen/)", 5, "luxe tender sloep"),
 ("sloep met kajuit", 320, 51, 3, "/kajuitboten/", "bestaand", "30,3", 3, "tender sloep met kajuit"),
 ("maxima 800 cabin", 320, 47, 3, "/maxima-800-cabin/", "bestaand", "1,5", 1, "maxima cabin 800"),
 ("maxima 620 retro", 260, 53, 3, "/maxima-620-retro-mc/", "bestaand", "9,7", 1, "maxima 620 retro mc, prijs"),
 ("kajuitsloep", 260, 47, 3, "/kajuitboten/", "bestaand", "48,4", 3, "kajuitsloep 4 slaapplaatsen"),
 ("maxima 600", 210, 53, 3, "/maxima-600/ (herstellen)", "bestaand, nu 404", "10,7 (op de 404-URL)", 1, "maxima 600 sloep, maxima 600 tender"),
 ("maxima 740", 210, 46, 3, "/maxima-740/", "bestaand", "11,8", 1, "maxima 740 tender, te koop"),
 ("maxima 630", 210, 50, 3, "/maxima-630/ (herstellen)", "bestaand, nu 404", "9,9 (verdeeld over 4 URL's)", 1, "maxima 630 elektrisch"),
 ("maxima 720 retro", 210, 41, 3, "/maxima-720-retro/", "bestaand", "15,9", 1, "maxima 720 retro prijs"),
 ("maxima 840", 170, 38, 3, "/maxima-840/", "bestaand", "2,3", 1, "maxima 840 tender"),
 ("maxima 730", 140, 46, 3, "/maxima-730/", "bestaand", "9,8", 1, "maxima 730 tender, 730i"),
 ("cabin cruiser", 140, 20, 2, "/cabin-cruisers/", "bestaand", "4,7", 3, "cabin cruiser te koop (70), cabincruiser"),
 ("nieuwe sloep kopen", 140, 61, 3, "/sloepen/", "bestaand", "niet in top 100", 5, "sloep kopen nieuw (140)"),
 ("kajuitboot met slaapplaatsen", 110, 55, 2, "/kajuitboten/", "bestaand", "1,8", 1, "boot met slaapplaatsen (90)"),
 ("maxima 550", 90, 43, 3, "/maxima-550/", "bestaand", "9,1", 1, "maxima 550 elektrisch"),
 ("maxima sloep occasion", 70, 69, 2, "/occasions/", "nieuw (dealervoorraad)", "20,4 (/sloepen/)", 3, "maxima tweedehands"),
 ("maxima dealer", 10, 90, 2, "/dealer-locator/", "bestaand", "3,7 (homepage)", 1, "maxima dealers"),
 ("schaluppe (DE)", 3600, 1, 2, "/de/schaluppen/", "bestaand", "11,7 (Duitsland); schaluppe kaufen 5,6", 5, "schaluppe kaufen (170)"),
 ("elektroboot kaufen (DE)", 720, 48, 2, "/de/elektrischen-schaluppen/", "bestaand", "niet in top 100 (Duitsland)", 10, "elektroboot (1.000)"),
]

CTR = {1: .28, 2: .15, 3: .10, 4: .07, 5: .055, 10: .02}

def ctr(pos):
    for p in sorted(CTR):
        if pos <= p:
            return CTR[p]
    return .01

def bouw(rijen):
    keis = [v * v / (c + 1) for _, v, c, *_ in rijen]
    lmax = math.log10(max(keis))
    uit = []
    for (kw, v, c, rel, lp, st, nu, doel, var), kei in zip(rijen, keis):
        kei_n = 100 * math.log10(max(kei, 1)) / lmax
        score = round(.5 * kei_n + .5 * (rel / 3 * 100))
        prio = "A" if score >= 75 else "B" if score >= 60 else "C"
        uit.append(dict(zoekwoord=kw, volume=v, concurrentie=c, kei=round(kei), relevantie=rel,
                        score=score, prioriteit=prio, landingspagina=lp, status=st,
                        positie_nu=nu, doel=doel, klikken_bij_doel=round(v * ctr(doel)), varianten=var))
    return sorted(uit, key=lambda r: -r["score"])

def nl(n):
    return f"{n:,}".replace(",", ".")

def schrijf(naam, rijen):
    with open(OUT / f"zoekwoorden-{naam}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rijen[0]), delimiter=";")
        w.writeheader(); w.writerows(rijen)
    md = ["| # | Zoekwoord | Vol./mnd | Conc. | KEI | Rel. | Score | Prio | Landingspagina | Pagina |",
          "|---|---|---:|---:|---:|:-:|---:|:-:|---|---|"]
    for i, r in enumerate(rijen, 1):
        md.append(f"| {i} | {r['zoekwoord']} | {nl(r['volume'])} | {r['concurrentie']} | {nl(r['kei'])} | {r['relevantie']} | {r['score']} | {r['prioriteit']} | `{r['landingspagina']}` | {r['status']} |")
    pos = ["| # | Zoekwoord | Positie nu | Doel dec 2027 | Klikken/mnd bij doel* | Meenemen op dezelfde pagina |",
           "|---|---|---|:-:|---:|---|"]
    for i, r in enumerate(rijen, 1):
        pos.append(f"| {i} | {r['zoekwoord']} | {r['positie_nu']} | {('1' if r['doel']==1 else 'top '+str(r['doel']))} | {nl(r['klikken_bij_doel'])} | {r['varianten']} |")
    return "\n".join(md), "\n".join(pos), sum(r["klikken_bij_doel"] for r in rijen)

def voeg_data_toe(plan):
    """Tabellen uit seo-geo/data (on-site scores en linkprofielen) en scores bij de paginakoppen in hoofdstuk 5."""
    sc = json.load(open(OUT / "data" / "onsite-scores.json"))
    lp = json.load(open(OUT / "data" / "linkprofielen.json"))
    t = ["| Site | Landingspagina | Hoofdzoekwoord | On-site score | Interne links | Grootste verbeterpunten |", "|---|---|---|---:|---:|---|"]
    for r in sorted(sc, key=lambda r: (r["site"], r["score"] or 0)):
        mis = sorted(r.get("verbeterpunten", []), key=lambda x: -float(x.rsplit("(-", 1)[1].rstrip(")")))[:3]
        mis = "; ".join(m.rsplit(" (-", 1)[0] for m in mis) or "geen"
        t.append(f"| {'Klop' if r['site'] == 'klop' else 'Maxima'} | {r['pagina']} | {r['zoekwoord']} | **{r['score']}%** | {r['inlinks']} | {mis} |")
    plan = plan.replace("{{TABEL_ONSITE}}", "\n".join(t))
    naam = {"eigen": "eigen", "dealer": "dealer", "fabrikant": "fabrikant", "platform": "platform", "media": "media"}
    l = ["| Domein | Soort | AS (0-100) | Linkende domeinen | Sterk (AS 40+) | Aandeel .nl |", "|---|---|---:|---:|---:|---:|"]
    for r in sorted(lp["profielen"], key=lambda r: -(r["AS"] or 0)):
        b = "**" if r["groep"] == "eigen" else ""
        l.append(f"| {b}{r['domein']}{b} | {naam[r['groep']]} | {b}{r['AS']}{b} | {b}{nl(r['linkende_domeinen'])}{b} | {nl(r['sterk_AS40plus'])} | {r['nl_aandeel']}% |")
    plan = plan.replace("{{TABEL_LINKPROFIEL}}", "\n".join(l))
    # scores bij de koppen van hoofdstuk 5
    idx = {(r["site"], r["pagina"]): r for r in sc}
    modellen = [r["score"] for r in sc if r["site"] == "max" and r["pagina"].startswith("/maxima-")]
    uit, site, in5 = [], None, False
    for regel in plan.split("\n"):
        uit.append(regel)
        if regel.startswith("## 5."): in5 = True
        elif regel.startswith("## 6."): in5 = False
        if regel.startswith("### 5a"): site = "klop"
        if regel.startswith("### 5b"): site = "max"
        if not (in5 and regel.startswith("#### ")): continue
        paden = re.findall(r"`(/[^`]*)`", regel)
        delen = []
        for pad in paden:
            r = idx.get((site, pad)) or idx.get((site, pad.replace("/maxima-600/", "/maxima-600-nieuw/")))
            if r: delen.append(f"`{pad}` **{r['score']}%** op \"{r['zoekwoord']}\"")
        if "Modelpagina" in regel:
            delen.append(f"alle {len(modellen)} gemeten modelpagina's: {min(modellen)} tot {max(modellen)}%")
        if not delen and "(nieuw)" in regel:
            delen.append("nieuwe pagina, nog geen score")
        if "`/ribs/`" in regel:
            r = idx[("klop", "/grand-ribs/")]; delen.append(f"nu scoort `/grand-ribs/` {r['score']}% op \"rib boot\"")
        if delen:
            uit.append("")
            uit.append("**On-site score:** " + " · ".join(delen))
    return "\n".join(uit)

zk, pk, kk = schrijf("klop", bouw(KLOP))
zm, pm, km = schrijf("maxima", bouw(MAXIMA))
plan = (pathlib.Path(__file__).with_name("seo_plan_bron.md").read_text()
        .replace("{{TABEL_KLOP_ZW}}", zk).replace("{{TABEL_KLOP_POS}}", pk)
        .replace("{{TABEL_MAXIMA_ZW}}", zm).replace("{{TABEL_MAXIMA_POS}}", pm)
        .replace("{{KLIK_KLOP}}", nl(round(kk, -2))).replace("{{KLIK_MAXIMA}}", nl(round(km, -2))))
plan = voeg_data_toe(plan)
(OUT / "seo-geo-plan.md").write_text(plan)
print("klikken bij doel: klop", kk, "maxima", km)
