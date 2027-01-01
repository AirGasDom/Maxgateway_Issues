"""Refresh the version tables from the gateways' REST records (read-only).

versions/rec/<device>.json  -> last.tsv (newest post and versions on record), pkg.tsv (package-job results)
those + job lists + notes   -> gateway_versions.csv, then concentrator_site_motes.csv
"""
import base64
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import urllib.parse
from datetime import datetime

from . import common as c
from .corrections import PHONES, UPDATE_NOTES
from .tables import build_sites

REC = os.path.join(c.VERSIONS, 'rec')
MGW = os.environ.get('MGW_UNIFIED', '/home/dom/work/maxgateway/apps/mgw-unified')   # mgwctl.py; config in ~/.mgwctl
PACKAGES = ('concentrator', 'diagnostic-app', 'remote-command')
PREFIX = 'CellConcentrator-'


def refresh(fetch=True):
    if fetch:
        fetch_records()
    if not os.path.isdir(REC) or not any(n.endswith('.json') for n in os.listdir(REC)):
        sys.exit(f'No records in {REC}. Run refresh without --no-fetch.')
    records = _load()
    _write_tsv('last.tsv', [_last(g, rows, err) for g, rows, err in records])
    _write_tsv('pkg.tsv', [line for g, rows, err in records if not err for line in _package_jobs(g, rows)])
    _report({g: rows for g, rows, err in records if not err})
    build_sites()


def fetch_records():
    """Every gateway in targets.txt, 8 at a time; a second pass retries timeouts and errors."""
    if not os.path.isfile(os.path.join(MGW, 'mgwctl.py')):
        sys.exit(f'mgwctl.py not found in {MGW}. Set MGW_UNIFIED to its folder.')
    os.makedirs(REC, exist_ok=True)

    def path(g):
        return os.path.join(REC, f'{PREFIX}{g}.json')

    def get(g):
        with open(path(g), 'wb') as f:
            subprocess.run([sys.executable, 'mgwctl.py', '--insecure', 'records', '--device-id', f'{PREFIX}{g}_write'],
                           cwd=MGW, stdout=f, stderr=subprocess.STDOUT)

    def failed(g):
        with open(path(g), 'rb') as f:
            text = f.read()
        return not text or re.search(rb'^Error', text, re.M) is not None

    todo = targets = [t[0].strip() for t in c.read_tsv('targets.txt')]
    for _ in range(2):
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            list(pool.map(get, todo))
        todo = [g for g in todo if failed(g)]
    if len(todo) == len(targets):
        sys.exit('No gateway could be fetched (network, or ~/.mgwctl config?). Version tables left as they were.')
    if todo:
        print(f'{len(todo)} gateways could not be fetched:', ' '.join(todo), file=sys.stderr)


def _load():
    """[(gateway key, records by id, error text)]"""
    out = []
    for name in sorted(os.listdir(REC)):
        if not name.endswith('.json'):
            continue
        with open(os.path.join(REC, name), encoding='utf-8') as f:
            text = f.read()
        g = name[:-5].replace(PREFIX, '')
        try:
            rows = json.loads(text)
        except ValueError:
            out.append((g, [], text.split(':')[-1].strip()[:40] or 'empty'))
            continue
        for r in rows:
            r['content'] = urllib.parse.unquote(r.get('content', ''))
        out.append((g, sorted(rows, key=lambda r: r['id']), ''))
    return out


def _write_tsv(name, rows):
    with open(os.path.join(c.VERSIONS, name), 'w', encoding='utf-8') as f:
        f.writelines('\t'.join(map(str, r)) + '\n' for r in rows)


def _time(content):
    """The gateway's own clock in a record, or None."""
    m = re.search(r'"DateTime"\s*:\s*"([^"]+)"', content)
    if not m:
        return None
    s = re.sub(r' (?:[A-Z]{2,5}|[+-]\d{2,4}) (\d{4})$', r' \1', m.group(1).strip())
    try:
        return datetime.strptime(re.sub(r'\s+', ' ', s), '%a %b %d %H:%M:%S %Y')
    except ValueError:
        return None


def _decode(b64):
    return base64.b64decode(b64).decode(errors='replace')


def _last(g, rows, err):
    """last.tsv: gateway, records, last post, three package versions, last record id, id the versions came from."""
    if err:
        return [g, 'ERR', err, '', '', '', '']
    last, ver, ver_id = '', {}, 0
    for r in rows:
        t = _time(r['content'])
        if t:
            last = t.strftime('%Y-%m-%d %H:%M')
        blob = r['content']
        for m in re.finditer(r'"stdout_b64"\s*:\s*"([^"]*)"', r['content']):
            try:
                blob += _decode(m.group(1))
            except ValueError:
                pass
        for p in PACKAGES:
            found = re.findall(p + r'-(\d[\w.\-]*?)\.(?:cortexa|armv|aarch|noarch|core|mx)', blob)
            if found:
                ver[p], ver_id = found[-1], r['id']
    return [g, len(rows), last, *(ver.get(p, '') for p in PACKAGES), rows[-1]['id'] if rows else 0, ver_id]


