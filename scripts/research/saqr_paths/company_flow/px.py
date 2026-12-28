# سعرُ كلّ سهمٍ يوماً بيوم من تكافؤ الكول والبوت، وتقلّبُه المسعَّر التقريبيّ، لكلّ رمزٍ في الأرشيف
import duckdb,time; t=time.time()
c=duckdb.connect(); c.execute("set threads=2; set memory_limit='5GB'; set temp_directory='/tmp/saqr_lab/tmp'; attach '/tmp/saqr_lab/dolt/full/q.db' as z (read_only)")
c.execute("create temp table out(s varchar,dd integer,u double,str double,dte integer)")
for d0 in range(19723,20815,60):
    c.execute(f"""insert into out
    with m as (select s,dd,ee,k,max(case when c then (a+b)/2 end) cm,max(case when not c then (a+b)/2 end) pm from z.q where dd between {d0} and {d0+59} and a>0 and ee-dd between 10 and 60 group by 1,2,3,4),
    r as (select *,row_number() over (partition by s,dd order by abs(cm-pm)/greatest(k,1),ee) rn from m where cm is not null and pm is not null)
    select s,dd,k+cm-pm,(cm+pm)/k,ee-dd from r where rn=1""")
c.execute("copy (select * from out order by s,dd) to '/tmp/saqr_lab/px.parquet'")
print(c.execute("select count(*),count(distinct s),min(dd),max(dd) from out").fetchall(),round(time.time()-t))
