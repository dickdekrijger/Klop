"""Bouwt seo-geo/rapport/index.html: het SEO-GEO-plan als visuele pagina in de JUST.LEAD.-huisstijl.

Bronnen: seo-geo/seo-geo-plan.md (tekst), seo-geo/zoekwoorden-*.csv, seo-geo/data/*.json.
Vereist pandoc. Gebruik: python3 tools/seo_rapport_html.py
"""
import csv, html, json, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SG = ROOT / "seo-geo"
OUT = SG / "rapport" / "index.html"
esc = html.escape


def nl(n):
    return f"{n:,}".replace(",", ".")


def lees_csv(naam):
    with open(SG / f"zoekwoorden-{naam}.csv") as f:
        return list(csv.DictReader(f, delimiter=";"))


def eerste_positie(tekst):
    m = re.search(r"\d+(?:,\d+)?", tekst)
    if "niet in top 100" in tekst or not m:
        return None
    return float(m.group().replace(",", "."))


plan = (SG / "seo-geo-plan.md").read_text()
links = json.load(open(SG / "data" / "linkprofielen.json"))
scores = json.load(open(SG / "data" / "onsite-scores.json"))
kw = {"klop": lees_csv("klop"), "maxima": lees_csv("maxima")}
klik = {k: sum(int(r["klikken_bij_doel"]) for r in v) for k, v in kw.items()}

# ---------- tekstdeel: alles vanaf hoofdstuk 1, via pandoc ----------
romp = plan[plan.index("## 1. Werkwijze"):]
romp = romp.replace("\n---\n", "\n")
frag = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--no-highlight"], input=romp,
                      capture_output=True, text=True, check=True).stdout
frag = re.sub(r"<table>", '<div class="scroll"><table>', frag).replace("</table>", "</table></div>")
# id's voor hoofdstukken (h2) zodat de navigatie werkt
hoofdstukken = []
def h2(m):
    tekst = " ".join(re.sub("<[^>]+>", "", m.group(2)).split())
    nr = re.match(r"(\d+)\.", tekst)
    hid = f"h{nr.group(1)}" if nr else re.sub(r"[^a-z0-9]+", "-", tekst.lower()).strip("-")
    hoofdstukken.append((hid, re.sub(r"^\d+\.\s*", "", tekst)))
    return f'<h2 id="{hid}" class="jl-h jl-h2">{m.group(2)}</h2>'
frag = re.sub(r'<h2( id="[^"]*")?>(.*?)</h2>', h2, frag, flags=re.S)
frag = re.sub(r'<h3( id="[^"]*")?>', '<h3 class="jl-h jl-h3">', frag)
# score-regels in hoofdstuk 5 als chip
frag = re.sub(r"<p><strong>On-site score:</strong>(.*?)</p>", r'<p class="chip"><span>On-site score</span>\1</p>', frag)

# ---------- samenvatting: tien acties ----------
kort = plan[plan.index("## In het kort"):plan.index("## 1. Werkwijze")]
acties = re.findall(r"^\d+\. (.+)$", kort, re.M)
def md_inline(t):
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t
acties_html = "".join(
    f'<li class="actie"><span class="nr">{i}</span><p>{md_inline(a)}</p></li>' for i, a in enumerate(acties, 1))

# ---------- grafiek 1: autoriteitsscore ----------
groepnaam = {"eigen": "eigen", "dealer": "dealer", "fabrikant": "fabrikant", "platform": "platform", "media": "media"}
prof = [p for p in links["profielen"] if p["AS"] is not None and p["groep"] != "media"]
prof.sort(key=lambda p: -p["AS"])
as_rows = "".join(
    f'<div class="bar{" eigen" if p["groep"] == "eigen" else ""}" title="{esc(p["domein"])}: AS {p["AS"]}, '
    f'{nl(p["linkende_domeinen"])} linkende domeinen">'
    f'<span class="lbl">{esc(p["domein"])}<small>{groepnaam[p["groep"]]}</small></span>'
    f'<span class="trk"><i style="width:{p["AS"]}%"></i></span><b>{p["AS"]}</b>'
    f'<span class="rd">{nl(p["linkende_domeinen"])}</span></div>' for p in prof)

