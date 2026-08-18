import re, sys

pcb_path = sys.argv[1]
out_path = sys.argv[2]

with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

with open(out_path, 'w', encoding='utf-8') as f:
    # Count pads with and without net
    total_pads = len(re.findall(r'\(pad ', content))
    pads_with_net = len(re.findall(r'\(pad [^)]*\(net ', content))
    f.write(f"Total pad entries: {total_pads}\n")
    f.write(f"Pads with (net ...): {pads_with_net}\n")
    f.write(f"Pads WITHOUT net: {total_pads - pads_with_net}\n\n")
    
    # Check net definitions
    nets = re.findall(r'\(net (\d+) "([^"]+)"', content)
    f.write(f"Net definitions: {len(nets)}\n")
    for nid, name in nets:
        f.write(f"  net {nid}: {name}\n")
    f.write("\n")
    
    # Check for pad net assignments - search for (pad entries that contain net keyword
    # in a broader search (not limited to same line)
    blocks = content.split('(footprint ')
    for block in blocks[1:]:
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
        if not ref_m:
            continue
        ref = ref_m.group(1)
        
        # Find all pads and their full text
        for pm in re.finditer(r'\(pad "(\d+)"', block):
            pad_num = pm.group(1)
            start = pm.start()
            depth = 0
            i = start
            while i < len(block):
                if block[i] == '(':
                    depth += 1
                elif block[i] == ')':
                    depth -= 1
                    if depth == 0:
                        break
                i += 1
            pad_full = block[start:i+1]
            has_net = '(net ' in pad_full
            if has_net or ref in ('U2', 'R3', 'L2', 'D2', 'C7', 'C9'):
                f.write(f"\n{ref} pad {pad_num}: net={'YES' if has_net else 'NO'}\n")
                # Extract key parts
                net_m = re.search(r'\(net \d+ "([^"]+)"', pad_full)
                if net_m:
                    f.write(f"  net: {net_m.group(1)}\n")
                else:
                    f.write(f"  [NO NET ASSIGNED]\n")
                # Show compact pad
                compact = re.sub(r'\s+', ' ', pad_full)
                f.write(f"  {compact[:200]}\n")
        break  # only need first pass

print(f"Written to {out_path}")