def _package_jobs(g, rows):
    """pkg.tsv: concentrator changes reported by MGWPKG1 package jobs, with the posts before and after."""
    def clean(b64):
        return _decode(b64).replace('concentrator-', '').replace('.armv7vet2hf_neon', '')

    def day(t):
        return t.strftime('%Y-%m-%d') if t else '?'

    times = [(r['id'], t) for r in rows for t in [_time(r['content'])] if t]
    for r in rows:
        if 'stdout_b64' not in r['content']:
            continue
        try:
            text = _decode(json.loads(r['content'])['stdout_b64'])
        except (ValueError, KeyError, TypeError):
            continue
        if not text.startswith('MGWPKG1'):
            continue
        for line in text.splitlines():
            p = line.split('\t')
            if len(p) >= 5 and p[0] == 'V' and p[2] == 'concentrator':
                before = [t for i, t in times if i < r['id']]
                after = [t for i, t in times if i > r['id']]
                yield [g, r['id'], clean(p[3]), '->', clean(p[4]),
                       day(before[-1] if before else None), day(after[0] if after else None)]


def _job_output(rows, job):
    """stdout of a REST job, or None if it has not answered."""
    for r in rows:
        if job not in r['content']:
            continue
        try:
            j = json.loads(r['content'])
        except ValueError:
            continue
        if isinstance(j, dict) and j.get('job_id') == job and j.get('kind') == 'result':
            return _decode(j.get('stdout_b64', ''))
    return None


def _install_day(s):
    s = re.sub(r' [A-Z]{2,5}(?= \d{4}$)', '', s.strip())
    for f in ('%a %d %b %Y %I:%M:%S %p', '%a %b %d %H:%M:%S %Y', '%a %d %b %Y %H:%M:%S'):
        try:
            return datetime.strptime(s, f).strftime('%Y-%m-%d')
        except ValueError:
            pass
    return s


def _known_updates():
    """{gateway: (date, detail)}: exact (notes) > package-job record > first seen (workbook, upper bound)."""
    upd = {}
    for r in c.read_csv(os.path.join(c.VERSIONS, 'Version.csv')):
        if r['Version as of']:
            upd['0010ec' + c.key(r['Short'])] = (c.excel_date(r['Version as of']),
                                                 f"on {r['rpm_concentrator']} by this date (first seen)")
    for g, rid, old, _, new, _, _ in c.read_tsv('pkg.tsv'):
        upd[g] = ('2026-11-15/16', f'{old} -> {new} (package job, rec {rid})')
    upd.update({g: note[:2] for g, note in UPDATE_NOTES.items()})
    return upd


def _sim(rows, job):
    """(phone, iccid) from the SIM-number job (sim_number.sh)."""
    out = _job_output(rows, job) if job else None
    if out is None:
        return '', ''
    n = re.search(r'SubscriberNumbers.*?array \[\s*(?:string "\+?1?(\d{10})")?', out, re.S)
    i = re.search(r'CardIdentifier.*?string "(\d+)', out, re.S)
    return (n.group(1) or 'not on SIM') if n else 'no answer from oFono', i.group(1) if i else ''


def _report(records):
    """gateway_versions.csv: one row per gateway in queued2.tsv (the rpm install-time job)."""
    fleet = {c.key(r['gateway']): r for r in c.read_csv(c.GATEWAYS_CSV)}
    last = {t[0]: t for t in c.read_tsv('last.tsv')}
    upd = _known_updates()
    phone_job = {t[0]: t[1] for t in c.read_tsv('queued_phone.tsv') if len(t) > 1}
    out = []
    for g, job in (t[:2] for t in c.read_tsv('queued2.tsv')):
        rows = records.get(g, [])
        answer = _job_output(rows, job)
        pkg = {}
        for line in (answer or '').splitlines():
            m = re.match(r'(concentrator|diagnostic-app|remote-command) (\S+) (.+)', line)
            if m:
                pkg[m.group(1)] = (m.group(2), _install_day(m.group(3)))
            m = re.match(r'package (\S+) is not installed', line)
            if m:
                pkg[m.group(1)] = ('not installed', '')
        ver, installed = pkg.get('concentrator', ('', ''))
        seen = last.get(g, [''] * 8)
        day, detail = upd.get(g, ('', ''))
        if not ver:
            sheet = fleet.get(g, {}).get('rpm_concentrator', '')
            if seen[3]:
                ver = seen[3] + ' (on record)'
            elif '-> 1.2.0-4' in detail:
                ver = '1.2.0-4 (on record)'
            elif sheet not in c.NO_VERSION:
                ver = sheet
        phone, iccid = _sim(rows, phone_job.get(g))
        if not phone and g in PHONES:
            phone = '%s (%s)' % PHONES[g]
        elif phone[:1].isdigit():
            phone += ' (SIM)'
        out.append({
            'gateway': g[6:] if g.startswith('0010ec') else g, 'site': fleet.get(g, {}).get('main_company', ''),
            'phone': phone, 'iccid': iccid, 'concentrator': ver, 'updated': installed,
            'diagnostic_app': '%s %s' % pkg.get('diagnostic-app', ('', '')),
            'remote_command': '%s %s' % pkg.get('remote-command', ('', '')),
            'last_known_update': installed or day,
            'update_detail': 'installed (rpm INSTALLTIME)' if installed else detail,
            'last_post': seen[2][:10], 'last_record_id': seen[6], 'query': 'pending' if answer is None else 'answered'})
    out.sort(key=lambda r: (r['last_record_id'] or '0').zfill(9), reverse=True)
    c.write_csv(c.VERSIONS_CSV, out)
    print(sum(r['query'] == 'answered' for r in out), 'answered of', len(out))
