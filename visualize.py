"""Plot SQL results; seller-cluster bootstrap gives descriptive reference intervals."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parent
out=root/'results';figdir=out/'figures';figdir.mkdir(exist_ok=True)
s=pd.read_csv(out/'comparison_summary.csv').set_index('scenario')
g=pd.read_csv(out/'robustness_groups.csv')
intervals=[]
for scenario,sub in g.groupby('scenario',sort=True):
 rng=np.random.default_rng(20261211)  # Stable per scenario, independent of scenario ordering.
 sub=sub.assign(gap=sub.rating_lower-sub.rating_higher,lowgap=100*(sub.low_rate_lower-sub.low_rate_higher))
 clusters=sub.groupby('seller_id').agg(total=('gap','sum'),lowtotal=('lowgap','sum'),n=('gap','size'))
 draws=rng.integers(0,len(clusters),size=(10000,len(clusters)))
 denominators=clusters.n.to_numpy()[draws].sum(axis=1)
 bs=clusters.total.to_numpy()[draws].sum(axis=1)/denominators
 bl=clusters.lowtotal.to_numpy()[draws].sum(axis=1)/denominators
 intervals.append(dict(scenario=scenario,rating_ci_low=np.quantile(bs,.025),rating_ci_high=np.quantile(bs,.975),lowrate_ci_low=np.quantile(bl,.025),lowrate_ci_high=np.quantile(bl,.975)))
ci=pd.DataFrame(intervals).set_index('scenario');s=s.join(ci);s.to_csv(out/'summary_with_intervals.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#fafafa','axes.facecolor':'#fafafa'})
b=s.loc['baseline'];fig,ax=plt.subplots(figsize=(9,4.5))
ax.barh(['Lower product price','Higher product price'],[b.rating_lower,b.rating_higher],color=['#147d92','#8190a0'],height=.55)
for i,x in enumerate([b.rating_lower,b.rating_higher]):ax.text(x+.04,i,f'{x:.3f}',va='center',weight='bold')
ax.set_xlim(0,5);ax.set_xlabel('Mean review score (1–5); equal weight per product–seller group')
ax.set_title('Nearly identical average ratings at lower and higher product prices',loc='left',pad=20,weight='bold',fontsize=13)
fig.text(.12,.01,f'{int(b.groups)} groups · {int(b.lower_orders+b.higher_orders):,} orders · lower − higher = {b.equal_group_gap:+.3f} stars',fontsize=10)
fig.tight_layout(rect=(0,.05,1,1));fig.savefig(figdir/'01_main_comparison.png',dpi=180);plt.close(fig)
base=g[g.scenario=='baseline'];d=base.rating_lower-base.rating_higher
fig,ax=plt.subplots(figsize=(9,4.5));ax.hist(d,bins=np.arange(np.floor(d.min()*5)/5, np.ceil(d.max()*5)/5+.21, .2),color='#147d92',edgecolor='white');ax.axvline(0,color='#293947',lw=1)
ax.set(xlabel='Mean rating gap within a product–seller group (lower − higher price)',ylabel='Number of groups',title='Group-level differences run in both directions')
fig.text(.12,.01,f'{int(b.positive_groups)} favor lower prices · {int(b.negative_groups)} favor higher prices · {int(b.tied_groups)} tie',fontsize=10);fig.tight_layout(rect=(0,.05,1,1));fig.savefig(figdir/'02_group_differences.png',dpi=180);plt.close(fig)
keys=['baseline','range_ge_10pct','each_side_ge_10','on_time_and_after','same_month','shipping_inclusive','shipping_on_time_and_after','ties_in_lower']
labels=['Product price: baseline','Price range ≥10%','≥10 orders per side','On time + reviewed after arrival','Within same month','Item price + shipping','Shipping-inclusive: on time + after','Median ties included in lower group']
fig,ax=plt.subplots(figsize=(10,6.3))
for i,k in enumerate(keys):
 r=s.loc[k];ax.plot([r.rating_ci_low,r.rating_ci_high],[i,i],color='#8190a0',lw=2);ax.scatter(r.equal_group_gap,i,color='#147d92',zorder=3,s=45)
 ax.text(.42,i,f'{int(r.groups)} groups',va='center',fontsize=10)
ax.axvline(0,color='#293947',lw=1,ls='--');ax.set_yticks(range(len(keys)),labels);ax.invert_yaxis();ax.set_xlim(-.3,.59)
ax.set_xlabel('Lower − higher price: mean rating gap')
ax.set_title('Sensitivity checks: definition and sample matter',loc='left',weight='bold',pad=18)
fig.text(.02,.01,'Bars: 95% seller-cluster bootstrap reference intervals (10,000 draws). Observational, not causal.',fontsize=9)
fig.tight_layout(rect=(0,.04,1,1));fig.savefig(figdir/'03_sensitivity.png',dpi=180);plt.close(fig)
print(s[['groups','sellers','rating_lower','rating_higher','equal_group_gap','size_weighted_gap','rating_ci_low','rating_ci_high','low_rate_gap_pp','lowrate_ci_low','lowrate_ci_high']].round(4).to_string())
