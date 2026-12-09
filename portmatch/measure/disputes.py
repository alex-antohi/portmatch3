"""Disputes with the independent checker: the held-out cases where our verdict is not what the checker accepts (L134).

  python -m portmatch.measure.disputes <build dir> <held-out.json> [<held-out2.json> ...] --results <result.json> [<result2.json> ...] [--out disputes.json]

Order of the steps: build -> export_data -> review_queue -> golden -> disputes.
This is a MEASURING step. It reads the held-out sets and their golden results, so it never runs inside the build (decision 4).
It writes its own file (default <build dir>/disputes.json) and never touches review_queue.json: the queue holds the real shop gaps.

A disputed row (result «false block» or «wrong») is split by WHO decides:
  our verdict is «Nu știm»        -> a FACT about this product is missing: the shop admin fills it in (type missing_fact, audience owner)
  our rule decided (block / fits)  -> a PRINCIPLE of the market: portmatch decides once for every shop (type principle, audience portmatch,
                                      one item per rule slot, never shown in a shop's panel); our prudent verdict stays until then
Items have the format of review_queue.py (same ids), so a caller may add them to a queue in an explicit step.
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from portmatch.engine import run
from portmatch.engine.bundle import engine_path
from portmatch.ids import key
from portmatch.review import review_queue as R
from portmatch.review.review_queue import VERDICT_RO, field_builder, jl, labeler, make_item


def build(site_dir, held_out, results):
    """-> list of review items. held_out: paths of held-out sets (hosts + cases); results: paths of golden result files (rows)."""
    d = Path(site_dir); P = [dict(p) for p in (jl(d / 'data_site.json') or {}).get('P') or []]
    pack_name = (jl(d / 'pack_used.json') or {}).get('domain'); pack = R.load_pack(pack_name) if pack_name else {}
    lab, field = labeler(pack), field_builder(pack)
    items = []
    def add(typ, audience, question, products, why, fields=(), evidence=(), ident=None):
        items.append(make_item(typ, audience, question, products, why, fields, evidence, ident))
    cases = {}
    for gf in held_out:
        G = jl(gf) or {}
        for c in G.get('cases') or []: cases[c['id']] = dict(c, host_slots=(G.get('hosts') or {}).get(c.get('host'), {}))
    disputed = [(r, cases.get(r.get('id'))) for f in results for r in (jl(f) or {}).get('rows') or []
                if r.get('result') in ('false block', 'wrong') and cases.get(r.get('id'))]
    parts = {}
    if disputed and engine_path(d).exists():
        ev = [{'u': c['product'], 'host': c['host_slots']} for r, c in disputed]
        try: parts = {c['id']: x for (r, c), x in zip(disputed, run.evaluate(engine_path(d), ev))}
        except RuntimeError: pass   # no verdict parts for the disputes (as before: a failed Node run is not an error here)
    dpp = {x['id']: x for x in (jl(d / 'data' / 'products.json') or {}).get('products') or []}
    groups = defaultdict(list)
    for r, c in disputed:
        pr = next((q for q in P if (q.get('t') or '') == r.get('t')), {'u': c.get('product'), 't': r.get('t')})
        if r.get('lvl') == 'unknown':
            miss = [a for a, v in ((dpp.get(key(pr.get('u'))) or {}).get('ports') or {}).items() if v.get('source') == 'missing']
            if miss:
                add('missing_fact', 'owner', 'Completează pentru «%s»: %s.' % ((r.get('t') or '')[:70], ', '.join(lab(a) for a in miss[:4])), [pr],
                    'Pagina nu scrie această valoare, deci verdictul e «nu știm»; doar magazinul o știe (din fișa furnizorului sau de pe produs).', [field(a) for a in miss[:6]], ident=key(pr.get('u')))
            continue
        slot = next((x['slot'] for x in (parts.get(c['id']) or {}).get('parts') or [] if x.get('lvl') == r.get('lvl')), None) or 'verdict'
        groups[(slot, r.get('lvl'), tuple(sorted(r.get('expect') or [])))].append((r, c, pr))
    slot_lab = {k: v.get('label') for k, v in ((jl(d / 'site_config.json') or {}).get('slots') or {}).items()}
    for r_ in (pack.get('engine') or {}).get('rules') or []:   # a rule's verdict slot («hub») is named after the buyer field it reads (h.hub_bore -> its label)
        hs = re.findall(r'\bh\.([a-z_][a-z0-9_]*)', json.dumps(r_))
        if r_.get('slot') and r_['slot'] not in slot_lab and hs and slot_lab.get(hs[0]): slot_lab[r_['slot']] = slot_lab[hs[0]]
    for (slot, lvl, exp), rows in groups.items():
        r0 = rows[0][0]
        add('principle', 'portmatch', 'Regula «%s»: în %d caz(uri) site-ul spune «%s», un verificator independent ar accepta «%s». Ce e corect pentru TOATĂ piața?' % (
                slot_lab.get(slot) or lab(slot), len(rows), VERDICT_RO.get(lvl, lvl), ' / '.join(VERDICT_RO.get(x, x) for x in exp)), [x[2] for x in rows],
            'O regulă de principiu (fizică, standard, precizia valorilor) se hotărăște o dată, pentru toate magazinele pieței; nu o decide administratorul unui magazin. Până la răspuns rămâne verdictul nostru (cel mai prudent).',
            [{'attr': 'decision', 'label': 'decizia', 'kind': 'enum', 'options': ['keep', 'change'], 'option_labels': {'keep': 'rămâne «%s»' % VERDICT_RO.get(lvl, lvl), 'change': 'devine «%s»' % ' / '.join(VERDICT_RO.get(x, x) for x in exp)}}],
            ['%s pe %s: %s' % ((x[0].get('t') or '')[:60], x[1].get('host'), (x[0].get('msg') or '')[:140]) for x in rows], ident='%s|%s|%s' % (slot, lvl, '/'.join(exp)))
    return items


def write(site_dir, held_out, results, out=None):
    """build the items and write them to <build dir>/disputes.json (or out). -> the document"""
    items = build(site_dir, held_out, results); d = Path(site_dir)
    doc = {'format': 1, 'site': d.name, 'items': items,
           'summary': {'items': len(items), 'by_type': {t: sum(1 for i in items if i['type'] == t) for t in sorted({i['type'] for i in items})}}}
    Path(out or d / 'disputes.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('site'); ap.add_argument('held_out', nargs='+'); ap.add_argument('--results', nargs='+', required=True); ap.add_argument('--out')
    a = ap.parse_args(argv)
    doc = write(a.site, a.held_out, a.results, a.out)
    print('%s: %d disputes %s -> %s' % (doc['site'], doc['summary']['items'], doc['summary']['by_type'], a.out or Path(a.site) / 'disputes.json'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
