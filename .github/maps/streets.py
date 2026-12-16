# Street, road and square names for the city map -> public/maps/city/streets.js
#
# From OpenStreetMap (streets-query.txt via Overpass, same as osm.py):
#   curl --data-urlencode "data@tools/maps/streets-query.txt" https://maps.vk.com/osm/tools/overpass/api/interpreter -o roads.json
#   python3 tools/maps/streets.py roads.json public/maps/city/streets.js
#
# Ways with the same name that touch are one street; each street gets label points every so often along it, with the
# direction of the road there, and a rank that decides from which zoom it shows (main roads first):
#   1 motorway/trunk (from zoom 12), 2 primary/secondary (13), 3 tertiary (15), 4 other streets (16)
# Squares and roundabouts with a name (ميدان، صينية) are points (from zoom 15).
# Output: cadStreets({v, n: [[name, en, rank, city, lat, lng]], p: [[lat, lng, angle, n index]], s: [[lat, lng, name, en, city]]})
# The data is © OpenStreetMap contributors (ODbL). After a new file nothing needs a version bump (sw.js refreshes it).
import sys, json, re, math, datetime
from collections import defaultdict

SRC, OUT = sys.argv[1], sys.argv[2]
CITIES = [('حدائق العاشر', (30.338, 31.672, 30.398, 31.745)), ('العاشر', (30.2029, 31.6440, 30.4033, 31.8352)),
          ('الشروق', (30.1075, 31.5887, 30.1861, 31.6696)), ('بدر', (30.1048, 31.6823, 30.1761, 31.7892))]
PAD = 0.004
RANK = {'motorway': 1, 'trunk': 1, 'motorway_link': 4, 'trunk_link': 4, 'primary': 2, 'secondary': 2, 'primary_link': 4, 'secondary_link': 4,
        'tertiary': 3, 'tertiary_link': 4}
SPACING = {1: 1400, 2: 900, 3: 600, 4: 400}       # metres between label points of one street
SQUARE = re.compile(r'^(ميدان|صينية|صنية|دوران)\s|\bsquare\b', re.I)
NOT_SQUARE = re.compile(r'بنزين|محطة|^طريق|^شارع|مجاورة|المجاورة')
FIX = {'صنية': 'صينية', 'الاسماعيليه': 'الإسماعيلية', 'الاسماعيلية': 'الإسماعيلية', 'الحريه': 'الحرية', 'الجامعه': 'الجامعة', 'الفرنسيه': 'الفرنسية',
       'النهضه': 'النهضة', 'احمد': 'أحمد', 'ابو': 'أبو', 'ابوبكر': 'أبو بكر', 'ابى': 'أبي', 'ابي': 'أبي', 'على': 'علي', 'الصحراوى': 'الصحراوي',
       'الجانبى': 'الجانبي', 'عرابى': 'عرابي', 'الشاذلى': 'الشاذلي', 'الامام': 'الإمام', 'حنيفه': 'حنيفة', 'رقيه': 'رقية', 'الصغيره': 'الصغيرة',
       'العروبه': 'العروبة', 'الخليفه': 'الخليفة', 'المنورة': 'المنورة', 'المدينه': 'المدينة', 'سكينه': 'سكينة', 'اسكندريه': 'إسكندرية',
       'عبيده': 'عبيدة', 'نفرتيتى': 'نفرتيتي', 'السباعى': 'السباعي', 'الرافعى': 'الرافعي', 'البدوى': 'البدوي', 'سرى': 'سري', 'الشافعى': 'الشافعي',
       'غزاله': 'غزالة', 'الواحه': 'الواحة', 'الوادى': 'الوادي', 'بدوى': 'بدوي', 'محى': 'محيي', 'المدرسه': 'المدرسة', 'الاكاديميه': 'الأكاديمية',
       'الاشجار': 'الأشجار', 'الامراء': 'الأمراء', 'الاهرام': 'الأهرام', 'الاندلس': 'الأندلس', 'الاسمري': 'الأشعري', 'حمزه': 'حمزة', 'راضى': 'راضي',
       'مدينه': 'مدينة', 'اسماعيل': 'إسماعيل', 'ابراهيم': 'إبراهيم', 'امون': 'آمون', 'أبن': 'ابن'}

def city_of(la, ln):
    return next((n for n, (a, b, c, d) in CITIES if a - PAD <= la <= c + PAD and b - PAD <= ln <= d + PAD), None)

def clean(n):
    n = (n or '').strip()
    n = re.sub(r'\s*,\s*', ' - ', n)                       # «طريق بلبيس, العاشر من رمضان» -> «طريق بلبيس - العاشر من رمضان»
    n = ' '.join(FIX.get(w, w) for w in n.split())
    return re.sub(r'\s+', ' ', n)

def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])))

