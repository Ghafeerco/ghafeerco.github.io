# Named places from OpenStreetMap for the four cities -> public/maps/city/osm.js
#
# Two ways to get the data (both are OpenStreetMap):
#   a) Overpass (worked from our build server through maps.vk.com):
#      curl --data-urlencode "data@tools/maps/osm-query.txt" https://maps.vk.com/osm/tools/overpass/api/interpreter -o osm.json
#      (the query asks for "out center meta", so each place carries the date it was last edited)
#      python3 tools/maps/osm.py osm.json public/maps/city/osm.js
#   b) the Egypt file:  curl -L -o egypt.osm.pbf https://download.geofabrik.de/africa/egypt-latest.osm.pbf
#      pip install osmium && python3 tools/maps/osm.py egypt.osm.pbf public/maps/city/osm.js
#
# Each row: [lat, lng, kind, name, english name or 0, year of the last edit in OpenStreetMap].
# Shops, kiosks, cafés and restaurants come too (people give directions by them). A shop or restaurant that nobody
# touched in OpenStreetMap since before 2017 is left out: shops close and change names (see STALE below).
# The data is © OpenStreetMap contributors (ODbL):
# the app shows that credit on the map and in every popup. After a new file, raise OSM_V in app-source/index.html.
import sys, json, re, datetime

SRC, OUT = sys.argv[1], sys.argv[2]
# the four cities: the boxes of MAP_CITIES in the app
BOXES = [(30.2029, 31.6440, 30.4033, 31.8352), (30.338, 31.672, 30.398, 31.745), (30.1075, 31.5887, 30.1861, 31.6696), (30.1048, 31.6823, 30.1761, 31.7892)]
def inside(la, ln): return any(a <= la <= c and b <= ln <= d for a, b, c, d in BOXES)

def kind(t):
    a = t.get('amenity'); l = t.get('leisure'); s = t.get('shop'); h = t.get('healthcare')
    if a in ('college', 'university'): return 'uni'
    if a == 'school': return 'school'
    if a in ('kindergarten', 'childcare'): return 'nursery'
    if a == 'place_of_worship':
        r = t.get('religion'); nm = t.get('name:ar', '') + ' ' + t.get('name', '')
        if r == 'muslim' or (not r and re.search(r'مسجد|جامع|زاوية|mosque|masjid', nm, re.I)): return 'mosque'
        if r == 'christian' or (not r and re.search(r'كنيسة|church', nm, re.I)): return 'church'
        return 'other'
    if a == 'pharmacy' or h == 'pharmacy': return 'pharmacy'
    if a in ('hospital', 'clinic', 'doctors', 'dentist') or h: return 'health'
    if a in ('bank',): return 'bank'
    if a == 'fuel': return 'fuel'
    if a in ('police', 'post_office', 'fire_station', 'townhall', 'courthouse', 'community_centre', 'library') or t.get('office') == 'government': return 'gov'
    if a == 'marketplace' or s in ('mall', 'supermarket', 'department_store'): return 'market'
    if l == 'park': return 'park'
    if l in ('sports_centre', 'stadium', 'sports_club', 'fitness_centre') or a == 'social_club' or t.get('club') == 'sport': return 'club'
    if a in ('restaurant', 'cafe', 'fast_food', 'food_court', 'ice_cream'): return 'food'
    if s: return 'market'                      # every other shop, kiosks too
    if a in ('bus_station', 'cinema', 'theatre') or t.get('tourism') == 'hotel': return 'other'
    return None

AR = re.compile(r'[؀-ۿ]')
def names(t):
    n, ar, en = t.get('name', '').strip(), t.get('name:ar', '').strip(), t.get('name:en', '').strip()
    main = ar or n
    if not main: return None, None
    if not AR.search(main) and en == '': en = main
    if not en and n and not AR.search(n): en = n
    return main[:80], (en[:80] if en and en != main else None)

