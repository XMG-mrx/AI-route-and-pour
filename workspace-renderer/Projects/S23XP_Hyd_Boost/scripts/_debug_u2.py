import re, sys

pcb_path = sys.argv[1]
out_path = sys.argv[2]

with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

with open(out_path, 'w', encoding='utf-8') as f:
    # Find U2 footprint
    blocks = content.split('(footprint ')
    for block in blocks[1:]:
        ref_m = re.search(r'\(property "Reference" "U2"', block)
        if not ref_m:
            continue
        
        f.write("=== U2 FOOTPRINT (first 5000 chars) ===\n")
        f.write(block[:5000])
        f.write("\n\n")
        
        # Also find all pad entries
        pad_count = 0
        for pm in re.finditer(r'\(pad ', block):
            pad_count += 1
            start = pm.start()
            end = min(start + 500, len(block))
            f.write(f"\n--- Pad {pad_count} raw ---\n")
            f.write(block[start:end] + "\n")
        
        f.write(f"\nTotal pads found: {pad_count}\n")
        break
    
    # Also check net definitions
    net_defs = re.findall(r'\(net \d+ "[^"]+"\)', content)
    f.write(f"\nNet definitions ({len(net_defs)} total):\n")
    for nd in net_defs:
        f.write(f"  {nd}\n")

print(f"Written to {out_path}")
