from pathlib import Path
import pandas as pd,base64,html
root=Path(__file__).resolve().parent
s=pd.read_csv(root/'results/summary_with_intervals.csv').set_index('scenario')
b=s.loc['baseline']
ship=s.loc['shipping_inclusive']
ship_after=s.loc['shipping_on_time_and_after']
month=s.loc['same_month']
diag=pd.read_csv(root/'results/shipping_diagnostics.csv').groupby('total_band').mean(numeric_only=True)
labels={'baseline':'主分析：商品価格','range_ge_5pct':'価格幅5%以上','range_ge_10pct':'価格幅10%以上','each_side_ge_10':'上下各10件以上','on_time':'予定日以内に到着','review_after_delivery':'受取後のレビュー','on_time_and_after':'予定日以内・受取後','same_month_subset_baseline':'同月比較可能な20組：全期間','same_month':'同じ月の中で比較','shipping_inclusive':'送料込み金額で再分類','shipping_on_time_and_after':'送料込み・予定日以内・受取後','ties_in_lower':'中央値と同額も安い側に含める'}
rows=[]
for k,l in labels.items():
 r=s.loc[k];rows.append([l,int(r.groups),int(r.lower_orders+r.higher_orders),f'{r.equal_group_gap:+.3f}',f'[{r.rating_ci_low:+.3f}, {r.rating_ci_high:+.3f}]',f'{r.low_rate_gap_pp:+.2f}'])
