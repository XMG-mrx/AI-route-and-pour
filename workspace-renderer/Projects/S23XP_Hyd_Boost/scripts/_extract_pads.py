#!/usr/bin/env python3
"""Extract all global pad coordinates from PCB file."""
import re
from pathlib import Path

PCB = Path(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\01\S23XP_Hyd_Boost.kicad_pcb")
text = PCB.read_text(encoding="utf-8")

# Parse footprints with their placement
fp_pattern = r'\(footprint "([^"]+)"\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\).*?fp_text\s+reference\s+"([^"]+)"'

# Simpler approach: find each fp_text user REF and the (at ...) right after (footprint ...)
# Then find all (pad "N" ... (at x y rot) ... (net "name"))

# Parse footprint positions
fps = {}
fp_re = re.finditer(r'\(footprint\s+"[^"]+"\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)[^)]*?\)\s*\(layer\s+"[^"]+"\)\s*\(tedit\s+\w+\)[^)]*?\)\s*\(attr\s+\w+\)[^)]*?\)\s*\(fp_text\s+reference\s+"([^"]+)"', text, re.DOTALL)

# Actually let me use a simpler two-pass approach
# Pass 1: find all (footprint ... (at FX FY FROT) ... (fp_text reference "REF") ...)
# The structure is complex, let me use a different approach

# Find all fp_text reference + pad blocks
# Each footprint starts with (footprint "LIB:NAME" (at X Y R) ...)
# Inside: (fp_text reference "REF" ...) then pads

# Simpler: use the already-known component positions from summary
# Let me just print the raw pad sections

# Find all (pad "N" smd ... (at PX PY PR) ... (net "name"))
pad_re = re.finditer(
    r'\(footprint\s+"[^"]+"\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)'
    r'.*?'
    r'\(fp_text\s+reference\s+"([^"]+)"'
    r'.*?'
    r'(\(pad\s+"(\d+)"\s+\S+\s+\S+'
    r'\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)'
    r'\s+\(size\s+[\d.]+\s+[\d.]+\)'
    r'\s+\(layers\s+"[^"]+"\)'
    r'(?:\s+\(roundrect_rratio\s+[\d.]+\))?'
    r'\s+\(net\s+"([^"]+)"\).*?\))+'
    , text, re.DOTALL
)

# This regex is too complex. Let me do it step by step.

# Find footprint boundaries
fp_blocks = []
pos = 0
while True:
    idx = text.find('(footprint "', pos)
    if idx == -1:
        break
    # Find the (at X Y R) right after
    at_match = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', text[idx:idx+200])
    if not at_match:
        pos = idx + 1
        continue
    fx, fy, frot = float(at_match.group(1)), float(at_match.group(2)), float(at_match.group(3))
    
    # Find reference
    ref_match = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', text[idx:idx+2000])
    ref = ref_match.group(1) if ref_match else "???"
    
    # Find all pads in this footprint
    # Look for the closing ) of this footprint
    depth = 0
    end = idx
    for i in range(idx, len(text)):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                end = i
                break
    
    block = text[idx:end+1]
    
    # Extract pads
    pad_re = re.finditer(
        r'\(pad\s+"(\d+)"\s+(\S+)\s+(\S+)\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)'
        r'\s+\(size\s+[\d.]+\s+[\d.]+\)'
        r'\s+\(layers\s+"[^"]+"\)'
        r'(?:\s+\(roundrect_rratio\s+[\d.]+\))?'
        r'\s+\(net\s+"([^"]+)"\)',
        block
    )
    
    for pm in pad_re:
        pnum = pm.group(1)
        px = float(pm.group(4))
        py = float(pm.group(5))
        prot = float(pm.group(6))
        pnet = pm.group(7)
        
        # Transform to global coords
        import math
        rad = math.radians(frot)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        gx = fx + px * cos_a - py * sin_a
        gy = fy + px * sin_a + py * cos_a
        
        print(f'{ref}.{pnum}: ({gx:.4f}, {gy:.4f}) [{pnet}]')
    
    pos = end + 1
