"""Rent view for the map: newer developments with studio and one-bed listings to let.

Two development lists are merged:
  * data/processed/projects.json: developments whose new flats were first sold
    from 2016 (Land Registry Price Paid, new-build flag);
  * reference/btr_london_20261104.csv: build-to-rent schemes, which Price Paid
    barely records because a whole block is sold to one investor.
A BTR scheme within 100 m of a Price Paid development is the same place and is
merged into it. Co-living is dropped.

Rightmove rent listings (studio and one bed) are attached to the nearest
development: within 120 m outright, or up to 350 m when the listing names the
development (a distinctive word of its name) or up to 200 m when the listing reads
as a new build. Listings that describe a period building, a conversion or an
ex-council flat are dropped, as are co-living rooms and student lets.

Writes web/data/rentals.json and reference/new_rentals_<date>.csv (the
£1,400-2,000, 300 sq ft and up cut). Usage:
  python3 scripts/build_rentals.py [unconstrained_listings.json unconstrained_studios.json]
Without arguments it reads data/processed/clean_{one_bed,studio}_listings.json.
"""
import collections
import csv
import gzip
import datetime as dt
import json
import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

KEEP_LO, KEEP_HI, KEEP_SQ = 900, 2600, 250       # what the page can filter within
CSV_LO, CSV_HI, CSV_SQ = 1400, 2000, 300           # the reference cut


def hav(a, b, c, d):
    p = math.pi / 180
    x = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742000 * math.asin(math.sqrt(x))


def developments():
    stations = list(csv.DictReader(open(ROOT / 'data/processed/stations.csv')))
    for s in stations:
        s['lat'], s['lon'] = float(s['lat']), float(s['lon'])

    def nearest(lat, lon):
        s = min(stations, key=lambda s: hav(lat, lon, s['lat'], s['lon']))
        return s['name'], s['zone'], round(hav(lat, lon, s['lat'], s['lon']))

    uni = {u['id']: u for u in json.load(open(ROOT / 'data/processed/target_developments_universe.json'))}
    devs = []
    for p in json.load(open(ROOT / 'data/processed/projects.json')):
        if p['lat'] is None:
            continue
        u = uni.get(p['id'], {})
        devs.append(dict(id=p['id'], name=p['name'] or p.get('street') or p['id'],
                         type={'btr': 'btr', 'ha': 'ha'}.get(p['kind'], 'sale'),
                         lat=p['lat'], lon=p['lon'], units=p['units'], built=(p['first'] or '')[:4],
                         status='open', operator=p.get('dev_name') or '',
                         borough=p.get('borough') or u.get('district') or '', coliving=False, src='lr',
                         streets=[s.lower() for s in (p.get('streets') or []) + [p.get('street') or ''] if s],
                         names=[re.sub(r'^[\d\-–, ]+', '', s) for s in (p.get('labels') or []) + (p.get('osm_names') or [])]))
    lr = list(devs)
    for b in csv.DictReader(open(ROOT / 'reference/btr_london_20261104.csv')):
        if b['exists'] == 'pipeline':
            continue
        lat, lon = float(b['lat']), float(b['lon'])
        rec = dict(id='B' + b['pld_ref'] if b['pld_ref'] else 'B:' + b['name'], name=b['name'], type='btr',
                   lat=lat, lon=lon, units=int(b['homes']) if b['homes'] else None,
                   built=b['completed'][-4:] if b['completed'] else '',
                   status='open' if b['exists'] == 'yes' else 'building', operator=b['operator'],
                   borough=b['borough'], coliving=b['coliving'] == 'True', src='btr', streets=[], names=[])
        near = [d for d in lr if hav(lat, lon, d['lat'], d['lon']) < 100]
        if near:
            d = near[0]
            d.update(type='btr', operator=rec['operator'] or d['operator'], coliving=rec['coliving'], src='both')
            if len(b['name'] or '') > len(d['name'] or ''):
                d['name'] = b['name']
        else:
            devs.append(rec)
    hv_btr(devs)
    devs = dedupe_btr(devs)
    for d in devs:
        d['station'], d['zone'], d['station_m'] = nearest(d['lat'], d['lon'])
        d.setdefault('hv', '')
    return devs


