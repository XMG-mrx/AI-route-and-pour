import re

with open(r'C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost.kicad_sch', encoding='utf-8') as f:
    content = f.read()

# Components: extract Reference + Value + Description blocks
pattern = r'property "Reference" "([^"]*)"\s*\(\n\s*\(at[^)]*\)\n\s*\(hide[^)]*\)\n\s*\(uuid[^)]*\)\n\s*\)\n\s*\(property "Value" "([^"]*)"'
refs = re.findall(pattern, content)

# Also get description after value
desc_pattern = r'property "Description" "([^"]*)"'
descs = re.findall(desc_pattern, content)

print("=== COMPONENTS ===")
for i, (ref, val) in enumerate(refs):
    d = descs[i] if i < len(descs) else ""
    print(f"{ref}: {val} | {d[:80]}")

# Wires
wires = re.findall(r'\(wire\s+\(\n\s+at\s+\((\S+)\s+(\S+)\)\s+to\s+\((\S+)\s+(\S+)\)\)', content)
print(f"\n=== WIRES: {len(wires)} ===")
for w in wires:
    print(f"  ({w[0]}, {w[1]}) -> ({w[2]}, {w[3]})")

# Junctions (not no_connect)
junctions = re.findall(r'\(junction\s+\((\S+)\s+(\S+)\)\)', content)
print(f"\n=== JUNCTIONS: {len(junctions)} ===")
for j in junctions:
    print(f"  ({j[0]}, {j[1]})")

# Labels
labels = re.findall(r'\(label\s+"([^"]*)"\s*\(\n\s+at\s+\((\S+)\s+(\S+)\)', content)
print(f"\n=== LABELS: {len(labels)} ===")
for label, x, y in labels:
    print(f"  {label} at ({x}, {y})")

# Nets
nets = re.findall(r'\(net\s+\("([^"]*)"\s+\(number\s+\d+\)', content)
print(f"\n=== NETS ({len(set(nets))}) ===")
for n in sorted(set(nets)):
    count = nets.count(n)
    print(f"  {n} (#{count})")
