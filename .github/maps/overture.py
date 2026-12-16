# Shops, restaurants, cafés, clinics... from Overture Maps (places theme) -> public/maps/city/ovt.js
#
# Overture's places come mostly from the places' own Facebook pages (Meta), plus Microsoft, Foursquare and others,
# refreshed every month, so they are much newer than OpenStreetMap in our cities. Licence: CDLA-Permissive-2.0
# (a few rows Apache-2.0 / CC0). The app credits "Overture Maps" on the map and in every popup.
#
#   pip install pyarrow fsspec aiohttp
#   python3 tools/maps/overture.py fetch 2026-11-18.0 /home/claude/ovt-raw/places.json    # ~10 min, reads only our area ("latest" = newest release)
#   python3 tools/maps/overture.py build /home/claude/ovt-raw/places.json public/maps/city/ovt.js
#
# The raw file stays OUT of the repo (it has addresses of homes and small offices); only the rows below are published.
# Releases: https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/
# After a new file raise OVT_V in app-source/index.html.
#
# What is kept (a Facebook page pin can be anywhere, so be strict):
#  - inside the four cities, confidence >= MIN_CONF, not marked closed
#  - a kind people give directions by (KIND below): no factories, offices, contractors, real estate, ATMs
#  - coordinates with real precision (not 30.3, 31.75) and not three or more places piled on one point (except malls)
#  - the address does not name another city, and its «مجاورة N» fits the neighbourhood on the city drawing
#  - not already on the map from OpenStreetMap or names.js (same kind within 60 m, or a similar name within 300 m)
import sys, json, re, math, datetime

BASE = 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
W, S, E, N = 31.58, 30.10, 31.84, 30.41
BOXES = [(30.2029, 31.6440, 30.4033, 31.8352), (30.338, 31.672, 30.398, 31.745), (30.1075, 31.5887, 30.1861, 31.6696), (30.1048, 31.6823, 30.1761, 31.7892)]
CITY = ['العاشر', 'العاشر', 'الشروق', 'بدر']          # the city of each box
MIN_CONF = 0.6


def latest_release():
    import urllib.request
    s = urllib.request.urlopen(BASE + '?list-type=2&prefix=release/&delimiter=/').read().decode()
    return sorted(re.findall(r'<Prefix>release/([^<]+)/</Prefix>', s))[-1]


def fetch(release, out):
    import urllib.request, fsspec, pyarrow.parquet as pq
    if release == 'latest': release = latest_release()
    s = urllib.request.urlopen(BASE + '?list-type=2&prefix=release/' + release + '/theme=places/').read().decode()
    keys = re.findall(r'<Key>([^<]+\.parquet)</Key>', s)
    fs = fsspec.filesystem('https', block_size=2 ** 22)
    rows = []
    for k in keys:
        f = pq.ParquetFile(fs.open(BASE + k)); md = f.metadata
        ix = {md.schema.column(i).path: i for i in range(md.num_columns)}
        rgs = []
        for r in range(md.num_row_groups):
            g = md.row_group(r); st = lambda c: g.column(ix[c]).statistics
            if st('bbox.xmin').min <= E and st('bbox.xmax').max >= W and st('bbox.ymin').min <= N and st('bbox.ymax').max >= S: rgs.append(r)
        if not rgs: continue
        cols = ['id', 'names', 'confidence', 'operating_status', 'basic_category', 'taxonomy', 'addresses', 'sources', 'bbox']
        for r in f.read_row_groups(rgs, columns=cols).to_pylist():
            b = r['bbox']
            if W <= b['xmin'] <= E and S <= b['ymin'] <= N:
                rows.append({'id': r['id'], 'name': (r['names'] or {}).get('primary'), 'conf': r['confidence'], 'status': r['operating_status'],
                             'cat': r['basic_category'], 'tax': (r['taxonomy'] or {}).get('primary'),
                             'addr': ((r['addresses'] or [{}])[0] or {}).get('freeform'), 'lat': b['ymin'], 'lng': b['xmin'],
                             'src': sorted({s['dataset'] for s in r['sources'] or []}), 'lic': sorted({s['license'] for s in r['sources'] or [] if s.get('license')})})
        print(k[-40:], len(rows), flush=True)
    json.dump({'release': release, 'places': rows}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)


