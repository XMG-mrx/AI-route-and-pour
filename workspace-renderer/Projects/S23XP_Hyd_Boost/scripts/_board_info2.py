import re, sys

with open(sys.argv[1], encoding='utf-8') as f:
    content = f.read()

# Find Edge.Cuts items
lines = content.split('\n')
edge_section = False
edge_lines = []
for i, line in enumerate(lines):
    if 'Edge.Cuts' in line:
        # Print context around this line
        start = max(0, i-2)
        end = min(len(lines), i+3)
        for j in range(start, end):
            marker = ">>>" if j == i else "   "
            edge_lines.append(f"  {marker} {j}: {lines[j]}")
        edge_lines.append("")

print("Edge.Cuts references:")
for l in edge_lines[:50]:
    print(l)

# Find setup section
setup_start = content.find('(setup')
if setup_start >= 0:
    setup_end = content.find('\n\t)', setup_start) + 3
    setup_text = content[setup_start:setup_end]
    print("\nSetup section (first 2000 chars):")
    print(setup_text[:2000])

# Find all gr_ items on Edge.Cuts
edge_gr = re.findall(r'\((gr_\w+)\s[^)]*?Edge\.Cuts[^)]*?\)', content)
print(f"\ngr_ items with Edge.Cuts: {len(edge_gr)}")
for item in edge_gr[:20]:
    print(f"  {item}")

# Alternative: look for gr_line or gr_poly near Edge.Cuts
for m in re.finditer(r'\((gr_line|gr_poly|gr_rect|gr_arc)', content):
    pos = m.start()
    # Get the full entry (find matching paren)
    depth = 0
    i = pos
    while i < len(content):
        if content[i] == '(':
            depth += 1
        elif content[i] == ')':
            depth -= 1
            if depth == 0:
                break
        i += 1
    entry = content[pos:i+1]
    if 'Edge.Cuts' in entry:
        print(f"\nEdge.Cuts entry:")
        print(entry[:300])
