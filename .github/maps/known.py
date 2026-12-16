# Well-known schools, mosques and churches -> public/maps/city/names.js (shown to every user as «من غفيركو»)
#
#   python3 tools/maps/known.py public/maps/city/names.js
#
# Two sources:
#  1. Public directories (KNOWN below). A directory usually says only the neighbourhood ("مجاورة 46").
#     - The name goes on the parcel when the city drawing (maps/city/idx.js) has exactly one school parcel there
#       and the directory names a regular public school (pin=True).
#     - Otherwise Wikimapia (tools/maps/wikimapia-10th.json, from wikimapia.py) is asked for the same name near
#       that neighbourhood; its outline shows which parcel it is.
#     - If neither finds it, the name stays "known in this neighbourhood" ("a" rows): search finds it, the map shows
#       the neighbourhood with rings on the parcels it could be, and an office can tap the right one
#       («أنا عارف مكانها») and send the names file back (tools/maps/names.py), which pins it.
#  2. Every other named school, mosque, church and nursery in Wikimapia, unless OpenStreetMap (osm.js) or a
#     directory already has it.
# A pin sits on the drawing's own label for that parcel (مدرسة/مسجد...) when the Wikimapia outline holds one.
#  3. Every neighbourhood gets landmarks: the drawing's own facility parcels (مسجد، مدرسة، حضانة، السوق التجاري، مخبز…)
#     that no name above (or OpenStreetMap) covers, called by what and where they are: «مسجد المجاورة ٢٨».
#     Source "رسم المدينة"; the app says the name describes the parcel and asks whoever knows its real name to correct it.
# Wikimapia shops, pharmacies, banks and fuel stations are not used: Wikimapia gives no dates and these change.
# Names that offices sent (names.py rows without a "دليل:"/"Wikimapia"/"رسم المدينة" source) are kept as they are.
# Raise NAMES_V in app-source/index.html after running.
import sys, json, re, math, datetime

OUT = sys.argv[1]
import os
MAPS = os.environ.get('MAPS_DIR', 'public/maps/city')          # the demo repo's monthly update sets maps/city
IDX = MAPS + '/idx.js'
OSMF = MAPS + '/osm.js'
# universities / higher institutes and Azhar institutes have their own kinds (asked by brokers: «جامعة أو معهد عالي»، «معهد أزهري»)
def edu_kind(k, nm, en):
    t = (nm or '') + ' ' + (en or '')
    if k in ('school', 'other', 'nursery', 'uni') and re.search(r'أزهر|ازهر|azhar', t, re.I): return 'azhar'
    if k in ('school', 'uni') and re.search(r'طباع|تصوير|print', t, re.I): return 'market'
    if k == 'school' and re.match(r'\s*(ال)?[أا]كاديمي[ةه]', nm or ''): return 'uni'
    if k in ('school', 'other') and not re.match(r'\s*(مسجد|جامع\b)', nm or '') and re.search(r'جامع[ةه]|معهد عال|المعهد العالي|معاهد|university|college|higher institute', t, re.I): return 'uni'
    return k
WMF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wikimapia-10th.json')

