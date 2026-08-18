"""Deeper inspection of .kicad_pcb."""
import re
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# All net names referenced anywhere
net_names = set(re.findall(r'\(net\s+"([^"]+)"\)', content))
print(f"Unique nets: {len(net_names)}")
for n in sorted(net_names):
    print(f"  {n}")

# Segments: parse properly with multi-line
seg_pat = re.compile(
    r"\(segment\s+"
    r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r"\(width\s+([\d.+-]+)\)\s+"
    r'\(layer\s+"([^"]+)"\)\s+'
    r'\(net\s+"([^"]+)"\)',
    re.DOTALL,
)
segs = seg_pat.findall(content)
print(f"\nParsed segments: {len(segs)}")
by_layer = {}
for s in segs:
    layer = s[5]
    by_layer[layer] = by_layer.get(layer, 0) + 1
print(f"Segments by layer: {by_layer}")

# Footprints
fp_pat = re.compile(r'\(footprint\s+"([^"]+)"', re.DOTALL)
fps = fp_pat.findall(content)
print(f"\nFootprints: {len(fps)}")
for fp in fps[:10]:
    print(f"  {fp}")

# Board outline from gr_line on Edge.Cuts
edge_pat = re.compile(
    r'\(gr_line\s+'
    r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r'\(layer\s+"Edge\.Cuts"\)',
    re.DOTALL,
)
edges = edge_pat.findall(content)
print(f"\nEdge.Cuts lines: {len(edges)}")
for e in edges:
    print(f"  ({e[0]},{e[1]}) -> ({e[2]},{e[3]})")

# Arcs on Edge.Cuts
arc_pat = re.compile(
    r'\(gr_arc\s+'
    r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r"\(mid\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
    r'\(layer\s+"Edge\.Cuts"\)',
    re.DOTALL,
)
arcs = arc_pat.findall(content)
print(f"\nEdge.Cuts arcs: {len(arcs)}")
