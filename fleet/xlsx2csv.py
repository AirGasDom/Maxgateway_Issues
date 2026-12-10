import sys, zipfile, re, csv, xml.etree.ElementTree as ET
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
z=zipfile.ZipFile(sys.argv[1]); out=sys.argv[2]
ss=[]
if 'xl/sharedStrings.xml' in z.namelist():
    for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',ns):
        ss.append(''.join(t.text or '' for t in si.iter('{%s}t'%ns['m'])))
rels={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
def col(ref):
    n=0
    for ch in re.match(r'[A-Z]+',ref).group(): n=n*26+ord(ch)-64
    return n-1
for sh in ET.fromstring(z.read('xl/workbook.xml')).find('m:sheets',ns):
    tgt=rels[sh.get('{%s}id'%ns['r'])].lstrip('/'); tgt=tgt if tgt.startswith('xl/') else 'xl/'+tgt
    rows=[]
    for row in ET.fromstring(z.read(tgt)).iter('{%s}row'%ns['m']):
        r={}
        for c in row.findall('m:c',ns):
            v=c.find('m:v',ns); t=c.get('t')
            if t=='inlineStr': val=''.join(x.text or '' for x in c.iter('{%s}t'%ns['m']))
            elif v is None: continue
            elif t=='s': val=ss[int(v.text)]
            else: val=v.text
            r[col(c.get('r'))]=val
        if r: rows.append([r.get(i,'') for i in range(max(r)+1)])
    p=f"{out}/{sh.get('name')}.csv"; csv.writer(open(p,'w',newline='')).writerows(rows); print(p,len(rows),'rows')