# name, english, kind, neighbourhood, source, pin
#   pin True: the only school parcel of the right kind in that neighbourhood on the drawing
#   pin (lat, lng): a spot the source gives (or "the neighbourhood centre"); the name goes on the drawing's parcel of
#   that kind within 60 m of it
#   pin False: Wikimapia is asked; if it doesn't know, the name stays "known in this neighbourhood"
KNOWN = [
    ('مدرسة خالد بن الوليد', 'Khalid Ibn Al-Walid School', 'school', 10, 'egyedu و140online', True),
    ('مدرسة الأمل الابتدائية', 'Al-Amal Primary School', 'school', 31, '3enwany', True),
    ('مدرسة أبو بكر الصديق', 'Abu Bakr El-Seddik School', 'school', 32, 'صفحة المدرسة وIECF', True),
    ('مدرسة الزهور الابتدائية', 'El-Zohour Primary School', 'school', 46, 'صفحة المدرسة و140online', False),
    ('مدرسة عمر بن الخطاب للتعليم الأساسي', 'Omar Ibn El-Khattab School', 'school', 48, 'صفحة المدرسة و140online', False),
    ('مدرسة حياة أبو غالي', 'Hayat Abu Ghali School', 'school', 38, 'egyedu', False),
    ('مدرسة العاشر الإعدادية', 'El-Asher Preparatory School', 'school', 1, '140online', False),
    ('مدرسة السادات بنات', 'El-Sadat Girls School', 'school', 5, '140online', False),
    ('مدرسة العاشر الثانوية', 'El-Asher Secondary School', 'school', 5, '140online', False),
    ('مدارس السلام الإعدادية', 'El-Salam Preparatory School', 'school', 13, '140online', False),
    ('مدرسة اللغات التجريبية', 'Experimental Language School', 'school', 6, 'egyedu', False),
    ('مدرسة العلا الخاصة', 'El-Ola Private School', 'school', 6, 'infoeg', False),
    ('مدارس الخطيب', 'El-Khatib Schools', 'school', 8, 'egyedu', False),
    ('مدارس الصديق المتكاملة للغات', 'El-Seddik Integrated Language Schools', 'school', 9, 'egyedu وinfoeg', False),
    ('أكاديمية الألسن للغات', 'El-Alsun Academy', 'school', 31, 'infoeg', False),
    ('مدارس جرين هايتس', 'Green Heights Egypt Schools', 'school', 56, 'infoeg وyellowpages: مركز المجاورة', (30.309331, 31.753018)),
    ('مدارس بي بي إس للغات (PPS)', 'PPS Pioneer Private Schools', 'school', 47, 'egymoe', False),
    ('مسجد قباء', 'Quba Mosque', 'mosque', 7, 'infoeg', False),
    ('مسجد العشيرة المحمدية', 'El-Ashira El-Mohammadia Mosque', 'mosque', 3, 'yellowpages', (30.286355, 31.737769)),
    ('مسجد الخلفاء الراشدين', 'El-Kholafaa El-Rashideen Mosque', 'mosque', 79, 'دليل عام', False),
]
# known around a spot, exact parcel not known yet (search finds them; an office taps «أنا عارف مكانها» to pin them)
#   name, english, kind, (lat, lng) of the area, where in words, source
AREA_ONLY = [
    ('محطة شيل أوت', 'Chillout station', 'fuel', (30.3040, 31.7445), 'جنب داون تاون مول، قريب من السنترال والمطافي (منطقة البنوك)',
     'خبر جهاز مدينة العاشر (2025)، وعناوين محلات جنبها على Overture Maps، ومكتب من العاشر قال إنها شغالة'),
    ('بلبن', 'B.Laban', 'food', (30.3022, 31.7421), 'في مول المنال جنب المطافي', 'عناوين محلات جنبه على Overture Maps، ومكتب من العاشر (ديسمبر 2026)'),
    ('وهمي', 'Wahmy', 'food', (30.3035, 31.7440), 'قصاد محطة شيل أوت', 'مكتب من العاشر (ديسمبر 2026)'),
    ('مول المنال', 'Al Manal Mall', 'market', (30.3023, 31.7422), 'جنب المطافي (الأردنية)', 'عناوين محلات فيه على Overture Maps، ومكتب من العاشر'),
]
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
KIND_RX = {'school': 'مدرس|تعليم|ابتدا|اعداد|ثانو', 'mosque': 'مسجد|جامع', 'church': 'كنيس', 'nursery': 'حضان'}
GENERIC = {'مدرسه', 'مدارس', 'معهد', 'مسجد', 'جامع', 'كنيسه', 'حضانه', 'اكاديميه', 'ابتدائيه', 'اعداديه', 'اعدادي', 'ثانويه',
           'تعليم', 'للتعليم', 'اساسي', 'رسميه', 'خاصه', 'دوليه', 'لغات', 'بنات', 'بنين', 'مشتركه', 'عاشر', 'رمضان', 'من',
           'بن', 'ابن', 'مجاوره', 'مجوره', 'school', 'schools', 'mosque', 'صيدليه', 'مستشفي', 'عياده', 'بنك', 'نادي', 'سوق',
           'مول', 'ماركت', 'سوبر', 'هايبر', 'محطه', 'وقود', 'بنزين', 'قسم', 'شرطه', 'بريد', 'مكتب', 'حديقه'}

def norm(t):
    t = t.lower(); t = re.sub(r'[إأآا]', 'ا', t); t = t.replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'\s+', ' ', t).strip()

def tok(w):
    for p, r in (('وال', ''), ('بال', ''), ('لل', 'ل'), ('ال', '')):
        if w.startswith(p) and len(w) - len(p) >= 2: return r + w[len(p):]
    return w

def words(n):
    return {t for t in (tok(w) for w in re.split(r'[\s\-–/،,:.()]+', norm(n)) if w) if t not in GENERIC and (len(t) > 1 or t.isdigit())}

