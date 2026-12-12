import json,os,re,sys,base64,urllib.parse
from datetime import datetime
d=sys.argv[1]
def pdt(s):
    s=re.sub(r'\s+',' ',re.sub(r' (?:[A-Z]{2,5}|[+-]\d{2,4}) (\d{4})$',r' \1',s.strip()))
    try: return datetime.strptime(s,'%a %b %d %H:%M:%S %Y')
    except: return None
b=lambda x: base64.b64decode(x).decode(errors='replace').replace('concentrator-','').replace('.armv7vet2hf_neon','')
for fn in sorted(os.listdir(d)):
    try: rows=json.load(open(os.path.join(d,fn)))
    except: continue
    rows.sort(key=lambda x:x['id']); dts=[]
    for r in rows:
        c=urllib.parse.unquote(r['content'])
        m=re.search(r'"DateTime"\s*:\s*"([^"]+)"',c)
        if m and pdt(m.group(1)): dts.append((r['id'],pdt(m.group(1))))
    for r in rows:
        c=urllib.parse.unquote(r['content'])
        if 'stdout_b64' not in c: continue
        try: t=base64.b64decode(json.loads(c)['stdout_b64']).decode(errors='replace')
        except: continue
        if not t.startswith('MGWPKG1'): continue
        for l in t.splitlines():
            p=l.split('\t')
            if len(p)>=5 and p[0]=='V' and p[2]=='concentrator':
                before=[x for i,x in dts if i<r['id']]; after=[x for i,x in dts if i>r['id']]
                print(fn[17:29],r['id'],b(p[3]),'->',b(p[4]),(before[-1].strftime('%Y-%m-%d') if before else '?'),(after[0].strftime('%Y-%m-%d') if after else '?'),sep='\t')
