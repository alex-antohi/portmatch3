#!/usr/bin/env python3
"""make_config.py - site_config.json from the shop's categories + the pack (intents, engine slots, aliases) + the data (roles, hosts).

  python -m portmatch.build.make_config data_site.json --pack knowledge/<market>/pack --shop shop.json [--facets shop_facets.json] --out site_config.json [--tree categories_tree.json]

  * slots: every host input `h.<name>` that an engine rule reads becomes a slot (type from how the rules use it: labels -> select, eq values -> select/radio yes-no, comparisons -> number);
    label from the pack port (`label_ro`) when one has the same key. No host identity slot (P2c removed the car and phone logic).
  * texts: domain-neutral Romanian UI strings (the domain only enters through the pack name_ro and the role labels).
  * search: synonyms from pack.search_aliases (when a dict), role_aliases from the type aliases_ro, domain words from the roles; `suggest` from intent phrases.
  * decision tree: categories_tree.json = what you need (role group) -> role -> shop category when a node holds more than 25 products (levels of 4-8 options); a leaf stays a filter.
  * facets: when shop_facets.json is present, a facet whose name matches an attr_synonyms key becomes the extra filter (filters.extra: label, field `sp.<key>`, roles); the others are listed in facets_unmatched."""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
from portmatch.build.common import AutoError, fold, jdump, jload, load_pack

TEXTS = {
    'search_title': 'Caută', 'intents_title': 'Ce vrei să faci', 'tree_title': 'Categorii', 'filters_title': 'Filtre din magazin', 'host_none': 'nu știu / nu am ales', 'host_note': 'Numărul din paranteză = produse din magazin care scriu exact acest model.',
    'say_prefix': 'Ai spus: ', 'say_suffix': 'Verificăm fiecare produs după ce scrie în titlul și în fișa din magazin; ce nu scrie acolo rămâne „nu știm”.', 'say_derived': ' (din modelul ales)',
    'say_empty': 'Alege în stânga ce ai (modelul exact sau măcar o dimensiune) și fiecare produs primește un verdict: se potrivește, atenție, nu se potrivește sau nu știm.', 'card_empty': 'Verdictul apare după ce completezi în stânga ce ai.',
    'buy_or_make': 'Gata făcut sau pe bucăți?', 'gift_title': 'Alegeri sigure de cadou', 'gift_sub': 'obiecte gata de folosit, fără să trebuiască să știi ce are cel care primește', 'gift_card_msg': 'Nu depinde de ce are altcineva: este un produs gata de folosit.',
    'gift_none': 'Nu avem un produs gata de folosit în bugetul ales; mărește „Preț max”.', 'gift_unknown_title': 'Produse gata de folosit fără preț scris în magazin', 'gift_unknown_msg': 'Nu depinde de ce are altcineva; magazinul nu scrie prețul, deci nu putem verifica bugetul.',
    'part_count': 'magazinul are {n} produse aici', 'part_none': 'Nimic care să nu fie blocat pentru datele tale aici. Schimbă datele sau scoate un filtru; dacă nu găsești, produsul lipsește din magazin.', 'intents_label': 'Intenții:',
    'query_host_replaces': ' Ai scris {label} în căutare, deci folosim acest model în loc de cel ales în stânga.', 'query_host_note': 'Model exact din căutare: {label}. Verdictele sunt pentru acest model, nu pentru variantele apropiate.',
    'query_host_unclear': ' Încă {n} produse nu scriu clar modelul și nu sunt arătate.', 'empty_filters': 'filtrele alese', 'hit_in_list': '(în lista de modele: {m})'}
YN = [['', 'nu știu'], ['yes', 'da'], ['no', 'nu']]


def short(t):
    return str(t).split('.')[-1]


def port_map(pack):
    pl = pack.get('ports')
    return {p['key']: p for p in pl if isinstance(p, dict) and 'key' in p} if isinstance(pl, list) else {}


def say_label(label: str) -> str:
    """The label inside a sentence: «Tip SSD M.2» -> «tip SSD M.2». Only a word written like «Tip» goes to lower case; a code (SSD, M.2, LGA1700) stays."""
    return re.sub(r'(?<![\w.])[^\W\d_][^\W\d_]*(?![\w])(?!\.\w)', lambda m: m[0].lower() if m[0][1:].islower() else m[0], label)


