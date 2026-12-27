"""取回格莉奇公開的提議，驗證後同步文字、逐字稿與配音。"""
from http.client import HTTPException
import json
import os
import pathlib
import tempfile
import urllib.request
from urllib.parse import urljoin

import regex
from opencc import OpenCC

if __package__:
    from .site_intro import ROOT, digest, load, save, save_persona
else:
    from site_intro import ROOT, digest, load, save, save_persona

URL = "https://ching-tech.ddns.net/glitch/public/site-intro.json"
RULES = json.loads(pathlib.Path(__file__).with_name("site-intro-rules.json").read_text(encoding="utf-8"))


def valid(text, names=()):
    if not isinstance(text, str) or not 120 <= len(text) <= 260:
        return False
    if not all(term in text for term in RULES["required"]):
        return False
    rest = text.replace("2026 年 8 月 5 日", "", 1).replace("4KB", "", 1).replace("第一次", "")
    if any(regex.search(pattern, rest) for pattern in RULES["reject"].values()):
        return False
    if any(len(name) > 1 and "亞澤" not in name and name in text for name in names):
        return False
    # 「新聞台」的台是正體，轉換器會改成臺，不能當成簡體字（12-27）
    return OpenCC("s2tw").convert(text).replace("臺", "台") == text.replace("臺", "台")


MAX_AUDIO = 5 * 1024 * 1024


def download(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        audio = response.read(MAX_AUDIO + 1)
    if len(audio) > MAX_AUDIO:
        raise ValueError("配音超過大小限制")
    if not (audio.startswith(b"ID3") or (len(audio) >= 2 and audio[0] == 255 and audio[1] & 224 == 224)):
        raise ValueError("配音格式不符")
    return audio


def main(root=ROOT):
    url = os.getenv("SITE_INTRO_URL") or URL
    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            data = json.loads(response.read(16384))
    except (OSError, ValueError, HTTPException):
        return
    if not isinstance(data, dict):
        return
    text = data.get("text")
    names = [s.strip().replace("_", " ") for s in os.getenv("SITE_INTRO_NAMES", "").splitlines()]
    if not valid(text, names) or data.get("hash") != digest(text):
        print("自介檢查未通過，保留原稿。")
        return
    persona = load(root)
    version = digest(text)
    name = data.get("audio")
    out = root / "audio/intro-glitch.mp3"
    if name is not None and name != f"site-intro-{version}.mp3":
        print("配音檔名不符，保留原稿。")
        return
    if name and (persona.get("siteIntroAudioHash") != version or not out.is_file()):
        try:
            audio = download(urljoin(url, name))
        except (OSError, ValueError, HTTPException):
            print("無法取得有效配音，保留原稿。")
            return
        # 先在暫存目錄完成驗證與寫入，最後才發佈人設中的摘要。
        with tempfile.TemporaryDirectory(dir=root) as folder:
            stage = pathlib.Path(folder)
            (stage / out.name).write_bytes(audio)
            persona["siteIntroAudioHash"] = version
            if persona["siteIntro"] != text:
                persona["siteIntro"] = text
                (stage / "index.html").write_bytes((root / "index.html").read_bytes())
                save(stage, persona)
                (stage / "index.html").replace(root / "index.html")
            else:
                save_persona(stage, persona)
            (stage / out.name).replace(out)
            (stage / "persona.json").replace(root / "persona.json")
    elif persona["siteIntro"] != text:
        persona["siteIntro"] = text
        save(root, persona)


if __name__ == "__main__":
    main()
