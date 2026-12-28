"""Show which MaxGateway sites are down, and whether to suspect the gateway or a sensor.

Usage (from the repo folder; no extra packages needed):
  python3 fleet/fleet.py status                          newest Dashboard_*.csv in web_data/
  python3 fleet/fleet.py status NEW.csv                  a given ACS dashboard export
  python3 fleet/fleet.py status NEW.csv --prev OLD.csv   also list new outages and recoveries
  --site TEXT    only sites whose name contains TEXT     --all    include old outages and test units
  --csv OUT.csv  save the result as a table              --hours / --window / --old   change the limits

It only reads the export and fleet/concentrator_site_motes.csv. It never contacts a gateway.
Firmware and last REST post are as of the last fleet refresh, not live.
"""
import argparse, collections, csv, datetime as dt, glob, os, re, sys

from . import common as c

MAC = re.compile(r'^([0-9A-F]{2}:){7}[0-9A-F]{2}$')
TEST = re.compile(r'\btest|\bdemo\b|R&D|EZ-GAZ|^1?Airgas', re.I)  # our own units, hidden unless --all


def when(s):
    try:
        return dt.datetime.strptime(s.strip(), c.ACS_TIME)
    except ValueError:
        return None


def file_time(path):
    m = re.search(r'(\d\d)-(\d\d)-(\d{4})(?: (\d\d)-(\d\d)-(\d\d))?', os.path.basename(path))
    if not m:
        return dt.datetime.min
    mo, d, y, h, mi, s = (int(x or 0) for x in m.groups())
    return dt.datetime(y, mo, d, h, mi, s)


def newest_export():
    files = glob.glob(os.path.join(c.WEB_DATA, 'Dashboard_*.csv'))
    if not files:
        sys.exit('No Dashboard_*.csv in web_data/. Give the export file as the first argument.')
    return max(files, key=file_time)


def load_export(path, hours):
    """Return ({mote: row}, newest reading time). Only wireless sensors (8-byte MAC) are kept."""
    motes, skipped = {}, 0
    with open(path, newline='', encoding='utf-8-sig', errors='replace') as f:
        rd = csv.DictReader(f)
        need = {'CompanyName', 'AlarmType', 'CellPhoneNumber', 'CurrentDate'}
        if not need <= set(rd.fieldnames or []):
            sys.exit(f'{path}: not an ACS dashboard export (missing {", ".join(sorted(need - set(rd.fieldnames or [])))})')
        for r in rd:
            m = (r['CellPhoneNumber'] or '').strip().upper()
            if not MAC.match(m):
                skipped += 1
                continue
            r['_t'] = when(r['CurrentDate'] or '')
            old = motes.get(m)
            if old is None or (r['_t'] or dt.datetime.min) > (old['_t'] or dt.datetime.min):
                motes[m] = r
    if not motes:
        sys.exit(f'{path}: no wireless sensors found')
    now = max((r['_t'] for r in motes.values() if r['_t']), default=None)
    if now is None:
        sys.exit(f'{path}: no readable dates in CurrentDate')
    # "Now" is the export time in the file name; without a clock time there, the newest reading.
    if re.search(r'\d{4} \d\d-\d\d-\d\d', os.path.basename(path)):
        now = file_time(path)
    for r in motes.values():
        # Silent = ACS says so, or the last reading is too old (ACS may show another alarm instead).
        r['_silent'] = (r['AlarmType'] or '').strip() == 'Missed Readings' or r['_t'] is None \
            or now - r['_t'] > dt.timedelta(hours=hours)
    return motes, now, skipped