def infer_slots(pack, roles_present=None):
    """v20 (L121): only the rules of the roles the SITE has give slots (a car-wheel shop never asks for the bicycle chain standard of a mixed pack)"""
    eng = pack.get('engine') or {}
    rules = [r for r in eng.get('rules') or [] if roles_present is None or not r.get('roles') or set(r['roles']) & set(roles_present)]
    blob = json.dumps(rules, ensure_ascii=False)
    names = sorted(set(re.findall(r'\bh\.([a-z_][a-z0-9_]*)', blob)))
    qslot = (eng.get('quantity') or {}).get('slot')
    ports = port_map(pack)
    eq_vals, numeric = defaultdict(set), set()
    for r in rules:
        if r.get('kind') == 'range_fit':
            for m in re.findall(r'\bh\.([a-z_][a-z0-9_]*)', json.dumps(r)):
                numeric.add(m)
        for m in re.finditer(r'\{"p": "h\.([a-z_][a-z0-9_]*)", "eq": "([^"]+)"\}', json.dumps(r)):
            eq_vals[m.group(1)].add(m.group(2))
        for m in re.finditer(r'"p": "h\.([a-z_][a-z0-9_]*)", "(?:lt|lte|gt|gte)"', json.dumps(r)):
            numeric.add(m.group(1))
    names = list(dict.fromkeys(names + ([qslot] if qslot and qslot not in names else [])))
    slots = {}
    for n in names:
        p = ports.get(n) or ports.get(n + '_mm') or ports.get(re.sub(r'_mm$', '', n)) or {}   # v20 (L121): the slot `hub_bore` is the port `hub_bore_mm` (its Romanian label)
        label = (pack.get('slot_labels') or {}).get(n) or p.get('label_ro') or n.replace('_', ' ')   # v20 (L121): a slot with no port gets its Romanian label from the pack, never the English id
        label = label[:1].upper() + label[1:]
        labs = (eng.get('labels') or {}).get(n)
        if labs:
            slots[n] = {'type': 'select', 'label': label, 'options': [['', 'nu știu']] + [[k, v] for k, v in labs.items()], 'say': say_label(label) + ' {v|lab:%s}' % n}
        elif eq_vals.get(n) and eq_vals[n] <= {'yes', 'no', 'da', 'nu', 'true', 'false'}:
            slots[n] = {'type': 'radio', 'label': label + '?', 'options': YN, 'say': {'yes': say_label(label), 'no': 'fără ' + say_label(label)}}
        elif eq_vals.get(n) and n not in numeric:
            vals = sorted(eq_vals[n])
            slots[n] = {'type': 'select', 'label': label, 'options': [['', 'nu știu']] + [[v, v] for v in vals], 'say': say_label(label) + ' {v}'}
        else:
            unit = p.get('unit') or (re.search(r'_([a-z]+)$', n).group(1) if re.search(r'_(mm|cm|kg|g|w|l|lph|bar|m)$', n) else '')
            slots[n] = {'type': 'number', 'label': label + (' (%s)' % unit if unit else ''), 'placeholder': 'ex: 10', 'strip': ('\\s*%s\\s*$' % re.escape(unit)) if unit else '', 'err_label': label, 'min': 0, 'max': 1000000, 'unit': unit, 'say': '%s {v|fmt}%s' % (say_label(label), ' ' + unit if unit else '')}
    return slots


def search_cfg(pack, data, roles_present):
    sa = pack.get('search_aliases')
    syn = [[k] + [fold(x) for x in v] for k, v in sa.items()] if isinstance(sa, dict) else []
    tr = pack.get('type_roles') or {}
    ra = {}
    for t in pack.get('types') or []:
        r = tr.get(short(t['id']), short(t['id']))
        if r in roles_present:
            ra.setdefault(r, '')
            ra[r] = (ra[r] + ' ' + ' '.join(fold(a) for a in t.get('aliases_ro') or [])).strip()
    words = sorted({w for r in ra.values() for w in r.split() if len(w) > 3})[:12]
    suggest = []
    for it in data['INT']:
        if it['ph']:
            suggest.append(it['ph'][0])
    labels = [v.lower() for r, v in data['ROLE'].items() if r != 'uncertain']
    return {'placeholder': 'ex: ' + ', '.join(suggest[:3]), 'synonyms': syn, 'role_aliases': ra, 'extra_text': [], 'domain_words': words[:8], 'off_domain_words': words[:6],
            'sells': ', '.join(labels[:8]) or pack.get('name_ro', ''), 'not_sold': [], 'not_sold_alternative': 'Poți căuta ' + (labels[0] if labels else 'un produs din magazin') + '.', 'suggest': suggest[:4], 'brand_words': [], 'unglue_brands': []}