# HomeViews names the operator as the "developer" of a build-to-rent block; these are
# operators and lettings managers of whole rental buildings. Co-living brands are left out.
BTR_OPERATORS = {'Greystar', 'Uncle - Realstar Living', 'Grainger', 'Quintain Living', 'A2Dominion Rental Only',
                 'Way of Life', 'VervLife', 'Populo Living', 'Native Communities', 'ila', 'Dstrkt', 'Simple Life Homes',
                 'Folio London', 'The Folio Collection', 'Fizzy Living', 'Vertus', 'Legal & General', 'Get Living',
                 'Essential Living', 'Allsop Letting and Management', 'Mason & Fifth', 'Canary Wharf Group',
                 'Berkeley Living', 'Dolphin Living', 'Let It Direct', 'Savills', 'JLL', 'CompassRock', 'urbanbubble',
                 'Outpost Management', 'Related Argent', 'Pinnacle Investment', 'Home Made', 'Hello Neighbour'}
BTR_NAME = re.compile(r'fizzy|\buncle\b|tipi|vertus|get living|greystar|way of life|folio|be:here|hello neighbour|'
                      r'essential living|vervlife|populo|simple life|\bila\b|dstrkt|rental only', re.I)
BTR_DESC = re.compile(r'build[- ]to[- ]rent|purpose[- ]built (for )?rent|homes? (are )?(available )?(only )?for rent\b|'
                      r'rental[- ]only|professionally managed rental', re.I)
COLIVING_OPS = {'ARK Co-living', 'The Quarters by Bravo', 'Dandi Living', 'Gravity Co', 'Rooms and Studios'}


HV_TYPE = re.compile(r'\\"slug\\":\\"([a-z0-9\-]+)\\",\\"state\\":\\"[a-z]+\\",\\"lat\\":(-?[\d.]+|null),'
                     r'\\"lng\\":(-?[\d.]+|null),\\"type\\":\\"([a-z\-]+)\\"')
COLIVING_NAME = re.compile(r'morro|dandi|quarters|\bark\b|gravity|vonder|collective|lyle|co-?living|noho|folk co', re.I)


def dedupe_btr(devs):
    """The same BTR block can come from GLA planning, HomeViews and Rightmove under slightly
    different names and pins ("Elephant Central", "Elephant Central, SE1"). Same name within
    800 m is one block: keep the richest record and fold the others into it."""
    def norm(n):
        n = re.sub(r',.*$', '', (n or '').lower())
        n = re.sub(r'\b(the|apartments|london|by [a-z0-9 &]+)\b', '', n)
        return re.sub(r'[^a-z0-9]', '', n)
    rank = {'both': 0, 'lr': 1, 'btr': 2, 'hv': 3}
    groups = collections.defaultdict(list)
    for d in devs:
        if d['type'] == 'btr' and len(norm(d['name'])) >= 5:
            groups[norm(d['name'])].append(d)
    gone = set()
    for g in groups.values():
        g.sort(key=lambda d: rank.get(d['src'], 9))
        for i, keep in enumerate(g):
            if id(keep) in gone:
                continue
            for other in g[i + 1:]:
                if id(other) in gone or hav(keep['lat'], keep['lon'], other['lat'], other['lon']) > 800:
                    continue
                keep['hv'] = keep.get('hv') or other.get('hv', '')
                keep['units'] = keep['units'] or other['units']
                keep['built'] = keep['built'] or other['built']
                keep['operator'] = keep['operator'] or other['operator']
                keep['names'] = keep['names'] + other['names'] + [other['name']]
                keep['streets'] = keep['streets'] + other['streets']
                gone.add(id(other))
    print(f'BTR duplicates folded: {len(gone)}', file=sys.stderr)
    return [d for d in devs if id(d) not in gone]


def hv_types():
    """HomeViews' own classification of each development (build-to-rent, build-to-sell,
    housing-association) and its map pin, read from the saved development pages."""
    out = {}
    for f in (ROOT / 'data/raw/homeviews/pages').glob('*.html.gz'):
        slug = f.name[:-8]
        for s, la, ln, ty in HV_TYPE.findall(gzip.open(f).read().decode('utf-8', 'replace')):
            if s == slug and la != 'null':
                out[slug] = (float(la), float(ln), ty)
                break
    return out


