"""Executed on the workstation's data host by launch_refresh.py."""
def export_recent_caps(end):
    import polars as pl
    from datetime import timedelta
    from production_contract import ROOT
    from rq_source import query_csv
    keys = ['date', 'symbol']
    start = end - timedelta(days=21)
    cap_members = pl.scan_parquet(ROOT/'runtime/shadow/micro200/membership.parquet').filter(
        pl.col('date').is_between(pl.lit(str(start)), pl.lit(str(end))))
    master = pl.scan_parquet(ROOT/'source/security_master.parquet').select('symbol','de_listed_date')
    members = cap_members.join(master,on='symbol',validate='m:1').filter(
        pl.col('de_listed_date').is_null() | (pl.col('de_listed_date') > pl.col('date'))
    ).select(keys).collect()
    ids = sorted(set(members['symbol']))
    code = f"""import rqdatac as rq
rq.init()
ids={ids!r}
bars=rq.get_price(ids,start_date='{start}',end_date='{end}',frequency='1d',fields=['close'],adjust_type='none',expect_df=True)
shares=rq.get_shares(ids,start_date='{start}',end_date='{end}',fields=['total'],expect_df=True)
derived=(bars['close']*shares['total']).rename('market_cap_3')
official=rq.get_factor(ids,['market_cap_3'],start_date='{start}',end_date='{end}')
cap=derived if official is None else official['market_cap_3'].combine_first(derived)
cap.rename('market_cap_3').reset_index().to_csv('__OUTPUT__',index=False)
print('MARGIN_CAP_OK')
"""
    caps = query_csv(code,'MARGIN_CAP_OK','margin_micro400_cap.csv',timeout=60).select(
        pl.col('date').cast(pl.String).str.slice(0,10),pl.col('order_book_id').alias('symbol'),'market_cap_3')
    # RQ can emit an entire dated row set with null marks before publication.
    # Keep a trailing incomplete session pending while publishing completed closes.
    daily = members.join(caps,on=keys,how='left',validate='1:1')
    complete = daily.group_by('date').agg(pl.col('market_cap_3').is_not_null().all().alias('ready'))
    last = complete.filter(pl.col('ready'))['date'].max()
    if last is None:
        return []
    daily = daily.filter(pl.col('date') <= last)
    if daily.is_empty() or not daily['market_cap_3'].is_finite().fill_null(False).all() or daily['market_cap_3'].min()<=0:
        raise ValueError('Incomplete micro400 closing capitalization')
    return daily.group_by('date').agg(pl.len(),pl.col('market_cap_3').mean()/1e8).sort('date').rows()
