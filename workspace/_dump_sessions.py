import json, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

base = r'C:\Users\runxun.ma\.openclaw\agents\main\sessions'

files = [
    '816f2322-ffe6-48e4-9f4a-6786171f3721',
    'e55d3fac-617a-46d0-b47b-044025a8db31',
    '0407aaef-cf1f-478d-88ad-6bae495b2bf1',
    'fbc4f5c0-1f04-4e86-8b43-2fc3a045c834',
    '60302dae-6ca5-4148-b730-753b375cf2ca',
]

for f in files:
    path = os.path.join(base, f + '.jsonl')
    traj_path = os.path.join(base, f + '.trajectory.jsonl')

    use_path = path if os.path.exists(path) else (traj_path if os.path.exists(traj_path) else None)
    if not use_path:
        print(f'=== Session {f}: NO FILE ===\n')
        continue

    print(f'=== Session: {f} ({os.path.basename(use_path)}) ===')
    count = 0
    with open(use_path, 'r', encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            # type=message format
            if obj.get('type') == 'message':
                msg = obj.get('message', {})
                role = msg.get('role', '')
                content = msg.get('content', '')
            else:
                role = obj.get('role', '')
                content = obj.get('content', '')

            if role == 'user':
                if isinstance(content, list):
                    text_parts = [p.get('text', '') for p in content if isinstance(p, dict) and p.get('type') == 'text']
                    content = ' '.join(text_parts)
                if not content or not content.strip():
                    continue
                if 'openclaw.inbound_meta' in content:
                    # extract just the human part
                    parts = content.split('openclaw.inbound_meta')
                    human = parts[0].strip()
                    if human:
                        content = human
                    else:
                        continue
                content = content[:300].replace('\n', ' ').strip()
                if content:
                    print(f'  USER: {content}')
                    count += 1
            elif role == 'assistant':
                if isinstance(content, list):
                    text_parts = [p.get('text', '') for p in content if isinstance(p, dict) and p.get('type') == 'text']
                    content = ' '.join(text_parts)
                if content and len(content.strip()) > 5:
                    preview = content[:200].replace('\n', ' ').strip()
                    print(f'  ASST: {preview}')
                    count += 1

            if count > 30:
                print('  ... (truncated)')
                break
    print()
