"""取回格莉奇公開的提議，驗證後只更新文字與逐字稿。"""
from http.client import HTTPException
import json
import os
import pathlib
import urllib.request

import regex
from opencc import OpenCC

if __package__:
    from .site_intro import ROOT, digest, load, save
else:
    from site_intro import ROOT, digest, load, save

URL = "https://ching-tech.ddns.net/glitch/public/site-intro.json"
RULES = json.loads(pathlib.Path(__file__).with_name("site-intro-rules.json").read_text(encoding="utf-8"))


def valid(text, names=()):
    if not isinstance(text, str) or not 120 <= len(text) <= 260:
        return False
    if not all(term in text for term in RULES["required"]):
        return False
    rest = text.replace("2026 年 8 月 5 日", "", 1).replace("4KB", "", 1)
    if any(regex.search(pattern, rest) for pattern in RULES["reject"].values()):
        return False
    if any(len(name) > 1 and "亞澤" not in name and name in text for name in names):
        return False
    return OpenCC("s2t").convert(text) == text


def main(root=ROOT):
    try:
        with urllib.request.urlopen(os.getenv("SITE_INTRO_URL") or URL, timeout=15) as response:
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
    if persona["siteIntro"] != text:
        persona["siteIntro"] = text
        save(root, persona)


if __name__ == "__main__":
    main()
