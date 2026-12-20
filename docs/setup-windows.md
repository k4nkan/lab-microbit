# Windows でのセットアップ

実験に必要なもの（MakeCode・ロガー・問題サイト・API）は、すべてこの Windows 1 台で動かします。分析用の PC には、実験が終わったあとに API が集めたデータ（`backend/data/`）だけを USB メモリなどで移します。

Mac の `make` の代わりに、Git に付いてくる Git Bash で `scripts/experiment-windows.sh` を使います。起動後の使い方は [setup.md](setup.md)・[experiment.md](experiment.md) と同じです。

## 1. インストール

| ソフト | 入れ方 |
| --- | --- |
| Git | [git-scm.com](https://git-scm.com/download/win) のインストーラー（設定はすべて既定のまま）。Git Bash も一緒に入る |
| Node.js | [nodejs.org](https://nodejs.org/) の LTS（22 以上） |
| Python | [python.org](https://www.python.org/downloads/windows/) の 3.13 系（最新版だと API の依存パッケージがまだ対応していないことがある）。最初の画面で「Add python.exe to PATH」にチェック |
| Chrome または Edge | Edge は最初から入っている |

あわせて、Windows の時刻の自動設定をオンにし（ログの時刻はブラウザ側の時計で記録される）、実験中にスリープしないよう電源の設定で「なし」にしておきます。

## 2. 取得と準備

Git Bash を開いて実行します。

```bash
cd ~
git clone --recurse-submodules https://github.com/k4nkan/lab-microbit.git
cd lab-microbit
./scripts/experiment-windows.sh setup
```

## 3. 起動

```bash
cd ~/lab-microbit
./scripts/experiment-windows.sh
```

1. 問題サイトと MakeCode がブラウザで開く。開かない場合は、Git Bash に出ている URL（MakeCode は `local_token=` 付き）をブラウザに貼る。
2. ファイアウォールの確認が出たら「許可」を押す。
3. 問題サイト上部が「API: 接続中」になる。
4. MakeCode で Edit Logger を開き、micro:bit を WebUSB で接続する（「ダウンロード」横の「…」）。
5. 初回は試しに実験を開始し、書き込んで `boot` とセンサーが記録されることを確かめてから、その実験を終了する。

止めるときは Git Bash で Ctrl+C を押します。ウィンドウを閉じてしまったときは、次で残ったサーバーを止めます（起動時にも自動で止めます）。

```bash
./scripts/experiment-windows.sh stop
```

## 4. データを分析用の PC に移す

**Windows で**

1. 問題サイトで実験を終了してから、Git Bash で Ctrl+C を押して止める。
2. エクスプローラーで次のフォルダを開き、`data` をフォルダごと USB メモリにコピーする。

   ```text
   C:\Users\<ユーザー名>\lab-microbit\microbit-research-website\backend\data
   ```

**分析用の PC で**

3. USB メモリの `data` を、分析用の PC の `microbit-research-website/backend/data/windows/<日付>/` にコピーする（gitignore 済みで、`make backup` にも含まれる）。コピーしたら USB メモリからは消す。
4. コピーした DB を指定してデータセットを作る。分析用の PC の `research.db` には手を加えない。

   ```bash
   python3 tools/build-dataset.py --db microbit-research-website/backend/data/windows/<日付>/research.db P-XXXX
   ```

   データセットはほかの実験と同じ `backend/data/datasets/` に入り、`make analysis` や `mblog.load("P-XXXX")` で読める。
5. `make dataset`（`--all`）は分析用の PC の DB しか見ないので、Windows で取った実験は作り直されない。作り直すときは 4. のコマンドを使う。
6. `make backup` でバックアップを取る（[experiment.md](experiment.md#バックアップ)）。

## うまくいかないとき

| 症状 | 確認・対処 |
| --- | --- |
| `$'\r': command not found` | 改行が CRLF になっている。`git rm --cached -r . && git reset --hard` で取り出し直す |
| 「Python 3.10 以上が見つかりません」 | python.org の Python を入れ直し、Git Bash を開き直す |
| 起動時に port 使用中のエラー | `./scripts/experiment-windows.sh stop` してから起動し直す |
| 問題サイトが「API: 未接続」 | Git Bash のログに uvicorn のエラーが出ていないか確認する。`setup` をやり直す |
| micro:bit が接続の一覧に出ない | データ転送に対応したケーブルか確認する。Chrome か Edge を使う |
