#!/usr/bin/env python3
"""Fleet tables, gateway versions, workbook updates and outage status, in one command.

  python3 fleet/fleet.py status [EXPORT.csv] [...]         which sites are down (see: status --help)
  python3 fleet/fleet.py import WORKBOOK.xlsx              rebuild the fleet tables from the fleet workbook
  python3 fleet/fleet.py sites                             rebuild concentrator_site_motes.csv
  python3 fleet/fleet.py refresh [--no-fetch]              re-fetch REST records, rebuild the version tables
  python3 fleet/fleet.py annotate EXPORT.csv [COLUMN]      add concentrator/version columns to an ACS export
  python3 fleet/fleet.py workbook versions     WB.xlsx     conc-motes: version columns
  python3 fleet/fleet.py workbook missed       WB.xlsx MISSED.csv
  python3 fleet/fleet.py workbook last-reading WB.xlsx STATUS.csv
  python3 fleet/fleet.py workbook add-missing  WB.xlsx STATUS.csv

annotate and workbook edit the given file in place. Only workbook needs openpyxl.
Nothing here sends a job to a gateway; only refresh uses the network (read-only REST).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python3 -I leaves this out


def main():
    argv = sys.argv[1:]
    if argv[:1] == ['status']:          # has its own options and help
        from fleetlib import status
        return status.main(argv[1:])

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')
    sub.add_parser('status', help='which sites are down', add_help=False)
    p = sub.add_parser('import', help='rebuild the fleet tables from the workbook')
    p.add_argument('workbook')
    p.add_argument('--out', help='write the two workbook tables here instead of fleet/ (the site table is then not rebuilt)')
    p.add_argument('--sheets', metavar='DIR', help='also save every sheet as DIR/<sheet>.csv')
    sub.add_parser('sites', help='rebuild concentrator_site_motes.csv')
    p = sub.add_parser('refresh', help='re-fetch REST records and rebuild the version tables')
    p.add_argument('--no-fetch', action='store_true', help='only rebuild, from the records already in versions/rec/')
    p = sub.add_parser('annotate', help='add concentrator/version columns to an ACS export, in place')
    p.add_argument('export')
    p.add_argument('column', nargs='?', default='CellPhoneNumber', help='mote MAC column (default CellPhoneNumber)')
    p = sub.add_parser('workbook', help='update the fleet workbook, in place')
    ws = p.add_subparsers(dest='action', required=True, metavar='action')
    for name, text in (('versions', 'version columns on conc-motes'),
                       ('missed', '"Last reading (missed)" column and missed-readings sheet'),
                       ('last-reading', 'last_reading_date column'),
                       ('add-missing', 'append export motes that are not on conc-motes; format the header')):
        q = ws.add_parser(name, help=text)
        q.add_argument('workbook')
        if name != 'versions':
            q.add_argument('export')
    a = ap.parse_args(argv)

    if a.cmd == 'import':
        from fleetlib import tables
        tables.import_workbook(a.workbook, a.out, a.sheets)
    elif a.cmd == 'sites':
        from fleetlib import tables
        tables.build_sites()
    elif a.cmd == 'refresh':
        from fleetlib import rest
        rest.refresh(fetch=not a.no_fetch)
    elif a.cmd == 'annotate':
        from fleetlib import versions
        versions.annotate(a.export, a.column)
    elif a.cmd == 'workbook':
        from fleetlib import workbook
        if a.action == 'versions':
            workbook.versions(a.workbook)
        else:
            {'missed': workbook.missed, 'last-reading': workbook.last_reading,
             'add-missing': workbook.add_missing}[a.action](a.workbook, a.export)


if __name__ == '__main__':
    main()
