import re, sys

with open(sys.argv[1], encoding='utf-8') as f:
    content = f.read()

# Find the net named Net-(D2-A)
net_m = re.search(r'\(net \d+ "Net-\(D2-A\)"', content)
if not net_m:
    print("Net-(D2-A) not found")
    sys.exit(0)

net_id = net_m.group().split('(')[1].split(' ')[1]
print(f"Net ID: {net_id}")

# Find all pads referencing this net
blocks = content.split('(footprint ')
for block in blocks[1:]:
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    val_m = re.search(r'\(property "Value" "([^"]+)"', block)
    at_m = re.search(r'\(at ([^\)]+)\)', block)
    # Find pads with this net
    pad_matches = re.findall(r'\(pad "(\d+)"[^)]*\(net ' + net_id + r' "([^"]+)"\)', block)
    if pad_matches:
        ref = ref_m.group(1) if ref_m else '?'
        val = val_m.group(1) if val_m else '?'
        pos = at_m.group(1) if at_m else '?'
        for pad_num, net_name in pad_matches:
            print(f"  {ref:6s} ({val:15s}) pad {pad_num} @ ({pos}) -- net: {net_name}")
