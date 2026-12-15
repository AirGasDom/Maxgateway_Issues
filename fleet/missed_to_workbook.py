"""Put an ACS missed-readings export into the fleet workbook, in place.

Usage: python3 fleet/missed_to_workbook.py <workbook.xlsx> <missed_readings.csv>   (needs openpyxl)
- conc-motes: column "Last reading (missed)" (H, or wherever it already is) = the export's CurrentDate for each mote
  in the export, blank for the rest. Rows are matched on Mote (column B) = CellPhoneNumber.
- missed-readings sheet (replaced if present): every export row plus Concentrator, ConcentratorVersion,
  VersionUpdated, VersionNote from add_versions.version().
"""
import copy, csv, datetime as dt, os, sys
import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Font
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_versions import m2g, version, NEW

HEAD = 'Last reading (missed)'
wbp, csvp = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(csvp, newline='')))
src = f'{os.path.basename(csvp)} (ACS export, {len(rows)} rows, AlarmType "Missed Readings")'

def when(s):
    for f in ('%m/%d/%Y %I:%M %p', '%m/%d/%Y', '%Y-%m-%d'):
        try:
            return dt.datetime.strptime(s.strip(), f)
        except ValueError:
            pass
    return s.strip() or None

def num(s):
    try:
        return float(s) if s.strip() not in ('',) else None
    except ValueError:
        return s.strip() or None

wb = openpyxl.load_workbook(wbp)
ws = wb['conc-motes']
hdr = [c.value for c in ws[1]]
col = hdr.index(HEAD) + 1 if HEAD in hdr else next(i for i in range(5, ws.max_column + 2) if not ws.cell(1, i).value)
h = ws.cell(1, col, HEAD)
h.font, h.fill, h.border, h.alignment = (copy.copy(x) for x in (ws['D1'].font, ws['D1'].fill, ws['D1'].border, ws['D1'].alignment))
h.comment = Comment(f'CurrentDate (last reading) from {src}. Blank = mote not in that export.', 'Claude')
last = {r['CellPhoneNumber'].strip().upper(): when(r['CurrentDate']) for r in rows}
hit = 0
for r in range(2, ws.max_row + 1):
    m = (ws.cell(r, 2).value or '').strip().upper()
    c = ws.cell(r, col)
    c.value = last.get(m) if m else None
    c.font = copy.copy(ws.cell(r, 4).font)
    if isinstance(c.value, dt.datetime):
        c.number_format = 'yyyy-mm-dd hh:mm'; hit += 1
ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20

if 'missed-readings' in wb.sheetnames:
    del wb['missed-readings']
ms = wb.create_sheet('missed-readings')
fields = list(rows[0].keys()) + [c for c in NEW if c not in rows[0]]
DATES, NUMS = {'CurrentDate', 'ProvisionDate', 'DeliveryDate'}, {'Value', 'DaysToEmpty'}
ms.append(fields)
for c in ms[1]:
    c.font = Font(name='Arial', bold=True)
for r in rows:
    g = m2g.get(r['CellPhoneNumber'].strip().upper(), '')
    v, d, note = version(g)
    extra = dict(zip(NEW, (g, v, (when(d) if d and '/' not in d else d), note)))
    vals = []
    for f in fields:
        x = extra[f] if f in extra else r[f]
        vals.append(when(x) if f in DATES and isinstance(x, str) else num(x) if f in NUMS else (x.strip() if isinstance(x, str) else x) or None)
    ms.append(vals)
for row in ms.iter_rows(min_row=2):
    for c in row:
        c.font = Font(name='Arial')
        if isinstance(c.value, dt.datetime):
            c.number_format = 'yyyy-mm-dd hh:mm' if fields[c.column - 1] in DATES else 'yyyy-mm-dd'
ms['A1'].comment = Comment(f'From {src}; Concentrator/version columns added by fleet/missed_to_workbook.py on {dt.date.today()}.', 'Claude')
ms.freeze_panes = 'A2'
ms.auto_filter.ref = ms.dimensions
for i, f in enumerate(fields, 1):
    ms.column_dimensions[openpyxl.utils.get_column_letter(i)].width = 60 if f == 'VersionNote' else max(10, min(32, len(f) + 4))
wb.calculation.fullCalcOnLoad = True   # openpyxl drops cached formula values; Excel recalculates on open
wb.save(wbp)
print(f'conc-motes: {hit} motes dated in column {openpyxl.utils.get_column_letter(col)}; missed-readings sheet: {len(rows)} rows')
