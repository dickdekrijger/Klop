#!/bin/bash
# Haalt uit de Common Crawl-webgraaf (domeinniveau) de linkdata voor de domeinen in targets.txt.
# Gebruik: tools/seo_commoncrawl.sh <werkmap met targets.txt> [graaf, standaard cc-main-2026-sep-oct-nov]
# Stroomt ca. 12 GB door (niets wordt opgeslagen behalve de treffers); duurt circa 10 minuten.
set -e
cd "$1"; G=${2:-cc-main-2026-sep-oct-nov}
B=https://data.commoncrawl.org/projects/hyperlinkgraph/$G/domain
python3 -c "import sys;[print('.'.join(reversed(l.strip().split('.')))) for l in open('targets.txt') if l.strip()]" > rev.txt
zcat_url() { curl -s "$1" | zcat; }
zcat_url $B/$G-domain-vertices.txt.gz | awk -F'\t' 'NR==FNR{t[$1]=1;next} ($2 in t)' rev.txt - > vertices_hit.tsv
zcat_url $B/$G-domain-ranks.txt.gz | awk -F'\t' 'NR==FNR{t[$1]=1;next} ($5 in t)' rev.txt - > ranks_hit.tsv
cut -f1 vertices_hit.tsv > ids.txt
zcat_url $B/$G-domain-edges.txt.gz | awk -F'\t' 'NR==FNR{t[$1]=1;next} ($2 in t)' ids.txt - > edges_hit.tsv
cut -f1 edges_hit.tsv | sort -u > from_ids.txt
zcat_url $B/$G-domain-vertices.txt.gz | awk -F'\t' 'NR==FNR{t[$1]=1;next} ($1 in t)' from_ids.txt - > from_vertices.tsv
cut -f2 from_vertices.tsv > from_rev.txt
zcat_url $B/$G-domain-ranks.txt.gz | awk -F'\t' 'NR==FNR{t[$1]=1;next} ($5 in t)' from_rev.txt - > from_ranks.tsv
echo "klaar: $(wc -l < edges_hit.tsv) links naar de doeldomeinen"