def hv_btr(devs):
    """Add every development HomeViews classes as build-to-rent: merged into a development
    already on the list when one is within 120 m and is a BTR or shares a name word,
    otherwise added. Co-living is left out."""
    hv = json.load(open(ROOT / 'data/raw/homeviews/developments.json'))['developments']
    types = hv_types()
    added = merged = 0
    for h in hv:
        t = types.get(h['slug'])
        if not t or t[2] != 'build-to-rent':
            continue
        dev = h.get('developer') or ''
        if dev in COLIVING_OPS or COLIVING_NAME.search(h['name']) or re.search(r'co-?living', h.get('desc') or '', re.I):
            continue
        lat, lon = t[0], t[1]
        name = re.sub(r',\s*[A-Z]{1,2}\d[\dA-Z]?\s*$', '', h['name']).strip()
        words = {w for w in re.findall(r'[a-z]{4,}', name.lower()) if w not in GENERIC}
        best = None
        for d in devs:
            dist = hav(lat, lon, d['lat'], d['lon'])
            if dist > 120:
                continue
            same = d['type'] == 'btr' or words & set(re.findall(r'[a-z]{4,}', ' '.join([d['name'] or ''] + d['names']).lower()))
            if same and (best is None or dist < best[0]):
                best = (dist, d)
        homes = None
        m = re.search(r'(\d[\d,]{1,5})\s+(?:new\s+)?(?:rental\s+)?(?:homes|apartments|flats|residences)', h.get('desc') or '')
        if m and 10 <= int(m.group(1).replace(',', '')) <= 6000:
            homes = int(m.group(1).replace(',', ''))
        if best:
            d = best[1]
            d.update(type='btr', hv=d.get('hv') or h['slug'], operator=d['operator'] or (dev if dev != '0' else ''))
            d['names'] = d['names'] + [name]
            d['units'] = d['units'] or homes
            merged += 1
        else:
            devs.append(dict(id='H:' + h['slug'], name=name, type='btr', lat=lat, lon=lon, units=homes,
                             built='', status='open', operator=dev if dev != '0' else '',
                             borough=(h.get('crumbs') or [''])[-1].replace('Borough of ', ''),
                             coliving=False, src='hv', streets=[], names=[name], hv=h['slug']))
            added += 1
    print(f'HomeViews BTR: {merged} merged into listed developments, {added} added', file=sys.stderr)


def sqft(s):
    m = s and re.search(r'([\d\.]+)\s*sq\.?\s*(ft|m)', s.replace(',', ''))
    if not m:
        return None
    v = float(m.group(1))
    return round(v * 10.764) if m.group(2) == 'm' else round(v)


OLD = re.compile(r'victorian|edwardian|georgian|period (property|building|conversion)|conversion|mansion block|'
                 r'ex-?local authority|ex-?council|high ceilings|period terrace|terraced house')
SHARE = re.compile(r'co-?living|room only|house share|flat share|student')
NEW = re.compile(r'new build|newly built|brand new|built in 20[12]|concierge|residents.? lounge|gym')


def listings(paths):
    rows = []
    if paths:
        for path in paths:     # the crawler stores listings already normalised
            data = json.load(open(path))
            for area in data['areas'].values():
                rows += (area.get('rent') or {}).get('properties', [])
        stamp = max((r['checked_at'] or '') for r in rows)[:10]
    else:
        stamp = None
        for f in ['clean_studio_listings.json', 'clean_one_bed_listings.json']:
            data = json.load(open(ROOT / 'data/processed' / f))
            stamp = data['source_checked_at'][:10]
            rows += [x for x in data['kept'] if x.get('mode') == 'rent']
    out, seen = [], set()
    for x in rows:
        if x['id'] in seen or not x.get('location') or x.get('students') or x.get('commercial'):
            continue
        seen.add(x['id'])
        if x.get('bedrooms') not in (0, 1) or not x.get('price'):
            continue
        rent = x['price'] * 52 / 12 if x.get('frequency') == 'weekly' else x['price']
        text = ' '.join([x.get('address') or '', x.get('summary') or '',
                         ' '.join(k['description'] for k in x.get('key_features') or [])]).lower()
        if SHARE.search(text) or OLD.search(text):
            continue
        sq = sqft(x.get('display_size'))
        if not (KEEP_LO <= rent <= KEEP_HI) or (sq is not None and sq < KEEP_SQ):
            continue
        out.append(dict(id=x['id'], url=x['url'], beds=x['bedrooms'], rent=round(rent), sq=sq,
                        lat=x['location']['latitude'], lon=x['location']['longitude'], text=text,
                        address=x.get('address') or '', agent=x.get('agent') or '',
                        newsig=bool(x.get('development')) or bool(NEW.search(text))))
    return out, stamp