# ---------- grafiek 2: on-site scores ----------
def score_rows(site):
    rs = sorted([r for r in scores if r["site"] == site and r["score"] is not None], key=lambda r: r["score"])
    return "".join(
        f'<div class="bar{" laag" if r["score"] < 60 else ""}" title="{esc(r["pagina"])} op &quot;{esc(r["zoekwoord"])}&quot;: {r["score"]}%">'
        f'<span class="lbl">{esc(r["pagina"])}<small>{esc(r["zoekwoord"])}</small></span>'
        f'<span class="trk"><i style="width:{r["score"]}%"></i><em style="left:90%"></em></span><b>{r["score"]}%</b></div>'
        for r in rs)

# ---------- grafiek 3: positie nu -> doel (A-zoekwoorden) ----------
MAXPOS = 50
def x(p):
    return min(p, MAXPOS) / MAXPOS * 100
def pos_rows(naam):
    out = []
    for r in kw[naam]:
        if r["prioriteit"] != "A":
            continue
        nu = eerste_positie(r["positie_nu"]); doel = int(r["doel"])
        nu_x = x(nu) if nu else 100
        nu_txt = f"{nu:g}".replace(".", ",") if nu else "niet in top 100"
        lo, hi = sorted([x(doel), nu_x])
        out.append(
            f'<div class="pos" title="{esc(r["zoekwoord"])}: nu {nu_txt}, doel {"1" if doel == 1 else "top " + str(doel)}">'
            f'<span class="lbl">{esc(r["zoekwoord"])}<small>{nl(int(r["volume"]))} per maand</small></span>'
            f'<span class="trk"><span class="lijn" style="left:{lo}%;width:{hi - lo}%"></span>'
            f'<span class="dot nu{" buiten" if not nu else ""}" style="left:{nu_x}%"></span>'
            f'<span class="dot doel" style="left:{x(doel)}%"></span></span>'
            f'<b>{nu_txt} → {"1" if doel == 1 else "top " + str(doel)}</b></div>')
    return "".join(out)

# ---------- kerncijfers ----------
eig = {p["domein"]: p for p in links["profielen"]}
dealers_linken = 8
stats = [
    ("55", "vastgestelde zoekwoorden", "27 voor Klop, 28 voor Maxima"),
    (nl(round(klik["klop"] + klik["maxima"], -2)), "klikken per maand bij doel", f"Klop {nl(round(klik['klop'], -2))}, Maxima {nl(round(klik['maxima'], -2))} (schatting)"),
    (str(eig["klopwatersport.nl"]["AS"]), "autoriteitsscore Klop", f"{eig['klopwatersport.nl']['linkende_domeinen']} linkende domeinen, sterkste dealer"),
    ("8/37", "Maxima-dealers die linken", "de snelste linkwinst van het plan"),
]
stats_html = "".join(
    f'<div class="stat"><div class="n">{n}</div><div class="u">{esc(u)}</div><p>{esc(t)}</p></div>' for n, u, t in stats)

nav = "".join(f'<a href="#{hid}">{esc(t.split(":")[0])}</a>' for hid, t in hoofdstukken)

