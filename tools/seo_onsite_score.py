"""On-site SEO-score (0-100%) per landingspagina voor het hoofdzoekwoord.

Leest een crawl (JSON uit de technische crawl) en scoort per pagina 15 punten met gewichten.
Gebruik: python3 tools/seo_onsite_score.py crawl_klop.json crawl_max.json > uitvoer.json
"""
import json, re, sys, unicodedata

def n(s):
    s = unicodedata.normalize('NFKD', (s or '').lower())
    return re.sub(r'[^a-z0-9 ]+', ' ', s).replace('  ', ' ')

def bevat(tekst, kw):
    """Alle woorden van het zoekwoord (enkelvoud/meervoud-tolerant) komen voor."""
    t = ' ' + n(tekst) + ' '
    return all(re.search(r'\b' + re.escape(w[:-1] if len(w) > 4 and w.endswith(('en', 's')) else w), t) for w in n(kw).split())

def exact(tekst, kw):
    return n(kw) in n(tekst)

# (domein, pad, hoofdzoekwoord, verwachte bestaande pagina of None als nieuw)
PAGINAS = [
 ('klop', '/boot-kopen/', 'boten te koop'), ('klop', '/motorboot-kopen/', 'motorboot kopen'),
 ('klop', '/speedboten/', 'speedboot kopen'), ('klop', '/rubberboten/', 'rubberboot'),
 ('klop', '/sloepen/', 'sloep kopen'), ('klop', '/buitenboordmotoren/', 'buitenboordmotor'),
 ('klop', '/zodiac/', 'zodiac boot'), ('klop', '/kajuitboten/', 'kajuitboot kopen'),
 ('klop', '/open-en-console-boten/', 'consoleboot'), ('klop', '/antaris/', 'antaris sloep'),
 ('klop', '/occasions/', 'tweedehands boot kopen'), ('klop', '/yachtservice/', 'buitenboordmotor onderhoud'),
 ('klop', '/elektrische-sloepen/', 'elektrische sloep kopen'), ('klop', '/quicksilver/', 'quicksilver boot'),
 ('klop', '/van-vossen/', 'van vossen sloep'), ('klop', '/maril/maril-7nxt/', 'maril 7nxt'),
 ('klop', '/diensten/financiering/', 'boot financieren'), ('klop', '/grand-ribs/', 'rib boot'),
 ('klop', '/maxima-boats/', 'maxima sloep kopen'),
 ('max', '/', 'maxima boats'), ('max', '/sloepen/', 'sloep'), ('max', '/kajuitboten/', 'kajuitsloep'),
 ('max', '/sloepen-en-tenders/', 'tender sloep'), ('max', '/elektrische-sloepen/', 'elektrische sloep'),
 ('max', '/cabin-cruisers/', 'cabin cruiser'), ('max', '/maxima-800-cabin/', 'maxima 800 cabin'),
 ('max', '/maxima-620-retro-mc/', 'maxima 620 retro'), ('max', '/maxima-600-nieuw/', 'maxima 600'),
 ('max', '/maxima-740/', 'maxima 740'), ('max', '/maxima-630-nieuw/', 'maxima 630'),
 ('max', '/maxima-720-retro/', 'maxima 720 retro'), ('max', '/maxima-840/', 'maxima 840'),
 ('max', '/maxima-730/', 'maxima 730'), ('max', '/maxima-550/', 'maxima 550'),
 ('max', '/dealer-locator/', 'maxima dealer'),
]
HOST = {'klop': 'https://www.klopwatersport.nl', 'max': 'https://www.maximaboats.nl'}
# extra feiten uit eerdere controles: oude URL geeft 404 (punt 'url-stabiel')
URL_404 = {'/maxima-600-nieuw/': 'oude URL /maxima-600/ geeft 404', '/maxima-630-nieuw/': 'oude URL /maxima-630/ geeft 404'}