GENERIC = set('house court road street place square tower towers building apartments the gardens park quarter '
              'point wharf village west east north south london lane way new phase block station land adjacent '
              'former site rear'.split())
COMMON_STREET_END = set('road street lane avenue way drive close high'.split())
# long streets of mixed age: being on one says nothing about the building
BUSY_STREETS = {'high street', 'high road', 'station road', 'london road', 'church road', 'church street',
                'the broadway', 'broadway', 'king street', 'queens road', 'park road', 'north end', 'uxbridge road',
                'lower road', 'old kent road', 'kingsland road', 'holloway road', 'seven sisters road', 'ealing road'}


def attach(devs, rents, why=None):
    """Distance alone is not evidence: an old conversion 80 m from a new block shares its
    coordinates. A listing is attached only when it names the development (a distinctive
    word of its name, a building label or an OSM building name), is on one of its streets
    (with a new-build reading, or practically on top of it), or carries the operator's name."""
    df = collections.Counter(t for r in rents for t in set(re.findall(r'[a-z]{4,}', r['text'])))
    # place names say where a flat is, not which building it is in ("Stanmore Hill" vs "The Broadway, Stanmore")
    place = {t for s in csv.DictReader(open(ROOT / 'data/processed/stations.csv')) for t in re.findall(r'[a-z]{4,}', s['name'].lower())}
    stn_names = {s['name'].lower() for s in csv.DictReader(open(ROOT / 'data/processed/stations.csv'))}
    place |= {t for d in devs for t in re.findall(r'[a-z]{4,}', (d['borough'] or '').lower())}
    def toks(s):
        return [t for t in re.findall(r'[a-z]{4,}', (s or '').lower()) if t not in GENERIC and t not in place and df[t] <= 25]
    for d in devs:
        d['tok'] = sorted(set(toks(d['name']) + [t for n in d['names'] for t in toks(n)]))
        phrase = re.sub(r'\s+', ' ', re.split(r',|\(', (d['name'] or '').lower())[0]).strip()
        d['phrase'] = phrase if len(phrase) >= 9 and not re.search(r'\d', phrase) and phrase.split()[-1] not in COMMON_STREET_END \
            and phrase not in stn_names else ''
        d['op'] = [t for t in re.findall(r'[a-z]{4,}', (d['operator'] or '').lower()) if t not in GENERIC]
        d['lst'] = []
    grid = collections.defaultdict(list)
    for d in devs:
        grid[(round(d['lat'] * 200), round(d['lon'] * 120))].append(d)
    for r in rents:
        gi, gj = round(r['lat'] * 200), round(r['lon'] * 120)
        street = r['address'].lower().split(',')[0]
        best = None
        for i in (gi - 1, gi, gi + 1):
            for j in (gj - 1, gj, gj + 1):
                for d in grid[(i, j)]:
                    dist = hav(r['lat'], r['lon'], d['lat'], d['lon'])
                    if dist > 350:
                        continue
                    name = any(re.search(r'\b' + t + r'\b', r['text']) for t in d['tok']) or bool(d['phrase'] and d['phrase'] in r['text'])
                    oper = d['type'] == 'btr' and any(t in r['agent'].lower() for t in d['op'])
                    on_street = [s for s in d['streets'] if s and s in r['address'].lower()]
                    busy = on_street and all(s in BUSY_STREETS for s in on_street)
                    if name or oper:
                        reason = 'name' if name else 'operator'
                    elif on_street and dist <= 200 and (r['newsig'] or (dist <= 60 and not busy)):
                        reason = 'street'
                    elif r['newsig'] and dist <= 60 and not re.search(r'\d', street):
                        reason = 'new-build next door'
                    else:
                        continue
                    score = dist - (300 if name or oper else 0)
                    if best is None or score < best[0]:
                        best = (score, d, reason)
        if best:
            best[1]['lst'].append(r)
            if why is not None:
                why[best[2]] += 1


