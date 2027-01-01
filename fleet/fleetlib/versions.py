"""Which version is a gateway on? The lookup behind annotate and the workbook commands.

Mote -> concentrator comes from fleet_motes.csv (workbook 12/08). Version, in order:
  1. corrections.CONFIRMED: changes confirmed after the 12/12 refresh
  2. 12/11 rollback result in REST (version 1.1.7-r19 from a record on/after 12/11, gateway in the rollback targets)
  3. versions/gateway_versions.csv (REST, 12/12): rpm install date, issue notes, package jobs, or "first seen"
  4. the workbook's Version sheet (12/08): date is when the version was read, not when it was installed
"""
import csv
import functools
import types

from . import common as c
from .corrections import CONFIRMED, ROLLBACK_FAILED, ROLLBACK_FIRST_ID

NEW = ['Concentrator', 'ConcentratorVersion', 'VersionUpdated', 'VersionNote']


@functools.lru_cache(maxsize=None)
def _data():
    return types.SimpleNamespace(
        gateway_of={r['mote'].strip().upper(): r['gateway'] for r in c.read_csv(c.MOTES_CSV)},
        workbook={r['gateway']: r for r in c.read_csv(c.GATEWAYS_CSV)},
        rest={r['gateway']: r for r in c.read_csv(c.VERSIONS_CSV)},
        last={t[0]: t for t in c.read_tsv('last.tsv')},
        targets={t[0].split()[0] for t in c.read_tsv('rollback_targets.txt')},
        deleted={t[0].split()[0] for t in c.read_tsv('queued_rollback.tsv') if 'deleted' in '\t'.join(t)})


def gateway_of(mote):
    return _data().gateway_of.get(mote.strip().upper(), '')


def version(g):
    """(version, date, note) for a gateway MAC."""
    v, d, note = _version(g)
    k = c.key(g)
    if k in _data().targets and d != '2026-12-11' and k not in CONFIRMED:
        why = ('12/11 rollback to 1.1.7-r19 failed' if k in ROLLBACK_FAILED else
               '12/11 rollback job deleted before it ran (12/12)' if k in _data().deleted else
               '12/11 rollback to 1.1.7-r19 queued, no result on record: version unconfirmed')
        note = f'{note}; {why}' if note else why
    return v, d, note


def _version(g):
    if not g:
        return '', '', 'mote not in fleet workbook'
    k, data = c.key(g), _data()
    if k in CONFIRMED:
        return CONFIRMED[k]
    t = data.last.get(k)
    if t and k in data.targets and t[3] == '1.1.7-r19' and t[7].isdigit() and int(t[7]) >= ROLLBACK_FIRST_ID:
        return '1.1.7-r19', '2026-12-11', f'12/11 rollback from 1.2.0-4 (REST result {t[7]})'
    r = data.rest.get(k[-6:]) if k.startswith('0010ec') else None
    if r and r['concentrator'].strip():
        v = r['concentrator'].replace('(on record)', '').strip()
        return v, r['updated'].strip() or r['last_known_update'].strip(), r['update_detail'].strip()
    w = data.workbook.get(g, {})
    v = w.get('rpm_concentrator', '')
    if v and v not in c.NO_VERSION:
        return v, w.get('version_as_of', ''), 'version read on this date (workbook)'
    if r is not None:
        why = f" (on the REST account; last post {r['last_post']}, so it can't answer a version job)" if r['last_post'] else ''
    else:
        why = ' (not on the REST account)' if k.startswith('0010ec') else ' (not a 00:10:EC gateway; no REST access)'
    return 'unknown', '', 'no version on record' + why


def annotate(path, column='CellPhoneNumber'):
    """Append the NEW columns to an ACS export keyed by mote MAC, in place."""
    rows = c.read_csv(path)
    fields = list(rows[0])
    fields += [f for f in NEW if f not in fields]
    for r in rows:
        g = gateway_of(r[column])
        r.update(zip(NEW, (g, *version(g))))
    with open(path, 'w', newline='', encoding='utf-8') as f:
        f.write(','.join(fields) + '\n')   # header unquoted, rows quoted, as in the ACS export
        csv.DictWriter(f, fieldnames=fields, quoting=csv.QUOTE_ALL, lineterminator='\n').writerows(rows)
    known = sum(r['ConcentratorVersion'] not in ('', 'unknown') for r in rows)
    print(f'{len(rows)} rows, {known} with a known version')