def dist(a, b, c, e):
    return math.hypot((a - c) * 111320, (b - e) * 111320 * math.cos(math.radians(a)))

def inside(lat, lng, poly):
    ins, n = False, len(poly)
    for i in range(n):
        y1, x1 = poly[i]; y2, x2 = poly[(i + 1) % n]
        if (y1 > lat) != (y2 > lat) and lng < (x2 - x1) * (lat - y1) / (y2 - y1) + x1: ins = not ins
    return ins

def load_js(path, fn):
    s = open(path, encoding='utf-8').read()
    return json.loads(s.split(fn + '(', 1)[1].rsplit(')', 1)[0])

s = open(IDX, encoding='utf-8').read()
BOXES = [(30.2029, 31.6440, 30.4033, 31.8352), (30.1075, 31.5887, 30.1861, 31.6696), (30.1048, 31.6823, 30.1761, 31.7892)]
ALL = [r for r in json.loads(s[s.index('['):s.rindex(']') + 1]) if any(b[0] <= r[1] <= b[2] and b[1] <= r[2] <= b[3] for b in BOXES)]
R = [r for r in ALL if 30.2029 <= r[1] <= 30.335 and 31.644 <= r[2] <= 31.8352]   # main city, for the neighbourhood labels
nb = {}
for r in R:
    m = re.match(r'^(مجاوره|مجاورة|المجاورة|المجاوره)\s*(\d+)$', r[0].strip())
    if m: nb.setdefault(int(m.group(2)), []).append((r[1], r[2]))
cent = {k: (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v)) for k, v in nb.items()}
CAD = {'school': [r for r in ALL if re.search(KIND_RX['school'], norm(r[0])) and not re.search('حضان|حدود|عالي', norm(r[0]))],
       'mosque': [r for r in ALL if re.search(r'مسجد|جامع(?!ه|ي)', norm(r[0]))],
       'church': [r for r in ALL if re.search('كنيس', norm(r[0]))],
       'nursery': [r for r in ALL if re.search('حضان', norm(r[0]))],
       'uni': [r for r in ALL if re.search('جامعه|معهد|معاهد|اكاديمي|تعليم عالي', norm(r[0])) and not re.search('ازهر|حدود', norm(r[0]))],
       'azhar': [r for r in ALL if re.search('ازهر', norm(r[0]))],
       'health': [r for r in ALL if re.search('مستشف|صحي|طبي|عياد', norm(r[0]))],
       'club': [r for r in ALL if re.search('نادي|نادى|ملعب', norm(r[0]))],
       'market': [r for r in ALL if re.search('سوق|تجاري', norm(r[0]))],
       'fuel': [r for r in ALL if re.search('بنزين|وقود', norm(r[0]))],
       'gov': [r for r in ALL if re.search('شرطه|بريد|مطافي|حكوم|مجلس|جهاز', norm(r[0]))],
       'bank': [r for r in ALL if re.search('بنك', norm(r[0]))],
       'pharmacy': [r for r in ALL if re.search('صيدل', norm(r[0]))],
       'park': [r for r in ALL if re.search('حديق|منتزه', norm(r[0]))]}

def home(r):
    b = sorted((dist(r[1], r[2], *c), k) for k, c in cent.items())
    return b[0][1], b[0][0], b[1][0] / max(b[0][0], 1)

def level(t):
    t = norm(t)
    if 'ثانو' in t: return 'sec'
    if 'ابتدا' in t: return 'pri'
    if 'اعداد' in t: return 'prep'
    if 'اساس' in t: return 'basic'
    return None

def fits(want, have):
    if want == 'sec' or have == 'sec': return want == have
    if want in ('pri', 'prep') and have in ('pri', 'prep'): return want == have
    return True

def cands(kind, n, name):
    out = []
    for r in CAD[kind]:
        if r[1] > 30.335: continue
        k, d, ratio = home(r)
        if k != n or d > 700 or ratio < 1.05: continue
        if kind == 'school' and not fits(level(name), level(r[0])): continue
        if any(dist(r[1], r[2], c[0], c[1]) < 25 for c in out): continue
        out.append([round(r[1], 6), round(r[2], 6)])
    return out

# ---- Wikimapia places, the same place drawn twice kept once
OSM = load_js(OSMF, 'cadOsm')['r']
def in_osm(lat, lng, kind):
    return next((o for o in OSM if o[2] == kind and dist(o[0], o[1], lat, lng) < 60), None)

