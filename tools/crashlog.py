"""Prints what matters from iOS crash reports: python3 tools/crashlog.py file.ips ..."""
import json, sys
for f in sys.argv[1:]:
    try:
        head, body = open(f).read().split('\n', 1)
        d = json.loads(body)
        print('CRASH', f.split('/')[-1], d.get('captureTime'), d.get('exception'), d.get('termination', {}).get('indicator'))
        for k, v in (d.get('asi') or {}).items(): print('  says', k, v)
        images = d['usedImages']
        for t in d['threads']:
            if not t.get('triggered'): continue
            print('  thread', t.get('name') or t.get('queue'))
            for fr in t['frames'][:28]:
                print('   ', images[fr['imageIndex']].get('name'), fr.get('symbol'), fr.get('sourceFile', ''), fr.get('sourceLine', ''))
    except Exception as e:
        print('CRASH report unreadable', f, e)