def tree(data):
    P = data['P']
    by = defaultdict(list)
    for p in P:
        by[p['r']].append(p)
    t = []
    for gname, roles in data['GROUPS']:
        node = {'name': gname, 'children': []}
        for r in roles:
            items = by.get(r, [])
            ch = {'role': r, 'name': data['ROLE'].get(r, r), 'products': len(items)}
            if len(items) > 25:
                c = Counter(x for p in items for x in p['c'][:2] if x)
                ch['split_by_category'] = [{'name': k, 'products': v} for k, v in c.most_common(8) if v >= 3]
            node['children'].append(ch)
        t.append(node)
    return t


def facets_cfg(pack, facets, roles_present):
    if not facets:
        return None, []
    from portmatch.build.map_attrs import keymatch
    syn = pack.get('attr_synonyms') or {}
    names = set()
    for cat, fs in (facets.get('facets_by_category') or {}).items():
        names |= set(fs)
    matched, unmatched = None, []
    for n in sorted(names):
        hit = next((k for k, e in syn.items() if e.get('type') in ('enum', 'text') and keymatch(n, e.get('keys') or [])), None)
        if hit and not matched:
            e = syn[hit]
            matched = {'label': n, 'field': 'sp.' + hit, 'roles': [r for r in e.get('roles') or [] if r in roles_present] or None}
        else:
            unmatched.append(n)
    return matched, unmatched


MIN_ROLE_PRODUCTS = 3   # v20.4 (L124): a role with fewer products is a misread, not a section of the shop; it never puts questions on the home page


def present_roles(data):
    """roles that give slots / intents: every role with at least MIN_ROLE_PRODUCTS products; never `uncertain`"""
    from collections import Counter
    n = Counter(p.get('r') for p in data.get('P') or [])
    return {r for r, k in n.items() if r and r != 'uncertain' and k >= MIN_ROLE_PRODUCTS}


def build_config(data, pack, shop, facets=None):
    present = present_roles(data)
    slots = infer_slots(pack, present)
    eng = pack.get('engine') or {}
    name = pack.get('name_ro') or pack.get('domain')
    domain = shop.get('domain') or shop.get('name') or ''
    ub = shop.get('url_base') or ((shop.get('origin') or '').rstrip('/') + '/')
    order = list(slots)
    cfg = {'title': shop.get('title') or '%s: ce se potrivește' % name, 'h1': shop.get('h1') or '%s: fiecare produs, verificat pe ce ai tu' % name,   # v20 (L121): the shop may name its own catalog (shop.json)
           'source_note': 'Date din %s, {n} produse reale' % domain,
           'shop': {'name': shop.get('name') or domain, 'url_base': ub, 'url_suffix': '', 'img_base': shop.get('img_base') or ''}, 'has_stock': any(p['st'] is not None for p in data['P']),
           'hosts': {}, 'texts': dict(TEXTS), 'slots': slots, 'say_order': order,
           'boxes': [{'title': 'Ce ai tu', 'rows': [[k] for k in order]}] if slots else [], 'filters': {'brand_label': 'Marca'},
           'search': dict(search_cfg(pack, data, present), word_hints=pack.get('search_hints') or []), 'gloss': []}
    cfg['texts']['gift_none_all'] = (pack.get('gift_hints') or {}).get('none_ro') or 'Aici fiecare produs depinde de aparatul celui care primește; întreabă-l întâi ce are.'   # v20 (L122)   # v20 (L121): pack words with a hint for the buyer
    extra, unmatched = facets_cfg(pack, facets, present)
    if extra:
        cfg['filters']['extra'] = extra
    if unmatched:
        cfg['facets_unmatched'] = unmatched
    return cfg


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('data'); ap.add_argument('--pack', required=True); ap.add_argument('--shop'); ap.add_argument('--facets'); ap.add_argument('--out', default='site_config.json'); ap.add_argument('--tree')
    a = ap.parse_args(argv)
    data = jload(a.data)
    pack = jload(a.pack) if a.pack.endswith('.json') else load_pack(a.pack)
    cfg = build_config(data, pack, jload(a.shop, {}) if a.shop else {}, jload(a.facets) if a.facets else None)
    jdump(cfg, a.out)
    if a.tree:
        jdump(tree(data), a.tree)
    print('site_config: %d slots, extra filter=%s' % (len(cfg['slots']), (cfg['filters'].get('extra') or {}).get('field')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
