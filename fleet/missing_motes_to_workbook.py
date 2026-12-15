"""Append motes that are in an ACS mote-status export but not on the conc-motes sheet, in place.

Usage: python3 fleet/missing_motes_to_workbook.py <workbook.xlsx> <motes_status.csv>   (needs openpyxl)
Rows match on Mote (column B) = CellPhoneNumber (case ignored). A new row gets the mote, CompanyName, address,
Version "unknown", a note and the export's latest CurrentDate (column H); Gateway stays blank because the export
does not name it. The note names the customer's gateway when the sheet has exactly one for that company (likely,
not confirmed). New rows are shaded light yellow. Re-running adds nothing for motes already on the sheet.
Also formats row 1 as a frozen header with a filter over the data.
"""
import copy, csv, datetime as dt, os, sys
from collections import defaultdict
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

HEADER = ['Gateway', 'Motes', 'Company', 'Address', 'Version', 'VersionDate', 'Notts', 'Last Readings']
wbp, csvp = sys.argv[1], sys.argv[2]
last = {}
for r in csv.DictReader(open(csvp, newline='')):
    m = r['CellPhoneNumber'].strip().upper()
    t = dt.datetime.strptime(r['CurrentDate'].strip(), '%m/%d/%Y %I:%M %p')
    if m and (m not in last or t > last[m][0]):
        last[m] = (t, r)

wb = openpyxl.load_workbook(wbp)
ws = wb['conc-motes']
end = max(r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value or ws.cell(r, 2).value)
on_sheet, gws = set(), defaultdict(set)
for r in range(2, end + 1):
    on_sheet.add((ws.cell(r, 2).value or '').strip().upper())
    if ws.cell(r, 1).value:
        gws[(ws.cell(r, 3).value or '').strip().lower()].add(ws.cell(r, 1).value)

fill = PatternFill('solid', fgColor='FFF2CC')
src = os.path.basename(csvp)
row = end
for m in sorted(set(last) - on_sheet, key=lambda m: (last[m][1]['CompanyName'].strip().lower(), m)):
    t, r = last[m]
    comp = r['CompanyName'].strip()
    addr = f"{r['StreetNumber'].strip()} {r['StreetName'].strip()} {r['City'].strip()}, {r['State'].strip()}, United States"
    g = sorted(gws.get(comp.lower(), ()))
    note = f'Mote not in fleet list; added from {src}. Gateway unknown'
    if comp.lower() == 'test company':
        note += '.'
    elif len(g) == 1:
        note += f'; same customer is on {g[0]} in this sheet (likely, unconfirmed).'
    elif g:
        note += f'; same customer has {len(g)} gateways in this sheet: {", ".join(g)}.'
    else:
        note += '; customer has no gateway in this sheet.'
    row += 1
    for c, v in enumerate([None, m, comp, addr, 'unknown', None, note, t], 1):
        cell, ref = ws.cell(row, c, v), ws.cell(2, c)
        cell.font, cell.alignment, cell.border = (copy.copy(x) for x in (ref.font, ref.alignment, ref.border))
        cell.number_format, cell.fill = ref.number_format, fill
    print('added', row, m, comp)

for i, n in enumerate(HEADER, 1):
    c = ws.cell(1, i, n)
    c.font = Font(name='Arial', size=9, bold=True, color='FFFFFF')
    c.fill = PatternFill('solid', fgColor='305496')
    c.border = Border(bottom=Side(style='thin', color='000000'))
    c.alignment = Alignment(horizontal='center', vertical='center')
ws.freeze_panes = 'A2'
ws.auto_filter.ref = f'A1:H{row}'
wb.calculation.fullCalcOnLoad = True   # openpyxl drops cached formula values; Excel recalculates on open
wb.save(wbp)
print(f'{row - end} motes added (rows {end + 1}-{row})' if row > end else 'no missing motes')
