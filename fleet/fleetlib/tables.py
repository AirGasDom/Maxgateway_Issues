"""Build the fleet tables: workbook -> fleet_gateways_sites.csv + fleet_motes.csv -> concentrator_site_motes.csv."""
import collections
import csv
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

from . import common as c
from .corrections import CONFIRMED, VERSION_SHEET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}


def read_xlsx(path):
    """{sheet name: rows} with raw cell values (dates stay Excel serial numbers). No openpyxl needed."""
    text = '{%s}t' % NS['m']
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        shared = [''.join(t.text or '' for t in si.iter(text))
                  for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS)]
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}

    def column(ref):
        n = 0
        for ch in re.match(r'[A-Z]+', ref).group():
            n = n * 26 + ord(ch) - 64
        return n - 1

    sheets = {}
    for sh in ET.fromstring(z.read('xl/workbook.xml')).find('m:sheets', NS):
        target = rels[sh.get('{%s}id' % NS['r'])].lstrip('/')
        if not target.startswith('xl/'):
            target = 'xl/' + target
        rows = []
        for row in ET.fromstring(z.read(target)).iter('{%s}row' % NS['m']):
            r = {}
            for cell in row.findall('m:c', NS):
                v, t = cell.find('m:v', NS), cell.get('t')
                if t == 'inlineStr':
                    val = ''.join(x.text or '' for x in cell.iter(text))
                elif v is None:
                    continue
                else:
                    val = shared[int(v.text)] if t == 's' else v.text
                r[column(cell.get('r'))] = val
            if r:
                rows.append([r.get(i, '') for i in range(max(r) + 1)])
        sheets[sh.get('name')] = rows
    return sheets


def _records(sheets, name):
    if not sheets.get(name):
        sys.exit(f'no "{name}" sheet (or it is empty) in this workbook')
    head, *rows = sheets[name]
    return [dict(zip(head, r + [''] * (len(head) - len(r)))) for r in rows]


def import_workbook(path, out=None, sheets_dir=None):
    sheets = read_xlsx(path)
    if sheets_dir:
        os.makedirs(sheets_dir, exist_ok=True)
        for name, rows in sheets.items():
            with open(os.path.join(sheets_dir, name + '.csv'), 'w', newline='', encoding='utf-8') as f:
                csv.writer(f).writerows(rows)
    ver = {r['Gateway'].strip().lower(): r for r in _records(sheets, 'Version') if r['Gateway'].strip()}
    motes = _records(sheets, 'conc-motes')
    # "workbook add-missing" renames these two headers
    gw_col = 'Max Gateway' if motes and 'Max Gateway' in motes[0] else 'Gateway'
    mote_col = 'Mote' if motes and 'Mote' in motes[0] else 'Motes'

    gws = collections.defaultdict(lambda: {'motes': [], 'sites': collections.Counter()})
    for r in motes:
        k = c.key(r[gw_col])
        if not k:
            continue
        m, company, addr = r[mote_col].strip(), r['Company'].strip(), r['Address'].strip()
        if m:
            gws[k]['motes'].append((m, company, addr))
        if company:
            gws[k]['sites'][(company, addr)] += 1
    for k in ver:
        gws[k]      # gateways without motes get a row too
    for k, fix in VERSION_SHEET.items():
        ver[k] = {**ver.get(k, {}), **fix}

    def field(k, name):
        return ver.get(k, {}).get(name, '') or ''

    gw_rows, mote_rows = [], []
    for k in sorted(gws):
        sites = gws[k]['sites'].most_common()
        main, addr = sites[0][0] if sites else ('', '')
        others = collections.Counter()
        for (company, _), n in sites:
            if company != main:
                others[company] += n
        gw_rows.append({
            'gateway': c.mac(k), 'device_id': 'CellConcentrator-' + k,
            'rpm_concentrator': field(k, 'rpm_concentrator') or c.NO_VERSION[k not in ver],
            'app': field(k, 'App'), 'activity': field(k, 'Activity'), 'last_rest': c.excel_date(field(k, 'Last REST')),
            'version_as_of': c.excel_date(field(k, 'Version as of')), 'version_sheet_site': field(k, 'Site'),
            'motes': len(gws[k]['motes']), 'main_company': main, 'main_address': addr,
            'other_companies': '; '.join(f'{name} ({n})' for name, n in others.most_common()), 'flag': field(k, 'Flag')})
        for m, company, a in sorted(gws[k]['motes']):
            mote_rows.append({'mote': m, 'gateway': c.mac(k), 'company': company, 'address': a,
                              'gateway_rpm_concentrator': field(k, 'rpm_concentrator'),
                              'gateway_activity': field(k, 'Activity')})
    for default, rows in ((c.GATEWAYS_CSV, gw_rows), (c.MOTES_CSV, mote_rows)):
        name = os.path.basename(default)
        c.write_csv(os.path.join(out, name) if out else default, rows)
        print(name, len(rows))
    print('by activity', dict(collections.Counter(r['activity'] or 'no REST/version row' for r in gw_rows)))
    print('in version sheet, no motes:', sum(r['motes'] == 0 for r in gw_rows))
    print('motes on active ≤2wk gateways:', sum(r['motes'] for r in gw_rows if r['activity'] == 'Active ≤2 wk'))
    if not out:
        build_sites()


def build_sites():
    """One row per concentrator: site(s), current version, phone and motes -> concentrator_site_motes.csv.

    Version: corrections.CONFIRMED, else the REST record if there is one, else the workbook.
    """
    motes = collections.defaultdict(list)
    for m in c.read_csv(c.MOTES_CSV):
        motes[m['gateway']].append(m)
    rest = {r['gateway']: r for r in c.read_csv(c.VERSIONS_CSV)}
    out = []
    for g in c.read_csv(c.GATEWAYS_CSV):
        k = c.key(g['gateway'])
        r = rest.get(k[-6:], {}) if k.startswith('0010ec') else {}
        ver, src, note = re.sub(r'\s*\(.*\)', '', r.get('concentrator', '')).strip(), 'REST', g['flag']
        if not ver:
            ver, src = g['rpm_concentrator'], 'workbook 12/08'
        if k in CONFIRMED:
            ver, _, note = CONFIRMED[k]
            src = 'REST job (after 12/12)'
        ms = motes[g['gateway']]
        sites = collections.Counter(m['company'] for m in ms if m['company'])
        out.append({
            'concentrator': g['gateway'], 'site': g['main_company'] or r.get('site', '') or g['version_sheet_site'],
            'address': g['main_address'],
            'other_sites': '; '.join(f'{name} ({n})' for name, n in sites.most_common()[1:]),
            'version': ver, 'version_source': src, 'phone': r.get('phone', ''),
            'last_post': r.get('last_post', '') or g['last_rest'], 'activity': g['activity'],
            'mote_count': len(ms), 'motes': '; '.join(m['mote'] for m in ms), 'note': note})
    out.sort(key=lambda x: (x['site'].lower() or '~', x['concentrator']))
    c.write_csv(c.SITES_CSV, out)
    print(f"{os.path.basename(c.SITES_CSV)}: {len(out)} concentrators, {sum(x['mote_count'] for x in out)} motes, "
          f"{sum(x['version_source'] != 'workbook 12/08' for x in out)} with REST version")
