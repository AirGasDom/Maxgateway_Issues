import sys,re,glob,os,urllib.parse,datetime as dt
src,out=sys.argv[1],sys.argv[2]
rows={}
for f in sorted(glob.glob(src+"/archived/log.txt_*"))+[src+"/log.txt"]:
    for line in open(f,errors="replace"):
        d=urllib.parse.unquote(line.strip())
        m=re.search(r'"RSSI":"(-?\d+)","DateTime":"(.+?)"',d)
        if m:
            t=dt.datetime.strptime(m.group(2),"%a %b %d %H:%M:%S UTC %Y")
            rows[t]=(m.group(1),os.path.basename(f))
with open(out+"/rssi_6h.csv","w") as o:
    o.write("utc,rssi_pct,source\n")
    for t in sorted(rows): o.write(f"{t:%Y-%m-%d %H:%M:%S},{rows[t][0]},{rows[t][1]}\n")
# minute signal log
pat=re.compile(r'^(\d\d/\d\d \d\d:\d\d:\d\d) ofono=(\S*) qmi=\[(.*?)\] ppp0=(.*?) app=')
with open(out+"/signal_1min.csv","w") as o:
    o.write("utc,ofono_strength,rsrq_db,rsrp_dbm,snr_db,ppp0,source\n")
    for line in open(src+"/archived/rssi_sampler.csv_Wed_Dec_9_00_05_56.txt"):
        p=line.strip().split(",")
        if p[0].startswith("2026"): o.write(f"{p[0].replace('T',' ')},{p[2]},{p[4]},{p[5]},{p[6]},,rssi_sampler\n")
    for line in open(src+"/test_signal.log"):
        m=pat.match(line)
        if not m: continue
        q=re.findall(r'(-?[\d.]+) dBm?|(-?[\d.]+) dB',m.group(3))
        nums=re.findall(r'-?[\d.]+',m.group(3))
        rsrq,rsrp,snr=(nums+["","",""])[:3]
        t=dt.datetime.strptime("2026/"+m.group(1),"%Y/%m/%d %H:%M:%S")
        ppp="up" if "mtu" in m.group(4) else m.group(4)
        o.write(f"{t:%Y-%m-%d %H:%M:%S},{m.group(2)},{rsrq},{rsrp},{snr},{ppp},test_signal.log\n")