# Overture category -> our kind (None: not a landmark people use)
KIND = {
    'restaurant': 'food', 'cafe': 'food', 'coffee_shop': 'food', 'fast_food_restaurant': 'food', 'casual_eatery': 'food',
    'smoothie_juice_bar': 'food', 'lounge': 'food', 'food_and_drink': 'food',
    'shopping': 'market', 'shopping_mall': 'market', 'department_store': 'market', 'warehouse_club_store': 'market', 'convenience_store': 'market',
    'food_and_beverage_store': 'market', 'fashion_and_apparel_store': 'market', 'electronics_store': 'market', 'hardware_home_and_garden_store': 'market',
    'specialty_store': 'market', 'flowers_and_gifts_store': 'market', 'office_supply_store': 'market', 'books_music_and_video_store': 'market',
    'sporting_goods_store': 'market', 'personal_care_and_beauty_store': 'market', 'arts_crafts_and_hobby_store': 'market', 'vehicle_parts_store': 'market',
    'animal_and_pet_store': 'market', 'toys_and_games_store': 'market', 'library': 'market',          # «مكتبة» here is a stationery shop
    'personal_or_beauty_service': 'market', 'laundry_service': 'market',
    'pharmacy_and_drug_store': 'pharmacy',
    'hospital': 'health', 'dental_clinic': 'health', 'diagnostics_imaging_or_lab_service': 'health', 'health_care': 'health',
    'outpatient_care_facility': 'health', 'reproductive_perinatal_and_womens_care': 'health', 'specialized_health_care': 'health',
    'pediatric_clinic': 'health', 'physical_medicine_and_rehabilitation': 'health', 'primary_care_or_general_clinic': 'health',
    'vision_or_eye_care_clinic': 'health', 'medical_service': 'health',
    'place_of_learning': 'school', 'college_university': 'uni', 'education': 'school', 'elementary_school': 'school', 'middle_school': 'school',
    'high_school': 'school', 'specialty_school': 'school',
    'preschool': 'nursery',
    'muslim_place_of_worship': 'mosque', 'christian_place_of_worship': 'church',
    'bank_or_credit_union': 'bank', 'gas_station': 'fuel', 'fueling_station': 'fuel',
    'gym': 'club', 'stadium_arena': 'club', 'sport_or_fitness_facility': 'club', 'fitness_studio': 'club', 'swimming_pool': 'club', 'sports_and_recreation': 'club',
    'government_office': 'gov', 'police_station': 'gov', 'courthouse': 'gov', 'community_and_government': 'gov', 'post_office': 'gov',
    'hotel': 'other', 'movie_theater': 'other', 'amusement_park': 'other', 'event_venue': 'other', 'performing_arts_venue': 'other',
    'public_transit_facility_or_service': 'other', 'public_plaza': 'other',
}
TAX_KIND = {'day_care_preschool': 'nursery', 'veterinarian': 'other', 'bus_station': 'other'}
# names of other places in the address: the page's pin is not where the place is
ELSEWHERE = re.compile(r'الدقي|المهندسين|مدينة نصر|مصر الجديدة|التجمع|الرحاب|الشيخ زايد|اكتوبر|أكتوبر|المعادي|الزمالك|شبرا|الجيزة|الهرم|فيصل|'
                       r'المنصورة|الزقازيق|طنطا|بنها|العبور|مدينتي|الإسماعيلية الجديدة|'
                       r'nasr city|heliopolis|maadi|zamalek|dokki|mohandes|new cairo|sheikh zayed|october|alexandria|giza|mansoura|zagazig|tanta|obour|madinaty', re.I)