WM = json.load(open(WMF, encoding='utf-8'))['places']
def nb_ok(e):          # "مسجد المجاورة 48" only where the drawing's nearest neighbourhood label says 48
    if not e.get('nb'): return True
    b = sorted((dist(e['lat'], e['lng'], *c), k) for k, c in cent.items())
    return b[0][1] == e['nb'] and b[0][0] < 900
for e in WM: e['kind'] = edu_kind(e['kind'], e['name'], e.get('en') or '')
WM = [e for e in WM if nb_ok(e) or print('neighbourhood number does not fit the drawing:', e['name'], e['lat'], e['lng'])]
groups = []
for e in WM:
    g = next((g for g in groups if g['kind'] == e['kind'] and any(
        dist(e['lat'], e['lng'], x['lat'], x['lng']) < (400 if norm(x['name']) == norm(e['name']) else 25) for x in g['m'])), None)
    if g: g['m'].append(e)
    else: groups.append({'kind': e['kind'], 'name': e['name'], 'en': e['en'], 'm': [e]})
for g in groups:
    g['lat'] = sum(x['lat'] for x in g['m']) / len(g['m']); g['lng'] = sum(x['lng'] for x in g['m']) / len(g['m'])
    ins = [r for r in CAD.get(g['kind'], []) if any(x['poly'] and inside(r[1], r[2], x['poly']) for x in g['m'])]
    near = [r for r in CAD[g['kind']] if min(dist(r[1], r[2], x['lat'], x['lng']) for x in g['m']) < 35]
    pick = sorted(ins or near, key=lambda r: dist(r[1], r[2], g['lat'], g['lng']))
    if pick: g['lat'], g['lng'], g['on'] = pick[0][1], pick[0][2], pick[0][0]
    g['lat'], g['lng'] = round(g['lat'], 6), round(g['lng'], 6)
    g['ids'] = [x['id'] for x in g['m']]

def wm_match(name, kind, c):
    a = words(name); best = None
    if not a: return None
    for g in groups:
        if g['kind'] != kind or g.get('used'): continue
        d = dist(c[0], c[1], g['lat'], g['lng'])
        if d > 1200: continue
        sc = len(a & words(g['name'])) / len(a)
        if sc >= 0.5 and (not best or (sc, -d) > (best[0], -best[1])): best = (sc, d, g)
    return best and best[2]

CADSRC = 'رسم المدينة'
rows, area, hide = [], [], []
try:
    old = load_js(OUT, 'cadNames')
    hide = old.get('h', [])                 # places offices reported closed / not there (names.py)
    rows = [r for r in old.get('r', []) if not (len(r) > 8 and (str(r[8]).startswith('دليل:') or 'Wikimapia' in str(r[8]) or r[8] == CADSRC))]
except (FileNotFoundError, IndexError, ValueError):
    pass
pinned = {(r[2], norm(r[3])) for r in rows}
for name, en, kind, n, src, pin in KNOWN:
    if (kind, norm(name)) in pinned: continue
    where = 'مجاورة ' + str(n).translate(AR)
    priv = kind == 'school' and re.search('خاص|لغات|دولي|أكاديمي|جرين|الخطيب', name)
    cs = [] if priv else cands(kind, n, name)
    if pin is True:
        assert len(cs) == 1, (name, cs)
        o = in_osm(cs[0][0], cs[0][1], kind)
        if o: print('OpenStreetMap already names this spot:', name, '=', o[3]); continue
        rows.append([cs[0][0], cs[0][1], kind, name, en, 0, None, None, 'دليل: ' + src + ' (' + where + ')'])
        continue
    if pin:
        near = sorted((dist(pin[0], pin[1], r[1], r[2]), r) for r in CAD[kind])
        assert near and near[0][0] < 60, (name, near[:1])
        r = near[0][1]
        o = in_osm(r[1], r[2], kind)
        if o: print('OpenStreetMap already names this spot:', name, '=', o[3]); continue
        rows.append([round(r[1], 6), round(r[2], 6), kind, name, en, 0, None, None, 'دليل: ' + src + ' (' + where + ')'])
        continue
    c = cent[n]
    if cs: c = (sum(x[0] for x in cs) / len(cs), sum(x[1] for x in cs) / len(cs))
    g = wm_match(name, kind, c)
    if g:
        g['used'] = True
        o = in_osm(g['lat'], g['lng'], kind)
        if o: print('OpenStreetMap already names this spot:', name, '=', o[3]); continue
        if words(name) <= words(g['name']) and len(g['name']) > len(name): name = g['name']   # Wikimapia says more (e.g. الثانوية)
        rows.append([g['lat'], g['lng'], kind, name, en, 0, None, None, 'دليل: ' + src + ' (' + where + ')، والمكان من Wikimapia'])
        print('placed by Wikimapia:', name, '<-', g['name'], g['ids'], g.get('on', ''))
        continue
    area.append([round(c[0], 6), round(c[1], 6), kind, name, en, where, src, cs])

