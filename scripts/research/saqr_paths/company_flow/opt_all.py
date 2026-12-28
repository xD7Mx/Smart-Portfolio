# لكلّ شركةٍ متداولة وكلِّ يوم: عقدان (كولٌ وبوت) يناسبان محفظة 250$، وعقدٌ عند السعر بأيّ ثمن — بعرضه، وطلبُه في كلّ يومٍ من العشرة بعده
import duckdb,glob,os,sys,time,numpy as np,pandas as pd
SP="/tmp/saqr_lab"; t0=time.time(); lo,hi=int(sys.argv[1]),int(sys.argv[2])
c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='3GB'; set temp_directory='{SP}/tmp{lo}'; attach '{SP}/dolt/full/q.db' as z (read_only)")
c.execute(f"create temp table sp as select s,dd,u from read_parquet('{SP}/px.parquet')")
c.execute("create temp table cal as select dd,row_number() over (order by dd) i from (select dd from sp group by 1 having count(*)>600)")
o=[]; al=[]
for d0 in range(lo,hi,30):
    c.execute(f"""create or replace temp table g as select q.s,q.dd,q.ee,q.k,q.c,q.a,q.b,sp.u,case when q.c then q.k/sp.u-1 else 1-q.k/sp.u end m from z.q q join sp using(s,dd) where q.dd between {d0} and {d0+29} and q.a>0.2 and q.b>=.85*q.a and q.ee-q.dd between 10 and 35 and abs(q.k/sp.u-1)<.12""")
    c.execute("""create or replace temp table ch as
      select * from (select *,'A' kind,row_number() over (partition by s,dd,c order by abs(m),ee) rn from g where a between .5 and 2.4 and m between -.03 and .10) where rn=1
      union all select * from (select *,'C' kind,row_number() over (partition by s,dd,c order by abs(m),ee) rn from g where a>2.4 and ee-dd>=14 and m between -.03 and .03) where rn=1""")
    o.append(c.execute(f"""select ch.s,ch.dd,ch.c,ch.kind,ch.ee-ch.dd dte,ch.m,ch.a,ch.b,ch.u,b.i-a.i h,x.b bx from ch join z.q x on x.s=ch.s and x.ee=ch.ee and x.k=ch.k and x.c=ch.c and x.dd between {d0} and {d0+46} join cal a on a.dd=ch.dd join cal b on b.dd=x.dd where b.i between a.i+1 and a.i+10""").df())
    al.append(c.execute("select s,dd,c,kind,ee-dd dte,m,a,b,u from ch").df())
    print(d0,len(o[-1]),round(time.time()-t0),flush=True)
o=pd.concat(o); p=o.pivot_table(index=["s","dd","c","kind"],columns="h",values="bx").reset_index(); p.columns=[str(x) if not isinstance(x,int) else f"h{x}" for x in p.columns]
p=pd.concat(al).merge(p,on=["s","dd","c","kind"],how="left"); p.to_pickle(f"{SP}/opt_all_{lo}.pkl"); print("تمّ",len(p),round(time.time()-t0))