# Spelling fixes for names as they are written in OpenStreetMap (typos, missing hamza, ة/ه, ى/ي),
# and the Arabic names of banks and shops that OSM has only in English. Reviewed by hand.
FIX = {
    'ميتشفى شرف': 'مستشفى شرف', 'مستشفي الجامعة': ('مستشفى العاشر من رمضان الجامعي', '10th of Ramadan University Hospital'), 'مستشفي بدر الجامعي - جامعة حلوان': 'مستشفى بدر الجامعي - جامعة حلوان',
    'الهلال الاخضر': ('مستشفى الهلال الأخضر', 'Green Crescent Hospital'), 'عيادة د ابراهيم زهران': 'عيادة د. إبراهيم زهران',
    'مسجد اأوابين': 'مسجد الأوابين', 'نظرسة السلام الابتدائية': 'مدرسة السلام الابتدائية', 'مدرسة الحى 28 مجاورة 5': 'مدرسة الحي 28 مجاورة 5',
    'عمر بن العاص الرسمية': ('مدرسة عمرو بن العاص الرسمية', 'Amr Ibn Al-Aas Official School'),
    'المكتبة الجامعة البريطانية في مصر': ('مكتبة الجامعة البريطانية في مصر', 'Library of the British University in Egypt'),
    'الجامعة البريطانية فى مصر': 'الجامعة البريطانية في مصر', 'نادى الرواد بالعاشر': 'نادي الرواد بالعاشر', 'محطه ⛽': 'محطة وقود',
    'Al Mostakbal - Future School': ('مدرسة المستقبل', 'Al Mostakbal - Future School'),
    'Dr. Murad Phramacy': ('صيدلية د. مراد', 'Dr. Murad Pharmacy'), 'Ghanim': ('صيدلية غانم', 'Ghanim Pharmacy'),
    'ص. الدكتور وليد كشك': 'صيدلية د. وليد كشك',
    'Al Ahly Bank': ('البنك الأهلي المصري', 'National Bank of Egypt'), 'Alex. Bank': ('بنك الإسكندرية', 'Bank of Alexandria'),
    'Bank Du Cair': ('بنك القاهرة', 'Banque du Caire'), 'CIB': ('البنك التجاري الدولي CIB', 'CIB'), 'Misr Bank': ('بنك مصر', 'Banque Misr'),
    'hsbc bank فرع الشروق': ('بنك HSBC فرع الشروق', 'HSBC'), 'بنك ابو ظبي الاسلامي': ('مصرف أبوظبي الإسلامي', 'Abu Dhabi Islamic Bank'),
    'بنك التعمير و الاسكان': ('بنك التعمير والإسكان', 'Housing and Development Bank'), 'بنك فيصل الاسلامي المصري': ('بنك فيصل الإسلامي المصري', 'Faisal Islamic Bank of Egypt'),
    'بنك القاهرة': ('بنك القاهرة', 'Banque du Caire'), 'بنك قناة السويس': ('بنك قناة السويس', 'Suez Canal Bank'), 'البنك الأهلي المصري': ('البنك الأهلي المصري', 'National Bank of Egypt'),
    'Carrefour': ('كارفور', 'Carrefour'), 'hayper one': ('هايبر وان', 'Hyper One'), 'Mobil': ('محطة موبيل', 'Mobil'), 'Ola Petrol Station': ('محطة أولا للبترول', 'Ola Petrol Station'),
    'توتال': ('محطة توتال', 'Total'), 'CO OP Gas Station': ('محطة كوب', 'CO OP Gas Station'), 'World Gym': ('وورلد جيم', 'World Gym'),
    "Mo'men": ('مؤمن', "Mo'men"), 'Pizza Hut': ('بيتزا هت', 'Pizza Hut'), 'Gemy': ('جيمي', 'Gemy'), 'shahd market': ('شهد ماركت', 'Shahd Market'),
    'eltolle motors': ('التلي موتورز', 'Eltolle Motors'), 'Diamond': ('فندق دايموند', 'Diamond Hotel'), 'University Hospital': ('مستشفى العاشر من رمضان الجامعي', '10th of Ramadan University Hospital'),
    'موقف باصات مدينة العاشر من رمضان : مدينة ديرب نجم': 'موقف باصات العاشر - ديرب نجم', 'كوافير رجالي مرح الشام': 'كوافير مرح الشام',
    # Barclays Egypt became Attijariwafa bank Egypt in 2017; the office user confirmed this branch carries the new name (Dec 2026)
    'بنك باركليز': ('التجاري وفا بنك', 'Attijariwafa Bank'),
    'FUTURE MALL': ('فيوتشر مول', 'Future Mall'), 'Misr Mall': ('مصر مول', 'Misr Mall'), 'Panorama Mall': ('بانوراما مول', 'Panorama Mall'),
    'Sky Mall': ('سكاي مول', 'Sky Mall'), 'TOWN CENTER MALL': ('تاون سنتر مول', 'Town Center Mall'), 'Value Mall': ('فاليو مول', 'Value Mall'), 'Family': ('فاميلي ماركت', 'Family Market'),
    'ابو احمد': 'أبو أحمد', 'ابو عبدالله': 'أبو عبدالله', 'ابو علي': 'أبو علي', 'ابو هاني': 'أبو هاني', 'اسواق الحمد': 'أسواق الحمد', 'اسواق المختار': 'أسواق المختار',
    'اسواق خفاجه': 'أسواق خفاجة', 'اسواق شهد': 'أسواق شهد', 'ال البيت': 'آل البيت', 'ال عبدالرحمن': 'آل عبدالرحمن', 'الاسرة السعيده': 'الأسرة السعيدة',
    'الاقصي': 'الأقصى', 'الاوقاف': 'الأوقاف', 'الايمان': 'الإيمان', 'البركه': 'البركة', 'العمده': 'العمدة', 'المدينه المنورة': 'المدينة المنورة', 'المصطفي': 'المصطفى',
    'الهدايه': 'الهداية', 'الهدي': 'الهدى', 'الواحه': 'الواحة', 'الوحه': 'الواحة', 'الوادي الاخضر': 'الوادي الأخضر', 'اوبن اير مول': 'أوبن إير مول', 'اولاد عقبه': 'أولاد عقبة',
    'جمله': 'جملة', 'محلات جمله': 'محلات جملة', 'جنه': 'جنة', 'طيبه': 'طيبة', 'هايبر المدينه المنورة': 'هايبر المدينة المنورة', 'صالح الاسواني': 'صالح الأسواني',
    'كشك اسلام': 'كشك إسلام', 'كشك ام عبده': 'كشك أم عبده', 'كشك اولاد يحيي': 'كشك أولاد يحيى', 'مول ابو النجا': 'مول أبو النجا', 'مقلة ابو الشافعي': 'مقلة أبو الشافعي',
    'مخزن اسواق البدر': 'مخزن أسواق البدر', 'مسجد عباد الرحمن الحى 28 مجاورة 5': 'مسجد عباد الرحمن - الحي 28 مجاورة 5',
    'brosia Egypt club': ('نادي بروزيا', 'Brosia Egypt Club'), 'الشبراوى ارابياتا': 'الشبراوي أرابياتا', 'مكدونالدز': 'ماكدونالدز',
    # checked on public sources (Dec 2026): university, school and hospital names
    'Innovation University': ('جامعة الابتكار', 'Innovation University'),
    'جامعة مدينة العاشر من رمضان': ('جامعة العاشر من رمضان', '10th of Ramadan University'),
    'NIS - ElShorouk Campus': ('مدارس د. نيرمين إسماعيل NIS - فرع الشروق', 'NIS Schools - Shorouk Campus'),
    'اكاديمية الشروق': ('أكاديمية الشروق', 'El Shorouk Academy'), 'مسجد آلِ فرج': ('مسجد آل فرج', 'Al Farag Mosque'),
    'مسجد المجاورة 15': ('مسجد المجاورة 15', 'Neighborhood 15 Mosque'), 'يو سى ماس': ('يو سي ماس', 'UCMAS'),
}
# not places (a customer note tagged as a bank), and places an office user who lives there told us are wrong (Dec 2026):
#   فاميلي ماركت closed about 15 years ago; there is no Abu Dhabi Islamic Bank next to Faisal Islamic Bank;
#   «مستشفى شرف» is not in that commercial block (it is in the hospitals land, the Wikimapia pin in names.js).
DROP = {'عميل مصنع بلاستيك ايهاب', 'Family', 'فاميلي ماركت', 'بنك ابو ظبي الاسلامي', 'مصرف أبوظبي الإسلامي', 'ميتشفى شرف', 'مستشفى شرف',
        'كشك', 'Hospital', 'Nour\'s backyard', 'مباحث الكهرباء الشروق',
        'مؤمن', "Mo'men"}            # Mo'men in the 10th closed years ago
