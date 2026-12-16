"""直近 N 分のログだけを分析する（実験を終了せずに使う）。

実験を 1 つ開始したまま記録を続け、見たいときにこのスクリプトを実行する。
DB から実験のデータセットを作り直し、指定した区間だけを切り出して図と集計を出す。

    python tools/recent.py                 # 最新の実験の直近 15 分
    python tools/recent.py --last 10       # 直近 10 分
    python tools/recent.py --since 14:05   # 14:05 から最後のログまで（来場者が入れ替わった時刻）
    python tools/recent.py OPENLAB         # 参加者ID・フォルダ名・セッションIDで指定

結果はウィンドウで開き、図と集計は tools/out/<データセット>/recent/<開始時刻>-<終了時刻>/ にも保存する。
ウィンドウを開かずに保存だけするときは --no-window。
「直近」は最後のログの時刻を基準にする（micro:bit がつながっていれば、ほぼ現在時刻）。
"""

from __future__ import annotations

import argparse
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib

if "--no-window" in sys.argv:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

import mblog  # noqa: E402

TOOLS = Path(__file__).resolve().parent
DB_PATH = mblog.ROOT / "microbit-research-website" / "backend" / "data" / "research.db"


def latest_session_id(key: str | None) -> str:
    """指定がなければ、実行中かどうかに関係なく、最後に開始した実験。"""
    if key:
        return key
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    row = db.execute("SELECT session_id FROM sessions ORDER BY started_at DESC LIMIT 1").fetchone()
    if not row:
        raise SystemExit("実験がまだありません。問題サイトで開始してください")
    return row[0]


def clock_axis(ax, started: datetime) -> None:
    """経過時間（分）の軸を時刻（HH:MM）で表示する。"""
    ax.xaxis.set_major_formatter(FuncFormatter(lambda m, _: f"{started + timedelta(minutes=m):%H:%M}"))
    ax.set_xlabel("時刻")


def keep_step_labels_inside(ax, start_min: float, end_min: float) -> None:
    """区間の外にあるステップ名を消し、区間の始まりで続いているステップの名前は左端に寄せる。"""
    labels = [t for t in ax.texts if t.get_transform() == ax.get_xaxis_transform()]
    earlier = [t for t in labels if t.get_position()[0] < start_min]
    for t in labels:
        x, y = t.get_position()
        if x > end_min or (t in earlier and t is not earlier[-1]):
            t.remove()
        elif x < start_min:
            t.set_position((start_min + (end_min - start_min) * 0.005, y))