cols=['分析条件','組数','比較注文数','平均評価差','95%参考区間','低評価率差(pt)']
table='| '+' | '.join(cols)+' |\n|'+'---|'*len(cols)+'\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
sections=[('結論',f'''同じ商品・同じ出店者の124組、5,142注文を比較したところ、記録された商品価格が安い側の平均評価は{b.rating_lower:.3f}、高い側は{b.rating_higher:.3f}だった。組を均等に扱った差は{b.equal_group_gap:+.3f}点で、明確な一方向の傾向は確認できなかった。
安い側が高評価だったのは61組、高い側は62組、同点は1組。取引数の多い組に重みを置いても差は{b.size_weighted_gap:+.3f}点。
「価格は評価に影響しない」と証明したものではなく、この限定された標本・比較方法では大きく一貫した関連が見えなかった、という結論。'''),
('問いと比較方法','''問い：同じ商品でも、安く買った人ほど高評価をつけるのか？
対象は配達済み・注文明細1行・有効な価格と評価があり、レビューが1件に特定できる注文。購入日時より前に回答された不整合レビュー3件を追加除外した（候補124組には含まれず、主分析の結果は変わらない）。元99,441注文から85,841注文を構成し、商品×出店者ごとに20注文以上、価格中央値の下・上に各5注文以上ある124組を採用した。75出店者が含まれる。
7,223注文のうち中央値と同額の2,081注文を主分析から除き、5,142注文を比較。金額は2桁小数、中央値の計算は4桁小数で端数を保ち、中央値は全観測期間の各組内で計算し、全商品を一括した安値・高値比較は行っていない。各組の「安い側−高い側」の平均評価差を求め、124組を等しく重み付けした。低評価は星1〜2。
価格幅・件数の条件は評価差を見る前の実行可能性確認で設定。送料込み・その配送条件限定分析は追加の探索として区別する。'''),
('条件を変えた結果',table),
('送料込み金額で見えた違い',f'''同じ124組で商品価格＋送料の中央値を使って再分類すると、安い側の評価が{ship.equal_group_gap:.3f}点高かった。これは最終支払額や割引適用後の金額とは限らない。
ただし、送料込みで安い側・高い側の平均配送日数はそれぞれ{diag.loc['lower','delivery_days']:.2f}日・{diag.loc['higher','delivery_days']:.2f}日、遅延率は{diag.loc['lower','late_pct']:.2f}%・{diag.loc['higher','late_pct']:.2f}%、配達前レビュー割合は{diag.loc['lower','pre_delivery_pct']:.2f}%・{diag.loc['higher','pre_delivery_pct']:.2f}%だった（いずれも組ごとに均等集計）。配送条件も異なる。
予定日以内到着かつ受取後レビューに絞ると評価差は{ship_after.equal_group_gap:.3f}点に縮小し、参考区間はゼロを含む。差が縮んだことを配送の因果効果・媒介効果の証明とは扱わない。配送先地域、距離、商品重量などは調整していない。送料込みの結果を商品の値下げ効果とは解釈できない。'''),
('注文時期をそろえた比較',f'''同じ商品×出店者×購入月の中で、元の価格分類の両側に各3注文以上あるセルだけを比較した。月内セルの差を、両側合計の注文数を共通の重みとして組内で集約し、その後20組を均等に平均した。
対象は20組・586注文まで減り、差は−0.033点。95%参考区間は約{month.rating_ci_low:+.3f}〜{month.rating_ci_high:+.3f}点と広い。主分析の時期差を解消できたと結論づけるには精度が不足する。同じ20組を全期間で比較した差（+0.026点）も併記し、標本が変わった影響を隠さない。'''),
('参考区間と限界','''主分析の平均評価差の95%参考区間は約−0.089〜+0.113点で、差がゼロと確定したわけではない。参考区間は出店者単位のクラスターブートストラップ10,000回・乱数シード20261211で計算した。同一出店者の複数商品を一緒に再抽出し、各回で組を均等に重み付けした差を再計算。標本の選択・中央値の再推定・注文単位の再抽出は行わない。同一商品が別出店者にも登場する例があり、その相関を完全には扱わない。出店者間の独立性を仮定する条件付きの参考範囲で、全購入者を代表する無作為標本の信頼区間ではない。多重比較補正はしておらず、追加検証は探索的に扱う。
対象は価格変動がありレビューを特定できる1点購入・配達済み注文に限定される。キャンセルや未配達、複数商品購入を代表しない。価格中央値での二分は価格差の大きさや非線形性を十分に表さない。時期・送料・配送先・購入者構成等の違いが残る。星1〜5を等間隔の数値として平均しており、尺度の順序性にも限界がある。レビューは商品の純粋な品質ではなく購入体験の評価。主分析の差が小さいことは、値下げの因果効果がゼロという証明ではない。'''),
('検証・再実行','''元CSVから独立にpandasで標本を再構成し、85,841注文と全12条件の組別・全体集計がSQL結果と一致することを確認。注文IDの一意性と組別件数合計も確認した。
実行順：python -m pip install -r requirements.txt → python download.py → python run.py → python verify.py → python visualize.py → python make_report.py。
集計はSQL、Pythonは実行・検算・図表・参考区間の計算に使用。ZIPはソースコード、CSV集計結果、図、データ取得手順を含む。生データと生成DBはGitHub向けZIPから除外。元CSVのハッシュはdata/manifest.jsonを参照。'''),
('出典','''Data: Olist Brazilian E-Commerce Public Dataset, https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce 。データのライセンス：CC BY-NC-SA 4.0（https://creativecommons.org/licenses/by-nc-sa/4.0/）。
Research motivation: Li & Hitt (2010), Price Effects in Online Product Reviews: An Analytical Model and Empirical Analysis, MIS Quarterly 34(4), 809–831. https://aisel.aisnet.org/misq/vol34/iss4/11/ 。論文の問いに着想を得た記述分析であり、その因果推定の再現ではない。''')]
md='# 同じ商品でも、安く買った人ほど高評価をつけるのか？\n\nOlist SQL analysis · 2026-12-11\n\n'+'\n\n'.join('## '+t+'\n\n'+v for t,v in sections)
(root/'REPORT.md').write_text(md)
body=''
for idx,(t,v) in enumerate(sections):
 body+='<section><h2>'+html.escape(t)+'</h2>'
 if t=='条件を変えた結果': body+=pd.DataFrame(rows,columns=cols).to_html(index=False,border=0)
 else:body+=''.join('<p>'+html.escape(p)+'</p>' for p in v.split('\n'))
 if idx in [0,2]:
  fn='01_main_comparison.png' if idx==0 else '03_sensitivity.png'
  enc=base64.b64encode((root/'results/figures'/fn).read_bytes()).decode();body+=f'<img alt="Analysis chart" src="data:image/png;base64,{enc}">'
 body+='</section>'
html_doc='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Olist：購入価格とレビュー評価</title><style>body{max-width:1000px;margin:40px auto;padding:0 24px;font-family:system-ui,sans-serif;line-height:1.85;color:#233746;background:#fafafa}h1{font-size:30px;line-height:1.4}h2{font-size:21px;color:#147d92;margin-top:40px}p{white-space:normal}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%;font-size:13px;display:block;overflow-x:auto}td,th{padding:9px;border-bottom:1px solid #d7dfe2;text-align:right}td:first-child,th:first-child{text-align:left}header{border-bottom:3px solid #147d92;padding-bottom:24px}.meta{color:#607484}</style><header><p class="meta">OLIST · SQL ANALYSIS · 2026-12-11</p><h1>同じ商品でも、安く買った人ほど<br>高評価をつけるのか？</h1><p>124組・5,142注文の主分析と、条件を変えた追加検証</p></header>'''+body+'</html>'
(root/'report.html').write_text(html_doc)
print('REPORT.md and report.html regenerated.')
