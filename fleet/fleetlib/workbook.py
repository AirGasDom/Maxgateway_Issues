"""Edit the fleet workbook in place (needs openpyxl). Re-running a command replaces its data, it doesn't duplicate it.

Rows on conc-motes are matched on Mote (column B) = CellPhoneNumber in the ACS export, case ignored.
"""
import collections
import copy
import datetime as dt
import os
import sys

try:
    import openpyxl
except ImportError:
    sys.exit('The workbook commands need openpyxl (pip install openpyxl; run without python3 -I if it is a user install).')
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as letter

from . import common as c
from .versions import NEW, gateway_of, version

VERSION_HEAD = ['Concentrator version', 'Version updated', 'Version note']
MISSED_HEAD = 'Last reading (missed)'
LAST_HEAD = 'last_reading_date'
LAST_ALIASES = (LAST_HEAD, 'Last Readings')   # header as renamed by hand in ConcentratorFleetVersion.xlsx
SHEET_HEAD = ['Gateway', 'Motes', 'Company', 'Address', 'Version', 'VersionDate', 'Notts', 'Last Readings']


# ---- shared ----

def _open(path):
    wb = openpyxl.load_workbook(path)
    return wb, wb['conc-motes']


def _save(wb, path):
    wb.calculation.fullCalcOnLoad = True   # openpyxl drops cached formula values; Excel recalculates on open
    wb.save(path)


def _style(cell, ref, *names):
    for n in names:
        setattr(cell, n, copy.copy(getattr(ref, n)))


def _find_column(ws, *names):
    """The column already headed with one of names, else None."""
    head = [x.value for x in ws[1]]
    return next((head.index(n) + 1 for n in names if n in head), None)


def _free_column(ws):
    return next(i for i in range(5, ws.max_column + 2) if not ws.cell(1, i).value)


def _heading(ws, col, text, comment=None):
    h = ws.cell(1, col, text)
    _style(h, ws['D1'], 'font', 'fill', 'border', 'alignment')
    if comment:
        h.comment = Comment(comment, 'Claude')


def _mote(ws, row):
    return (ws.cell(row, 2).value or '').strip().upper()


def _fill_dates(ws, col, dates):
    """Write {mote: datetime} into a column, blank for other motes. Returns the motes found."""
    seen = set()
    for r in range(2, ws.max_row + 1):
        m, cell = _mote(ws, r), ws.cell(r, col)
        cell.value = dates.get(m) if m else None
        _style(cell, ws.cell(r, 4), 'font')
        cell.number_format = 'yyyy-mm-dd hh:mm'
        if m and m in dates:
            seen.add(m)
    ws.column_dimensions[letter(col)].width = 20
    return seen


def _latest(path):
    """{mote: (time, row)}: the newest row per mote in an ACS mote-status export."""
    last = {}
    for r in c.read_csv(path, 'utf-8-sig'):
        m = r['CellPhoneNumber'].strip().upper()
        t = dt.datetime.strptime(r['CurrentDate'].strip(), c.ACS_TIME)
        if m and (m not in last or t > last[m][0]):
            last[m] = (t, r)
    return last


def _when(s):
    """Date text -> datetime; anything else (ranges like 2026-11-15/16) stays text, blank -> None."""
    s = s.strip()
    for f in (c.ACS_TIME, '%m/%d/%Y', '%Y-%m-%d'):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    return s or None


def _number(s):
    try:
        return float(s)
    except ValueError:
        return s.strip() or None


# ---- commands ----

def versions(path):
    """conc-motes: version, date and note for each row's gateway (column A)."""
    wb, ws = _open(path)
    col = _find_column(ws, VERSION_HEAD[0]) or 5
    for i, h in enumerate(VERSION_HEAD):
        _heading(ws, col + i, h, None if i else (
            'Added 2026-12-14 from the fleet REST records (refreshed 12/12), the 12/11 rollback results and the '
            'test-unit jobs of 12/14; else the Version sheet (12/08). Built by fleet/fleet.py workbook versions. '
            '"unknown" = no version on record anywhere.'))
    n = known = 0
    for row in range(2, ws.max_row + 1):
        g = (ws.cell(row, 1).value or '').strip().upper()
        if not g:
            continue
        v, d, note = version(g)
        for i, val in enumerate((v, _when(d), note)):
            cell = ws.cell(row, col + i, val)
            _style(cell, ws.cell(row, 4), 'font', 'alignment')
            if isinstance(val, dt.datetime):
                cell.number_format = 'yyyy-mm-dd'
        n += 1
        known += v not in ('', 'unknown')
    for i, w in enumerate((20, 16, 70)):
        ws.column_dimensions[letter(col + i)].width = w
    _save(wb, path)
    print(f'{n} rows, {known} with a known version, columns {letter(col)}:{letter(col + 2)}')