CSS = r"""
@font-face{font-family:Archivo;src:url(fonts/Archivo-wdth-normal.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-style:normal;font-display:swap}
@font-face{font-family:Archivo;src:url(fonts/Archivo-wdth-italic.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-style:italic;font-display:swap}
:root{color-scheme:light dark;--black:#0a0a0b;--white:#fff;--orange:#ff5a1f;
 --bg:light-dark(#fff,#0a0a0b);--alt:light-dark(#f3f3f3,#1a1a1b);--ink:light-dark(#0a0a0b,#fff);
 --body:light-dark(#3a3a3a,#ffffffb3);--label:light-dark(#6b6b6b,#ffffff8c);--line:light-dark(#0a0a0b38,#ffffff29);
 --hair:light-dark(#0a0a0b1a,#ffffff29);--trk:light-dark(#e9e9e9,#2a2a2b);--ctx:light-dark(#3a3a3a,#bdbdbd);
 --gutter:clamp(20px,4.2vw,72px);--section:clamp(72px,9vw,150px);--ease:cubic-bezier(.16,1,.3,1)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:72px;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:400 clamp(16px,1.2vw,18px)/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:1240px;margin:0 auto;padding:0 var(--gutter)}
.jl-h{margin:0;font-weight:600;letter-spacing:-.03em;line-height:1.02;font-variation-settings:"wdth" 90}
.jl-display{font-size:clamp(40px,6.4vw,104px)}
.jl-h2{font-size:clamp(32px,4.4vw,64px);margin:var(--section) 0 28px;padding-top:28px;border-top:1px solid var(--line)}
.jl-h3{font-size:clamp(22px,2vw,30px);margin:56px 0 16px}
h4{font:600 19px/1.25 Archivo,sans-serif;margin:40px 0 8px;font-variation-settings:"wdth" 90}
.acc{font-style:italic;font-weight:800;color:transparent;-webkit-text-stroke:max(1.5px,.026em) currentColor}
.acc{-webkit-text-stroke-color:var(--white)}
.lead{font:500 clamp(18px,1.6vw,24px)/1.25 Archivo,sans-serif;letter-spacing:-.018em;max-width:34em}
.kicker{display:inline-flex;align-items:center;gap:8px;font:500 14px/1.3 Archivo,sans-serif;color:var(--label)}
.kicker::before{content:"";width:10px;height:13px;background:currentColor;border-radius:999px 999px 1px 1px}
p,li{color:var(--body);max-width:72ch}
strong{color:var(--ink);font-weight:600}
a{color:inherit;text-underline-offset:3px}
code{font:500 .9em/1 Archivo,monospace;background:var(--alt);padding:2px 6px;border-radius:6px;overflow-wrap:anywhere}
pre{background:var(--black);color:#fff;padding:20px 24px;border-radius:16px;overflow-x:auto;font:13px/1.55 ui-monospace,Menlo,monospace}
pre code{background:none;padding:0;color:inherit;font:inherit}
.scroll{overflow-x:auto;margin:20px 0;border-top:1px solid var(--ink)}
table{border-collapse:collapse;width:100%;font-size:15px}
th{text-align:left;font-weight:600;color:var(--ink);padding:12px 14px 12px 0;border-bottom:1px solid var(--line);vertical-align:bottom}
td{padding:11px 14px 11px 0;border-bottom:1px solid var(--hair);vertical-align:top;color:var(--body)}
td code,th code{white-space:nowrap}
/* hero */
.hero{background:var(--black);color:#fff;padding:clamp(28px,4vw,48px) 0 0;border-radius:0}
.hero .kicker{color:#ffffffb3}
.hero p{color:#ffffffb3}.hero strong{color:#fff}
.top{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:clamp(48px,7vw,110px)}
.logo{font:900 italic 22px/1 Archivo,sans-serif;font-variation-settings:"wdth" 70;letter-spacing:.01em}
.hero h1{max-width:13em;margin:18px 0 28px}
.arcade{display:flex;gap:12px;height:56px;padding:16px 16px 0;margin-top:clamp(48px,6vw,96px)}
.arcade i{flex:1;border:1px solid #ffffff29;border-bottom:0;border-radius:999px 999px 0 0}
.sheet{background:var(--bg);border-radius:32px 32px 0 0;margin-top:-1px;position:relative}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:0;border-top:1px solid var(--line);padding-top:8px}
.stat{padding:24px 24px 24px 0;border-bottom:1px solid var(--hair)}
.stat .n{font:600 clamp(48px,5.4vw,84px)/1 Archivo,sans-serif;letter-spacing:-.03em;font-variation-settings:"wdth" 90;color:var(--orange)}
.stat .u{font:600 20px/1.15 Archivo,sans-serif;margin-top:8px;font-variation-settings:"wdth" 90}
.stat p{font-size:15px;margin:8px 0 0}
nav.scroll{position:sticky;top:0;z-index:5;display:flex;gap:8px;padding:12px var(--gutter);margin:0;background:var(--bg);border-top:0;border-bottom:1px solid var(--hair)}
nav a{flex:none;text-decoration:none;font:500 14px/1 Archivo,sans-serif;padding:12px 16px;border:1px solid var(--ink);border-radius:999px;transition:background .6s var(--ease)}
nav a:hover,nav a:focus-visible{background:var(--orange);border-color:var(--orange);color:var(--black)}
@media(max-width:900px){nav.scroll{position:static}}
:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
/* acties */
.acties{list-style:none;padding:0;margin:32px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.actie{background:var(--alt);border-radius:20px;padding:24px;display:flex;gap:16px;max-width:none}
.actie:first-child{background:var(--orange)}.actie:first-child p,.actie:first-child strong{color:var(--black)}
.actie .nr{flex:none;width:40px;height:52px;border-radius:999px 999px 8px 8px;background:var(--ink);color:var(--bg);display:grid;place-items:center;font:600 18px/1 Archivo,sans-serif}
.actie p{margin:0;font-size:16px}
/* grafieken */
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr));gap:24px;margin-top:32px}
.fig{border-top:1px solid var(--ink);padding-top:20px}
.fig h3{margin:0 0 6px}.fig .sub{margin:0 0 20px;font-size:15px}
.bar,.pos{display:grid;grid-template-columns:minmax(0,11.5em) minmax(0,1fr) 3.6em;gap:12px;align-items:center;padding:6px 0;border-bottom:1px solid var(--hair)}
.bar:has(.rd){grid-template-columns:minmax(0,11.5em) minmax(0,1fr) 2.4em 3.6em}
.pos{grid-template-columns:minmax(0,10em) minmax(0,1fr) 8.5em}
.lbl{font:500 14px/1.2 Archivo,sans-serif;color:var(--ink);overflow-wrap:anywhere}
.lbl small{display:block;font-weight:400;font-size:12.5px;color:var(--label)}
.trk{position:relative;height:14px;background:var(--trk);border-radius:4px}
.trk i{position:absolute;inset:0 auto 0 0;background:var(--ctx);border-radius:0 4px 4px 0}
.eigen .trk i,.bar.laag .trk i{background:var(--orange)}
.trk em{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
.bar b,.pos b{font:600 14px/1 Archivo,sans-serif;text-align:right;color:var(--ink)}
.rd{font-size:13px;color:var(--label);text-align:right}
.eigen .lbl{font-weight:700}
.pos .trk{background:none;height:20px}
.pos .trk::before{content:"";position:absolute;left:0;right:0;top:9px;height:2px;background:var(--trk)}
.lijn{position:absolute;top:8px;height:4px;background:var(--orange);opacity:.45;border-radius:2px}
.dot{position:absolute;top:2px;width:16px;height:16px;margin-left:-8px;border-radius:50%;border:2px solid var(--bg)}
.dot.nu{background:var(--ctx)}.dot.nu.buiten{background:transparent;border:2px dashed var(--ctx)}
.dot.doel{background:var(--orange)}
.pos b{font-weight:500;font-size:13px;color:var(--body)}
.legend{display:flex;flex-wrap:wrap;gap:16px;font-size:13px;color:var(--label);margin:0 0 12px}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend i{width:12px;height:12px;border-radius:3px;background:var(--ctx)}.legend i.o{background:var(--orange)}
.legend i.c{border-radius:50%}.legend i.l{width:2px;height:14px;background:var(--ink);border-radius:0}
.as{display:flex;justify-content:space-between;font-size:12px;color:var(--label);margin:6px 0 0;padding-left:calc(11.5em + 12px);padding-right:calc(6em + 24px)}
.chip{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;background:var(--alt);border-radius:14px;padding:12px 16px;font-size:15px;max-width:none}
.chip span{background:var(--black);color:#fff;border-radius:999px;padding:6px 12px;font-size:13px;font-weight:500}
.chip strong{color:var(--ink)}
.band{background:var(--alt);margin-top:var(--section);padding:clamp(48px,6vw,96px) 0}
.band .jl-h2{margin-top:0;border-top:0;padding-top:0}
footer{background:var(--black);color:#fff;margin-top:var(--section);border-radius:32px 32px 0 0;padding:56px 0 40px}
footer p{color:#ffffffb3;font-size:15px}
.wm{font:900 italic clamp(64px,13vw,200px)/.9 Archivo,sans-serif;font-variation-settings:"wdth" 70;color:transparent;-webkit-text-stroke:1.5px #ffffff8c;margin:24px 0}
@media(max-width:640px){.bar,.bar:has(.rd){grid-template-columns:minmax(0,1fr) 3em}.bar .trk{grid-column:1/-1;grid-row:2}.rd{display:none}
 .pos{grid-template-columns:minmax(0,1fr) auto}.pos .trk{grid-column:1/-1;grid-row:2}.as{display:none}
 table{font-size:13px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
"""

