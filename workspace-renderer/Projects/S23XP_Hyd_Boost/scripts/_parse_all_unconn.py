import json

data = json.loads(open(r'C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_v2.drc.json', encoding='utf-8').read())

print(f"=== ALL {len(data.get('unconnected_items', []))} UNCONNECTED ===")
for i, u in enumerate(data.get('unconnected_items', [])):
    print(f"\n[{i}] {u.get('description', '')}")
    for it in (u.get('items') or [])[:3]:
        desc = it.get('description', '')
        pos = it.get('pos', {})
        print(f"    {desc} @ ({pos.get('x','?')},{pos.get('y','?')})")

print(f"\n=== ALL {len(data.get('violations', []))} VIOLATIONS ===")
for i, v in enumerate(data.get('violations', [])):
    print(f"\n[{i}] {v.get('type')}: {v.get('description', '')[:150]}")
    for it in (v.get('items') or [])[:2]:
        desc = it.get('description', '')
        pos = it.get('pos', {})
        print(f"    {desc} @ ({pos.get('x','?')},{pos.get('y','?')})")
