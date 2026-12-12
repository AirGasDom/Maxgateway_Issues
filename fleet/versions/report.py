"""Gateway version report: site, version, last update date, last REST post.
Reads rec/, last.tsv, pkg.tsv, queued2.tsv, Version.csv and ../fleet_gateways_sites.csv; writes gateway_versions.csv.
Run via refresh.sh."""
import csv,subprocess,sys,re,os
from datetime import datetime
S=os.path.dirname(os.path.abspath(__file__))
FLEET='/home/dom/work/maxgateway/bugs/fleet/fleet_gateways_sites.csv'
site={};prev={}
for r in csv.DictReader(open(FLEET)):
    k=r['gateway'].replace(':','').lower()
    site[k]=r['main_company']; prev[k]=r['rpm_concentrator']
last={l.split('\t')[0]:l.rstrip('\n').split('\t') for l in open(S+'/last.tsv')}
import json,base64,urllib.parse
def status(job,g):
    """Find this job's result in the cached _write records (rec/<device>.json)."""
    try: rows=json.load(open(f"{S}/rec/CellConcentrator-{g}.json"))
    except Exception: return ''
    for r in rows:
        c=urllib.parse.unquote(r.get('content',''))
        if job not in c: continue
        try: j=json.loads(c)
        except Exception: continue
        if j.get('job_id')==job and j.get('kind')=='result':
            return 'COMPLETE\n--- stdout ---\n'+base64.b64decode(j.get('stdout_b64','')).decode(errors='replace')
    return ''
def d(s):
    s=re.sub(r' [A-Z]{2,5}(?= \d{4}$)','',s.strip())
    for f in ('%a %d %b %Y %I:%M:%S %p','%a %b %d %H:%M:%S %Y','%a %d %b %Y %H:%M:%S'):
        try: return datetime.strptime(s,f).strftime('%Y-%m-%d')
        except: pass
    return s
# last known update: exact (notes) > package-job record > first seen (workbook, upper bound)
from datetime import date,timedelta
upd={}
for r in csv.DictReader(open(S+'/Version.csv')):
    k='0010ec'+r['Short'].replace(':','').lower()
    if r['Version as of']: upd[k]=((date(1899,12,30)+timedelta(days=int(float(r['Version as of'])))).isoformat(),'on '+r['rpm_concentrator']+' by this date (first seen)','workbook')
for l in open(S+'/pkg.tsv'):
    g,rid,a,_,b,d1,d2=l.rstrip('\n').split('\t')
    upd[g]=('2026-11-15/16',a+' -> '+b+' (package job, rec '+rid+')','REST record')
NOTES={'0010ec022241':('2026-12-09','1.2.1-3 -> 1.2.0-4 downgrade (upgraded 1.2.0-4 -> 1.2.1-3 on 12/02)','findings'),
 '0010ec01e335':('2026-12-09','1.2.1-3 reinstalled (12/07 rolled back to 1.2.0-4, 12/08 upgraded to 1.2.1-3)','findings'),
 '0010ec0221f0':('2026-12-08','1.2.0-4 -> 1.1.7-r19 rollback','findings')}
upd.update(NOTES)
# phone numbers known before the SIM job answers: Telit pages, issue notes, gateways' own Phone_Number records
PHONES={'0010ec01e335':('5337449804','notes (bench SIM)'),'0010ec0221f0':('5776120327','Telit / rec 1781819'),
 '0010ec02225b':('5445235894','Telit'),'0010ec022241':('5253300151','Telit / notes'),'0010ec022234':('5448292971','Telit'),
 '0010ec020865':('5662871162','Phone_Number record'),'0010ec022219':('5005661494','Phone_Number record (earlier: 5332160230)')}
phjob={l.split()[0]:l.split()[1] for l in open(S+'/queued_phone.tsv') if len(l.split())>1}
def sim(g):
    o=status(phjob.get(g,'-'),g)
    if not o: return '',''
    n=re.search(r'SubscriberNumbers.*?array \[\s*(?:string "\+?1?(\d{10})")?',o,re.S)
    i=re.search(r'CardIdentifier.*?string "(\d+)',o,re.S)
    return (n.group(1) or 'not on SIM') if n else 'no answer from oFono', (i.group(1) if i else '')
rows=[]
for line in open(S+'/queued2.tsv'):
    g,job=line.split()
    o=status(job,g); res={}
    if 'COMPLETE' in o:
        out=o.split('--- stdout ---',1)[-1]
        for l in out.splitlines():
            m=re.match(r'(concentrator|diagnostic-app|remote-command) (\S+) (.+)',l)
            if m: res[m.group(1)]=(m.group(2),d(m.group(3)))
            m=re.match(r'package (\S+) is not installed',l)
            if m: res[m.group(1)]=('not installed','')
        state='answered'
    else: state='pending'
    L=last.get(g,['']*8)
    c=res.get('concentrator',('',''))
    ph,icc=sim(g)
    if not ph and g in PHONES: ph=PHONES[g][0]+' ('+PHONES[g][1]+')'
    elif ph and ph[0].isdigit(): ph+=' (SIM)'
    rows.append(dict(gateway=g[6:] if g.startswith('0010ec') else g, site=site.get(g,''), phone=ph, iccid=icc,
        concentrator=c[0] or ('1.2.0-4 (on record)' if g in upd and '-> 1.2.0-4' in upd[g][1] and not L[3] else '') or (L[3] and L[3]+' (on record)') or (prev.get(g,'') if prev.get(g,'') not in ('unknown','not in version sheet') else ''),
        updated=c[1], diagnostic_app='%s %s'%res.get('diagnostic-app',('','')), remote_command='%s %s'%res.get('remote-command',('','')),
        last_known_update=(c[1] or upd.get(g,('',))[0]), update_detail=('installed (rpm INSTALLTIME)' if c[1] else upd.get(g,('',''))[1]),
        last_post=L[2][:10], last_record_id=L[6], query=state))
rows.sort(key=lambda r:(r['last_record_id'] or '0').zfill(9),reverse=True)
w=csv.DictWriter(open(S+'/gateway_versions.csv','w',newline=''),fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(sum(r['query']=='answered' for r in rows),'answered of',len(rows))
