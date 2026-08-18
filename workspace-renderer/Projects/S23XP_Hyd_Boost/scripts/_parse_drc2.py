import json

data = json.loads(open(r'C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_routed.drc.json', encoding='utf-8').read())
# Dump first violation and first unconnected fully
v = data.get('violations', [])
if v:
    print('=== FIRST VIOLATION (full keys) ===')
    print(json.dumps(v[0], indent=2, ensure_ascii=False)[:1500])
u = data.get('unconnected_items', [])
if u:
    print('\n=== FIRST UNCONNECTED (full keys) ===')
    print(json.dumps(u[0], indent=2, ensure_ascii=False)[:1500])

# Also summarize unconnected with net info
print(f'\n=== ALL {len(u)} UNCONNECTED SUMMARY ===')
for i, item in enumerate(u):
    desc = item.get('description', '')
    # Check various possible locations for net info
    items = item.get('items', [])
    nets = set()
    refs = set()
    for it in items:
        # Could be 'net' at top level, or inside 'parent'
        if 'net' in it:
            nets.add(str(it['net']))
        if 'parent' in it and isinstance(it['parent'], dict):
            if 'net' in it['parent']:
                nets.add(str(it['parent']['net']))
            if 'reference' in it['parent']:
                refs.add(it['parent']['reference'])
        if 'reference' in it:
            refs.add(it['reference'])
        # Check for 'pos' or 'position'
        pos = it.get('pos') or it.get('position') or {}
    print(f'  [{i}] {desc}  nets={nets}  refs={refs}')
