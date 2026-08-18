import json

data = json.loads(open(r'C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_modified.drc.json', encoding='utf-8').read())

# Count by type
from collections import Counter
all_items = data.get('violations', []) + data.get('unconnected_items', [])
types = Counter(v.get('type','?') for v in all_items)
print('Summary:', dict(types))
print()

# Show shorting violations first (critical)
print("=== SHORTING VIOLATIONS (CRITICAL) ===")
for v in data.get('violations', []):
    if v.get('type') == 'shorting_items':
        print(f"  {v.get('description', '')[:200]}")
        for it in (v.get('items') or [])[:4]:
            desc = it.get('description', '')
            pos = it.get('pos', {})
            print(f"    {desc} @ ({pos.get('x','?')},{pos.get('y','?')})")
        print()

print("=== CLEARANCE VIOLATIONS ===")
for v in data.get('violations', []):
    if v.get('type') == 'clearance':
        print(f"  {v.get('description', '')[:200]}")
        for it in (v.get('items') or [])[:4]:
            desc = it.get('description', '')
            pos = it.get('pos', {})
            print(f"    {desc} @ ({pos.get('x','?')},{pos.get('y','?')})")
        print()

print("=== COURTYARD OVERLAPS ===")
for v in data.get('violations', []):
    if v.get('type') == 'courtyards_overlap':
        print(f"  {v.get('description', '')[:150]}")

print()
print("=== UNCONNECTED (first 5) ===")
for u in data.get('unconnected_items', [])[:5]:
    desc = u.get('description', '')
    print(f"  {desc}")
    for it in (u.get('items') or [])[:2]:
        d = it.get('description', '')
        pos = it.get('pos', {})
        print(f"    {d} @ ({pos.get('x','?')},{pos.get('y','?')})")