def missed(path, export):
    """conc-motes: last reading of each mote in a missed-readings export; the export itself on its own sheet."""
    rows = c.read_csv(export, 'utf-8-sig')
    src = f'{os.path.basename(export)} (ACS export, {len(rows)} rows, AlarmType "Missed Readings")'
    wb, ws = _open(path)
    col = _find_column(ws, MISSED_HEAD) or _free_column(ws)
    _heading(ws, col, MISSED_HEAD, f'CurrentDate (last reading) from {src}. Blank = mote not in that export.')
    hit = _fill_dates(ws, col, {r['CellPhoneNumber'].strip().upper(): _when(r['CurrentDate']) for r in rows})

    if 'missed-readings' in wb.sheetnames:
        del wb['missed-readings']
    ms = wb.create_sheet('missed-readings')
    fields = list(rows[0]) + [f for f in NEW if f not in rows[0]]
    dates, numbers = {'CurrentDate', 'ProvisionDate', 'DeliveryDate'}, {'Value', 'DaysToEmpty'}
    ms.append(fields)
    for cell in ms[1]:
        cell.font = Font(name='Arial', bold=True)
    for r in rows:
        g = gateway_of(r['CellPhoneNumber'])
        r = {**r, **dict(zip(NEW, (g, *version(g))))}
        ms.append([_when(r[f]) if f in dates or f == 'VersionUpdated' else
                   _number(r[f]) if f in numbers else r[f].strip() or None for f in fields])
    for row in ms.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name='Arial')
            if isinstance(cell.value, dt.datetime):
                cell.number_format = 'yyyy-mm-dd hh:mm' if fields[cell.column - 1] in dates else 'yyyy-mm-dd'
    ms['A1'].comment = Comment(f'From {src}; Concentrator/version columns added by fleet/fleet.py workbook missed '
                               f'on {dt.date.today()}.', 'Claude')
    ms.freeze_panes = 'A2'
    ms.auto_filter.ref = ms.dimensions
    for i, f in enumerate(fields, 1):
        ms.column_dimensions[letter(i)].width = 60 if f == 'VersionNote' else max(10, min(32, len(f) + 4))
    _save(wb, path)
    print(f'conc-motes: {len(hit)} motes dated in column {letter(col)}; missed-readings sheet: {len(rows)} rows')


def last_reading(path, export):
    """conc-motes: time of the last reading of every mote in a mote-status export. Lists export motes not on the sheet."""
    last = _latest(export)
    wb, ws = _open(path)
    col = _find_column(ws, *LAST_ALIASES)
    head = ws.cell(1, col).value if col else LAST_HEAD
    col = col or _free_column(ws)
    _heading(ws, col, head, f'CurrentDate (time of last reading) from {os.path.basename(export)}, ACS mote-status export '
             f'({len(last)} motes). Blank = mote not in that export. Added by fleet/fleet.py workbook last-reading.')
    seen = _fill_dates(ws, col, {m: t for m, (t, _) in last.items()})
    _save(wb, path)
    print(f'{head} in column {letter(col)}: {len(seen)} of {len(last)} export motes matched')
    for m in sorted(set(last) - seen, key=lambda m: (last[m][1]['CompanyName'].strip().lower(), m)):
        t, r = last[m]
        print('not in sheet:', m, t.strftime('%Y-%m-%d %H:%M'), r['CompanyName'].strip(), '|', r['AlarmType'].strip())


def add_missing(path, export):
    """Append export motes that aren't on conc-motes, shaded yellow, and format row 1 as a frozen, filtered header.

    The export doesn't name the gateway, so it stays blank; the note names the customer's only gateway if there is one.
    """
    last = _latest(export)
    wb, ws = _open(path)
    head = ws.cell(1, 8).value
    if head and head not in LAST_ALIASES:
        sys.exit(f'Column H is headed "{head}", but this command writes last readings there and would mislabel it. '
                 'Nothing changed. Move that column to I or later first.')
    end = max(r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value or ws.cell(r, 2).value)
    on_sheet, gateways = set(), collections.defaultdict(set)
    for r in range(2, end + 1):
        on_sheet.add(_mote(ws, r))
        if ws.cell(r, 1).value:
            gateways[(ws.cell(r, 3).value or '').strip().lower()].add(ws.cell(r, 1).value)

    yellow = PatternFill('solid', fgColor='FFF2CC')
    row = end
    for m in sorted(set(last) - on_sheet, key=lambda m: (last[m][1]['CompanyName'].strip().lower(), m)):
        t, r = last[m]
        company = r['CompanyName'].strip()
        addr = (f"{r['StreetNumber'].strip()} {r['StreetName'].strip()} {r['City'].strip()}, "
                f"{r['State'].strip()}, United States")
        g = sorted(gateways.get(company.lower(), ()))
        note = f'Mote not in fleet list; added from {os.path.basename(export)}. Gateway unknown'
        if company.lower() == 'test company':
            note += '.'
        elif len(g) == 1:
            note += f'; same customer is on {g[0]} in this sheet (likely, unconfirmed).'
        elif g:
            note += f'; same customer has {len(g)} gateways in this sheet: {", ".join(g)}.'
        else:
            note += '; customer has no gateway in this sheet.'
        row += 1
        for i, v in enumerate([None, m, company, addr, 'unknown', None, note, t], 1):
            cell, ref = ws.cell(row, i, v), ws.cell(2, i)
            _style(cell, ref, 'font', 'alignment', 'border')
            cell.number_format, cell.fill = ref.number_format, yellow
        print('added', row, m, company)

    for i, n in enumerate(SHEET_HEAD, 1):
        cell = ws.cell(1, i, n)
        cell.font = Font(name='Arial', size=9, bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='305496')
        cell.border = Border(bottom=Side(style='thin', color='000000'))
        cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = f'A1:H{row}'
    _save(wb, path)
    print(f'{row - end} motes added (rows {end + 1}-{row})' if row > end else 'no missing motes')