def main():
    els = json.load(open(SRC, encoding='utf-8'))['elements']
    ways = defaultdict(list)      # name -> [(rank, en, [pts])]
    squares = []
    for e in els:
        t = e.get('tags', {}); raw = t.get('name:ar') or t.get('name') or ''
        if not raw: continue
        name, en = clean(raw), re.sub(r'\s*,\s*', ' - ', (t.get('name:en') or '').strip()) or 0
        geo = [(p['lat'], p['lon']) for p in (e.get('geometry') or []) if p]
        if not geo and 'lat' in e: geo = [(e['lat'], e['lon'])]
        if not geo: continue
        is_sq = (t.get('place') == 'square' or t.get('junction') == 'roundabout' or SQUARE.search(name)) and not NOT_SQUARE.search(name)
        if is_sq:
            if t.get('junction') == 'roundabout' and not SQUARE.search(name) and not re.search('[؀-ۿ]', name): continue
            la = sum(p[0] for p in geo) / len(geo); ln = sum(p[1] for p in geo) / len(geo)
            c = city_of(la, ln)
            if c: squares.append([round(la, 6), round(ln, 6), name, en, c])
            continue
        if t.get('junction') == 'roundabout' or 'highway' not in t: continue
        hw = t['highway']
        if hw in ('footway', 'path', 'cycleway', 'steps', 'pedestrian', 'track', 'bridleway', 'corridor', 'platform', 'proposed'): continue
        if hw == 'construction': hw = t.get('construction', 'residential')
        # keep the parts inside our cities
        run, runs = [], []
        for p in geo:
            if city_of(*p): run.append(p)
            elif run: runs.append(run); run = []
        if run: runs.append(run)
        for r in runs:
            if len(r) >= 2: ways[name].append((RANK.get(hw, 4), en, r))
    # squares: one per name and spot (a node, its roundabout, an English duplicate)
    sq = []
    for s in sorted(squares, key=lambda s: (not re.search('[؀-ۿ]', s[2]), s[2])):
        if any(dist(s, x) < 250 for x in sq): continue
        sq.append(s)
    # streets: join ways of one name that touch (ends within 60 m) into components
    names, points = [], []
    for name, parts in ways.items():
        comp = []
        for p in parts:
            hit = [c for c in comp if any(dist(a, b) < 60 for a in (p[2][0], p[2][-1]) for q in c for b in (q[2][0], q[2][-1]))]
            for c in hit: comp.remove(c)
            comp.append(sum(hit, []) + [p])
        for c in comp:
            length = sum(dist(r[2][i], r[2][i + 1]) for r in c for i in range(len(r[2]) - 1))
            if length < 120: continue
            rank = min(r[0] for r in c); en = next((r[1] for r in c if r[1]), 0)
            longest = max(c, key=lambda r: len(r[2]))[2]
            mid = longest[len(longest) // 2]
            ni = len(names); names.append([name, en, rank, city_of(*mid), round(mid[0], 6), round(mid[1], 6)])
            gap = SPACING[rank]
            for r in c:                       # label points along each part, the first half a gap in
                pts = r[2]; walked, nxt = 0.0, gap / 2
                for i in range(len(pts) - 1):
                    a, b = pts[i], pts[i + 1]; d = dist(a, b)
                    while d > 0 and walked + d >= nxt:
                        f = (nxt - walked) / d
                        la, ln = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                        dx = (b[1] - a[1]) * math.cos(math.radians(a[0])); dy = b[0] - a[0]
                        ang = -math.degrees(math.atan2(dy, dx))          # screen angle (y grows down)
                        if ang > 90: ang -= 180
                        if ang <= -90: ang += 180
                        points.append([round(la, 6), round(ln, 6), round(ang), ni]); nxt += gap
                    walked += d
            if not any(p[3] == ni for p in points[-50:]):          # a short street still gets its middle
                a, b = longest[max(0, len(longest) // 2 - 1)], longest[min(len(longest) - 1, len(longest) // 2)]
                dx = (b[1] - a[1]) * math.cos(math.radians(a[0])); dy = b[0] - a[0]
                ang = -math.degrees(math.atan2(dy, dx)) if (dx or dy) else 0
                if ang > 90: ang -= 180
                if ang <= -90: ang += 180
                points.append([round(mid[0], 6), round(mid[1], 6), round(ang), ni])
    out = {'v': datetime.date.today().isoformat(), 'n': names, 'p': points, 's': sq}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('/* Street and square names © OpenStreetMap contributors, ODbL 1.0 (openstreetmap.org/copyright) */\n')
        f.write('cadStreets(' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ');\n')
    from collections import Counter
    print(len(names), 'streets', dict(Counter(n[2] for n in names)), dict(Counter(n[3] for n in names)), len(points), 'label points', len(sq), 'squares')

main()
