#!/usr/bin/env bash
# 実験データ（研究 DB・生ログ・別の PC から持ってきたデータ）を 1 つの tar.gz にまとめて保存する。
# datasets/ は DB から作り直せるので含めない。
#
# 保存先は backup.local.env（gitignore 済み）の BACKUP_DIR か、環境変数 BACKUP_DIR で指定する。
#   echo 'BACKUP_DIR="/path/to/backup"' > backup.local.env
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="$ROOT/microbit-research-website/backend/data"

if [[ -z "${BACKUP_DIR:-}" && -f "$ROOT/backup.local.env" ]]; then
  # shellcheck disable=SC1091
  source "$ROOT/backup.local.env"
fi
if [[ -z "${BACKUP_DIR:-}" ]]; then
  echo "保存先が決まっていません。backup.local.env に BACKUP_DIR=\"...\" を書いてください" >&2
  exit 1
fi
mkdir -p "$BACKUP_DIR"

name="lab-microbit-data-$(date +%Y%m%d-%H%M%S)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir "$work/$name"

# DB は書き込み中でも壊れないよう、SQLite のバックアップ機能でコピーする
python3 - "$DATA_DIR/research.db" "$work/$name/research.db" <<'EOF'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
dst.execute("PRAGMA journal_mode=DELETE")  # 復元時に research.db だけで開けるようにする
assert dst.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
dst.close()
src.close()
EOF
rm -f "$work/$name/research.db-wal" "$work/$name/research.db-shm"

for dir in exports archive windows; do
  if [[ -d "$DATA_DIR/$dir" ]]; then cp -R "$DATA_DIR/$dir" "$work/$name/"; fi
done
find "$work/$name" -name .DS_Store -delete

out="$BACKUP_DIR/$name.tar.gz"
tar -czf "$out.partial" -C "$work" "$name"
mv "$out.partial" "$out"

sessions=$(find "$work/$name" -path '*/sessions/*' -name session.json | wc -l | tr -d ' ')
echo "保存しました: ${out}（$(du -h "$out" | cut -f1)、実験 ${sessions} 件）"