for name, en, kind, c, where, src in AREA_ONLY:
    if (kind, norm(name)) in pinned: continue
    area.append([c[0], c[1], kind, name, en, where, src, []])

def similar(a, b):
    x, y = words(a), words(b)
    return bool(x and y) and len(x & y) / min(len(x), len(y)) >= 0.5

added = 0
for g in groups:
    if g.get('used'): continue
    if g['kind'] in ('pharmacy', 'bank', 'fuel'): continue      # undated shop data: too likely closed or renamed
    dup = next((o for o in OSM if o[2] == g['kind'] and (dist(o[0], o[1], g['lat'], g['lng']) < 60 or
               (dist(o[0], o[1], g['lat'], g['lng']) < 300 and similar(o[3], g['name'])))), None)
    if dup: print('already in OpenStreetMap:', g['name'], '=', dup[3]); continue
    dup = next((r for r in rows if r[0] is not None and r[2] == g['kind'] and (dist(r[0], r[1], g['lat'], g['lng']) < 60 or
               (dist(r[0], r[1], g['lat'], g['lng']) < 300 and similar(r[3], g['name'])))), None)
    if dup: print('already named:', g['name'], '=', dup[3]); continue
    rows.append([g['lat'], g['lng'], g['kind'], g['name'], g['en'] or 0, 0, None, None, 'Wikimapia']); added += 1

# rings only on parcels that no other name took
for a in area:
    free = [c for c in a[7] if not any(r[0] is not None and r[2] == a[2] and dist(r[0], r[1], c[0], c[1]) < 30 for r in rows)]
    if free != a[7]:
        a[7] = free
        if free: a[0], a[1] = round(sum(c[0] for c in free) / len(free), 6), round(sum(c[1] for c in free) / len(free), 6)
# ---- 3. landmarks from the drawing for every neighbourhood
BASE = [  # label on the drawing (normalised), kind, name, english
    (r'^(ال)?مسجد$|^(ال)?جامع$|^(ال)?مصلي$', 'mosque', 'مسجد', 'Mosque'),
    (r'^(ال)?معهد (ال)?ازهري$', 'azhar', 'المعهد الأزهري', 'Azhar Institute'),
    (r'^(ال)?كنيسه$', 'church', 'كنيسة', 'Church'),
    (r'^(ال)?حضانه$|^مدرسه حضانه$', 'nursery', 'حضانة', 'Nursery'),
    (r'^(ال)?مدرسه ابتدائيه$', 'school', 'مدرسة ابتدائية', 'Primary School'),
    (r'^(ال)?مدرسه (ال)?ثانويه', 'school', 'مدرسة ثانوية', 'Secondary School'),
    (r'^مدرسه تعليم اساسي$', 'school', 'مدرسة تعليم أساسي', 'Basic Education School'),
    (r'^(ال)?مدرسه$|^مدارس$', 'school', 'مدرسة', 'School'),
    (r'^(ال)?سوق( ال)?( ?تجاري)?$|^مركز تجاري$|^هايبر ماركت$', 'market', 'السوق التجاري', 'Market'),
    (r'^(ال)?مخبز$', 'market', 'مخبز', 'Bakery'),
    (r'^(ال)?وحده (ال)?صحيه$|^مركز صحي$', 'health', 'الوحدة الصحية', 'Health Unit'),
    (r'^مركز طبي$', 'health', 'المركز الطبي', 'Medical Centre'),
    (r'^(ال)?مستشفي($| و)', 'health', 'مستشفى', 'Hospital'),
    (r'^(ال)?حديقه( ال)?( ?عامه)?$', 'park', 'الحديقة', 'Park'),
    (r'^مركز شباب$', 'club', 'مركز شباب', 'Youth Centre'),
    (r'^نادي اجتماعي$|^(ال)?نادي (ال)?رياضي$', 'club', 'النادي', 'Club'),
    (r'^شرطه$', 'gov', 'نقطة شرطة', 'Police Point'),
    (r'^(ال)?مطافئ$', 'gov', 'المطافي', 'Fire Station'),
    (r'^(ال)?سنترال$', 'gov', 'السنترال', 'Telephone Exchange'),
    (r'^(ال)?اسعاف$', 'gov', 'الإسعاف', 'Ambulance Point'),
    (r'^(ال)?بنزينه$|^بنزين$|^محطه بنزين$', 'fuel', 'بنزينة', 'Fuel Station'),
]
def where_of(la, ln):          # the main city only: its neighbourhoods carry «مجاورة N» labels on the drawing
    if la > 30.342: return None
    b = sorted((dist(la, ln, *c), k) for k, c in cent.items())
    if b[0][0] <= 700 and b[1][0] / max(b[0][0], 1) >= 1.05: return b[0][1]
    return None
