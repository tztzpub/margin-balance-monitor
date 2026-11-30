"""Supply official microcap observations, then refresh and build the private dashboard locally."""
import json
import subprocess
import os
import sys
from pathlib import Path


def main():
    # Reuse the production dashboard's authenticated RiceQuant cache. Credentials
    # and SSH access remain on the workstation, never in the public repository.
    export = """import pandas as pd,json,sys
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
sys.path.insert(0,"/mnt/data/experiments/behavioral_alpha_strategy/scripts")
from rq_source import query_csv
p=pd.read_parquet('/mnt/data/experiments/behavioral_alpha_strategy/state/display_benchmarks/microcap_daily.parquet').sort_values('date').tail(500)
payload={'code':'866006.RI','rows':[[str(d)[:10],float(c)] for d,c in p[['date','close']].itertuples(index=False,name=None)]}
now=datetime.now(ZoneInfo('Asia/Shanghai'))
end=now.date() if now.hour>=15 else now.date()-timedelta(days=1)
start=end-timedelta(days=45)
code=f"import rqdatac;rqdatac.init();df=rqdatac.get_price(['932000.INDX','000985.XSHG','866006.RI'],'{start}','{end}',frequency='1d',fields=['close'],adjust_type='none',expect_df=True).reset_index();df.to_csv('__OUTPUT__',index=False);print('MARGIN_INDEX_OK')"
f=query_csv(code,'MARGIN_INDEX_OK','margin_index.csv',timeout=60).to_pandas()
micro=dict(payload['rows'])
for d,c in f.loc[f.order_book_id=='866006.RI',['date','close']].itertuples(index=False,name=None):
    day=str(d)[:10]
    if day in micro and abs(micro[day]-float(c))>1e-6:
        raise ValueError(f'Microcap close differs from production cache on {day}')
    micro[day]=float(c)
payload['rows']=sorted(micro.items())
payload['indices']={key:{'code':code,'rows':[[str(d)[:10],float(c)] for d,c in f.loc[f.order_book_id==code,['date','close']].itertuples(index=False,name=None)]} for key,code in [('csi2000','932000.INDX'),('all','000985.XSHG')]}
series={'866006.RI':payload['rows'],**{v['code']:v['rows'] for v in payload['indices'].values()}}
missing=[key for key,rows in series.items() if rows and rows[-1][0]<str(end)]
if end==now.date() and missing:
    snap=f"import rqdatac as rq,pandas as pd;rq.init();pd.DataFrame([(q.order_book_id,str(q.datetime),q.last,q.prev_close) for q in rq.current_snapshot({missing!r})],columns=['symbol','stamp','last','prev']).to_csv('__OUTPUT__',index=False);print('MARGIN_CLOSING_OK')"
    marks=query_csv(snap,'MARGIN_CLOSING_OK','margin_closing.csv',timeout=60)
    for symbol,stamp,last,prev in marks.select('symbol','stamp','last','prev').iter_rows():
        rows=series[symbol]
        if stamp[:10]==str(end) and stamp[11:16]>='15:00' and last>0 and abs(rows[-1][1]-prev)<=0.011:
            rows.append([str(end),float(last)])
"""
    export += (Path(__file__).parent/'cap_export.py').read_text()
    export += "\npayload['mean_cap']=export_recent_caps(end)\nprint(json.dumps(payload,separators=(',',':')))" 
    result=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',
        'ali-gpu','/opt/aiext/bin/python3 -'],input=export,text=True,
        stdout=subprocess.PIPE,check=True,timeout=140)
    payload=json.loads(result.stdout)
    if payload['code']!='866006.RI' or not payload['rows']:
        raise ValueError('Missing official microcap export')
    root=Path(__file__).resolve().parent
    env={**os.environ,'MICROCAP_JSON':json.dumps(payload,separators=(',',':'))}
    subprocess.run([sys.executable,'refresh.py'],cwd=root,env=env,check=True)
    subprocess.run([sys.executable,'build.py'],cwd=root,check=True)


if __name__=='__main__':main()