def score(p, pad, kw, dupt, meertalig):
    t, d, h1, h2 = p.get('title', ''), p.get('desc', ''), p.get('h1', []), p.get('h2', [])
    tekst = p.get('text', ''); eerste = ' '.join(tekst.split()[:150])
    woorden = p.get('words', 0); kwn = len(n(kw).split())
    voorkomen = len(re.findall(re.escape(n(kw)), n(tekst)))
    punten = [
     ('Zoekwoord in titel', 12, 1 if exact(t, kw) else .5 if bevat(t, kw) else 0),
     ('Zoekwoord vooraan in titel (eerste 30 tekens)', 5, 1 if exact(t[:35], kw) or bevat(t[:30], kw) else 0),
     ('Titellengte 30-60 tekens', 4, 1 if 30 <= len(t) <= 60 else .5 if len(t) <= 65 else 0),
     ('Zoekwoord in meta-beschrijving', 6, 1 if exact(d, kw) else .5 if bevat(d, kw) else 0),
     ('Meta-beschrijving 110-160 tekens', 3, 1 if 110 <= len(d) <= 160 else .5 if d else 0),
     ('Precies één H1', 5, 1 if len(h1) == 1 else 0),
     ('Zoekwoord in H1', 12, 1 if h1 and exact(h1[0], kw) else .5 if h1 and bevat(h1[0], kw) else 0),
     ('Zoekwoord in een H2', 6, 1 if any(exact(x, kw) for x in h2) else .5 if any(bevat(x, kw) for x in h2) else 0),
     ('Zoekwoord in eerste 150 woorden', 8, 1 if exact(eerste, kw) else .5 if bevat(eerste, kw) else 0),
     ('Zoekwoord 3+ keer in de tekst', 4, 1 if voorkomen >= 3 else .5 if voorkomen else 0),
     ('Voldoende tekst (800+ woorden categorie, 500+ model)', 6, 1 if woorden >= 800 else .5 if woorden >= 400 else 0),
     ('Afbeeldingen met alt-tekst (90%+)', 4, 1 if p.get('imgs') and p['img_noalt'] / p['imgs'] <= .1 else .5 if p.get('imgs') and p['img_noalt'] / p['imgs'] <= .3 else 0),
     ('Canonical naar zichzelf', 5, 1 if p.get('canonical', '').rstrip('/') == p['url'].rstrip('/') else 0),
     ('Geldige gestructureerde gegevens', 8, 0 if p.get('jsonld_bad') else 1),
     ('Interne links (10+ pagina\'s linken hierheen)', 6, 1 if p.get('inlinks', 0) >= 10 else .5 if p.get('inlinks', 0) >= 3 else 0),
     ('Stabiele URL (oude varianten doorverwezen)', 6, 0 if pad in URL_404 else 1),
     ('Unieke titel (geen andere URL met dezelfde titel)', 5, 1 if dupt.get(t, 0) <= 1 else 0),
     ('Taalversies gekoppeld met hreflang', 4, 1 if not meertalig or p.get('hreflang') else 0),
    ]
    tot = sum(g for _, g, _ in punten); behaald = sum(g * s for _, g, s in punten)
    return round(100 * behaald / tot), [(naam, g, s) for naam, g, s in punten if s < 1]

out = []
import collections
crawls = {'klop': json.load(open(sys.argv[1]))['pages'], 'max': json.load(open(sys.argv[2]))['pages']}
DUPT = {k: collections.Counter(p.get('title') for p in v.values() if p.get('status') == 200 and 'title' in p) for k, v in crawls.items()}
for dom, pad, kw in PAGINAS:
    p = crawls[dom].get(HOST[dom] + pad)
    if not p or 'title' not in p:
        out.append({'site': dom, 'pagina': pad, 'zoekwoord': kw, 'score': None}); continue
    s, mis = score(p, pad, kw, DUPT[dom], dom == 'max')
    out.append({'site': dom, 'pagina': pad, 'zoekwoord': kw, 'score': s, 'titel': p['title'], 'h1': p['h1'][:2],
                'woorden': p['words'], 'inlinks': p.get('inlinks'), 'verbeterpunten': [f"{a} (-{round(g*(1-x),1)})" for a, g, x in mis]})
json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
