#!/bin/bash
# 身體第三版：裝進正式版／還原。用法 bash install.sh install | restore <備份資料夾>。亞澤說可以才能跑 install。
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd)"; L="${LIVE_DIR:-$HOME/ai-brain-site-xmas/live}"; G="${GNN_CODE:-$HOME/glitch-growth/studio/variants/news/gnn}"; K="${KEEP_DIR:-$HOME/glitch-growth/backups}"
exec 9>"$G/.lock"; flock -w 5 9 || { echo "GNN 正在做片，等它做完再裝"; exit 1; }
case "${1:-}" in
 install) B="$K/lab-$(date +%m%d-%H%M%S)"; mkdir -p "$B/gnn"; cp -a "$L/show/lab" "$B/lab"; cp -a "$L/lab-pet.js" "$B/"; cp -a "$G/stage.js" "$G/film.cjs" "$B/gnn/"
  cp "$T"/assets/* "$L/show/lab/assets/"; cp "$T/lab.js" "$T/body_rig.py" "$T/wear_check.py" "$T/衣服標準.md" "$L/show/lab/"; cp "$T/lab-pet.js" "$L/"; cp "$T/gnn/stage.js" "$T/gnn/film.cjs" "$G/"
  (cd "$L/show/lab" && python3 wear_check.py) || { echo "檢查沒過，請還原：bash $T/install.sh restore $B"; exit 1; }; echo "裝好了。還原：bash $T/install.sh restore $B";;
 restore) B="$2"; [ -f "$B/lab/lab.js" ] && [ -f "$B/gnn/stage.js" ]; rsync -a --delete "$B/lab/" "$L/show/lab/"; cp -a "$B/lab-pet.js" "$L/"; cp -a "$B/gnn/." "$G/"; echo "已還原到 $B";;
 *) echo "用法 install | restore <備份資料夾>"; exit 2;; esac
