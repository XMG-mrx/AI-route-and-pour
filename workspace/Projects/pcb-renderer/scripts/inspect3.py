"""Inspect pad structure."""
import re
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find footprint blocks with their pads
fp_pat = re.compile(r'\(footprint\s+"([^"]+)"(.*?)(?=\n\t\(footprint|\n\t\(gr_|\n\t\(segment|\n\t\(zone|\Z)', re.DOTALL)
footprints = fp_pat.findall(content)
print(f"Footprints found: {len(footprints)}")

for fp_name, fp_body in footprints[:3]:
    print(f"\n=== {fp_name} ===")
    # Get position
    pos = re.search(r"\(at\s+([\d.+-]+)\s+([\d.+-]+)", fp_body)
    if pos:
        print(f"  Position: ({pos.group(1)}, {pos.group(2)})")

    # Get reference
    ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', fp_body)
    if ref:
        print(f"  Ref: {ref.group(1)}")

    # Get pads
    pad_pat = re.compile(
        r"\(pad\s+"
        r'"?([^"\s]+)"?\s+'       # pad number
        r"(\w+)\s+"               # pad type (smd, thru_hole, etc)
        r"(\w+)\s+"               # pad shape (rect, circle, etc)
        r"\(at\s+([\d.+-]+)\s+([\d.+-]+)(?:\s+([\d.+-]+))?\)\s+"
        r"\(size\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(drill(?:\s+([\d.+-]+))?(?:\s+([\d.+-]+))?\)\s*"
        r"\(layers?\s+(.*?)\)"
    )
    pads = pad_pat.findall(fp_body)
    print(f"  Pads: {len(pads)}")
    for p in pads[:5]:
        print(f"    Pad {p[0]}: type={p[1]}, shape={p[2]}, at=({p[3]},{p[4]}), size=({p[6]}x{p[7]}), layers={p[10][:60]}")

    # Check for net on pad
    pad_net_pat = re.compile(r'\(pad\s+.*?\(net\s+\d+\s+"([^"]+)"\)', re.DOTALL)
    pad_nets = pad_net_pat.findall(fp_body)
    if pad_nets:
        print(f"  Nets on pads: {set(pad_nets)}")

    # Also check the newer net format
    pad_net_pat2 = re.compile(r'\(pad\s+.*?\(net\s+"([^"]+)"\)', re.DOTALL)
    pad_nets2 = pad_net_pat2.findall(fp_body)
    if pad_nets2:
        print(f"  Nets on pads (v2): {set(pad_nets2)}")
