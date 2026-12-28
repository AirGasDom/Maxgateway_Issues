"""Every gateway with its site, phone, software version, last software update and last mote reading.

Mote -> gateway comes from the fleet workbook (fleet_motes.csv): ACS exports do not name the gateway.
Last reading is the newest one per mote over all ACS exports in web_data/.
"""
import collections
import csv
import datetime as dt
import glob
import os
import sys

from . import common as c
from . import phones
from .status import file_time, load_export
from .versions import version


def latest_readings():
    """({mote: newest row}, name and time of the newest dashboard export)"""
    files = [p for pat in ('Dashboard_*.csv', 'motes_status_*.csv') for p in glob.glob(os.path.join(c.WEB_DATA, pat))]
    if not files:
        sys.exit('No ACS export in web_data/. Run: fleet.py acs')
    best = {}
    for p in sorted(files, key=file_time):
        for m, r in load_export(p, 24)[0].items():
            if m not in best or (r['_t'] or dt.datetime.min) >= (best[m]['_t'] or dt.datetime.min):
                best[m] = r
    dash = [p for p in files if os.path.basename(p).startswith('Dashboard_')]
    newest = max(dash or files, key=file_time)
    return best, os.path.basename(newest), load_export(newest, 24)[1]


def company(row):
    return ' '.join((row.get('CompanyName') or '').split())


def updated(date, note):
    """'by DATE' when the date is only when the version was seen, not when it was installed."""
    return f'by {date}' if date and ('first seen' in note or 'read on this date' in note) else date


def build():
    """(gateway rows, ACS motes with no gateway, export name, export time)"""
    readings, export, now = latest_readings()
    phone, motes = phones.load(), collections.defaultdict(list)
    shipped = phones.shipped_app()
    app = {r['gateway']: r['app'] for r in c.read_csv(c.GATEWAYS_CSV)}
    for m in c.read_csv(c.MOTES_CSV):
        motes[m['gateway']].append((m['mote'].strip().upper(), m['company']))
    known = {m for ms in motes.values() for m, _ in ms}
    out = []
    for g in c.read_csv(c.SITES_CSV):
        mac = g['concentrator']
        ver, day, note = version(mac)
        number, source, phone_note = phone.get(c.key(mac), ('', '', ''))
        ms = []
        for m, workbook_company in motes[mac]:
            r = readings.get(m, {})
            ms.append({'mote': m, 'site': company(r) or workbook_company, 'description': (r.get('Description') or '').strip(),
                       'alarm': (r.get('AlarmType') or '').strip(), 'last_reading': r.get('_t')})
        # The newest-reporting mote names the site: the workbook can be behind when a gateway moves
        seen = [m for m in ms if m['last_reading']]
        sites = collections.Counter(m['site'] for m in seen or ms if m['site'])
        out.append({'gateway': mac, 'site': sites.most_common(1)[0][0] if sites else g['site'],
                    'phone': number, 'phone_source': source,
                    'app_version': app.get(mac) or (shipped[c.key(mac)] + ' (as shipped)' if c.key(mac) in shipped else ''),
                    'version': ver, 'last_update': updated(day, note), 'last_mote_reading':
                        max((m['last_reading'] for m in seen), default=None),
                    'motes': len(ms), 'motes_24h': sum(now - m['last_reading'] <= dt.timedelta(hours=24) for m in seen),
                    'last_rest_post': g['last_post'], 'version_note': note, 'phone_note': phone_note, '_motes': ms})
    out.sort(key=lambda r: (r['site'].lower() or '~', r['gateway']))
    return out, {m: r for m, r in readings.items() if m not in known}, export, now


def stamp(t):
    return t.strftime('%Y-%m-%d %H:%M') if t else ''


