"""Independent pandas reconstruction of every published comparison from raw CSVs."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from download import verify_inputs

ROOT = Path(__file__).resolve().parent
KEYS = ['product_id', 'seller_id']
verify_inputs()
o = pd.read_csv(ROOT/'data/raw/olist_orders_dataset.csv')
i = pd.read_csv(ROOT/'data/raw/olist_order_items_dataset.csv')
r = pd.read_csv(ROOT/'data/raw/olist_order_reviews_dataset.csv').drop_duplicates()
assert o.order_id.is_unique
assert not i.duplicated(['order_id','order_item_id']).any()
i = i[i.groupby('order_id').order_id.transform('size').eq(1)].copy()
r = r[r.groupby('order_id').order_id.transform('size').eq(1)]
# Integer cents avoid binary floating point when classifying prices around medians.
i['price_cents'] = (i.price*100).round().astype('int64')
i['freight_cents'] = (i.freight_value*100).round().astype('int64')
a = o.merge(i,on='order_id',validate='one_to_one').merge(r,on='order_id',validate='one_to_one')
for col in ['order_purchase_timestamp','order_delivered_customer_date','order_estimated_delivery_date','review_answer_timestamp']:
    a[col] = pd.to_datetime(a[col], errors='coerce')
valid = ((a.order_status=='delivered') & (a.price_cents>0) & a.review_score.between(1,5)
         & (a.order_delivered_customer_date>=a.order_purchase_timestamp)
         & (a.review_answer_timestamp>=a.order_purchase_timestamp))
a = a.loc[valid].copy()
assert a.order_id.is_unique
counts = json.loads((ROOT/'results/counts.json').read_text())
assert len(a)==counts['analysis_base']==85841
ag = a.groupby(KEYS)
a['median_cents'] = ag.price_cents.transform('median')
a['band'] = np.select([a.price_cents<a.median_cents,a.price_cents>a.median_cents],['lower','higher'],default='equal')
ns = a.groupby(KEYS+['band']).size().unstack(fill_value=0)
chosen = ns[(ns.sum(axis=1)>=20)&(ns.lower>=5)&(ns.higher>=5)].index
assert len(chosen)==124
b = a.set_index(KEYS).loc[chosen].reset_index()
b['low'] = (b.review_score<=2).astype(int)
b['late'] = b.order_delivered_customer_date.dt.normalize()>b.order_estimated_delivery_date.dt.normalize()
b['before'] = b.review_answer_timestamp<b.order_delivered_customer_date
sql = pd.read_csv(ROOT/'results/robustness_groups.csv')

def summarize(frame, band='band', minimum=1, keys=KEYS):
    out=[]
    for key, x in frame.groupby(keys,sort=True):
        lo=x[x[band]=='lower'];hi=x[x[band]=='higher']
        if len(lo)>=minimum and len(hi)>=minimum:
            out.append(dict(zip(keys,key)) | dict(n_lower=len(lo),n_higher=len(hi),rating_lower=lo.review_score.mean(),rating_higher=hi.review_score.mean(),low_rate_lower=lo.low.mean(),low_rate_higher=hi.low.mean()))
    return pd.DataFrame(out)

expected={};expected['baseline']=summarize(b)
ranges=b.groupby(KEYS).price_cents.agg(['min','max','median'])
# SQL stores the range percentage rounded to two decimals.
ranges['pct']=((ranges['max']-ranges['min'])/ranges['median']*100).round(2)
for threshold in [5,10]:
    idx=ranges[ranges.pct>=threshold].index
    expected[f'range_ge_{threshold}pct']=expected['baseline'].set_index(KEYS).loc[idx].reset_index()
expected['each_side_ge_10']=summarize(b,minimum=10)
expected['on_time']=summarize(b[~b.late],minimum=5)
expected['review_after_delivery']=summarize(b[~b.before],minimum=5)
expected['on_time_and_after']=summarize(b[(~b.late)&(~b.before)],minimum=5)
b['month']=b.order_purchase_timestamp.dt.to_period('M').astype(str)
cells=summarize(b,minimum=3,keys=KEYS+['month'])
monthly=[]
for key,x in cells.groupby(KEYS):
    w=x.n_lower+x.n_higher
    row=dict(zip(KEYS,key)) | dict(n_lower=x.n_lower.sum(),n_higher=x.n_higher.sum())
    for col in ['rating_lower','rating_higher','low_rate_lower','low_rate_higher']:
        row[col]=np.average(x[col],weights=w)
    monthly.append(row)
expected['same_month']=pd.DataFrame(monthly)
expected['same_month_subset_baseline']=expected['baseline'].set_index(KEYS).loc[expected['same_month'].set_index(KEYS).index].reset_index()
b['total_cents']=b.price_cents+b.freight_cents
b['total_median']=b.groupby(KEYS).total_cents.transform('median')
b['total_band']=np.select([b.total_cents<b.total_median,b.total_cents>b.total_median],['lower','higher'],default='equal')
expected['shipping_inclusive']=summarize(b,'total_band',minimum=5)
expected['shipping_on_time_and_after']=summarize(b[(~b.late)&(~b.before)],'total_band',minimum=5)
b['ties_band']=np.where(b.band=='higher','higher','lower')
expected['ties_in_lower']=summarize(b,'ties_band')
cols=['n_lower','n_higher','rating_lower','rating_higher','low_rate_lower','low_rate_higher']
for scenario, frame in expected.items():
    actual=sql[sql.scenario==scenario].set_index(KEYS).sort_index()
    check=frame.set_index(KEYS).sort_index()
    pd.testing.assert_index_equal(actual.index,check.index)
    if not np.allclose(actual[cols].to_numpy(),check[cols].to_numpy(),rtol=1e-10,atol=1e-12):
        bad=np.any(~np.isclose(actual[cols].to_numpy(),check[cols].to_numpy(),rtol=1e-10,atol=1e-12),axis=1)
        print(scenario, actual.loc[bad,cols],check.loc[bad,cols])
    np.testing.assert_allclose(actual[cols].to_numpy(),check[cols].to_numpy(),rtol=1e-10,atol=1e-12)
assert set(sql.scenario)==set(expected)
# Independently validate every summary, including common-weight pooling and sign counts.
summary=pd.read_csv(ROOT/'results/comparison_summary.csv').set_index('scenario')
for scenario,frame in expected.items():
    row=summary.loc[scenario];gap=frame.rating_lower-frame.rating_higher;w=frame.n_lower+frame.n_higher
    np.testing.assert_allclose([row.equal_group_gap,row.size_weighted_gap,row.low_rate_gap_pp],
        [gap.mean(),np.average(gap,weights=w),100*(frame.low_rate_lower-frame.low_rate_higher).mean()],rtol=1e-10,atol=1e-12)
    assert row.groups==len(frame)
    assert row.lower_orders+row.higher_orders==w.sum()
message=f'PASS: SHA-256 inputs; unique orders/items; {len(a):,} base orders; 124 candidate groups; all {len(expected)} scenario group statistics and summary estimands independently reconstructed from raw CSVs with pandas.\n'
(ROOT/'results/validation.txt').write_text(message)
print(message)
