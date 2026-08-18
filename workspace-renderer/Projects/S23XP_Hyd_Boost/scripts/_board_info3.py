import re, sys

pcb_path = sys.argv[1]
out_path = sys.argv[2]

with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

with open(out_path, 'w', encoding='utf-8') as f:
    # Find Edge.Cuts items
    for m in re.finditer(r'\((gr_line|gr_poly|gr_rect|gr_arc)', content):
        pos = m.start()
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
            f.write("Edge.Cuts entry:\n")
            f.write(entry + "\n\n")

    # Find setup section
    setup_start = content.find('(setup')
    if setup_start >= 0:
        setup_end = content.find('\n\t)', setup_start) + 3
        setup_text = content[setup_start:setup_end]
        f.write("Setup section:\n")
        f.write(setup_text[:3000] + "\n")

print(f"Written to {out_path}")
