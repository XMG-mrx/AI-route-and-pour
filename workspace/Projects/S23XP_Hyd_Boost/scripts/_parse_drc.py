import json, re, sys
data = json.loads(open(sys.argv[1], 'r', encoding='utf-8').read())
v = data.get('violations', [])
u = data.get('unconnected_items', [])
print(f"Violations: {len(v)}, Unconnected: {len(u)}")
vc = {}
for x in v:
    t = x.get('type', '?')
    vc[t] = vc.get(t, 0) + 1
for t, c in sorted(vc.items()):
    print(f"  {t}: {c}")
print()
for x in v:
    print(f"  [{x.get('type','?')}] {x.get('description','')}")
    for it in x.get('items', [])[:2]:
        d = it.get('description', '')
        p = it.get('pos', {})
        print(f"    {d} @ ({p.get('x',0):.2f},{p.get('y',0):.2f})")
print()
bn = {}
for x in u:
    items = x.get('items', [])
    m = re.search(r'\[([^\]]+)\]', items[0].get('description', '')) if items else None
    net = m.group(1) if m else '?'
    bn.setdefault(net, []).append(x)
for n in sorted(bn):
    print(f"  {n}: {len(bn[n])} pairs")
    for x in bn[n]:
        a = x['items'][0]['description'][:55]
        b = x['items'][1]['description'][:55] if len(x['items']) > 1 else '?'
        print(f"    {a} <-> {b}")
