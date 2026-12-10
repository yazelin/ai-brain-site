#!/usr/bin/env python3
"""產生網站版格莉奇自我介紹的配音，並把逐字稿寫進 index.html。

文字的唯一來源是 persona.json 的 siteIntro（現實版的她，不是小說版）。
聲音用格莉奇自己的語音服務（本機 glitch-tts-8010；聲音來源：王免，AI 合成），
響度統一到 -16 LUFS，存成 audio/intro-glitch.mp3。

    python3 scripts/gen_site_intro.py          # 8010 要開著
    python3 scripts/update_sw_hashes.py        # 跑完更新離線快取

TTS_URL 可改服務位址（預設 http://127.0.0.1:8010/api/tts）。
"""
import html, json, os, pathlib, re, subprocess, sys, tempfile, urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
URL = os.environ.get("TTS_URL", "http://127.0.0.1:8010/api/tts")

text = json.loads((HERE / "persona.json").read_text(encoding="utf-8"))["siteIntro"].strip()

req = urllib.request.Request(URL, json.dumps({"text": text}).encode(), {"content-type": "application/json"})
try:
    wav = urllib.request.urlopen(req, timeout=600).read()
except Exception as e:
    sys.exit(f"語音服務沒有回應（{URL}）：{e}")

out = HERE / "audio/intro-glitch.mp3"
with tempfile.NamedTemporaryFile(suffix=".wav") as w:
    w.write(wav); w.flush()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w.name, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "44100", "-ac", "1", "-b:a", "96k", str(out)], check=True)

idx = HERE / "index.html"
s = idx.read_text(encoding="utf-8")
s, n = re.subn(r'(<p class="said" id="said-glitch">)[^<]*(</p>)', lambda m: m[1] + html.escape(text, quote=False) + m[2], s)
if n != 1:
    sys.exit("index.html 找不到 said-glitch 段落")
idx.write_text(s, encoding="utf-8")
print(f"{out.relative_to(HERE)}  {out.stat().st_size // 1024} KB；index.html 逐字稿已更新")
