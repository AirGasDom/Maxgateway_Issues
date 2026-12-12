import json,sys,os,re,urllib.parse,base64
from datetime import datetime
d=sys.argv[1]
def pdt(s):
    s=re.sub(r'\s+',' ',re.sub(r' (?:[A-Z]{2,5}|[+-]\d{2,4}) (\d{4})$',r' \1',s.strip()))
    try: return datetime.strptime(s,'%a %b %d %H:%M:%S %Y')
    except: return None
for fn in sorted(os.listdir(d)):
    gw=fn[:-5].replace('CellConcentrator-',''); txt=open(os.path.join(d,fn)).read()
    try: rows=json.loads(txt)
    except: print(gw,'ERR',txt.split(':')[-1].strip()[:40],'','','','',sep='\t'); continue
    rows.sort(key=lambda r:r['id'])
    last=''; lastid=rows[-1]['id'] if rows else 0; ver={}; verid=0
    for r in rows:
        c=urllib.parse.unquote(r.get('content',''))
        m=re.search(r'"DateTime"\s*:\s*"([^"]+)"',c)
        if m:
            t=pdt(m.group(1))
            if t: last=t.strftime('%Y-%m-%d %H:%M'); lastraw=m.group(1)
        blob=c
        for m in re.finditer(r'"stdout_b64"\s*:\s*"([^"]*)"',c):
            try: blob+=base64.b64decode(m.group(1)).decode(errors='replace')
            except: pass
        for p in ('concentrator','diagnostic-app','remote-command'):
            m=list(re.finditer(p+r'-(\d[\w.\-]*?)\.(?:cortexa|armv|aarch|noarch|core|mx)',blob))
            if m: ver[p]=m[-1].group(1); verid=r['id']
    print(gw,len(rows),last,ver.get('concentrator',''),ver.get('diagnostic-app',''),ver.get('remote-command',''),lastid,verid,sep='\t')
