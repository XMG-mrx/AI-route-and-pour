import re, sys

with open(sys.argv[1], encoding='utf-8') as f:
    content = f.read()

blocks = content.split('(footprint ')
print(f"Total footprints: {len(blocks)-1}")
print()
for block in blocks[1:]:
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    val_m = re.search(r'\(property "Value" "([^"]+)"', block)
    at_m = re.search(r'\(at ([^\)]+)\)', block)
    layer_m = re.search(r'\(layer ([^\)]+)\)', block)
    ref = ref_m.group(1) if ref_m else '?'
    val = val_m.group(1) if val_m else '?'
    pos = at_m.group(1) if at_m else '?'
    layer = layer_m.group(1) if layer_m else '?'
    print(f"{ref:6s} {val:20s} @ ({pos})  layer: {layer}")
