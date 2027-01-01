"""Gateway phone numbers, best source first:

  1. gateway_versions.csv: the SIM's own answer, else corrections.PHONES
  2. the Telit export (web_data/telit_max_gateway.csv), SIM labelled with the gateway's MAC
  3. the serial-number list: gateway MAC -> SIM card number (ICCID) -> Telit export
"""
import collections
import csv
import glob
import os
import re

from . import common as c

MAC = re.compile(r'(?:[0-9A-F]{2}:){5}[0-9A-F]{2}|(?<![0-9A-F])[0-9A-F]{12}(?![0-9A-F])', re.I)


def _mac(text):
    m = MAC.search(text or '')
    return c.key(m.group()) if m else ''


def _serial_list():
    for path in glob.glob(os.path.join(c.WEB_DATA, '*Serial Number List*.csv')):
        with open(path, newline='', encoding='utf-8-sig') as f:
            for row in csv.reader(f):
                if len(row) > 6 and _mac(row[2]):
                    yield _mac(row[2]), row


def shipped_app():
    """{gateway key: app version on the serial-number list}: as shipped, often updated since."""
    return {k: row[6].strip() for k, row in _serial_list() if row[6].strip()}


def load():
    """{gateway key: (phone, source, note)}"""
    by_mac, by_iccid = collections.defaultdict(list), {}
    telit = os.path.join(c.WEB_DATA, 'telit_max_gateway.csv')
    if os.path.exists(telit):
        for r in c.read_csv(telit, 'utf-8-sig'):
            if r['MSISDN'].strip():
                by_iccid[r['ICCID'].strip()] = r
                if _mac(r['Custom3']):
                    by_mac[_mac(r['Custom3'])].append(r)
    out = {}
    for k, row in _serial_list():
        if row[4].strip() in by_iccid:
            out[k] = (by_iccid[row[4].strip()]['MSISDN'].strip(), 'serial list + Telit', '')
    for k, sims in by_mac.items():
        active = [r for r in sims if r['In Session'].strip() == 'Active'] or sims
        numbers = sorted({r['MSISDN'].strip() for r in active})
        out[k] = (' or '.join(numbers), 'Telit', 'several SIMs carry this MAC in Telit' if len(numbers) > 1 else '')
    for r in c.read_csv(c.VERSIONS_CSV):
        m = re.match(r'(\d{10})\s*\((.*)\)$', r['phone'].strip())
        if m:
            k = r['gateway'] if len(r['gateway']) == 12 else '0010ec' + r['gateway']
            other = out.get(k, ('', '', ''))[0]
            out[k] = (m.group(1), m.group(2),
                      f'Telit export says {other}' if other and m.group(1) not in other else '')
    return out
