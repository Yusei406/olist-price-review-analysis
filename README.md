# Olist: purchase prices and review scores

**同じ商品でも、安く買った人ほど高評価をつけるのか？**

Olistの公開注文データを使い、同じ商品・同じ出店者の中で購入価格とレビュー評価を比較する、再現可能なSQL分析です。Li & Hitt (2010) の価格とレビューに関する研究に着想を得ています。

## 結果

124組・5,142注文の主分析では、商品価格が安い側の平均評価は **4.198**、高い側は **4.190**。組ごとの評価差を均等に平均すると **+0.007点**でした。安い側が高評価だったのは61組、逆は62組、同点は1組です。

**今回の標本・比較方法では、安い購入価格と高評価の明確で一貫した関連は確認できませんでした。** これは価格の効果がゼロだと証明したものではありません。主分析の95%ブートストラップ参考区間は約 **−0.089〜+0.113点**です。

![Main result](results/figures/01_main_comparison.png)

価格幅・比較件数・配送条件を変えた結果も掲載しています。送料込みの金額では約+0.111点の差が見られますが、配送条件も異なり、予定日以内到着・受取後レビューに限定すると約+0.049点に縮まります。主分析と探索的な追加検証を分けて報告しています。

- [分析レポート：方法・全条件・解釈・限界](REPORT.md)
- [全条件の集計結果](results/comparison_summary.csv)
- [参考区間付き集計結果](results/summary_with_intervals.csv)
- [公開前の確認と修正内容](AUDIT.md)

## 比較方法

1. 配達済み・注文明細1行・レビュー1件を特定できる注文を使用。不整合な日時を除外する。
2. 商品ID×出店者IDごとに、記録された商品価格の中央値を求める。
3. 20注文以上、中央値より安い・高い注文が各5件以上ある組を比較する。中央値と同額の注文は主分析から除外する。
4. 組の中で「安い側−高い側」の平均評価差を計算し、各組を等しく重み付けする。全商品を一括して価格帯比較しない。

価格はBRL建ての記録された商品価格で、セール・値引きを直接識別したものではありません。星評価は購入体験全体への評価です。値下げの因果効果や、商品品質だけへの評価を推定したものではありません。

## 再実行

Python **3.12**で確認済み。リポジトリのルートで実行します。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python download.py
python run.py
python verify.py
python visualize.py
python make_report.py
```

Windowsの仮想環境の有効化は `.venv\Scripts\activate` を使います。

`download.py` は公開データを取得し、[固定したSHA-256](data/manifest.json)と照合します。Kaggleの取得が利用できない場合は、配布元から3つのCSVをダウンロードして `data/raw/` に配置してください。ファイルのハッシュが異なる場合は処理を停止します。ダウンロード済みならこのステップは省略できます。

SQLは `run.py` が順番に実行します。Pythonは実行・独立検算・図表・ブートストラップ参考区間の計算に使用します。`verify.py` は元CSVからpandasで全12条件を独立に再構成し、SQLの組別・全体集計と照合します。

| ファイル | 内容 |
|---|---|
| [01_profile.sql](sql/01_profile.sql) | 標本作成、価格変動と件数の確認 |
| [02_compare.sql](sql/02_compare.sql) | 主分析、件数・価格幅・配送条件・同月比較 |
| [03_extended_checks.sql](sql/03_extended_checks.sql) | 送料込み金額と中央値同額の扱い |
| [04_shipping_followup.sql](sql/04_shipping_followup.sql) | 送料込み結果を受けた探索的な配送条件限定分析 |
| [05_summary.sql](sql/05_summary.sql) | 共通の定義で集計・CSV出力 |

CSV集計は `results/`、図は `results/figures/`、再生成レポートは `REPORT.md` と `report.html` に出力されます。生データと生成DBはGitに含めません。

## データ・研究・ライセンス

- Olist, [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
- Li & Hitt (2010), [Price Effects in Online Product Reviews: An Analytical Model and Empirical Analysis](https://aisel.aisnet.org/misq/vol34/iss4/11/), *MIS Quarterly*, 34(4), 809–831.
- 元データとデータ由来の集計・図：**CC BY-NC-SA 4.0**。詳細は [DATA_LICENSE.md](DATA_LICENSE.md)。
- 分析コード：**MIT License**。データ由来の成果物はこのソフトウェアライセンスの対象外です。
