import re, sys
path = sys.argv[1]
with open(path, encoding='utf-8') as f:
    content = f.read()
patterns = ['footprint ', 'segment ', 'zone ', 'via ', 'arc ', 'net ']
for key in patterns:
    pat = re.escape('(') + key
    count = len(re.findall(pat, content))
    print(key.strip().capitalize() + ': ' + str(count))
