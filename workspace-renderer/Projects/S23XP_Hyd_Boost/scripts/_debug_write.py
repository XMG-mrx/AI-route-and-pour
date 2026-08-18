"""Debug PCB file write issue."""
import pcbnew, os, uuid

routed_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"
original_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"

# Try multiple output paths
paths_to_try = [
    r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\routed.kicad_pcb",
    r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\routed.txt",
    r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\routed_v1.kicad_pcb",
]

board = pcbnew.LoadBoard(routed_path)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

# Build minimal content
content = '(kicad_pcb (version 20260206) (generator "pcbnew") (generator_version "10.0")\n'
content += '  (general (thickness 1.6) (legacy_teardrops no))\n'
content += '  (paper "A4")\n'

# Copy layers, setup, nets from original
with open(original_path, 'r', encoding='utf-8') as f:
    orig = f.read()

# Extract key sections
import re

# Get everything between (paper ...) and first (footprint
paper_end = orig.find(')', orig.find('(paper'))
fp_start = orig.find('(footprint ')
header = orig[paper_end+1:fp_start].strip()

content += '\n' + header + '\n'

# Add one test track
content += '\t(segment (start 80.0 55.0) (end 81.0 55.0) (width 0.5) (layer "F.Cu") (net 1) (tstamp "' + str(uuid.uuid4()) + '"))\n'
content += ')\n'

for p in paths_to_try:
    # Remove locks
    for ext in ['.lck', '.kicad_prl']:
        lp = p + ext
        if os.path.exists(lp):
            os.remove(lp)
    
    print(f"\nWriting to: {p}")
    try:
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        
        exists = os.path.exists(p)
        size = os.path.getsize(p) if exists else 0
        print(f"  Result: exists={exists}, size={size}")
        
        if exists:
            # Try to re-read
            with open(p, 'r', encoding='utf-8') as f:
                head = f.read(50)
            print(f"  Head: {head}")
    except Exception as e:
        print(f"  ERROR: {e}")