def show(text='', motes=False, silent=None, save=None):
    """Print the table. text matches site, gateway MAC, phone or mote MAC."""
    rows, loose, export, now = build()
    total = len(rows)
    want = text.lower().strip()
    if want:
        bare = want.replace(':', '')
        def hit(r):
            macs = [r['gateway'], *(m['mote'] for m in r['_motes'])]
            return want in r['site'].lower() or any(want in m['site'].lower() for m in r['_motes']) \
                or bare in r['phone'] or any(bare in c.key(x) for x in macs)
        rows = [r for r in rows if hit(r)]
        loose = {m: r for m, r in loose.items() if want in company(r).lower() or bare in c.key(m)}
    if silent is not None:
        rows = [r for r in rows if r['motes'] and (r['last_mote_reading'] is None
                or now - r['last_mote_reading'] > dt.timedelta(hours=silent))]
        loose = {}

    print(f'ACS export {export}, ages counted from {stamp(now)}')
    line = '{:<17}  {:<32}  {:<24}  {:<12}  {:<16}  {:<16}  {}'
    print(line.format('GATEWAY', 'SITE', 'PHONE', 'VERSION', 'LAST UPDATE', 'LAST MOTE READ', 'MOTES <24H'))
    for r in rows:
        unsure = '?' if 'unconfirmed' in r['version_note'] else ''
        print(line.format(r['gateway'], r['site'][:32], r['phone'] or '-', (r['version'] or 'unknown') + unsure,
                          r['last_update'] or '-', stamp(r['last_mote_reading']) or '-',
                          f"{r['motes_24h']}/{r['motes']}"))
        if motes:
            for m in sorted(r['_motes'], key=lambda m: m['last_reading'] or dt.datetime.min, reverse=True):
                where = f" [{m['site']}]" if m['site'] != r['site'] else ''
                print(f"    {m['mote']}  {stamp(m['last_reading']) or 'not in any export':<17}  {m['alarm']:<15}  {m['description']}{where}")
    print(f'\n{len(rows)} of {total} gateways: {sum(bool(r["phone"]) for r in rows)} with a phone number, '
          f'{sum(r["version"] not in ("", "unknown") for r in rows)} with a version, '
          f'{sum(bool(r["last_mote_reading"]) for r in rows)} with a mote reading')
    print('"by DATE" = on that version by then, install date unknown.   "?" = a rollback was queued, result unconfirmed.')
    if loose:
        here = collections.defaultdict(set)
        for r in rows:
            for m in r['_motes']:
                here[m['site'].lower()].add(r['gateway'])
        print(f'\nACS motes with no known gateway ({len(loose)}); add them to the fleet workbook, then fleet.py import:')
        for m, r in sorted(loose.items(), key=lambda x: (company(x[1]).lower(), x[0])):
            near = sorted(here.get(company(r).lower(), ()))
            guess = f'same site has {", ".join(near[:3])}{" ..." if len(near) > 3 else ""} (unconfirmed)' if near else ''
            print(f'    {m}  {stamp(r["_t"]):<16}  {company(r)[:32]:<32}  {guess}')
    if save:
        _save(save, rows, loose, motes)


def _save(path, rows, loose, motes):
    cols = ['gateway', 'site', 'phone', 'phone_source', 'version', 'app_version', 'last_update', 'last_mote_reading', 'motes', 'motes_24h',
            'last_rest_post', 'version_note', 'phone_note']
    if motes:
        head = ['mote', 'mote_site', 'description', 'alarm', 'mote_last_reading']
        table = [{**r, 'mote': m['mote'], 'mote_site': m['site'], 'description': m['description'], 'alarm': m['alarm'],
                  'mote_last_reading': stamp(m['last_reading'])} for r in rows for m in r['_motes']]
        table += [{'mote': m, 'mote_site': company(r), 'description': (r.get('Description') or '').strip(),
                   'alarm': (r['AlarmType'] or '').strip(), 'mote_last_reading': stamp(r['_t'])} for m, r in loose.items()]
        cols = head + cols
    else:
        table = [dict(r) for r in rows]
    for r in table:
        r['last_mote_reading'] = stamp(r.get('last_mote_reading'))
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols, extrasaction='ignore', restval='')
        w.writeheader()
        w.writerows(table)
    print(f'\nSaved {len(table)} rows to {path}')