CITY_WORD = {'العاشر': re.compile(r'العاشر|10th|tenth|asher', re.I), 'الشروق': re.compile(r'الشروق|shoro|sheroo|shrou', re.I), 'بدر': re.compile(r'\bبدر\b|badr', re.I)}
AR = re.compile(r'[؀-ۿ]')
ORD = {'الاولي': 1, 'الأولى': 1, 'الاولى': 1, 'الثانية': 2, 'الثانيه': 2, 'التانية': 2, 'الثالثة': 3, 'الثالثه': 3, 'التالتة': 3, 'التالته': 3,
       'الرابعة': 4, 'الرابعه': 4, 'الخامسة': 5, 'الخامسه': 5, 'السادسة': 6, 'السادسه': 6, 'السابعة': 7, 'السابعه': 7, 'الثامنة': 8, 'الثامنه': 8,
       'التاسعة': 9, 'التاسعه': 9, 'العاشرة': 10, 'العاشره': 10}
DIG = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PLACE_ONLY = re.compile(r'^(?:ب?ال)?(?:فرع\s*)?(?:العاشر(?: من رمضان)?(?: الجديدة)?|مدينة العاشر(?: من رمضان)?|الشروق|مدينة الشروق|بدر|مدينة بدر|'
                        r'(?:in |at )?(?:10th|tenth)(?: of)? ?(?:ramadan|ramdan)(?: city)?|el ?asher|el ?shorouk|al ?shorouk|el ?sherouk|shorouk(?: city)?|badr(?: city)?|egypt|مصر)$', re.I)
# businesses that are not shops people walk into (Facebook calls many of them "store")
NOT_SHOP = re.compile(r'\b(?:co|company|corp|factory|industries|industrial|fabrication|steel|trading|engineering|marketing|solutions|import|export|contracting)\b|'
                      r'مصنع|شركة|للتجارة|للصناعات|للمقاولات|للاستيراد|للتصدير|للتسويق', re.I)
# a page renamed to say it closed
CLOSED_NAME = re.compile(r'^\W*(مغلق|مقفول|اغلق|أغلق|تم الاغلاق|تم الإغلاق|closed|permanently closed)\W*$', re.I)
# places in our cities that closed long ago but still have a page (told to us by offices in the 10th)
GONE_NAME = re.compile(r"^\s*(مؤمن|mo'?men)\b", re.I)
# what an office in the 10th told us (Dec 2026): these places are here (taken even below MIN_CONF), that one is there
CONFIRMED = {'مأمورية الشهر العقارى': ('مأمورية الشهر العقاري', 'Real Estate Registry Office', 'gov'), 'صيدناوي': ('صيدناوي', 'Sednaoui', 'market')}
MOVE = {'National Bank of Kuwait': (30.28893, 31.73878, 'بنك الكويت الوطني')}   # under the registry, behind Sednaoui; not in neighbourhood 40
# universities / higher institutes and Azhar institutes have their own kinds (asked by brokers: «جامعة أو معهد عالي»، «معهد أزهري»)
def edu_kind(k, nm, en):
    t = (nm or '') + ' ' + (en or '')
    if k in ('school', 'other', 'nursery', 'uni') and re.search(r'أزهر|ازهر|azhar', t, re.I): return 'azhar'
    if k in ('school', 'uni') and re.search(r'طباع|تصوير|print', t, re.I): return 'market'
    if k == 'school' and re.match(r'\s*(ال)?[أا]كاديمي[ةه]', nm or ''): return 'uni'
    if k in ('school', 'other') and not re.match(r'\s*(مسجد|جامع\b)', nm or '') and re.search(r'جامع[ةه]|معهد عال|المعهد العالي|معاهد|university|college|higher institute', t, re.I): return 'uni'
    return k
GENERIC = {'مول', 'كافيه', 'كافية', 'صيدلية', 'صيدليه', 'مطعم', 'ماركت', 'سوبر ماركت', 'مكتبة', 'cafe', 'restaurant', 'pharmacy', 'mall', 'market', 'gym'}


