# セットアップと起動

## 前提ソフト

| ソフト | 用途 | バージョン |
| --- | --- | --- |
| Git | submodule を含めた取得 | — |
| Node.js（npm） | ローカル MakeCode（pxt）、Edit Logger、問題サイト（Vite） | 22 LTS 以上（Vite 8 は 20.19 以上が必要） |
| Python 3 | API（FastAPI）、editor UI の配信（`python3 -m http.server`）、分析 | 3.10 以上 |
| Chrome または Edge | MakeCode から micro:bit への書き込み・記録（WebUSB） | Safari・Firefox は WebUSB 非対応 |

- macOS を前提にしています（Makefile でブラウザを `open` で開き、`make stop` で `lsof` を使うため）。`git` と `make` は Xcode Command Line Tools（`xcode-select --install`）で入ります。Windows では `make` の代わりに Git Bash で起動スクリプトを使います → [setup-windows.md](setup-windows.md)
- `make setup` と、MakeCode で拡張を GitHub から読み込むときにネットワーク接続が必要です。
- micro:bit はデータ転送に対応した USB ケーブルでつなぎます。
- 統合ログは PC の時刻で並べるため、時刻の自動設定を有効にしておきます。

## 取得

submodule を含めて取得します。

```bash
git clone --recurse-submodules https://github.com/k4nkan/lab-microbit.git
cd lab-microbit
```

既に clone 済みで submodule が空の場合は、次を実行します。

```bash
git submodule update --init --recursive
```

## 依存関係

```bash
make setup            # ロガー・ローカル MakeCode・問題サイトの依存関係
make analysis-setup   # 分析用（tools/.venv に pandas / matplotlib / ipykernel）
```

## 起動

MakeCode、Edit Logger、問題サイト、API をまとめて起動します。

```bash
make experiment
```

MakeCode と問題サイトは、準備ができるとそれぞれブラウザで自動的に開きます。すべて停止する場合は `Ctrl+C` を押します。

ローカル MakeCode と editor UI だけを起動する場合は、次を実行します。

```bash
make dev
```

ブラウザで開いた MakeCode の「拡張機能」に次を貼ります。

```text
https://github.com/k4nkan/microbit-edit-logger
```

## その他

```bash
make build   # 拡張のビルド確認
make stop    # port 競合時にローカル server を止める
make format  # TypeScript（Prettier）と Python（ruff）を整形。ruff は make analysis-setup で入る
```

| サービス | URL |
| --- | --- |
| ローカル MakeCode | http://localhost:3232 |
| editor UI | http://localhost:8080/extension.html |
| 問題サイト（学習者画面） | http://localhost:5173 |
| 問題サイト（管理画面） | http://localhost:5173/admin |
| API 仕様 | http://localhost:8000/docs |

## うまく接続できないとき

| 症状 | 確認・対処 |
| --- | --- |
| 問題サイトが「API: 未接続」 | API（port 8000）が落ちている。`make experiment` のログに `bad interpreter` があれば、下のコマンドで仮想環境を作り直す |
| 起動時に port 使用中のエラー | `make stop` してから `make experiment` |
| 「MakeCode記録: 未接続」 | MakeCode で Edit Logger を開き直す |
| 書き込んでも `boot` やセンサーが記録されない | micro:bit が WebUSB で接続されていない。MakeCode の「ダウンロード」横の「…」から接続する |

```bash
# Python のバージョンを入れ替えたあとなど、API の仮想環境が壊れたとき
cd microbit-research-website/backend
rm -rf .venv && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```