pagina = f"""<!DOCTYPE html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SEO-GEO-plan Klop Watersport en Maxima Boats 2027</title>
<meta name="claude:search" content="SEO- en GEO-plan voor 2027 voor een bootdealer en een sloepenmerk, als visuele rapportpagina in zwart, wit en oranje. Met tien acties, grafieken van linkautoriteit, on-site scores per landingspagina en posities nu tegenover het doel, en daaronder het volledige plan met zoekwoorden, techniek, linkbuilding en AI-vindbaarheid.">
<style>{CSS}</style>
</head>
<body>
<header class="hero">
 <div class="wrap">
  <div class="top"><span class="logo">JUST.LEAD.</span><span class="kicker">SEO-GEO-plan 2027 · 20 december 2026</span></div>
  <span class="kicker">Klop Watersport en Maxima Boats</span>
  <h1 class="jl-h jl-display">De basis staat. De winst zit in de <span class="acc">techniek.</span></h1>
  <p class="lead">Beide sites zijn snel en hebben goede teksten. Google kan de productgegevens niet lezen, Maxima mist taalkoppelingen en dode adressen kosten bezoekers. Eerst dat oplossen, dan linkbuilding via het eigen netwerk.</p>
  <div class="arcade" aria-hidden="true">{'<i></i>' * 8}</div>
 </div>
</header>
<main class="sheet">
 <nav class="scroll" aria-label="Hoofdstukken"><a href="#kort">In het kort</a><a href="#beeld">In beeld</a>{nav}</nav>
 <div class="wrap">
  <section id="kort">
   <div class="stats" style="margin-top:40px">{stats_html}</div>
   <h2 class="jl-h jl-h2">Tien acties, in volgorde</h2>
   <ol class="acties">{acties_html}</ol>
   <p style="margin-top:24px">De technische acties moeten vóór april klaar zijn: van mei tot en met augustus is het zoekvolume twee tot drie keer zo hoog als in de winter.</p>
  </section>
  <section id="beeld">
   <h2 class="jl-h jl-h2">In beeld</h2>
   <div class="figs">
    <div class="fig">
     <h3 class="jl-h jl-h3">Klop is de sterkste dealer, de platforms winnen</h3>
     <p class="sub">Autoriteitsscore (AS, 0-100) uit de Common Crawl-webgraaf, september t/m november 2026. Rechts: aantal linkende domeinen. Open alternatief voor Moz DA, niet hetzelfde getal.</p>
     <div class="legend"><span><i class="o"></i>Klop en Maxima</span><span><i></i>concurrent</span></div>
     {as_rows}
    </div>
    <div class="fig">
     <h3 class="jl-h jl-h3">Grote zoekwoorden: ver van het doel</h3>
     <p class="sub">A-zoekwoorden: gemiddelde positie juni t/m december 2026 (Search Console, Nederland) en het doel voor december 2027. Schaal 1 tot 50; verder weg staat aan de rand.</p>
     <div class="legend"><span><i class="c"></i>nu</span><span><i class="o c"></i>doel</span></div>
     <h4>Klop Watersport</h4>{pos_rows("klop")}
     <h4>Maxima Boats</h4>{pos_rows("maxima")}
    </div>
   </div>
   <div class="figs">
    <div class="fig">
     <h3 class="jl-h jl-h3">On-site score Klop</h3>
     <p class="sub">Hoe goed elke landingspagina is ingericht voor haar hoofdzoekwoord (17 punten). Oranje: onder 60%. Streep: doel 90%.</p>
     {score_rows("klop")}
    </div>
    <div class="fig">
     <h3 class="jl-h jl-h3">On-site score Maxima</h3>
     <p class="sub">Modelpagina's verliezen vooral op ongeldige productgegevens, twee H1's en ontbrekende taalkoppelingen.</p>
     {score_rows("max")}
    </div>
   </div>
  </section>
  <article class="plan">
{frag}
  </article>
 </div>
</main>
<footer>
 <div class="wrap">
  <p>SEO-GEO-plan Klop Watersport en Maxima Boats · opgesteld 20 december 2026 · bronnen: Google Search Console, Keyword Planner, eigen crawl, PageSpeed Insights en Common Crawl.</p>
  <div class="wm" aria-hidden="true">JUST.LEAD.</div>
  <p>JUST.LEAD. · Stationsweg 109, 3362 HC Sliedrecht · 0184 234 004 · info@just-lead.nl · just-lead.nl</p>
 </div>
</footer>
</body>
</html>
"""
OUT.write_text(pagina)
print("geschreven:", OUT, len(pagina) // 1024, "KB")
