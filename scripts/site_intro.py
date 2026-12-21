"""首頁文字、逐字稿與配音共用同一份文字摘要。"""
import hashlib
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def load(root):
    return json.loads((root / "persona.json").read_text(encoding="utf-8"))


def save(root, persona):
    text = persona["siteIntro"]
    persona["siteIntroHash"] = digest(text)
    idx = root / "index.html"
    page, count = re.subn(r'(<p class="said" id="said-glitch">)[^<]*(</p>)',
                          lambda m: m[1] + html.escape(text, quote=False) + m[2],
                          idx.read_text(encoding="utf-8"))
    if count != 1:
        raise ValueError("找不到唯一的自介段落")
    idx.write_text(page, encoding="utf-8")
    save_persona(root, persona)


def save_persona(root, persona):
    (root / "persona.json").write_text(json.dumps(persona, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
