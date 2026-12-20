"""Technische crawl voor het SEO-plan. Gebruik: python3 tools/seo_crawl.py <site> <sitemap-url> <uitvoer.json> <max-paginas>"""
import sys, json, re, time, requests, concurrent.futures as cf
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urldefrag
site, smurl, out, maxn = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
host = urlparse(site).netloc
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (compatible; JL-SEO-audit/1.0)'
sm = S.get(smurl, timeout=30).text
queue = list(dict.fromkeys(re.findall(r'<loc>\s*([^<\s]+)', sm)))
insm = set(queue); seen = set(queue); res = {}; inlinks = {}
SKIP = re.compile(r'\.(jpg|jpeg|png|gif|webp|svg|pdf|zip|mp4|css|js)(\?|$)|/winkelwagen|/admin', re.I)
def norm(u):
    u = urldefrag(u)[0]
    return u
def fetch(u):
    t = time.time()
    try:
        r = S.get(u, timeout=30, allow_redirects=True)
    except Exception as e:
        return u, {'url': u, 'err': str(e)[:100]}, []
    d = {'url': u, 'status': r.status_code, 'final': r.url, 'hops': [h.status_code for h in r.history],
         'ms': int(r.elapsed.total_seconds()*1000), 'kb': len(r.content)//1024,
         'ctype': r.headers.get('content-type',''), 'cache': r.headers.get('cache-control',''),
         'enc': r.headers.get('content-encoding',''), 'hsts': bool(r.headers.get('strict-transport-security')),
         'xrobots': r.headers.get('x-robots-tag',''), 'server': r.headers.get('server','')}
    links = []
    if 'html' in d['ctype'] and r.status_code == 200:
        s = BeautifulSoup(r.text, 'html.parser')
        g = lambda n, **a: s.find(n, attrs=a)
        md = g('meta', name='description'); rob = g('meta', name='robots'); can = s.find('link', rel='canonical')
        ld = []; bad = 0
        for t in s.find_all('script', type='application/ld+json'):
            try:
                j = json.loads(t.string or ''); items = j if isinstance(j, list) else j.get('@graph', [j])
                ld += [str(i.get('@type')) for i in items if isinstance(i, dict)]
            except Exception:
                bad += 1
        imgs = s.find_all('img')
        srcs = [i.get('src') or i.get('data-src') or '' for i in imgs]
        body = BeautifulSoup(str(s.body or ''), 'html.parser')
        for t in body(['script','style','noscript','nav','header','footer']): t.decompose()
        txt = ' '.join(body.get_text(' ').split())
        d.update({'title': s.title.get_text(strip=True) if s.title else '', 'desc': md.get('content','') if md else '',
          'h1': [h.get_text(' ', strip=True) for h in s.find_all('h1')], 'h2': [h.get_text(' ', strip=True) for h in s.find_all('h2')][:15],
          'canonical': can.get('href') if can else '', 'robots': rob.get('content','') if rob else '',
          'hreflang': [l.get('hreflang') for l in s.find_all('link', rel='alternate', hreflang=True)],
          'lang': s.html.get('lang') if s.html else '', 'og': bool(g('meta', property='og:title')), 'ogimg': bool(g('meta', property='og:image')),
          'viewport': bool(g('meta', name='viewport')), 'jsonld': ld, 'jsonld_bad': bad,
          'imgs': len(imgs), 'img_noalt': sum(1 for i in imgs if not (i.get('alt') or '').strip()),
          'img_nodim': sum(1 for i in imgs if not (i.get('width') and i.get('height'))),
          'img_lazy': sum(1 for i in imgs if i.get('loading') == 'lazy' or i.get('data-src')),
          'img_modern': sum(1 for x in srcs if re.search(r'\.(webp|avif)', x, re.I)),
          'img_legacy': sum(1 for x in srcs if re.search(r'\.(jpe?g|png)', x, re.I)),
          'scripts': len(s.find_all('script', src=True)), 'css': len(s.find_all('link', rel='stylesheet')),
          'mixed': len(re.findall(r'(?:src|href)="http://', r.text)),
          'words': len(txt.split()), 'text': txt[:6000]})
        for a in s.find_all('a', href=True):
            h = norm(urljoin(r.url, a['href']))
            if urlparse(h).netloc == host and h.startswith('http'):
                links.append((h, a.get_text(' ', strip=True)[:80]))
        d['int_links'] = len(set(l for l, _ in links))
    return u, d, links
with cf.ThreadPoolExecutor(8) as ex:
    while queue and len(res) < maxn:
        batch, queue = queue[:40], queue[40:]
        for u, d, links in ex.map(fetch, batch):
            res[u] = d
            for h, txt in links:
                inlinks.setdefault(h, []).append((u, txt))
                if h not in seen and not SKIP.search(h) and '?' not in h and len(seen) < maxn*2:
                    seen.add(h); queue.append(h)
for u, d in res.items():
    il = inlinks.get(u, []); d['inlinks'] = len(set(x for x, _ in il)); d['anchors'] = list({t for _, t in il if t})[:25]
    d['in_sitemap'] = u in insm
json.dump({'site': site, 'pages': res, 'unvisited': len(queue)}, open(out, 'w'), ensure_ascii=False)
print(site, 'pagina\'s', len(res), 'onbezocht', len(queue))
