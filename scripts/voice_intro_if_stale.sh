#!/usr/bin/env bash
# 在亞澤的電腦使用專用的主分支工作樹，保留其他人的未提交變更。
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(git branch --show-current) == main && -z $(git status --porcelain) ]] || exit 1
git pull --ff-only
# 上次推送中斷，只重送這支腳本的單筆提交。
if [[ $(git rev-parse HEAD) != "$(git rev-parse '@{u}')" ]]; then
  [[ $(git rev-parse HEAD^) == "$(git rev-parse '@{u}')" &&
     $(git log -1 --format=%s) == 'intro: 重配自我介紹語音' ]] || exit 1
  git push
  exit 0
fi
synced=$(python3 - <<'PY'
import json
from pathlib import Path
p = json.loads(Path("persona.json").read_text())
print(int(p["siteIntroHash"] == p.get("siteIntroAudioHash")))
PY
)
if [[ "$synced" == 1 ]]; then exit 0; fi

if ! systemctl --user is-active --quiet glitch-tts-8010; then
  systemctl --user start glitch-tts-8010 || exit 0
fi
for attempt in {1..60}; do
  if curl -fs --max-time 2 http://127.0.0.1:8010/health >/dev/null; then
    python3 scripts/gen_site_intro.py --if-stale
    python3 scripts/update_sw_hashes.py
    git commit -m 'intro: 重配自我介紹語音' -- audio/intro-glitch.mp3 persona.json index.html sw.js
    git push
    exit 0
  fi
  sleep 2
done
echo '語音服務尚未就緒，下次再試。'