def last_t_min(ds: mblog.Dataset) -> float:
    frames = [ds.sensors, ds.snapshots, ds.runs, ds.problem]
    return max(df["t_min"].max() for df in frames if not df.empty and "t_min" in df)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", nargs="?", help="参加者ID・フォルダ名・セッションID（省略すると最新の実験）")
    parser.add_argument("--last", type=float, default=15, help="最後のログから何分さかのぼるか（既定 15）")
    parser.add_argument("--since", help="この時刻（HH:MM）から最後のログまで。--last より優先")
    parser.add_argument("--no-window", action="store_true", help="ウィンドウを開かず、図を保存するだけにする")
    args = parser.parse_args()

    key = latest_session_id(args.session)
    subprocess.run([sys.executable, str(TOOLS / "build-dataset.py"), key], check=True, stdout=subprocess.DEVNULL)
    ds = mblog.load(key)
    started = datetime.fromisoformat(ds.summary["started_local"])

    end_min = last_t_min(ds)
    if args.since:
        hour, minute = map(int, args.since.split(":"))
        since = started.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if since < started:  # 日付をまたいだ場合
            since += timedelta(days=1)
        start_min = max((since - started).total_seconds() / 60, 0)
    else:
        start_min = max(end_min - args.last, 0)
    if start_min >= end_min:
        raise SystemExit("指定した区間にログがありません")

    at = lambda m: started + timedelta(minutes=m)  # noqa: E731
    inside = lambda df: df[(df["t_min"] >= start_min) & (df["t_min"] <= end_min)] if not df.empty else df  # noqa: E731
    out = TOOLS / "out" / ds.name / "recent" / f"{at(start_min):%H%M}-{at(end_min):%H%M}"
    out.mkdir(parents=True, exist_ok=True)

    # ---------- 集計 ----------
    snaps, runs, problem = inside(ds.snapshots), inside(ds.runs), inside(ds.problem)
    before = ds.snapshots[ds.snapshots["t_min"] < start_min]
    help_rows = problem[problem["event_type"].isin(mblog.HELP_EVENTS)] if not problem.empty else problem
    name = lambda s: ds.display_id(s) if s[0] in "TG" or s == "arrange" else mblog.STEP_LABELS.get(s, s)  # noqa: E731
    steps = list(dict.fromkeys(name(s) for s in snaps["step_id"].dropna())) if not snaps.empty else []
    # 区間の前にコードがなければ（実験の始まりから見るとき）、区間の最初のコードから数える
    first = before if not before.empty else snaps.head(1)
    bln_from = int(first["bln"].iloc[-1]) if not first.empty else 0
    bln_to = int(snaps["bln"].iloc[-1]) if not snaps.empty else bln_from

    lines = [
        f"{ds.name}  {at(start_min):%H:%M}〜{at(end_min):%H:%M}（{end_min - start_min:.0f} 分）",
        f"コードの変化 {len(snaps)} 回 / 書き込み {len(runs)} 回 / ヒント・解答 {len(help_rows)} 回",
        f"ブロック数（BLN） {bln_from} → {bln_to}　追加 {int(snaps['added_blocks'].sum()) if not snaps.empty else 0}"
        f"・削除 {int(snaps['removed_blocks'].sum()) if not snaps.empty else 0}",
        f"コードが変わったステップ: {' → '.join(steps) or 'なし'}",
    ]

    struggle = mblog.struggle_minutes(ds)
    struggle = struggle[struggle["struggle"] & (struggle["minute"] >= start_min) & (struggle["minute"] <= end_min)]
    if not struggle.empty:
        lines.append("試行錯誤が続いて進んでいない分: " + ", ".join(f"{at(m):%H:%M}" for m in struggle["minute"]))

    sr = mblog.sensing_runs(ds)
    sr = sr[(sr["t_min"] >= start_min) & (sr["t_min"] <= end_min)] if not sr.empty else sr
    focus = mblog.focus_runs(ds)
    focus = focus[(focus["t_min"] >= start_min) & (focus["t_min"] <= end_min)] if not focus.empty else focus
    if not sr.empty:
        sr.assign(time=sr["t_min"].map(lambda m: f"{at(m):%H:%M:%S}")).to_csv(
            out / "sensing_runs.csv", index=False, encoding="utf-8-sig"
        )
    real_runs = runs[runs["sim"].astype(str) != "True"].sort_values("t_sec") if not runs.empty else runs
    if not real_runs.empty:
        # LED が 1 つも点いていない割合は、ボールが画面の外に出て見えなくなっていた時間の目安。
        # 80% 以上を「ボールが消えた」サインとする
        lines += ["", "書き込みごとの、LED が消えていた時間と、いじっている条件（センサー値が閾値に届いたか）:"]
        for _, run in real_runs.iterrows():
            samples = ds.sensors[ds.sensors["run_id"] == run["run_id"]]
            off = (samples["lit"] == 0).mean() if len(samples) and "lit" in samples else float("nan")
            sign = "　← ボールが消えた" if off >= 0.8 else ""
            head = (
                f"  {at(run['t_min']):%H:%M} {name(run['step_id']):>3} 試した {run['duration_sec'] or 0:.0f} 秒"
                f"　LED 消灯 {off:.0%}{sign}"
            )
            lines.append(head)
            rows = focus[focus["run_index"] == run["run_index"]] if not focus.empty else focus
            conds = sr[sr["run_index"] == run["run_index"]] if not sr.empty else sr
            if rows.empty and len(conds):
                lines.append(f"      条件の変更なし（{len(conds)} 個の条件はそのまま）")
            for _, r in rows.iterrows():
                lines.append(
                    f"      {r['condition']:<16} {r['label']}（成立 {r['reached_ratio']:.0%}・切り替わり {r['switches']} 回）"
                )
        if not sr.empty:
            lines.append("  すべての条件は sensing_runs.csv")

    if not ds.snapshots.empty:
        last = ds.snapshots.iloc[-1]
        lines += ["", f"最後のコード（{at(last['t_min']):%H:%M} 時点）:", ds.code(int(last["snapshot_index"]))]

    text = "\n".join(lines)
    (out / "summary.txt").write_text(text, encoding="utf-8")
    print(text)

    # ---------- 図 ----------
    fig, ax = plt.subplots(figsize=(12, 4))
    mblog.plot_blocks(ds, ax)
    ax.set_xlim(start_min, end_min)
    keep_step_labels_inside(ax, start_min, end_min)
    clock_axis(ax, started)
    fig.tight_layout()
    fig.canvas.manager.set_window_title("ブロック数の推移")
    fig.savefig(out / "blocks.png", dpi=150)

    # 区間のコードに出てくるセンサー。条件がなければ加速度 x・y
    used = list(dict.fromkeys(sr["sensor"])) if not sr.empty else []
    sensors = (used or ["accelerationX", "accelerationY"]) + (["lit"] if "lit" in ds.sensors else [])
    if not mblog.sensing_runs(ds).empty:
        # 閾値ごとの数字の注記は書き込みが多いと重なるので付けない（数字は summary.txt にある）
        fig = mblog.plot_scene(ds, start_min, end_min, sensors, annotate=[])
        clock_axis(fig.axes[-1], started)
    else:  # 条件を含むコードが一度も書き込まれていない
        fig, axes = plt.subplots(len(sensors), 1, figsize=(12, 2.2 * len(sensors) + 0.6), sharex=True)
        s = inside(ds.sensors)
        for ax, col in zip(pd.Series(axes).tolist() if len(sensors) > 1 else [axes], sensors):
            ax.scatter(s["t_min"], s[col], s=3, color="0.35", lw=0)
            for t in runs["t_min"]:
                ax.axvline(t, color="0.75", lw=0.6)
            ax.set_ylabel(mblog.PANEL_LABELS[col], fontsize=9)
            ax.spines[["top", "right"]].set_visible(False)
        fig.axes[-1].set_xlim(start_min, end_min)
        clock_axis(fig.axes[-1], started)
        fig.tight_layout()
    fig.canvas.manager.set_window_title("センサー・LED とコードの閾値")
    fig.savefig(out / "sensing.png", dpi=150)

    print(f"\n図を保存しました: {out}")
    if not args.no_window:
        plt.show()


if __name__ == "__main__":
    main()
