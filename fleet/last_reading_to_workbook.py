"""Add last_reading_date to the conc-motes sheet from an ACS mote-status export, in place.

Usage: python3 fleet/last_reading_to_workbook.py <workbook.xlsx> <motes_status.csv>   (needs openpyxl)
Rows match on Mote (column B) = CellPhoneNumber (case ignored); value = the export's CurrentDate (latest if a mote
is listed more than once). Blank = mote not in the export. Goes in the column already headed last_reading_date (or Last Readings),
else the first empty column from E. Motes in the export but not in the sheet are printed.
"""
import copy, csv, datetime as dt, os, sys
import openpyxl
from openpyxl.comments import Comment

HEAD = 'last_reading_date'
ALIASES = (HEAD, 'Last Readings')   # header as renamed by hand in ConcentratorFleetVersion.xlsx
wbp, csvp = sys.argv[1], sys.argv[2]
last = {}
for r in csv.DictReader(open(csvp, newline='')):
    m = r['CellPhoneNumber'].strip().upper()
    t = dt.datetime.strptime(r['CurrentDate'].strip(), '%m/%d/%Y %I:%M %p')
    if m and (m not in last or t > last[m][0]):
        last[m] = (t, r['CompanyName'].strip(), r['AlarmType'].strip())

wb = openpyxl.load_workbook(wbp)
ws = wb['conc-motes']
hdr = [c.value for c in ws[1]]
have = [a for a in ALIASES if a in hdr]
col = hdr.index(have[0]) + 1 if have else next(i for i in range(5, ws.max_column + 2) if not ws.cell(1, i).value)
h = ws.cell(1, col, have[0] if have else HEAD)
h.font, h.fill, h.border, h.alignment = (copy.copy(x) for x in (ws['D1'].font, ws['D1'].fill, ws['D1'].border, ws['D1'].alignment))
h.comment = Comment(f'CurrentDate (time of last reading) from {os.path.basename(csvp)}, ACS mote-status export '
                    f'({len(last)} motes). Blank = mote not in that export. Added by fleet/last_reading_to_workbook.py.', 'Claude')
seen = set()
for r in range(2, ws.max_row + 1):
    m = (ws.cell(r, 2).value or '').strip().upper()
    c = ws.cell(r, col)
    c.value = last[m][0] if m in last else None
    c.font = copy.copy(ws.cell(r, 4).font)
    c.number_format = 'yyyy-mm-dd hh:mm'
    if m in last:
        seen.add(m)
ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 20
wb.calculation.fullCalcOnLoad = True   # openpyxl drops cached formula values; Excel recalculates on open
wb.save(wbp)
print(f'{HEAD} in column {openpyxl.utils.get_column_letter(col)}: {len(seen)} of {len(last)} export motes matched')
for m in sorted(set(last) - seen, key=lambda m: last[m][1].lower()):
    print('not in sheet:', m, last[m][0].strftime('%Y-%m-%d %H:%M'), last[m][1], '|', last[m][2])
