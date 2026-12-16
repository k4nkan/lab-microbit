# 実験データの分析

分析用のスクリプトはすべて `tools/` にあります。

| ファイル | 役割 |
| --- | --- |
| `build-dataset.py` | 研究DB → 実験ごとのデータセット（標準ライブラリのみ） |
| `mblog.py` | データセットを pandas で読み込み、指標の計算と図の描画を行う |
| `recent.py` | 実験を終了せずに、直近 N 分だけを分析する（オープンラボなど、記録を続けたまま使う場面向け） |
| `explore.py` | 探索用スクリプト。`# %%` セルごとに実行でき、図を `tools/out/<データセット>/` に保存（センシングは `sensing/`） |
| `block-analytics.py` / `sensor-analytics.py` | Edit Logger の Export CSV を直接読む簡易集計（`tools/logs/`） |

## 1. データセットを作る

```bash
make dataset                              # すべての実験を作り直す
python3 tools/build-dataset.py P01        # 参加者ID・フォルダ名・セッションIDで指定（省略すると最新の終了済み実験）
python3 tools/build-dataset.py --all      # すべての実験
```

出力先は `microbit-research-website/backend/data/datasets/<開始日時>_<参加者ID>/` です。`timeline.csv`（全イベントの時刻順一覧）、`steps.csv`（ステップごとの集計）、`runs.csv`（書き込みごとの集計）、`sensors.csv`、`code/`（コードの各版）などが入ります。各列の意味は、フォルダ内の `README.md` にあります。

## 2. 分析する

```bash
make analysis-setup   # 初回のみ：tools/.venv に pandas / matplotlib / ipykernel を入れる
make analysis         # explore.py を実行し、図を tools/out/<データセット>/ に保存
```

VS Code では `tools/explore.py` の `# %%` ごとにセルとして実行できます（インタプリタに `tools/.venv` を選ぶ）。

```python
import mblog
mblog.list_datasets()            # 実験の一覧
ds = mblog.load("P-5165")        # 参加者ID・フォルダ名・セッションID。省略すると最新
ds.steps                         # ステップごとの集計（滞在時間・コード保存・書き込み・ヒントなど）
ds.snapshots                     # コード保存ごとの BLN / スクリプト数 / LOB / CCN / 未接続ブロック
ds.minutes                       # 1分ごとの指標
ds.runs, ds.sensors              # 書き込み（実行）ごと / センサー値
ds.problem, ds.timeline          # 問題サイトの操作 / 全イベントの時刻順一覧
ds.step_bands                    # 各ステップを表示していた時間帯（分）
ds.code(120)                     # 120番目に保存されたコード（main.ts）

mblog.edit_run_cycles(ds)        # 書き込みごとの「直前の保存回数・試した時間・本体の動かし方」
mblog.struggle_minutes(ds)       # 追加・削除は多いのに実行ブロックが増えず、書き込みもない分
mblog.plot_blocks(ds)            # BLN・実行・未接続ブロックの推移（ステップ帯・書き込み・ヒント付き）
mblog.plot_step_time(ds); mblog.plot_sensors(ds)
```

時刻はPCのローカル時刻、`t_sec` / `t_min` は実験開始からの経過時間です。

## 実験を終了せずに直近だけを見る

問題サイトで実験を 1 つ開始したままにしておき（ロガーは実験がないと記録しません）、見たいときに実行します。DB から実行中の実験のデータセットを作り直し、指定した区間だけを切り出します。

```bash
make recent                # 最新の実験の、最後のログから 15 分
make recent LAST=10        # 10 分
make recent SINCE=14:05    # 14:05 から最後のログまで（来場者が入れ替わった時刻を指定する）
```

図はウィンドウで開き（閉じると終了）、`tools/out/<データセット>/recent/<開始>-<終了>/` にも保存されます。保存だけにするときは `python tools/recent.py --no-window` を使います。

- `summary.txt`: コードの変化・書き込み・ヒントの回数、ブロック数の増減、書き込みごとの LED が消えていた割合（80% 以上で「ボールが消えた」）と、いじっている条件にセンサー値が届いたか、最後のコード
- `blocks.png`: ブロック数の推移（横軸は時刻）
- `sensing.png`: センサー値とコードの閾値、点いている LED の数
- `sensing_runs.csv`: 書き込み × 条件のすべて

1 つの実験を続けて使うため、区間に前の人の操作が混ざることがあります。問題サイトの進み具合と MakeCode のコードも前の人のものが残るので、人が替わったら T1 に戻して新しいプロジェクトを作り、`SINCE` で区切ってください。

## コード指標

槇原ら（2022）の Scratch 向け指標を MakeCode に合わせたもの（定義は `build-dataset.py` の `code_metrics`）。

| 指標 | 定義 |
| --- | --- |
| BLN | 置かれているブロックの総数（シャドウ除く、未接続も含む） |
| scripts | 実行されるスクリプト（最初だけ・ずっと・各イベント）の数。SPN の代わり |
| LOB | スクリプトあたりの実行ブロック数の平均 |
| CCN | スクリプトごとの 1 + 条件分岐 + 繰り返し（平均 / 最大） |
