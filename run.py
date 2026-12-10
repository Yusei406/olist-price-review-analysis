from pathlib import Path
import duckdb,json,os
from download import verify_inputs
root=Path(__file__).resolve().parent
os.chdir(root)
verify_inputs()
(root/'results').mkdir(exist_ok=True)
con=duckdb.connect('data/olist.duckdb')
con.execute('SET threads=1')
con.execute((root/'sql/01_profile.sql').read_text())
counts={t:con.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ['orders','items','reviews','distinct_reviews','single_reviews','single_items','analysis_base','group_profile']}
counts['delivered_orders']=con.execute("SELECT count(*) FROM orders WHERE order_status='delivered'").fetchone()[0]
counts['multi_review_orders']=con.execute('SELECT count(*) FROM (SELECT order_id FROM distinct_reviews GROUP BY order_id HAVING count(*)>1)').fetchone()[0]
counts['variable_price_groups']=con.execute('SELECT count(*) FROM group_profile WHERE n_prices>=2').fetchone()[0]
counts['variable_price_orders']=con.execute('SELECT sum(n_orders) FROM group_profile WHERE n_prices>=2').fetchone()[0]
assert con.execute('SELECT count(*)=count(DISTINCT order_id) FROM analysis_base').fetchone()[0]
assert con.execute('SELECT sum(n_orders) FROM group_profile').fetchone()[0]==counts['analysis_base']
(root/'results/counts.json').write_text(json.dumps(counts,indent=2))
print(json.dumps(counts,indent=2))
print(con.execute("SELECT * FROM read_csv('results/threshold_sensitivity.csv') WHERE minimum_orders=20 AND minimum_each_side=5").fetchall())

for script in ["02_compare.sql", "03_extended_checks.sql", "04_shipping_followup.sql", "05_summary.sql"]:
    con.execute((root/"sql"/script).read_text())
assert con.execute("SELECT count(*)=count(DISTINCT order_id) FROM comparison_orders").fetchone()[0]
assert con.execute("SELECT sum(n_lower+n_higher) FROM group_comparison").fetchone()[0] == con.execute("SELECT count(*) FROM comparison_orders WHERE price_band <> 'equal'").fetchone()[0]
print(con.execute("SELECT scenario, groups, equal_group_gap FROM summary").fetchall())

assert con.execute("SELECT count(*) FROM analysis_base WHERE reviewed_at<purchased_at OR delivered_at<purchased_at").fetchone()[0] == 0
con.close()
