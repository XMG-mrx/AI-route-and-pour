import re, sys, json

with open(sys.argv[1], encoding='utf-8') as f:
    content = f.read()

# Extract Edge.Cuts graphics (board outline)
edge_items = []
# gr_line, gr_rect, gr_poly on Edge.Cuts
for m in re.finditer(r'\(gr_(line|rect|poly|arc)\s+(.*?)\n\s*\)', content, re.DOTALL):
    item_type = m.group(1)
    item_text = m.group(2)
    if '(layer "Edge.Cuts")' in item_text:
        pts = re.findall(r'\(xy ([\d.\-]+) ([\d.\-]+)\)', item_text)
        start = re.search(r'\(start ([\d.\-]+) ([\d.\-]+)\)', item_text)
        end = re.search(r'\(end ([\d.\-]+) ([\d.\-]+)\)', item_text)
        if item_type == 'line' and start and end:
            edge_items.append({
                'type': 'line',
                'start': (float(start.group(1)), float(start.group(2))),
                'end': (float(end.group(1)), float(end.group(2)))
            })
        elif item_type == 'rect':
            if start and end:
                edge_items.append({
                    'type': 'rect',
                    'start': (float(start.group(1)), float(start.group(2))),
                    'end': (float(end.group(1)), float(end.group(2)))
                })

print("Edge.Cuts items:")
for item in edge_items:
    print(f"  {json.dumps(item)}")

# Find all x/y coordinates from edges to get bounding box
all_x = []
all_y = []
for item in edge_items:
    if 'start' in item:
        all_x.append(item['start'][0])
        all_y.append(item['start'][1])
    if 'end' in item:
        all_x.append(item['end'][0])
        all_y.append(item['end'][1])

if all_x:
    print(f"\nBoard bounding box:")
    print(f"  X: {min(all_x):.2f} - {max(all_x):.2f}")
    print(f"  Y: {min(all_y):.2f} - {max(all_y):.2f}")
    print(f"  Size: {max(all_x)-min(all_x):.2f} x {max(all_y)-min(all_y):.2f} mm")

# Check DRC rules
setup_m = re.search(r'\(setup(.*?)\n\t\)', content, re.DOTALL)
if setup_m:
    setup = setup_m.group(1)
    # Track widths
    tw = re.findall(r'\(track_width ([\d.]+)\)', setup)
    print(f"\nDefined track widths: {tw}")
    # Via sizes
    vs = re.findall(r'\(via_size ([\d.]+)\)', setup)
    vd = re.findall(r'\(via_drill ([\d.]+)\)', setup)
    print(f"Via size: {vs}, drill: {vd}")
    # Clearance rules
    rules = re.findall(r'\(rule "([^"]+)"(.*?)\)', setup, re.DOTALL)
    for name, rule_body in rules[:5]:
        print(f"\nRule: {name}")
        clearance = re.search(r'\(clearance ([\d.]+)\)', rule_body)
        tw_r = re.search(r'\(track_width ([\d.]+)\)', rule_body)
        vs_r = re.search(r'\(via_size ([\d.]+)\)', rule_body)
        vd_r = re.search(r'\(via_drill ([\d.]+)\)', rule_body)
        if clearance: print(f"  clearance: {clearance.group(1)}mm")
        if tw_r: print(f"  track_width: {tw_r.group(1)}mm")
        if vs_r: print(f"  via_size: {vs_r.group(1)}mm")
        if vd_r: print(f"  via_drill: {vd_r.group(1)}mm")
