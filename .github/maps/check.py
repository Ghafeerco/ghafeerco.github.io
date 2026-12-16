# After the monthly rebuild: the new name files must parse, keep their size, and hold sane rows; otherwise stop (nothing is published).
#   python3 check.py <folder with the old files> <folder with the new files>
import sys, json, os
OLD, NEW = sys.argv[1], sys.argv[2]
KINDS = {'school', 'mosque', 'church', 'nursery', 'health', 'market', 'club', 'gov', 'pharmacy', 'bank', 'park', 'fuel', 'food', 'uni', 'azhar', 'other'}
LIMITS = {'osm.js': ('cadOsm', 0.7, 1.6), 'names.js': ('cadNames', 0.9, 1.3), 'ovt.js': ('cadOvt', 0.6, 1.8)}
def load(p, fn):
    s = open(p, encoding='utf-8').read()
    return json.loads(s.split(fn + '(', 1)[1].rsplit(')', 1)[0])
bad = []
for f, (fn, lo, hi) in LIMITS.items():
    new = load(os.path.join(NEW, f), fn)['r']
    old = load(os.path.join(OLD, f), fn)['r'] if os.path.exists(os.path.join(OLD, f)) else []
    for r in new:
        if not (isinstance(r[3], str) and r[3].strip() and r[2] in KINDS and (r[0] is None or (29.8 < r[0] < 30.6 and 31.2 < r[1] < 32.2))):
            bad.append(f + ': bad row ' + json.dumps(r, ensure_ascii=False)[:120]); break
    if old and not (lo * len(old) <= len(new) <= hi * len(old)):
        bad.append(f'{f}: {len(old)} -> {len(new)} rows, outside {lo}x..{hi}x')
    print(f, len(old), '->', len(new))
# streets.js: [name, en, rank, city, lat, lng] per street, label points, squares
if os.path.exists(os.path.join(NEW, 'streets.js')):
    new = load(os.path.join(NEW, 'streets.js'), 'cadStreets'); old = load(os.path.join(OLD, 'streets.js'), 'cadStreets') if os.path.exists(os.path.join(OLD, 'streets.js')) else None
    if not all(isinstance(n[0], str) and n[0].strip() and n[2] in (1, 2, 3, 4) and 29.8 < n[4] < 30.6 and 31.2 < n[5] < 32.2 for n in new['n']): bad.append('streets.js: bad street')
    if not all(0 <= p[3] < len(new['n']) for p in new['p']): bad.append('streets.js: bad label point')
    if old and not (0.7 * len(old['n']) <= len(new['n']) <= 1.6 * len(old['n'])): bad.append(f"streets.js: {len(old['n'])} -> {len(new['n'])} streets")
    print('streets.js', len(old['n']) if old else 0, '->', len(new['n']))
if bad:
    print('\n'.join(bad)); sys.exit(1)
