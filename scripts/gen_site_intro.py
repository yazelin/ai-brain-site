#!/usr/bin/env python3
"""產生網站版格莉奇自我介紹的配音，並把逐字稿寫進 index.html。

文字的唯一來源是 persona.json 的 siteIntro（現實版的她，不是小說版）。
聲音用格莉奇自己的語音服務（本機 glitch-tts-8010；聲音來源：王免，AI 合成），
響度統一到 -16 LUFS，存成 audio/intro-glitch.mp3。

    python3 scripts/gen_site_intro.py          # 8010 要開著
    python3 scripts/update_sw_hashes.py        # 跑完更新離線快取

TTS_URL 可改服務位址（預設 http://127.0.0.1:8010/api/tts）。
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request

if __package__:
    from .site_intro import ROOT, digest, load, save
else:
    from site_intro import ROOT, digest, load, save

URL = os.environ.get("TTS_URL", "http://127.0.0.1:8010/api/tts")


def generate(root, if_stale=False):
    persona = load(root)
    text = persona["siteIntro"]
    version = digest(text)
    out = root / "audio/intro-glitch.mp3"
    if if_stale and persona.get("siteIntroAudioHash") == version and out.is_file():
        return
    req = urllib.request.Request(URL, json.dumps({"text": text}).encode(), {"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as response:
            wav = response.read()
    except OSError as e:
        sys.exit(f"語音服務沒有回應（{URL}）：{e}")

    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        tmp = Path(folder) / out.name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "44100", "-ac", "1", "-b:a", "96k", str(tmp)], input=wav, check=True)
        if not tmp.stat().st_size or load(root) != persona:
            sys.exit("配音為空或人設已變動，下次再試。")
        tmp.replace(out)
    persona["siteIntroAudioHash"] = version
    save(root, persona)
    print("已更新自介配音與逐字稿。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--if-stale", action="store_true", help="配音已同步就跳過")
    generate(ROOT, parser.parse_args().if_stale)
