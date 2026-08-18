"""
Extract netlist from KiCad schematic by tracing wire→pin→symbol connections.
Then match to PCB footprints and inject net assignments.
"""
import re, sys, json

sch_path = sys.argv[1]
pcb_path = sys.argv[2]
out_path = sys.argv[3]

# ─── Parse schematic ───
with open(sch_path, encoding='utf-8') as f:
    sch = f.read()

# 1. Find all symbol instances with their pin UUIDs
#    Each (symbol (lib_id ...) ... (pin "N" (uuid "...")) ...) block
symbols = {}
sym_blocks = sch.split('\n\t(symbol\n')
for block in sym_blocks[1:]:  # skip header
    lib_m = re.search(r'\(lib_id "([^"]+)"', block)
    at_m = re.search(r'\(at ([\d.]+) ([\d.]+)', block)
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    
    if not ref_m:
        continue
    ref = ref_m.group(1)
    lib = lib_m.group(1) if lib_m else '?'
    
    # Find pin UUIDs
    pins = {}
    for pm in re.finditer(r'\(pin "(\d+)"\s*\n\s*\(uuid "([^"]+)"\)', block):
        pins[pm.group(1)] = pm.group(2)
    
    # Find instances (path info)
    symbols[ref] = {
        'lib': lib,
        'pins': pins,
    }

# 2. Build pin_uuid → (ref, pin_num) mapping
pin_uuid_map = {}
for ref, data in symbols.items():
    for pin_num, uuid in data['pins'].items():
        pin_uuid_map[uuid] = (ref, pin_num)

# 3. Find all wires and their endpoint UUIDs
wires = []
wire_pattern = re.compile(
    r'\(wire\s*\n\s*\(pts\s*\n\s*\(xy ([\d.]+) ([\d.]+)\) \(xy ([\d.]+) ([\d.]+)\)\s*\n\s*\)'
    r'.*?\(uuid "([^"]+)"\)',
    re.DOTALL
)
for m in wire_pattern.finditer(sch):
    wires.append({
        'x1': float(m.group(1)), 'y1': float(m.group(2)),
        'x2': float(m.group(3)), 'y2': float(m.group(4)),
        'uuid': m.group(5)
    })

# 4. Find all junctions
junctions = set()
for m in re.finditer(r'\(junction\s*\n\s*\(at ([\d.]+) ([\d.]+)\)', sch):
    junctions.add((float(m.group(1)), float(m.group(2))))

# 5. Find all labels (local, global, hierarchical)
labels = {}
for m in re.finditer(r'\((global_label|label|hierarchical_label) "([^"]+)".*?\(at ([\d.]+) ([\d.]+)', sch, re.DOTALL):
    labels[(float(m.group(3)), float(m.group(4)))] = m.group(2)

# 6. Find no_connect markers
no_connects = set()
for m in re.finditer(r'\(no_connect\s*\n\s*\(at ([\d.]+) ([\d.]+)\)', sch):
    no_connects.add((float(m.group(1)), float(m.group(2))))

# 7. Build connectivity graph using coordinate matching
#    Pin connection points are at the wire endpoints
#    A pin at symbol_pos + pin_offset connects to wires ending at that coordinate

def get_pin_xy(ref, pin_num):
    """Get absolute pin position from schematic symbol + pin definition"""
    # This requires knowing the pin offset within the symbol
    # We need to parse pin (at ...) from the symbol definition
    return None  # placeholder

# Actually, let's use a coordinate-based approach instead
# Wire endpoints either connect to:
#   - Another wire endpoint (same coordinate = junction)
#   - A pin endpoint (coordinate matches pin location)
#   - A label (coordinate matches label location)

# Build coordinate → connected things mapping
from collections import defaultdict

coord_items = defaultdict(list)

# Add wire endpoints
for i, w in enumerate(wires):
    coord_items[(w['x1'], w['y1'])].append(('wire_end', i, 'start'))
    coord_items[(w['x2'], w['y2'])].append(('wire_end', i, 'end'))

# Add junctions
for jx, jy in junctions:
    coord_items[(jx, jy)].append(('junction',))

# Add labels
for (lx, ly), name in labels.items():
    coord_items[(lx, ly)].append(('label', name))

# Add no_connects
for nx, ny in no_connects:
    coord_items[(nx, ny)].append(('no_connect',))

# Now we need to find pin positions from the symbol definitions
# Parse pin (at ...) within each symbol
sym_defs = {}
# Re-parse: find lib_symbols section and each symbol definition
lib_sym_start = sch.find('(lib_symbols')
lib_sym_end = sch.find('\n\t)', lib_sym_start) + 3 if lib_sym_start >= 0 else 0
lib_sym_section = sch[lib_sym_start:lib_sym_end] if lib_sym_start >= 0 else ''

# For each symbol definition in lib_symbols, extract pin positions
for sm in re.finditer(r'\(symbol "([^"]+)"', lib_sym_section):
    sym_name = sm.group(1)
    # Find the sub-block with pins
    start = sm.start()
    depth = 0
    i = start
    while i < len(lib_sym_section):
        if lib_sym_section[i] == '(':
            depth += 1
        elif lib_sym_section[i] == ')':
            depth -= 1
            if depth == 0:
                break
        i += 1
    sym_block = lib_sym_section[start:i+1]
    
    pins = {}
    # Pin definitions are in sub-symbols like "SY7304_1_1"
    for pm in re.finditer(r'\(pin ([^\s]+) ([^\s]+)\s*\n\s*\(at ([\d.\-]+) ([\d.\-]+) (\d+)\)', sym_block):
        pin_type = pm.group(1)
        pin_shape = pm.group(2)
        px = float(pm.group(3))
        py = float(pm.group(4))
        pin_angle = int(pm.group(5))
        # Find the pin number and name after this
        after = sym_block[pm.end():pm.end()+200]
        name_m = re.search(r'\(name "([^"]*)"', after)
        num_m = re.search(r'\(number "(\d+)"', after)
        if num_m:
            pin_num = num_m.group(1)
            pin_name = name_m.group(1) if name_m else '?'
            pins[pin_num] = {'x': px, 'y': py, 'angle': pin_angle, 'name': pin_name}
    
    sym_defs[sym_name] = pins