def dist(a, b, c, e):
    return math.hypot((a - c) * 111320, (b - e) * 111320 * math.cos(math.radians(a)))


def clean_name(n):
    n = re.sub(r'[^\w\s؀-ۿ&\'().,/+\-–|]', ' ', n or '')          # emojis and decorations out
    n = re.sub(r'_+', ' ', n)
    parts = [p.strip(' .,-') for p in re.split(r'\s[-–|]\s|\s[-–|]|[-–|]\s|\|', n)]
    parts = [p for p in parts if p and not PLACE_ONLY.match(p.strip())]
    if not parts: return None, None
    ar = next((p for p in parts if AR.search(p)), None)
    en = next((p for p in parts if not AR.search(p) and re.search(r'[A-Za-z]', p)), None)
    main = ar or en
    if ar and re.search(r'[A-Za-z]', ar):          # «دراى كلين الفجر Alfajr Dry Clean»: Arabic words are the name, Latin ones the English
        aw = [w for w in ar.split() if AR.search(w) and not re.search(r'[A-Za-z]', w)]
        lw = [w for w in ar.split() if re.search(r'[A-Za-z]', w) and not AR.search(w)]
        if len(aw) + len(lw) < len(ar.split()): return None, None          # a word mixing both scripts
        main = ' '.join(aw)
        if not en and len(lw) >= 1: en = ' '.join(lw)
    for w in (r'\s+(?:ب?ال)?(?:فرع\s*)?العاشر من رمضان$', r'\s+بالعاشر$', r'\s+(?:in |at |-\s*)?10th of ramadan(?: city)?$', r'\s+el ?asher$'):
        main = re.sub(w, '', main, flags=re.I).strip()
        if en: en = re.sub(w, '', en, flags=re.I).strip()
    main = re.sub(r'\s+', ' ', main).strip(' .,،/-')
    if len(main) > 48: main = main[:48].rsplit(' ', 1)[0]
    if en: en = re.sub(r'\s+', ' ', en).strip(' .,،/-')[:48] or None
    if not main or NOT_SHOP.search(main + ' ' + (en or '')) or main.lower() in GENERIC or len(re.sub(r'[\W\d_]', '', main)) < 2 or re.search(r'\d{7,}|https?:|www\.', main): return None, None
    return main, (en if en and en != main else None)


