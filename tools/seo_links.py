"""Linkprofielen uit de Common Crawl-webgraaf (domeinniveau, sep-okt-nov 2026).

Invoer (map met): vertices_hit.tsv, ranks_hit.tsv, edges_hit.tsv, from_vertices.tsv, from_ranks.tsv
Autoriteitsscore (AS, 0-100) = 100 * (1 - log10(harmonic-centrality-rang) / log10(aantal domeinen)) ** 0.6
Bedoeld als open alternatief voor Moz DA: zelfde idee (hoe goed is een domein verbonden met de rest van het web), andere bron.
"""
import sys, math, collections, json, pathlib
D = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
N = 145_600_000
def AS(rank): return round(100 * max(0, 1 - math.log10(max(rank, 1)) / math.log10(N)) ** 0.6)
def dom(rev): return '.'.join(reversed(rev.split('.')))
tid = {l.split('\t')[0]: dom(l.split('\t')[1]) for l in open(D/'vertices_hit.tsv')}
trank = {dom(l.split('\t')[4]): (int(l.split('\t')[0]), int(l.split('\t')[2])) for l in open(D/'ranks_hit.tsv')}
fid = {l.split('\t')[0]: dom(l.split('\t')[1]) for l in open(D/'from_vertices.tsv')}
frank = {dom(l.split('\t')[4]): int(l.split('\t')[0]) for l in open(D/'from_ranks.tsv')}
ref = collections.defaultdict(set)
for l in open(D/'edges_hit.tsv'):
    a, b = l.split()
    if a in fid and b in tid and fid[a] != tid[b]:
        ref[tid[b]].add(fid[a])
GROEP = {
 'eigen': ['klopwatersport.nl', 'maximaboats.nl'],
 'dealer': ['kemperswatersport.nl', 'poelgeest.nl', 'zuidschor.nl', 'vaartlander.nl', 'sandenwatersport.nl', 'boatland.nl',
            'brinkswatersport.nl', 'vandermeijwatersport.nl', 'schroderwatersport.nl', 'makmamarine.nl', 'riveranautic.nl', 'bootcenterwessem.nl', 'devalk.nl'],
 'fabrikant': ['interboat.nl', 'antaris.nl', 'maril.nl', 'topcraft.nl', 'seafury.nl', 'vanvossen.com', 'oudhuijzer.nl', 'makma.nl'],
 'platform': ['marktplaats.nl', 'botentekoop.nl', 'boot24.com', 'yachtall.com', 'hiswa.nl'],
 'media': ['anwb.nl', 'waterkampioen.nl', 'watersportalmanak.nl', 'sloepennetwerk.nl'],
}
rows = []
for g, ds in GROEP.items():
    for d in ds:
        r = ref.get(d, set()); rk = trank.get(d)
        sterk = [x for x in r if AS(frank.get(x, N)) >= 40]
        rows.append({'domein': d, 'groep': g, 'AS': AS(rk[0]) if rk else None, 'hc_rang': rk[0] if rk else None,
                     'linkende_domeinen': len(r), 'sterk_AS40plus': len(sterk), 'nl_aandeel': round(100*sum(x.endswith('.nl') for x in r)/len(r)) if r else 0,
                     'top_linkers': sorted(r, key=lambda x: frank.get(x, N))[:12]})
def gap(doel, concurrenten, minimaal=2):
    c = collections.Counter(x for d in concurrenten for x in ref.get(d, set()))
    eigen = ref.get(doel, set()) | set(GROEP['eigen'])
    kans = [(x, n, AS(frank.get(x, N)), [d for d in concurrenten if x in ref.get(d, set())]) for x, n in c.items() if n >= minimaal and x not in eigen]
    return sorted(kans, key=lambda k: (-k[1], -k[2]))
res = {'profielen': rows,
       'gap_klop': gap('klopwatersport.nl', GROEP['dealer']),
       'gap_maxima': gap('maximaboats.nl', GROEP['fabrikant'] + ['makmamarine.nl']),
       'linkers_klop': sorted(((x, AS(frank.get(x, N))) for x in ref['klopwatersport.nl']), key=lambda k: -k[1]),
       'linkers_maxima': sorted(((x, AS(frank.get(x, N))) for x in ref['maximaboats.nl']), key=lambda k: -k[1]),
       'klop_en_maxima_onderling': ['maximaboats.nl' in ref['klopwatersport.nl'], 'klopwatersport.nl' in ref['maximaboats.nl']]}
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
for r in sorted(rows, key=lambda r: -(r['AS'] or 0)):
    print(f"{r['domein']:26} {r['groep']:9} AS {r['AS']}  RD {r['linkende_domeinen']:5}  sterk {r['sterk_AS40plus']:4}  nl% {r['nl_aandeel']}")
for k in ['gap_klop', 'gap_maxima']:
    print('\n', k, len(res[k]))
    for x in res[k][:45]: print('  ', x[0], x[1], 'AS', x[2], x[3][:5])
print('\nlinkers klop', len(res['linkers_klop']), res['linkers_klop'][:40])
print('\nlinkers maxima', len(res['linkers_maxima']), res['linkers_maxima'][:40])
print(res['klop_en_maxima_onderling'])
