"""Bring a new ACS dashboard export into web_data/ and say what changed.

The ACS login has a reCAPTCHA, so a person has to log in and click export: this opens the page, waits for the
file to land in the downloads folder, checks it and copies it to web_data/, where the other commands find it.
"""
import datetime as dt
import glob
import os
import shutil
import subprocess
import sys
import time
import webbrowser

from . import common as c
from .status import file_time, load_export

URL = os.environ.get('ACS_URL', 'https://bam.airgas-rd.com/RDTelemetry/')
RECENT = 3600       # an export downloaded this many seconds ago is used without asking for a new one


def downloads_dir():
    try:
        d = subprocess.run(['xdg-user-dir', 'DOWNLOAD'], capture_output=True, text=True).stdout.strip()
    except OSError:
        d = ''
    return d if os.path.isdir(d) else os.path.expanduser('~/Downloads')


def current_export():
    files = glob.glob(os.path.join(c.WEB_DATA, 'Dashboard_*.csv'))
    return max(files, key=file_time) if files else None


def _downloaded(folder, since):
    """Newest finished Dashboard*.csv in folder written after since, or None."""
    found = []
    for p in glob.glob(os.path.join(glob.escape(folder), 'Dashboard*.csv')):
        try:
            st = os.stat(p)
        except OSError:
            continue
        # Firefox keeps an empty file under the final name until the download is complete
        if st.st_size and st.st_mtime >= since and not glob.glob(glob.escape(p[:-4]) + '*.part'):
            found.append((st.st_mtime, p))
    return max(found)[1] if found else None


def _wait(folder, minutes):
    start = time.time()
    while time.time() - start < minutes * 60:
        p = _downloaded(folder, start - 1)
        if p:
            size = os.path.getsize(p)
            time.sleep(1)
            if os.path.exists(p) and os.path.getsize(p) == size:
                return p
        time.sleep(1)
    sys.exit(f'No new Dashboard*.csv in {folder} after {minutes:g} min. '
             'If it was saved elsewhere, run: fleet.py acs FILE.csv')


def _sites(motes):
    return {' '.join((r['CompanyName'] or '').split()) for r in motes.values()}


def update(path=None, folder=None, minutes=10, browser=True, force=False):
    """File an export (given, just downloaded, or awaited) in web_data/. Returns its new path."""
    folder = folder or downloads_dir()
    old = current_export()
    if not path:
        path = _downloaded(folder, time.time() - RECENT)
        if path and old and file_time(path) <= file_time(old):
            path = None             # already filed
        if path:
            print(f'Using the export just downloaded: {path}')
    if not path:
        if not os.path.isdir(folder):
            sys.exit(f'Downloads folder {folder} not found. Give it with --downloads.')
        print(f'1. Log in to ACS: {URL}\n2. Export the full dashboard (all sites) as CSV.\n'
              f'Waiting for it in {folder} (Ctrl-C to stop) ...', flush=True)
        if browser:
            webbrowser.open(URL)
        path = _wait(folder, minutes)
    if not os.path.isfile(path):
        sys.exit(f'{path}: no such file')

    name = os.path.basename(path)
    if not name.startswith('Dashboard_') or not name.endswith('.csv') or file_time(name) == dt.datetime.min:
        name = dt.datetime.fromtimestamp(os.path.getmtime(path)).strftime('Dashboard_%m-%d-%Y %H-%M-%S.csv')
    dest = os.path.join(c.WEB_DATA, name)
    new, _, _ = load_export(path, 24)       # exits if it isn't an ACS export
    print(f'{os.path.basename(path)}: {len(new)} motes at {len(_sites(new))} sites')
    if old and os.path.abspath(old) != os.path.abspath(dest):
        before, _, _ = load_export(old, 24)
        # A filtered export would silently become "the newest" for every other command
        if len(new) < len(before) / 2 and not force:
            sys.exit(f'Not filed: {os.path.basename(old)} has {len(before)} motes, so this looks like a filtered export. '
                     'Use --force to file it anyway.')
        if file_time(name) < file_time(old):
            print(f'Note: older than {os.path.basename(old)}, which stays the current export.')
        print(f'Compared with {os.path.basename(old)}:')
        for label, items in (('new sites', _sites(new) - _sites(before)), ('sites gone', _sites(before) - _sites(new)),
                             ('new motes', set(new) - set(before)), ('motes gone', set(before) - set(new))):
            print(f'  {label}: {len(items)}' + (f' ({"; ".join(sorted(items)[:8])}{" ..." if len(items) > 8 else ""})' if items else ''))
    if not os.path.exists(dest):
        shutil.copy2(path, dest)
        print(f'Saved to {dest}')
    elif os.path.abspath(path) != os.path.abspath(dest):
        with open(path, 'rb') as a, open(dest, 'rb') as b:
            same = a.read() == b.read()
        if not same:
            sys.exit(f'Not filed: a different {name} is already in web_data/.')
        print('Already in web_data/.')
    return dest