# Now compute absolute pin positions for each symbol instance
for ref, data in symbols.items():
    lib = data['lib']
    if lib not in sym_defs:
        continue
    # Get symbol position from schematic (already parsed)
    # Need to re-find it
    pass

# Re-find symbol positions
sym_positions = {}
for m in re.finditer(r'\(symbol\s*\n\s*\(lib_id "([^"]+)"\)\s*\n\s*\(at ([\d.]+) ([\d.]+) (\d+)\)', sch):
    lib_id = m.group(1)
    x = float(m.group(2))
    y = float(m.group(3))
    angle = int(m.group(4))
    # Find the reference nearby
    after = sch[m.end():m.end()+500]
    ref_m2 = re.search(r'\(property "Reference" "([^"]+)"', after)
    if ref_m2:
        ref = ref_m2.group(1)
        sym_positions[ref] = {'lib': lib_id, 'x': x, 'y': y, 'angle': angle}

# Compute absolute pin coordinates
import math

pin_coords = {}  # (ref, pin_num) → (abs_x, abs_y)
for ref, pos in sym_positions.items():
    lib = pos['lib']
    if lib not in sym_defs:
        continue
    sx, sy = pos['x'], pos['y']
    angle = pos['angle']
    rad = math.radians(angle)
    
    for pin_num, pin_def in sym_defs[lib].items():
        # Pin offset is relative to symbol origin at angle 0
        px_off = pin_def['x']
        py_off = pin_def['y']
        # Apply rotation
        px_rot = px_off * math.cos(rad) - py_off * math.sin(rad)
        py_rot = px_off * math.sin(rad) + py_off * math.cos(rad)
        abs_x = round(sx + px_rot, 2)
        abs_y = round(sy + py_rot, 2)
        pin_coords[(ref, pin_num)] = (abs_x, abs_y)
        # Register in coordinate map
        coord_items[(abs_x, abs_y)].append(('pin', ref, pin_num))

# 8. Build nets using BFS on the coordinate graph
# Two coordinates are "connected" if they are the same point (within tolerance)
# or connected by a wire

visited = set()
nets = {}  # net_name → list of (ref, pin_num)
net_counter = 0

def find_connected_pins(start_ref, start_pin):
    """BFS from a pin to find all connected pins via wires"""
    start_xy = pin_coords.get((start_ref, start_pin))
    if not start_xy:
        return []
    
    visited_coords = set()
    connected = []
    queue = [start_xy]
    
    while queue:
        cx, cy = queue.pop(0)
        if (cx, cy) in visited_coords:
            continue
        visited_coords.add((cx, cy))
        
        items = coord_items.get((cx, cy), [])
        for item in items:
            if item[0] == 'pin':
                _, r, p = item
                connected.append((r, p))
            elif item[0] == 'wire_end':
                _, wire_idx, which_end = item
                w = wires[wire_idx]
                if which_end == 'start':
                    other = (w['x2'], w['y2'])
                else:
                    other = (w['x1'], w['y1'])
                if other not in visited_coords:
                    queue.append(other)
            elif item[0] == 'junction':
                # Junctions connect all wires meeting at this point
                pass
            elif item[0] == 'label':
                # Labels with same name are connected
                label_name = item[1]
                for coord, items2 in coord_items.items():
                    if coord != (cx, cy):
                        for i2 in items2:
                            if i2[0] == 'label' and i2[1] == label_name:
                                if coord not in visited_coords:
                                    queue.append(coord)
    
    return connected

# Build all nets
all_pin_refs = list(pin_coords.keys())
assigned = set()
net_list = []

for ref, pin_num in all_pin_refs:
    if (ref, pin_num) in assigned:
        continue
    connected = find_connected_pins(ref, pin_num)
    if len(connected) > 1:
        net_list.append(connected)
        for c in connected:
            assigned.add(c)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(f"Symbols found: {len(symbols)}\n")
    f.write(f"Symbol defs with pins: {len(sym_defs)}\n")
    f.write(f"Pin coordinates mapped: {len(pin_coords)}\n")
    f.write(f"Wires: {len(wires)}\n")
    f.write(f"Junctions: {len(junctions)}\n")
    f.write(f"Labels: {len(labels)}\n\n")
    
    f.write("SYMBOL POSITIONS:\n")
    for ref, pos in sorted(sym_positions.items()):
        f.write(f"  {ref}: lib={pos['lib']} @ ({pos['x']}, {pos['y']}) rot={pos['angle']}\n")
    
    f.write("\nPIN COORDINATES:\n")
    for (ref, pin), (x, y) in sorted(pin_coords.items()):
        f.write(f"  {ref} pin {pin} @ ({x}, {y})\n")
    
    f.write(f"\nNETS ({len(net_list)} multi-pin nets):\n")
    for i, net in enumerate(net_list):
        f.write(f"  Net {i+1}: {net}\n")

print(f"Written to {out_path}")
