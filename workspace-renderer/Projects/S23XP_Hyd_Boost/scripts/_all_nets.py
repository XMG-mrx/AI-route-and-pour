import re, sys

with open(sys.argv[1], encoding='utf-8') as f:
    content = f.read()

# List all nets
nets = re.findall(r'\(net (\d+) "([^"]+)"', content)
print(f"Total nets: {len(nets)}")
for nid, name in nets:
    # Count pads in this net
    pat = re.escape(f'(net {nid} "')
    count = len(re.findall(pat, content))
    print(f"  net {nid:3s} {name:35s} pads: {count}")
