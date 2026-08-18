import re, sys

pcb_path = sys.argv[1]
out_path = sys.argv[2]

with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

with open(out_path, 'w', encoding='utf-8') as f:
    # Find U2 footprint and dump first 3000 chars of its raw content
    idx = content.find('"Boost:DFN-10_L3.0-W3.0-P0.50-BL-EP"')
    if idx < 0:
        # Try finding U2 by reference
        idx = content.find('"Reference" "U2"')
    
    if idx >= 0:
        # Go back to find the (footprint start
        fp_start = content.rfind('(footprint ', 0, idx)
        f.write(f"U2 footprint starts at char {fp_start}\n\n")
        
        # Print raw chars around pad 7
        # Find pad "7" after fp_start
        pad7_idx = content.find('(pad "7"', fp_start)
        if pad7_idx >= 0:
            f.write(f"Raw around pad 7 (chars {pad7_idx} to {pad7_idx+400}):\n")
            f.write(repr(content[pad7_idx:pad7_idx+400]))
            f.write("\n\n")
        
        # Also check if there are net assignments elsewhere in the file
        # that reference U2 pads
        u2_uuid = None
        uuid_m = re.search(r'\(uuid "([^"]+)"', content[fp_start:fp_start+200])
        if uuid_m:
            u2_uuid = uuid_m.group(1)
            f.write(f"U2 footprint UUID: {u2_uuid}\n")
    
    # Search for any occurrence of "VDDIN" near a pad
    vddin_positions = [m.start() for m in re.finditer(r'"VDDIN"', content)]
    f.write(f"\n'VDDIN' occurrences: {len(vddin_positions)}\n")
    for pos in vddin_positions:
        ctx = content[max(0,pos-100):pos+50]
        f.write(f"  Context at {pos}: {repr(ctx)}\n\n")

print(f"Written to {out_path}")
