import re, sys
path = sys.argv[1]
with open(path, encoding='utf-8') as f:
    content = f.read()

# Find all footprints and extract ref + value
# Simple approach: find footprint blocks
blocks = re.split(r'\(footprint ', content)
for block in blocks[1:]:  # skip header
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    val_m = re.search(r'\(property "Value" "([^"]+)"', block)
    at_m = re.search(r'\(at ([^\)]+)\)', block)
    if ref_m and val_m:
        ref = ref_m.group(1)
        val = val_m.group(1)
        pos = at_m.group(1) if at_m else '?'
        if ref in ('R1','R2','R3','R4','R5','R6','R7','R8','C9','C1','C2','C4','C7','C8','L1','D1','U2'):
            print(f'{ref:4s} {val:15s} @ {pos}')