# shops and restaurants change: one nobody edited in OpenStreetMap since before this year is not shown
# (a «سوق …» is a market building of the city plan and stays)
STALE = 2017
# places whose OpenStreetMap tag gives the wrong kind (a club tagged as a sports shop, a mosque as a shop...)
KIND_FIX = {'brosia Egypt club': 'club', 'مسجد عباد الرحمن الحى 28 مجاورة 5': 'mosque', 'موقف باصات العاشر - ديرب نجم': 'other',
            'المصرية للاتصالات': 'other', 'مخبز ابني بيتك بالبطاقة': 'market'}
# places just outside the cities (Madinaty touches the edge of the Shorouk box) and names that are not places
SKIP = re.compile(r'madinaty|مدينتي|car parking', re.I)
# a government office is named after its city: one that names another of our cities is pinned in the wrong place
def city_of(la, ln):
    if inside_box(BOXES[2], la, ln): return 'الشروق'
    if inside_box(BOXES[3], la, ln): return 'بدر'
    return 'العاشر'
def inside_box(bx, la, ln): return bx[0] <= la <= bx[2] and bx[1] <= ln <= bx[3]
OTHER = {'العاشر': r'الشروق|\bبدر\b|مدينتي', 'الشروق': r'العاشر|\bبدر\b', 'بدر': r'العاشر|الشروق'}
def other_city(la, ln, nm): return bool(re.search(OTHER[city_of(la, ln)], nm))
# universities / higher institutes and Azhar institutes have their own kinds (asked by brokers: «جامعة أو معهد عالي»، «معهد أزهري»)
def edu_kind(k, nm, en):
    t = (nm or '') + ' ' + (en or '')
    if k in ('school', 'other', 'nursery', 'uni') and re.search(r'أزهر|ازهر|azhar', t, re.I): return 'azhar'
    if k in ('school', 'uni') and re.search(r'طباع|تصوير|print', t, re.I): return 'market'
    if k == 'school' and re.match(r'\s*(ال)?[أا]كاديمي[ةه]', nm or ''): return 'uni'
    if k in ('school', 'other') and not re.match(r'\s*(مسجد|جامع\b)', nm or '') and re.search(r'جامع[ةه]|معهد عال|المعهد العالي|معاهد|university|college|higher institute', t, re.I): return 'uni'
    return k
