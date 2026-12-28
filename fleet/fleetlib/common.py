"""Paths and small helpers shared by the fleet commands."""
import csv
import datetime as dt
import os

FLEET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSIONS = os.path.join(FLEET, 'versions')
WEB_DATA = os.path.join(os.path.dirname(FLEET), 'web_data')
GATEWAYS_CSV = os.path.join(FLEET, 'fleet_gateways_sites.csv')
MOTES_CSV = os.path.join(FLEET, 'fleet_motes.csv')
SITES_CSV = os.path.join(FLEET, 'concentrator_site_motes.csv')
VERSIONS_CSV = os.path.join(VERSIONS, 'gateway_versions.csv')
ACS_TIME = '%m/%d/%Y %I:%M %p'      # CurrentDate in ACS exports
NO_VERSION = ('unknown', 'not in version sheet')


def key(gateway):
    """'00:10:EC:02:22:41' -> '0010ec022241'"""
    return gateway.strip().lower().replace(':', '')


def mac(k):
    """'0010ec022241' -> '00:10:EC:02:22:41'"""
    return ':'.join(k[i:i + 2] for i in range(0, 12, 2)).upper()


def read_csv(path, encoding='utf-8'):
    with open(path, newline='', encoding=encoding) as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read_tsv(name):
    """Rows of versions/<name> as lists of fields."""
    with open(os.path.join(VERSIONS, name), encoding='utf-8') as f:
        return [line.rstrip('\n').split('\t') for line in f if line.strip()]


def excel_date(v):
    """Excel serial number -> 'YYYY-MM-DD', or '' if it isn't one."""
    try:
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))).isoformat()
    except (TypeError, ValueError, OverflowError):
        return ''