def main():
    devs = developments()
    rents, stamp = listings(sys.argv[1:])
    attach(devs, rents)
    # every build-to-rent block is kept, listed on Rightmove or not: many operators let only from their own site
    keep = [d for d in devs if (d['lst'] or d['type'] == 'btr') and not d['coliving']]
    page = {'checked': stamp, 'built': dt.date.today().isoformat(),
            'note': 'Rightmove studio and one-bed rent listings attached to developments first sold from 2016 '
                    'and to build-to-rent schemes; matching by name, operator or street, so a few may be a neighbouring building.',
            'devs': [dict(n=d['name'], t=d['type'], o=d['operator'], b=d['built'], u=d['units'], s=d['status'], h=d['hv'],
                          z=d['zone'], st=d['station'], sm=d['station_m'], x=round(d['lon'], 6), y=round(d['lat'], 6),
                          L=[[l['beds'], l['rent'], l['sq'], l['url'], l['address'], l['agent']]
                             for l in sorted(d['lst'], key=lambda l: (l['beds'], l['rent']))])
                     for d in keep]}
    (ROOT / 'web/data/rentals.json').write_text(json.dumps(page, ensure_ascii=False, separators=(',', ':')))

    def rng(v):
        return f'{min(v)}–{max(v)}' if v else ''
    rows = []
    for d in keep:
        L = [l for l in d['lst'] if CSV_LO <= l['rent'] <= CSV_HI and (l['sq'] is None or l['sq'] >= CSV_SQ)]
        if not L:
            continue
        st = [l for l in L if l['beds'] == 0]
        one = [l for l in L if l['beds'] == 1]
        rows.append(dict(name=d['name'], type={'btr': 'BTR', 'sale': 'for sale', 'ha': 'housing assoc'}[d['type']],
                         status=d['status'], operator=d['operator'], built=d['built'], units=d['units'],
                         borough=d['borough'], zone=d['zone'], station=d['station'], station_m=d['station_m'],
                         listings=len(L), studio=len(st), one_bed=len(one),
                         studio_rent=rng([l['rent'] for l in st]), one_bed_rent=rng([l['rent'] for l in one]),
                         studio_sqft=rng([l['sq'] for l in st if l['sq']]), one_bed_sqft=rng([l['sq'] for l in one if l['sq']]),
                         size_known=sum(1 for l in L if l['sq']),
                         example_urls=' '.join(l['url'] for l in sorted(L, key=lambda l: (l['sq'] is None, l['rent']))[:3]),
                         lat=d['lat'], lon=d['lon']))
    rows.sort(key=lambda r: (r['zone'], -r['listings']))
    btr = sorted((d for d in keep if d['type'] == 'btr'), key=lambda d: (d['zone'], d['name'] or ''))
    with open(ROOT / f'reference/btr_registry_{(stamp or "").replace("-", "")}.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['name', 'operator', 'status', 'built', 'homes', 'zone', 'station', 'station_m', 'borough',
                    'rightmove_studio_1bed', 'homeviews', 'source', 'lat', 'lon'])
        for d in btr:
            w.writerow([d['name'], d['operator'], d['status'], d['built'], d['units'] or '', d['zone'], d['station'],
                        d['station_m'], d['borough'], len(d['lst']),
                        'https://www.homeviews.com/development/' + d['hv'] if d['hv'] else '', d['src'],
                        round(d['lat'], 6), round(d['lon'], 6)])
    out = ROOT / f'reference/new_rentals_1400_2000_{(stamp or "").replace("-", "")}.csv'
    with open(out, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({'checked': stamp, 'rent_listings': len(rents), 'attached': sum(len(d['lst']) for d in keep),
                      'map_devs': len(keep), 'btr': len(btr), 'btr_with_listings': sum(1 for d in btr if d['lst']),
                      'btr_homes_known': sum(d['units'] or 0 for d in btr), 'csv_rows': len(rows),
                      'csv_listings': sum(r['listings'] for r in rows),
                      'csv_studio': sum(r['studio'] for r in rows), 'csv_one_bed': sum(r['one_bed'] for r in rows),
                      'csv': str(out.relative_to(ROOT))}))


if __name__ == '__main__':
    main()
