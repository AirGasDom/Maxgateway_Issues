import csv,sys,collections,datetime as dt
d,out=sys.argv[1],sys.argv[2]
cm=list(csv.DictReader(open(d+'/conc-motes.csv'))); ver={}
for r in csv.DictReader(open(d+'/Version.csv')):
    if (r['Gateway'] or '').strip(): ver[r['Gateway'].strip().lower()]=r
def xd(v):
    try: return (dt.date(1899,12,30)+dt.timedelta(days=int(float(v)))).isoformat()
    except: return ''
def mac(k): return ':'.join(k[i:i+2] for i in range(0,12,2)).upper()
g=collections.defaultdict(lambda:{'motes':[],'sites':collections.Counter()})
for r in cm:
    k=(r['Max Gateway'] or '').strip().lower().replace(':','')
    if not k: continue
    m=(r['Mote'] or '').strip(); c=(r['Company'] or '').strip(); a=(r['Address'] or '').strip()
    if m: g[k]['motes'].append((m,c,a))
    if c: g[k]['sites'][(c,a)]+=1
for k in ver: g[k]
# Corrections after the 12/08 Version sheet (sources: REST results and findings.txt)
OVR={'0010ec01e335':{'rpm_concentrator':'1.2.1-3','App':'V 1.01.08','Version as of':'46365','Flag':'Bench; 1.2.1-3 reinstalled 12/09 (REST result 1820603) for the signal-loss test'},
 '0010ec022241':{'rpm_concentrator':'1.2.0-4','App':'V 1.01.08','Version as of':'46365','Flag':'Downgraded 1.2.1-3 -> 1.2.0-4 on 12/09; RSSI_FIX and remote-command kept'},
 '0010ec0221f0':{'rpm_concentrator':'1.1.7-r19','App':'V 1.01.07','Version as of':'46364','Flag':'Rolled back 1.2.0-4 -> 1.1.7-r19 on 12/08 (REST result 1820484); quiet since 11-21; RSSI_FIX/remote-command removal unconfirmed'}}
for k,o in OVR.items(): ver[k]={**ver.get(k,{}),**o}
V=lambda k,f: (ver.get(k) or {}).get(f,'') or ''
gw_rows=[]
for k in sorted(g):
    v=g[k]; sites=v['sites'].most_common()
    gw_rows.append({'gateway':mac(k),'device_id':'CellConcentrator-'+k,'rpm_concentrator':V(k,'rpm_concentrator') or ('unknown' if k in ver else 'not in version sheet'),
      'app':V(k,'App'),'activity':V(k,'Activity'),'last_rest':xd(V(k,'Last REST')),'version_as_of':xd(V(k,'Version as of')),
      'version_sheet_site':V(k,'Site'),'motes':len(v['motes']),
      'main_company':sites[0][0][0] if sites else '','main_address':sites[0][0][1] if sites else '',
      'other_companies':'; '.join(f'{c} ({n})' for c,n in sum((collections.Counter({c:n}) for (c,a),n in sites[1:] if c!=sites[0][0][0]),collections.Counter()).most_common()),'flag':V(k,'Flag')})
mote_rows=[]
for k in sorted(g):
    for m,c,a in sorted(g[k]['motes']):
        mote_rows.append({'mote':m,'gateway':mac(k),'company':c,'address':a,'gateway_rpm_concentrator':V(k,'rpm_concentrator'),'gateway_activity':V(k,'Activity')})
for name,rows in (('fleet_gateways_sites.csv',gw_rows),('fleet_motes.csv',mote_rows)):
    w=csv.DictWriter(open(f'{out}/{name}','w',newline=''),fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows); print(name,len(rows))
c=collections.Counter((r['activity'] or 'no REST/version row') for r in gw_rows); print('by activity',dict(c))
print('in version sheet, no motes:',sum(1 for r in gw_rows if r['motes']==0))
print('motes on active ≤2wk gateways:',sum(r['motes'] for r in gw_rows if r['activity']=='Active ≤2 wk'))
