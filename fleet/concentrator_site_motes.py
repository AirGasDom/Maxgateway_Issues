"""One row per concentrator: site(s), current version, phone, and its motes.

Joins fleet_gateways_sites.csv + fleet_motes.csv (fleet workbook, 12/08) with versions/gateway_versions.csv
(REST, 12/12). Version: REST record if there is one, else the workbook. OVR: changes known after 12/12.
Usage: python3 -I fleet/concentrator_site_motes.py   -> fleet/concentrator_site_motes.csv
"""
import csv, collections, os, re
D = os.path.dirname(os.path.abspath(__file__))
OVR = {}  # 'xxxxxx' (last 6 hex of MAC) -> (version, note)

gws = list(csv.DictReader(open(f'{D}/fleet_gateways_sites.csv')))
motes = collections.defaultdict(list)
for m in csv.DictReader(open(f'{D}/fleet_motes.csv')):
    motes[m['gateway']].append(m)
rest = {r['gateway']: r for r in csv.DictReader(open(f'{D}/versions/gateway_versions.csv'))}

out = []
for g in gws:
    k = g['gateway'].replace(':', '').lower()[-6:]
    r = rest.get(k, {}) if g['gateway'].upper().startswith('00:10:EC') else {}
    ver = re.sub(r'\s*\(.*\)', '', r.get('concentrator', '')).strip()
    src = 'REST' if ver else 'workbook 12/08'
    if not ver:
        ver = g['rpm_concentrator']
    note = g['flag']
    if k in OVR:
        ver, n = OVR[k]; src = 'REST job (after 12/12)'; note = n
    ms = motes[g['gateway']]
    sites = collections.Counter(m['company'] for m in ms if m['company'])
    out.append({
        'concentrator': g['gateway'], 'site': g['main_company'] or r.get('site', '') or g['version_sheet_site'],
        'address': g['main_address'],
        'other_sites': '; '.join(f'{c} ({n})' for c, n in sites.most_common()[1:]),
        'version': ver, 'version_source': src, 'phone': r.get('phone', ''),
        'last_post': r.get('last_post', '') or g['last_rest'], 'activity': g['activity'],
        'mote_count': len(ms), 'motes': '; '.join(m['mote'] for m in ms), 'note': note})

out.sort(key=lambda x: (x['site'].lower() or '~', x['concentrator']))
with open(f'{D}/concentrator_site_motes.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'concentrators,', sum(x['mote_count'] for x in out), 'motes,',
      sum(1 for x in out if x['version_source'] != 'workbook 12/08'), 'with REST version')
