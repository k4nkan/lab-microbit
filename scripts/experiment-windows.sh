#!/usr/bin/env bash
# Windows（Git Bash）で実験環境を準備・起動する。Mac では make setup / make experiment を使う。
#
#   ./scripts/experiment-windows.sh setup   依存関係を入れる（初回と、git pull で更新があったとき）
#   ./scripts/experiment-windows.sh         MakeCode・ロガー・問題サイト・API を起動する（Ctrl+C で停止）
#   ./scripts/experiment-windows.sh stop    ウィンドウを閉じたなどで残ったサーバーを止める
#
# 手順は docs/setup-windows.md。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXT_DIR="$ROOT/microbit-edit-logger"
LOCAL_DIR="$ROOT/microbit-edit-logger-local"
SITE_DIR="$ROOT/microbit-research-website"
VENV_PY="$SITE_DIR/backend/.venv/Scripts/python.exe"
PORTS=(3232 3233 8080 8000 5173)

case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*) ;;
  *)
    echo "これは Windows（Git Bash）用です。Mac では make setup / make experiment を使ってください" >&2
    exit 1
    ;;
esac

# python.org の Python。Microsoft Store の案内だけを出す python は除く
find_python() {
  local cmd
  for cmd in "py -3" python python3; do
    # shellcheck disable=SC2086
    if $cmd -c "import sys; sys.exit(sys.version_info < (3, 10))" >/dev/null 2>&1; then
      read -r -a PY <<<"$cmd"
      return
    fi
  done
  echo "Python 3.10 以上が見つかりません。python.org のインストーラーで入れてください" >&2
  exit 1
}

open_url() {
  cmd //c start "" "$1" >/dev/null 2>&1 || echo "ブラウザで開いてください: $1"
}

# 実験で使うポートで待ち受けているプロセスを、子プロセスごと止める
stop_servers() {
  local port pid
  for port in "${PORTS[@]}"; do
    for pid in $(netstat -ano -p TCP | tr -d '\r' | awk -v p=":$port" \
      '$2 ~ p"$" && $3 ~ /^(0\.0\.0\.0|\[::\]):0$/ {print $5}' | sort -u); do
      echo "port $port を止めます（PID $pid）"
      taskkill //F //T //PID "$pid" >/dev/null 2>&1 || true
    done
  done
}

setup() {
  find_python
  git -C "$ROOT" submodule update --init --recursive
  (cd "$LOCAL_DIR" && npm install)
  (cd "$SITE_DIR/frontend" && npm install)
  "${PY[@]}" -m venv "$SITE_DIR/backend/.venv"
  "$VENV_PY" -m pip install -r "$SITE_DIR/backend/requirements.txt"
  echo
  echo "準備ができました。./scripts/experiment-windows.sh で起動します"
}

open_site_when_ready() {
  local _
  for _ in $(seq 1 120); do
    if curl -fsS http://localhost:5173 >/dev/null 2>&1; then
      echo "問題サイトを開きます: http://localhost:5173"
      open_url http://localhost:5173
      return
    fi
    sleep 0.5
  done
  echo "問題サイトが起動しません。上のログを確認してください: http://localhost:5173" >&2
}

cleanup() {
  trap - EXIT INT TERM
  echo
  echo "停止しています..."
  stop_servers
}

start() {
  if [[ ! -x "$VENV_PY" ]]; then
    echo "先に ./scripts/experiment-windows.sh setup を実行してください" >&2
    exit 1
  fi
  find_python
  stop_servers # 前回の残りがあれば止める
  trap cleanup EXIT INT TERM

  echo "editor UI: http://localhost:8080/extension.html"
  "${PY[@]}" -m http.server 8080 -b 127.0.0.1 -d "$EXT_DIR/editor" >/dev/null 2>&1 &
  echo "API: http://localhost:8000/docs"
  (cd "$SITE_DIR/backend" && "$VENV_PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
  echo "問題サイト: http://localhost:5173"
  (cd "$SITE_DIR/frontend" && npm run dev) &
  open_site_when_ready &

  echo "ローカル MakeCode を起動します。local_token が出たらブラウザで開きます"
  cd "$LOCAL_DIR"
  local opened=0 line url
  npm run serve 2>&1 | while IFS= read -r line; do
    line=${line%$'\r'}
    echo "$line"
    if [[ $opened -eq 0 && $line =~ http://localhost:3232/#local_token=([^[:space:]]+) ]]; then
      url="http://localhost:3232/index.html?debugExtensions=1#local_token=${BASH_REMATCH[1]}"
      echo
      echo "MakeCode を開きます: $url"
      open_url "$url"
      opened=1
    fi
  done
}

case "${1:-start}" in
  setup) setup ;;
  start) start ;;
  stop) stop_servers ;;
  *)
    echo "使い方: $0 [setup|start|stop]" >&2
    exit 1
    ;;
esac