def load_fleet():
    gw, of = {}, {}
    with open(c.SITES_CSV, newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            gw[r['concentrator']] = r
            for m in r['motes'].split(';'):
                if m.strip():
                    of[m.strip().upper()] = r['concentrator']
    return gw, of


def biggest_cluster(rows, minutes):
    """Largest group of sensors whose last readings fall inside one window."""
    rows = sorted((r for r in rows if r['_t']), key=lambda r: r['_t'])
    best, i = [], 0
    for j in range(len(rows)):
        while rows[j]['_t'] - rows[i]['_t'] > dt.timedelta(minutes=minutes):
            i += 1
        if j - i + 1 > len(best):
            best = rows[i:j + 1]
    return best


def judge(rows, minutes):
    silent = [r for r in rows if r['_silent']]
    n, tot, cl = len(silent), len(rows), biggest_cluster(silent, minutes)
    if tot == 1:
        return 'CANNOT TELL', 'only one sensor here, so it could be the sensor or the gateway', cl
    if n == tot:
        if len(cl) == n:
            return 'GATEWAY', f'all {n} sensors stopped together', cl
        if len(cl) >= 2 and len(cl) * 2 >= n:
            return 'GATEWAY', f'all {n} silent, {len(cl)} stopped together; check the other {n - len(cl)} separately', cl
        return 'CHECK SITE', f'all {n} silent, but they stopped at different times', cl
    if len(cl) >= 2:
        return 'CHECK SITE', f'{len(cl)} stopped together while {tot - n} still report: repeater, mesh or partial recovery', cl
    return 'SENSOR', f'{n} of {tot} silent, the rest still report', cl


def group(motes, of):
    """Group by gateway; sensors with no known gateway are grouped by company and address."""
    g = collections.defaultdict(list)
    for m, r in motes.items():
        site = ' '.join((r['CompanyName'] or '').split())
        addr = ' '.join(f"{r.get('StreetNumber') or ''} {r.get('StreetName') or ''}".split())
        g[(of[m], '') if m in of else ('', f'{site} | {addr}')].append(r)
    return g


def ago(now, t):
    if not t:
        return 'unknown'
    h = max(0, (now - t).total_seconds() / 3600)
    return f'{h:.0f} h' if h < 48 else f'{h / 24:.0f} days'


def main(argv=None):
    ap = argparse.ArgumentParser(prog='fleet.py status', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('export', nargs='?')
    ap.add_argument('--prev')
    ap.add_argument('--site', default='')
    ap.add_argument('--csv')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--hours', type=float, default=24, help='silent if no reading for this long (default 24)')
    ap.add_argument('--window', type=float, default=30, help='minutes that count as "together" (default 30)')
    ap.add_argument('--old', type=float, default=60, help='hide outages older than this many days (default 60)')
    a = ap.parse_args(argv)
    path = a.export or newest_export()
    motes, now, skipped = load_export(path, a.hours)
    gw, of = load_fleet()

    out = []
    for (g, label), rows in group(motes, of).items():
        silent = [r for r in rows if r['_silent']]
        if not silent:
            continue
        names = collections.Counter(' '.join((r['CompanyName'] or '').split()) for r in rows)
        info = gw.get(g, {})
        verdict, why, cl = judge(rows, a.window)
        times = [r['_t'] for r in (cl if verdict == 'GATEWAY' else silent) if r['_t']]
        since = max(times) if times else None
        out.append(dict(site=' + '.join(n for n, _ in names.most_common()), suspect=verdict, why=why,
                        silent=len(silent), sensors=len(rows), since=since, gateway=g or 'not in fleet list',
                        firmware=(info.get('version') or 'unknown').replace('not in version sheet', 'unknown'), last_post=info.get('last_post') or 'none on record',
                        phone=info.get('phone', ''), rows=silent,
                        latest=max((r['_t'] for r in silent if r['_t']), default=None)))
    out = [o for o in out if a.site.lower() in o['site'].lower()]
    out.sort(key=lambda o: o['since'] or dt.datetime.min, reverse=True)
    ours = [] if a.all or a.site else [o for o in out if all(TEST.search(n) for n in o['site'].split(' + '))]
    out = [o for o in out if o not in ours]
    old = [o for o in out if o['latest'] is None or now - o['latest'] > dt.timedelta(days=a.old)]
    shown = out if a.all else [o for o in out if o not in old]

    print(f'Export: {os.path.basename(path)}   ages counted from {now:%Y-%m-%d %H:%M}')
    print(f'{len(motes)} wireless sensors, {sum(r["_silent"] for r in motes.values())} silent'
          + (f' ({skipped} other rows skipped)' if skipped else ''))
    for v, title in (('GATEWAY', 'SUSPECT THE GATEWAY'), ('CHECK SITE', 'CHECK THE SITE'),
                     ('SENSOR', 'SUSPECT THE SENSOR'), ('CANNOT TELL', 'ONLY ONE SENSOR, CANNOT TELL')):
        part = [o for o in shown if o['suspect'] == v]
        if not part:
            continue
        print(f'\n=== {title} ({len(part)}) ===')
        for o in part:
            since = f"{o['since']:%Y-%m-%d %H:%M}" if o['since'] else 'unknown'
            print(f"\n{o['site']}")
            print(f"  Last reading {since} ({ago(now, o['since'])} ago), {o['silent']} of {o['sensors']} silent")
            print(f"  Why: {o['why']}")
            print(f"  Gateway {o['gateway']}  firmware {o['firmware']}  last REST post {o['last_post']}")
            if a.site or v != 'GATEWAY':
                for r in sorted(o['rows'], key=lambda r: r['_t'] or dt.datetime.min):
                    print(f"    {r['CellPhoneNumber'].strip().upper()[-8:]}  {r['CurrentDate'].strip():<20} {(r.get('Description') or '').strip()}")
    if old and not a.all:
        print(f'\n{len(old)} more silent for over {a.old:.0f} days (test units or removed?). Add --all to see them.')

    if ours:
        print(f'{len(ours)} test, demo or Airgas groups hidden. Add --all to see them.')

    if a.prev:
        pm, pnow, _ = load_export(a.prev, a.hours)
        both = [m for m in motes if m in pm and a.site.lower() in (motes[m]['CompanyName'] or '').lower()]
        def by_site(ms):
            return collections.Counter(' '.join((motes[m]['CompanyName'] or '').split()) for m in ms).most_common()
        print(f'\n=== CHANGES since {os.path.basename(a.prev)} ({len(both)} sensors in both) ===')
        for title, ms in (('New outages', [m for m in both if motes[m]['_silent'] and not pm[m]['_silent']]),
                          ('Recovered', [m for m in both if pm[m]['_silent'] and not motes[m]['_silent']])):
            print(f'{title}: ' + ('; '.join(f'{s} ({n})' for s, n in by_site(ms)) or 'none'))
        if pnow > now:
            print('WARNING: the --prev file is newer than the main export. Are they swapped?')
    if a.csv:
        cols = ['site', 'suspect', 'why', 'silent', 'sensors', 'since', 'gateway', 'firmware', 'last_post', 'phone']
        with open(a.csv, 'w', newline='') as f:
            w = csv.DictWriter(f, cols, extrasaction='ignore')
            w.writeheader()
            w.writerows(out)
        print(f'\nSaved {len(out)} rows to {a.csv}')
