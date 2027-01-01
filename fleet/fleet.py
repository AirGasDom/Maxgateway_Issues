#!/usr/bin/env python3
"""Fleet tables, gateway versions, workbook updates and outage status, in one command.

  python3 fleet/fleet.py                                   menu
  python3 fleet/fleet.py acs [EXPORT.csv]                  download/update the ACS sites and motes
  python3 fleet/fleet.py gateways [TEXT] [--motes]         gateways: phone, version, last update, last mote reading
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
Nothing here sends a job to a gateway. Only refresh (read-only REST) and acs (opens your browser) use the network.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python3 -I leaves this out


MENU = """
MaxGateway fleet
  1  Download/update ACS sites (opens ACS in your browser)
  2  Update gateway versions from REST (~6 min)
  3  Gateways: phone, version, last update, last mote reading
  4  Look up a site, gateway, mote or phone number
  5  Gateways with no mote reading in 24 h
  6  Save gateways and motes to a CSV file
  7  Which sites are down
  q  Quit"""


def menu():
    def ask(text):
        try:
            return input(text).strip()
        except EOFError:
            print()
            return 'q'

    while True:
        print(MENU)
        pick = ask('> ').lower()
        if pick in ('q', 'quit', 'exit'):
            return
        args = {'1': ['acs'], '2': ['refresh'], '3': ['gateways'], '5': ['gateways', '--silent', '24'],
                '7': ['status']}.get(pick)
        if pick == '4':
            text = ask('Site, MAC or phone: ')
            args = ['gateways', '--motes', '--', text] if text else None
        elif pick == '6':
            args = ['gateways', '--motes', '--csv', ask('File [gateways.csv]: ') or 'gateways.csv']
        if not args:
            continue
        try:
            main(args)
        except SystemExit as e:             # a command's own error message; stay in the menu
            if isinstance(e.code, str):
                print(e.code)
        except KeyboardInterrupt:
            print('\nStopped.')
        except OSError as e:
            print(e)


def main(argv):
    if not argv:
        return menu()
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
    p = sub.add_parser('acs', help='download/update the ACS sites and motes',
                       description='Opens ACS, waits for the dashboard export to be downloaded, checks it and files it in web_data/.')
    p.add_argument('export', nargs='?', help='file this export instead of waiting for a download')
    p.add_argument('--downloads', metavar='DIR', help='folder the browser saves to')
    p.add_argument('--wait', type=float, default=10, metavar='MIN', help='minutes to wait (default 10)')
    p.add_argument('--no-browser', action='store_true', help='only wait; do not open ACS')
    p.add_argument('--force', action='store_true', help='accept an export with under half the usual motes')
    p = sub.add_parser('gateways', help='gateways: phone, version, last update, last mote reading')
    p.add_argument('text', nargs='?', default='', help='only this site, gateway or mote MAC (or part of it), or phone')
    p.add_argument('--motes', action='store_true', help='list the motes under each gateway')
    p.add_argument('--silent', type=float, metavar='HOURS', help='only gateways with no mote reading for this long')
    p.add_argument('--csv', metavar='OUT.csv', help='also save the result (one row per mote with --motes)')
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

    if a.cmd == 'acs':
        from fleetlib import acs
        acs.update(a.export, a.downloads, a.wait, not a.no_browser, a.force)
    elif a.cmd == 'gateways':
        from fleetlib import gateways
        gateways.show(a.text, a.motes, a.silent, a.csv)
    elif a.cmd == 'import':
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
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        sys.exit('\nStopped.')
    except BrokenPipeError:                 # piped into head or a closed pager
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
