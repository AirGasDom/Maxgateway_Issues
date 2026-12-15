"""Append Concentrator, ConcentratorVersion, VersionUpdated, VersionNote to an ACS export keyed by mote MAC.

Usage: python3 -I fleet/add_versions.py missed_readings.csv [mote_column]   (default column: CellPhoneNumber)
Rewrites the file in place. Mote -> concentrator from fleet_motes.csv (workbook 12/08). Version, in order:
  1. 12/11 rollback result in REST (version 1.1.7-r19 from a record on/after 12/11, gateway in the rollback targets)
  2. versions/gateway_versions.csv (REST, 12/12): rpm install date, issue notes, package jobs, or "first seen"
  3. the workbook's Version sheet (12/08): date is when the version was read, not when it was installed
OVR (checked first): changes confirmed after the 12/12 refresh.
Import version(g) to reuse the lookup (fleet/conc_motes_versions.py does).
"""
import csv, os, sys
D = os.path.dirname(os.path.abspath(__file__))
V = f'{D}/versions'
FIRST_1211 = 1823403          # first REST record of 12/11 (22:41 RSSI, 00:00 CST)
NEW = ['Concentrator', 'ConcentratorVersion', 'VersionUpdated', 'VersionNote']

m2g = {r['mote'].strip().upper(): r['gateway'] for r in csv.DictReader(open(f'{D}/fleet_motes.csv'))}
wb = {r['gateway']: r for r in csv.DictReader(open(f'{D}/fleet_gateways_sites.csv'))}
gv = {r['gateway']: r for r in csv.DictReader(open(f'{V}/gateway_versions.csv'))}
last = {l.split('\t')[0]: l.rstrip('\n').split('\t') for l in open(f'{V}/last.tsv')}
rb = {l.split()[0] for l in open(f'{V}/rollback_targets.txt') if l.strip()}
# 12/11 rollback targets with no rollback result: why (commit 2d76a19, queued_rollback.tsv)
RB_FAILED = {'0010ec0221eb', '0010ec0221fb'}
RB_DELETED = {l.split()[0] for l in open(f'{V}/queued_rollback.tsv') if 'deleted' in l}
OVR = {'0010ec020858': ('1.1.7-r19', '2026-12-14', 'test unit: 1.2.1-3 -> 1.1.7-r19 -> 1.0.4-r51 -> 1.1.7-r19 on 12/14 (REST result 1825559)')}

def version(g):
    v, d, note = _version(g)
    k = g.replace(':', '').lower()
    if k in rb and d != '2026-12-11' and k not in OVR:
        why = ('12/11 rollback to 1.1.7-r19 failed' if k in RB_FAILED else
               '12/11 rollback job deleted before it ran (12/12)' if k in RB_DELETED else
               '12/11 rollback to 1.1.7-r19 queued, no result on record: version unconfirmed')
        note = f'{note}; {why}' if note else why
    return v, d, note

def _version(g):
    if not g:
        return '', '', 'mote not in fleet workbook'
    k = g.replace(':', '').lower()
    if k in OVR:
        return OVR[k]
    t = last.get(k)
    if t and k in rb and t[3] == '1.1.7-r19' and t[7].isdigit() and int(t[7]) >= FIRST_1211:
        return '1.1.7-r19', '2026-12-11', f'12/11 rollback from 1.2.0-4 (REST result {t[7]})'
    r = gv.get(k[-6:]) if k.startswith('0010ec') else None
    if r and r['concentrator'].strip():
        v = r['concentrator'].replace('(on record)', '').strip()
        d = r['updated'].strip() or r['last_known_update'].strip()
        return v, d, r['update_detail'].strip()
    w = wb.get(g, {})
    v = w.get('rpm_concentrator', '')
    if v and v not in ('unknown', 'not in version sheet'):
        return v, w.get('version_as_of', ''), 'version read on this date (workbook)'
    if r is not None:
        why = f" (on the REST account; last post {r['last_post']}, so it can't answer a version job)" if r['last_post'] else ''
    else:
        why = ' (not on the REST account)' if k.startswith('0010ec') else ' (not a 00:10:EC gateway; no REST access)'
    return 'unknown', '', 'no version on record' + why

def main():
    path = sys.argv[1]; col = sys.argv[2] if len(sys.argv) > 2 else 'CellPhoneNumber'
    with open(path, newline='') as f:
        rows = list(csv.DictReader(f))
    fields = list(rows[0].keys()); fields += [c for c in NEW if c not in fields]
    for r in rows:
        g = m2g.get(r[col].strip().upper(), '')
        r.update(zip(NEW, (g, *version(g))))
    with open(path, 'w', newline='') as f:
        f.write(','.join(fields) + '\n')  # header unquoted, rows quoted, as in the ACS export
        w = csv.DictWriter(f, fieldnames=fields, quoting=csv.QUOTE_ALL, lineterminator='\n'); w.writerows(rows)
    known = sum(1 for r in rows if r['ConcentratorVersion'] not in ('', 'unknown'))
    print(f'{len(rows)} rows, {known} with a known version')


if __name__ == '__main__':
    main()
