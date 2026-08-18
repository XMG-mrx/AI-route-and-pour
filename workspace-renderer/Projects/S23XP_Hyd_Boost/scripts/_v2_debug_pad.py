#!/usr/bin/env python3
import re, sys
filepath = sys.argv[1]
with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()
count = 0
for m in re.finditer(r'\(pad\s', content):
    start = m.start()
    snippet = content[start:start+250]
    print(f"--- PAD BLOCK {count+1} ---")
    print(snippet)
    print()
    count += 1
    if count >= 3:
        break
pad_count = len(list(re.finditer(r'\(pad\s', content)))
print(f"Total pad entries found: {pad_count}")
