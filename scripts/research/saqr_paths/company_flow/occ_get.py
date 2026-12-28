# ملفّاتُ حجم العقود اليوميّة لكلّ الرموز من المقاصة (نقطتُها المنشورة للمعالجة بالدفعات): كلُّ يومٍ مرّةً، ثلاثُ ثوانٍ بين الطلبين، ويتوقّف عند أوّل رفض
import csv,datetime as dt,gzip,io,os,subprocess,sys,time
D="/tmp/saqr_lab/occ/day"; U="https://marketdata.theocc.com/volume-query?reportDate=%s&format=csv&volumeQueryType=O&symbolType=ALL&reportType=D&accountType=ALL&productKind=OSTK&porc=BOTH"
d=dt.date(2026,12,24); end=dt.date(2025,1,2); bad=0; t0=time.time(); n=0
while d>=end:
    f=f"{D}/{d:%Y%m%d}.csv.gz"
    if d.weekday()<5 and not os.path.exists(f):
        r=subprocess.run(["curl","-sS","--compressed","-m","90","-w","\n%{http_code}",U%d.strftime("%Y%m%d")],capture_output=True); b,_,c=r.stdout.rpartition(b"\n")
        if c.strip()!=b"200": print("رُفض",d,c,r.stderr[:200],flush=True); bad+=1; time.sleep(60) if bad<2 else sys.exit("توقّف")
        else:
            bad=0; a={}
            for x in csv.reader(io.StringIO(b.decode("utf-8","replace"))):
                if len(x)>=7 and x[0].isdigit(): k=(x[1],x[3],x[4]); a[k]=a.get(k,0)+int(x[0])
            with gzip.open(f,"wt") as g: g.write("\n".join(f"{u},{t},{p},{q}" for (u,t,p),q in sorted(a.items())))
            n+=1
            if n<4 or n%25==0: print(d,len(b),len(a),round(time.time()-t0),"ث",flush=True)
            time.sleep(3)
    d-=dt.timedelta(1)
print("تمّ",n,flush=True)
