"""Add Concentrator version / Version updated / Version note to the conc-motes sheet of a fleet workbook, in place.

Usage: python3 fleet/conc_motes_versions.py "<Concentrator Fleet Versions>.xlsx"   (needs openpyxl)
The version for each row's Max Gateway (column A) comes from add_versions.version(): see that file for sources.
Writes columns E:G (or the columns already headed that way); other sheets and columns are left as they are.
"""
import copy, datetime as dt, os, sys
import openpyxl
from openpyxl.comments import Comment
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_versions import version

HEAD = ['Concentrator version', 'Version updated', 'Version note']
SRC = ('Added 2026-12-14 from the fleet REST records (refreshed 12/12), the 12/11 rollback results and the '
       'test-unit jobs of 12/14; else the Version sheet (12/08). Built by fleet/conc_motes_versions.py. '
       '"unknown" = no version on record anywhere.')

def as_date(s):
    try:
        return dt.datetime.strptime(s, '%Y-%m-%d')
    except ValueError:
        return s or None   # ranges like 2026-11-15/16 stay text

path = sys.argv[1]
wb = openpyxl.load_workbook(path)
ws = wb['conc-motes']
hdr = [c.value for c in ws[1]]
col = hdr.index(HEAD[0]) + 1 if HEAD[0] in hdr else 5          # E unless already present
for i, h in enumerate(HEAD):
    c = ws.cell(1, col + i, h)
    c.font, c.fill, c.border, c.alignment = (copy.copy(x) for x in (ws['D1'].font, ws['D1'].fill, ws['D1'].border, ws['D1'].alignment))
ws.cell(1, col).comment = Comment(SRC, 'Claude')
n = known = 0
for row in range(2, ws.max_row + 1):
    g = (ws.cell(row, 1).value or '').strip().upper()
    if not g:
        continue
    v, d, note = version(g)
    for i, val in enumerate((v, as_date(d), note)):
        c = ws.cell(row, col + i, val)
        ref = ws.cell(row, 4)
        c.font, c.alignment = copy.copy(ref.font), copy.copy(ref.alignment)
        if i == 1 and isinstance(val, dt.datetime):
            c.number_format = 'yyyy-mm-dd'
    n += 1; known += v not in ('', 'unknown')
L = openpyxl.utils.get_column_letter
for i, w in enumerate((20, 16, 70)):
    ws.column_dimensions[L(col + i)].width = w
wb.calculation.fullCalcOnLoad = True   # openpyxl drops cached formula values; Excel recalculates on open
wb.save(path)
print(f'{n} rows, {known} with a known version, columns {L(col)}:{L(col + 2)}')
