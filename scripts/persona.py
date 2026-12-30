"""格莉奇（Glitch）的單一人設來源。

真正的內容在 repo 根的 persona.json，Python（日記、頭像、桌寵）與 Cloudflare
Worker（聊天）共用同一份。這裡只負責載入並維持既有的常數名稱。

造型描述拆成兩段：IDENTITY 是不隨服裝變的特徵，OUTFITS 是她的兩套衣服。
IDENTITY 那段跟 ai-comic-starter 的 story/cast.json cast.glitch.identity
**逐字相同**，由 scripts/check_character_sync.py 把關。要改造型先改 persona.json，
再跑那支檢查，不要在各個 generate_*.py 裡各寫一份——那正是造型漂掉的原因。
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
_P = json.loads((ROOT / "persona.json").read_text(encoding="utf-8"))

# 畫風錨點：image 1 是大頭照，跟直播同一張臉（2026-12-30 起；以前用貼圖 01，那是舊臉），鎖畫風、冰藍與淡紫粉配色。
# 兩張圖的圖說放在 persona.json，Worker 的 /img（聊天、格莉奇手機畫自畫像）讀同一份。
REF_IMAGE = _P["styleAnchor"]
REF_DESC = _P["styleAnchorDesc"]
# 角色設計以三視圖為準（髮型、臉、整套衣服），日記插畫當 image 2 一起送。
# 只送貼圖時，模型常照文字把頭髮畫成整齊的漸層鮑伯頭，看起來就不是她。
REF_SHEET = _P["modelSheet"]
REF_SHEET_DESC = _P["modelSheetDesc"]

_G = _P["characters"]["glitch"]
IDENTITY = _G["identity"]
OUTFITS = _G["outfits"]
DEFAULT_OUTFIT = _G["defaultOutfit"]


def sheet(outfit=None):
    """組出送給生圖模型的角色表：IDENTITY 加上指定的那套衣服。

    outfit=None 用 persona.json 的 defaultOutfit（目前是 A，三視圖那套）。
    """
    return f"{IDENTITY}\n\n{OUTFITS[outfit or DEFAULT_OUTFIT]}"


SHEET = sheet()
BASE = _P["imageBase"]
RULES = _P["imageRules"]
VOICE = _P["voice"]