built = [r for r in ALL if re.search(r'قائم', r[0])]          # «( قائمة )»: the drawing marks the building as standing
CAP = {'azhar': 1, 'mosque': 3, 'school': 2, 'nursery': 1, 'market': 2, 'health': 2, 'club': 1, 'gov': 1, 'fuel': 1, 'church': 1, 'park': 1}
named = [(o[0], o[1], o[2]) for o in OSM] + [(r[0], r[1], r[2]) for r in rows if r[0] is not None]
named_h = [(o[0], o[1], o[2], o[3], o[4]) for o in OSM if o[2] == 'health' and re.search('مستشف', o[3])] + \
          [(r[0], r[1], r[2], r[3], r[4]) for r in rows if r[0] is not None and r[2] == 'health' and re.search('مستشف', r[3])]
hospital_mosques = []
found = []
for lab in ALL:
    t = norm(lab[0]).strip()
    hit = next((b for b in BASE if re.search(b[0], t)), None)
    if not hit: continue
    _, kind, base, en = hit; la, ln = lab[1], lab[2]
    if any(dist(la, ln, x[0], x[1]) < (80 if x[2] == kind else 25) for x in named): continue
    # the mosque of a named hospital is that hospital's mosque («مسجد مستشفى شرف»), not «مسجد المجاورة ٧»
    hosp = sorted((dist(la, ln, x[0], x[1]), x) for x in named_h if dist(la, ln, x[0], x[1]) < 60)
    if kind == 'mosque' and hosp:
        hn, he = hosp[0][1][3], hosp[0][1][4]
        hospital_mosques.append([round(la, 6), round(ln, 6), 'mosque', 'مسجد ' + hn, ('Mosque of ' + he) if he else 0, 0, None, None, CADSRC]); continue
    if any(dist(la, ln, x[0], x[1]) < 45 for x in named): continue      # next to another named place: part of it
    n = where_of(la, ln)
    if n is None: continue
    up = any(dist(la, ln, b[1], b[2]) < 40 for b in built)
    found.append((n, kind, base, en, la, ln, up, dist(la, ln, *cent[n])))
cad, per = [], {}
for n, kind, base, en, la, ln, up, dc in sorted(found, key=lambda f: (f[0], not f[6], f[7])):
    key = (n, kind, base if kind == 'gov' else '')
    if per.get(key, 0) >= CAP[kind]: continue
    if any(c[2] == kind and dist(la, ln, c[0], c[1]) < 70 for c in cad): continue
    per[key] = per.get(key, 0) + 1
    cad.append([round(la, 6), round(ln, 6), kind, base + ' المجاورة ' + str(n).translate(AR), 'Neighbourhood ' + str(n) + ' ' + en, 0, None, None, CADSRC])
rows += cad + [m for i, m in enumerate(hospital_mosques) if not any(dist(m[0], m[1], x[0], x[1]) < 70 for x in hospital_mosques[:i])]
print(len(cad), 'landmarks from the drawing (' + CADSRC + ')')

for r in rows: r[2] = edu_kind(r[2], r[3], r[4] if isinstance(r[4], str) else '')
rows.sort(key=lambda r: (r[2], r[3]))
day = datetime.date.today().isoformat()
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('/* أسامي غفيركو للأماكن المعروفة. ' + day + '. فيها أسامي من Wikimapia (CC BY-SA) */\n')
    f.write('cadNames(' + json.dumps({'v': day, 'r': rows, 'a': area, 'h': hide}, ensure_ascii=False, separators=(',', ':')) + ');\n')
print(len(rows), 'pinned (' + str(added) + ' from Wikimapia only),', len(area), 'known by neighbourhood ->', OUT)
for a in area: print('  still by neighbourhood:', a[3], a[5], len(a[7]), 'parcels')
