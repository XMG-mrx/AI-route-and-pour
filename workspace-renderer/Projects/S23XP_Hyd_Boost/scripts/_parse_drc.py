import json, sys

data = json.loads(open(r'C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_routed.drc.json', encoding='utf-8').read())
print('=== VIOLATIONS ===')
for v in data.get('violations', []):
    vtype = v.get('type', '?')
    desc = v.get('description', '')[:120]
    print(f'  {vtype}: {desc}')
    for it in (v.get('items') or [])[:4]:
        kind = it.get('kind', '?')
        x = it.get('x', '?')
        y = it.get('y', '?')
        net = it.get('net', '?')
        ref = it.get('reference', '')
        print(f'    {kind} @ ({x},{y}) net={net} ref={ref}')
print()
print('=== UNCONNECTED ===')
for u in data.get('unconnected_items', []):
    desc = u.get('description', '')[:150]
    print(f'  {desc}')
    for it in (u.get('items') or [])[:4]:
        kind = it.get('kind', '?')
        x = it.get('x', '?')
        y = it.get('y', '?')
        net = it.get('net', '?')
        ref = it.get('reference', '')
        print(f'    {kind} @ ({x},{y}) net={net} ref={ref}')