def build(raw, out):
    sys.argv = ['known', '/tmp/none']
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    ns = {'__file__': here + '/known.py'}
    exec(open(here + '/known.py', encoding='utf-8').read().split('# ---- Wikimapia places')[0], ns)   # drawing labels, neighbourhood centres, words()
    cent, load_js, words = ns['cent'], ns['load_js'], ns['words']
    data = json.load(open(raw, encoding='utf-8'))
    maps = ns['MAPS']
    osm = load_js(maps + '/osm.js', 'cadOsm')['r']
    nm = load_js(maps + '/names.js', 'cadNames')
    have = [(r[0], r[1], r[2], r[3]) for r in osm] + [(r[0], r[1], r[2], r[3]) for r in nm['r'] if r[0] is not None and r[8] != 'رسم المدينة']
    why = {}
    def no(reason): why[reason] = why.get(reason, 0) + 1
    cand = []
    for p in data['places']:
        la, ln = p['lat'], p['lng']
        box = next((i for i, (a, b, c, e) in enumerate(BOXES) if a <= la <= c and b <= ln <= e), None)
        if box is None: no('outside'); continue
        conf_ok = p['name'] in CONFIRMED and box == 0
        if (p['conf'] or 0) < MIN_CONF and not conf_ok: no('low confidence'); continue
        if CLOSED_NAME.match(p['name'] or '') or GONE_NAME.search(p['name'] or ''): no('closed'); continue
        if conf_ok:
            nm_, en_, k_ = CONFIRMED[p['name']]
            cand.append({'lat': round(la, 6), 'lng': round(ln, 6), 'kind': k_, 'name': nm_, 'en': en_, 'conf': 1.0, 'cat': 'confirmed'}); continue
        if p['name'] in MOVE:
            mla, mln, mar = MOVE[p['name']]
            cand.append({'lat': mla, 'lng': mln, 'kind': KIND.get(p['cat'], 'other'), 'name': mar, 'en': p['name'], 'conf': 1.0, 'cat': 'moved'}); continue
        if p['status'] and p['status'] != 'open': no('closed'); continue
        kind = TAX_KIND.get(p['tax']) or KIND.get(p['cat'])
        if not kind: no('not a landmark kind'); continue
        kind = edu_kind(kind, p['name'], '')
        if round(la, 4) == la or round(ln, 4) == ln: no('rough spot'); continue
        addr = (p['addr'] or '').translate(DIG)
        if ELSEWHERE.search(addr) or ELSEWHERE.search(p['name'] or ''): no('address elsewhere'); continue
        city = CITY[box]
        if addr and not CITY_WORD[city].search(addr) and any(CITY_WORD[c].search(addr) for c in CITY_WORD if c != city): no('address in another of our cities'); continue
        m = re.search(r'(?:مجاور[ةه]|المجاور[ةه])\s*(?:رقم\s*)?(\d{1,2}|' + '|'.join(ORD) + r')(?!\d)', addr)
        if m and box == 0 and la <= 30.342:
            n = int(m.group(1)) if m.group(1).isdigit() else ORD[m.group(1)]
            if n in cent and dist(la, ln, *cent[n]) > 900: no('neighbourhood in the address does not fit'); continue
        name, en = clean_name(p['name'])
        if not name: no('no usable name'); continue
        cand.append({'lat': round(la, 6), 'lng': round(ln, 6), 'kind': kind, 'name': name, 'en': en, 'conf': p['conf'], 'cat': p['cat']})
    # three or more pages pinned on one point: a geocoded address, not the place (malls stay)
    keep = []
    for c in cand:
        pile = sum(1 for x in cand if dist(c['lat'], c['lng'], x['lat'], x['lng']) < 3)
        if pile >= 3 and c['cat'] not in ('shopping_mall', 'confirmed', 'moved'): no('piled on one point'); continue
        keep.append(c)
    keep.sort(key=lambda c: -c['conf'])
    rows = []
    def similar(a, b):
        x, y = words(a), words(b)
        return bool(x and y) and len(x & y) / min(len(x), len(y)) >= 0.5
    for c in keep:
        la, ln = c['lat'], c['lng']
        if any(h[2] == c['kind'] and dist(la, ln, h[0], h[1]) < 60 or dist(la, ln, h[0], h[1]) < 300 and similar(h[3], c['name']) for h in have):
            no('already on the map'); continue
        if any(dist(la, ln, r[0], r[1]) < 300 and similar(r[3], c['name']) for r in rows): no('same place twice'); continue
        rows.append([la, ln, c['kind'], c['name'], c['en'] or 0])
    rows.sort(key=lambda r: (r[2], r[3]))
    rel = data.get('release', '')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('/* Overture Maps Foundation, places ' + rel + ' (overturemaps.org). Data licence CDLA-Permissive-2.0 '
                '(cdla.dev/permissive-2-0); some rows Apache-2.0 or CC0. Sources: Meta, Microsoft, Foursquare and others. */\n')
        f.write('cadOvt(' + json.dumps({'v': rel, 'b': datetime.date.today().isoformat(), 'r': rows}, ensure_ascii=False, separators=(',', ':')) + ');\n')
    from collections import Counter
    print(len(rows), 'places', dict(Counter(r[2] for r in rows)))
    print('left out:', why)


if __name__ == '__main__':
    if sys.argv[1] == 'fetch': fetch(sys.argv[2], sys.argv[3])
    else: build(sys.argv[2], sys.argv[3])