rows, seen = [], set()
def add(la, ln, t, year=0):
    if not inside(la, ln): return
    k = kind(t)
    if not k: return
    nm, en = names(t)
    if not nm or nm in DROP or t.get('name', '') in DROP or SKIP.search(nm + ' ' + (en or '')): return
    if year and year < STALE and k in ('market', 'food', 'pharmacy') and not nm.startswith('سوق'): return
    if nm in FIX:
        f = FIX[nm]
        if isinstance(f, tuple): nm, en = f[0], (f[1] if f[1] != f[0] else None)
        else: nm = f
    k = edu_kind(KIND_FIX.get(t.get('name', ''), KIND_FIX.get(nm, k)), nm, en)
    if k == 'gov' and other_city(la, ln, nm): return
    key = (k, nm, round(la, 3), round(ln, 3))
    if key in seen: return
    seen.add(key)
    rows.append([round(la, 6), round(ln, 6), k, nm, en or 0] + ([year] if year else []))

def centroid(ring):
    pts = [(n.lat, n.lon) for n in ring]
    if len(pts) > 1 and pts[0] == pts[-1]: pts = pts[:-1]
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

if SRC.endswith('.json'):
    for e in json.load(open(SRC, encoding='utf-8'))['elements']:
        t = e.get('tags', {})
        c = e if 'lat' in e else e.get('center')
        if c: add(c['lat'], c['lon'], t, int(e.get('timestamp', '0')[:4] or 0))
    SRC = None
if SRC:
  import osmium
  fp = (osmium.FileProcessor(SRC).with_locations().with_areas()
        .with_filter(osmium.filter.KeyFilter('amenity', 'leisure', 'shop', 'healthcare', 'office', 'club')))
  for o in fp:
      t = dict(o.tags)
      if 'name' not in t and 'name:ar' not in t: continue
      try:
          if o.is_node():
              add(o.location.lat, o.location.lon, t)
          elif o.is_area():
              ring = next(iter(o.outer_rings()), None)
              if ring is not None: add(*centroid(ring), t)
          elif o.is_way() and not o.is_closed():
              la, ln = centroid(o.nodes); add(la, ln, t)
      except (osmium.InvalidLocationError, ZeroDivisionError, StopIteration):
          pass

rows.sort(key=lambda r: (r[2], r[3]))
day = datetime.date.today().isoformat()
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('/* © OpenStreetMap contributors, ODbL 1.0 (openstreetmap.org/copyright). ' + day + ' */\n')
    f.write('cadOsm(' + json.dumps({'v': day, 'r': rows}, ensure_ascii=False, separators=(',', ':')) + ');\n')
from collections import Counter
print(len(rows), 'places', dict(Counter(r[2] for r in rows)))
