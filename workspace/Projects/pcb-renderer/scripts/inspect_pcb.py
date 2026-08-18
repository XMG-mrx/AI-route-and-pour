"""Quick inspection of .kicad_pcb structure."""
import re
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Segments (tracks)
tracks = re.findall(r"\(segment\s.*?\)", content, re.DOTALL)
print(f"=== SEGMENTS (tracks): {len(tracks)} total ===")
for t in tracks[:3]:
    print(t[:300])
    print("---")

# Zones (copper pours)
zones = re.findall(r"\(zone\s", content)
print(f"\n=== ZONES (copper pours): {len(zones)} total ===")

# Footprints
fps = re.findall(r"\(footprint\s", content)
print(f"\n=== FOOTPRINTS: {len(fps)} total ===")

# Pads
pads = re.findall(r"\(pad\s", content)
print(f"\n=== PADS: {len(pads)} total ===")

# Vias
vias = re.findall(r"\(via\s", content)
print(f"\n=== VIAS: {len(vias)} total ===")

# Nets
nets = re.findall(r'\(net\s+\d+\s+"([^"]+)"', content)
print(f"\n=== NETS: {len(nets)} ===")
for n in nets:
    print(f"  {n}")

# Sample one segment in detail
if tracks:
    print("\n=== SAMPLE SEGMENT (full) ===")
    print(tracks[0])

# Sample one zone header
zone_blocks = re.findall(r"\(zone\s.*?\n\s*\(layer\s+[^)]+\)", content, re.DOTALL)
if zone_blocks:
    print("\n=== SAMPLE ZONE HEADER ===")
    print(zone_blocks[0][:500])

# Sample footprint header
fp_blocks = re.findall(r"\(footprint\s[^\n]+\n\s+\(layer\s+[^)]+\)", content, re.DOTALL)
if fp_blocks:
    print("\n=== SAMPLE FOOTPRINT HEADER ===")
    print(fp_blocks[0][:500])
