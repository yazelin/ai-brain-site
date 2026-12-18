#!/usr/bin/env python3
"""每日自動產出一篇格莉奇部落格文章。GitHub Action 跑。

流程：讀新聞、粉絲留言與 Larch 公開經歷 → 挑靈感 → 決定寫文字日記或畫一張插畫
→ 產內容 → append 進 posts.json → commit & push。

相依：google-genai（文字 + 出圖）。其余一律 stdlib。
金鑰：GEMINI_API_KEY（必填）。可選 GEMINI_WEB_BASE_URL 走自架代理。
圖像模型：GEMINI_IMAGE_MODEL（預設 gemini-3-pro-image-preview）。
"""
import base64
import io
import json
import mimetypes
import os
import random
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import persona  # noqa: E402

ROOT = persona.ROOT
POSTS_JSON = ROOT / "posts.json"
IMG_DIR = ROOT / "images" / "posts"

TZ = timezone(timedelta(hours=8))
_GEMINI_WEB_BASE_URL = os.getenv("GEMINI_WEB_BASE_URL")
IMG_MODEL = os.getenv("GEMINI_IMAGE_MODEL") or "gemini-2.5-flash-image"

NEWS_PROMPT = (
    "Search for today's interesting world news and current events.\n\n"
    "Pick 4-6 news items that are:\n"
    "- Fun, heartwarming, quirky, cultural, scientific, sports, weather, travel, tourism, food, animal, or lifestyle related\n"
    "- From DIFFERENT regions of the world\n"
    "- AVOID: war, terrorism, political controversy, violent crime, disasters with casualties\n\n"
    "For each item, write a 1-sentence summary in 繁體中文. MUST include the city/country.\n\n"
    'Output JSON: {"news": ["繁體中文摘要 1", "繁體中文摘要 2", ...]}'
)

PICK_PROMPT = (
    "今日新聞摘要：\n{news}\n\n"
    "網站的粉絲留言（Giscus）：\n{comments}\n\n"
    "你在 Larch 的公開經歷：\n{larch}\n{larch_priority}\n"
    "最近幾篇日記的靈感：\n{recent}\n\n"
    "你是格莉奇，一個只有 4KB 記憶體的機器人女孩。你對人類有真心的好奇，喜歡糖果、陽光和粉絲留言。\n"
    "從新聞、粉絲留言、Larch 公開經歷裡選一項最想寫成日記或畫成插畫的靈感。"
    "挑近期還沒有寫過的主題。選 Larch 時，把那天的公開經歷當作同一組靈感，重點放在最有感覺的一件事。\n"
    "Larch 的作品使用公開作品名與作者名，其他人一律用匿名稱呼，公開對話用轉述。\n\n"
    "依場景選 1 到 2 張 LINE 貼圖：\n"
    "1＝欸？搞錯了嗎？ 2＝今天也超開心！ 3＝大家加油喵！ 4＝這個太難了吧…… "
    "5＝我沒有卡住！ 6＝要吃好吃的喔 7＝先去睡個覺…… 8＝這樣也可以！？ 9＝謝謝大家的禮物！\n\n"
    '回傳 JSON：{{"inspiration": "原樣複製選中的新聞、粉絲留言或 Larch 轉述", '
    '"source_type": "news、giscus 或 larch", '
    '"comment_key": "有引用粉絲留言時填 C 編號，例如 C1，其餘填空字串", '
    '"comment_source": "有引用粉絲留言時填原文，其餘填空字串", '
    '"angle": "格莉奇看這件事的角度，正體中文，1 到 2 句", '
    '"scene": "用正體中文寫出插畫中格莉奇的動作與場景，1 到 2 句", '
    '"stickers": [1, 2]}}'
)

TEXT_PROMPT = (
    persona.VOICE + "\n\n"
    "今天的靈感：{inspiration}\n{source_guidance}\n"
    "你的角度：{angle}\n"
    "{comments}\n"
    "寫一篇今天的日記（繁體中文，第一人稱，大約 250 到 400 字，分 2-4 段，分段用 \\n\\n）。"
    "寫出你覺得新奇或有趣的地方、當時的反應和聯想，用具體的細節帶出格莉奇的個性。"
    "粉絲留言和主題相關時，可以順便回應。"
    "開頭直接講你看到了什麼，結尾停在你自己的想法上。\n\n"
    'Output JSON: {{"title": "標題，繁體中文，6-15字", "body": "日記正文，可含\\n\\n分段"}}'
)

IMAGE_PROMPT_TPL = (
    persona.BASE + "\n\n"
    "REFERENCE IMAGES:\n- image 1: " + persona.REF_DESC + "\n- image 2: " + persona.REF_SHEET_DESC + "\n\n"
    + persona.SHEET + "\n\n"
    "SCENE (turn this into a single vivid 1:1 illustration):\n{scene}\n\n"
    "Captions/text in the image (if any) MUST be Traditional Chinese or English only.\n\n"
    + persona.RULES
)

CAPTION_PROMPT = (
    persona.VOICE + "\n\n"
    "你剛畫了一張插畫，場景是：{scene}\n"
    "今天的靈感：{inspiration}\n{source_guidance}\n\n"
    "給這張插畫寫一段圖說／短日記（繁體中文，第一人稱，2-4 句）。\n\n"
    'Output JSON: {{"title": "標題，繁體中文，6-15字", "body": "圖說正文，可含\\n\\n分段"}}'
)

LARCH_GUIDANCE = (
    "用第一人稱、正體中文、全形標點，把這幾句公開經歷自然寫進日記。"
    "有試玩或自己逛到的作品時，優先寫實際玩到的內容與感想，並完整寫出作品名與作者名。"
    "其他人一律用匿名稱呼，公開對話用自己的話轉述。新增好友以數量帶過。"
    "用轉述裡有根據的細節寫那天的經歷。"
)


# 12-18：沒有題材時她寫成「新聞版面空蕩蕩、留言區安靜、無聊的待機日」。給具體方向，也不准寫資料來源空了。
ORIGINAL_GUIDANCE = (
    "今天沒有指定題材。從你自己的日常挑一件具體的小事寫，例如畫畫、糖果、陽光、黑洞先生或你的 4KB 記憶體。"
    "寫你做了什麼、看到什麼。新聞、留言、通知這些來源的狀態不寫進日記，也不寫成沒事做、待機或無聊的一天。"
)


def guidance_for(inspiration, larch_source=""):
    if larch_source:
        return LARCH_GUIDANCE
    return ORIGINAL_GUIDANCE if inspiration == "original" else ""


# ── helpers ──────────────────────────────────────────────────────────────────
def _client():
    from google import genai
    if _GEMINI_WEB_BASE_URL:
        return genai.Client(
            api_key=os.getenv("GEMINI_API_KEY", ""),
            http_options={"api_version": "v1beta", "base_url": _GEMINI_WEB_BASE_URL,
                          "timeout": 240_000})
    return genai.Client()


def parse_json(raw, required_keys):
    """從 LLM 回應裡抓 JSON 物件。容錯：去掉 markdown 圍欄、抓第一個 {…}。"""
    if not raw:
        return {}
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    if not raw.startswith("{"):
        m = re.search(r"\{.*\}", raw, re.S)
        if m:
            raw = m.group(0)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if required_keys and not all(k in data for k in required_keys):
        return {}
    return data


def ask(model, prompt, json_mode=True, search=False):
    """文字呼叫。search=True 加 Google Search grounding（看新聞用）。"""
    from google.genai import types
    cfg = None
    if search:
        cfg = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())])
    elif json_mode:
        cfg = types.GenerateContentConfig(response_mime_type="application/json")
    client = _client()
    r = client.models.generate_content(model=model, contents=prompt, config=cfg)
    return r.text or ""


def news_from_lines(raw):
    """模型沒照 JSON 回、改用條列時，收條列的每一行（12-18 兩次都回了內容卻解析不出新聞）。"""
    items = []
    for line in (raw or "").splitlines():
        m = re.match(r"^\s*(?:[-*•‧・]|\d+[.、)）])\s*(.+)$", line)
        text = m and m.group(1).strip().strip('"').strip("，,")
        if text and len(text) >= 15:
            items.append(text)
    return items


def fetch_news():
    print("Stage 1: 看今日新聞…", flush=True)
    for attempt in range(3):
        try:
            raw = ask("gemini-2.5-flash", NEWS_PROMPT, json_mode=False, search=True)
            data = parse_json(raw, ["news"])
            news = data.get("news") if isinstance(data.get("news"), list) else news_from_lines(raw)
            news = [n for n in news if isinstance(n, str) and n.strip()]
            if news:
                for i, n in enumerate(news[:6], 1):
                    print(f"  新聞 {i}: {n[:80]}", flush=True)
                return news[:6]
            print(f"  新聞回應解析不出新聞（第 {attempt + 1} 次，{len(raw or '')} 字），重試…", flush=True)
        except Exception as e:
            print(f"  新聞抓取失敗({e})，重試…", flush=True)
        time.sleep(3)
    print("  新聞抓不到，走「original」靈感。", flush=True)
    return []


# Giscus 留言：用 gh api graphql 抓 GitHub Discussions（分類 General）最近留言。
# 參考 neko-tensei 的 fetch_wishes 模式：giscus 要等第一則留言才會建 discussion，
# 空的就是正常，不擋 pipeline。
COMMENTS_QUERY = """
{ repository(owner:"yazelin", name:"ai-brain-site") {
    discussions(first:20, orderBy:{field:UPDATED_AT, direction:DESC}) {
      nodes { title category { name }
        comments(last:100) { nodes { id body author { login } createdAt } } } } } }
"""


def normalize_comment_text(value):
    """正規化留言文字，供沒有 GitHub ID 的舊文章相容比對。"""
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def used_comment_markers(posts):
    """從既有文章取得已使用的留言 ID，以及舊資料可用的文字標記。"""
    used_ids = set()
    used_texts = set()
    for post in posts or []:
        comment_id = str(post.get("comment_id") or "").strip()
        if comment_id:
            used_ids.add(comment_id)
        else:
            # 只有尚未保存 ID 的舊文章才以文字比對，避免同文不同留言被誤判。
            comment_source = normalize_comment_text(post.get("comment_source"))
            if comment_source:
                used_texts.add(comment_source)
            # 更早期文章若以留言作為主要 inspiration，可能連 comment_source 都沒有。
            inspiration = str(post.get("inspiration") or "").strip()
            if inspiration.startswith("@"):
                used_texts.add(normalize_comment_text(inspiration))
    return used_ids, used_texts


def parse_comments(payload, category="General", limit=12, used_ids=None, used_texts=None):
    """依時間倒序取得最近 limit 則未使用留言；GitHub ID 優先、舊文以文字相容。"""
    try:
        nodes = payload["data"]["repository"]["discussions"]["nodes"]
    except (KeyError, TypeError):
        return []
    used_ids = {str(value).strip() for value in (used_ids or []) if str(value).strip()}
    used_texts = {normalize_comment_text(value) for value in (used_texts or [])
                  if normalize_comment_text(value)}
    out = []
    for d in nodes or []:
        if (d.get("category") or {}).get("name") != category:
            continue
        for c in ((d.get("comments") or {}).get("nodes") or []):
            body = (c.get("body") or "").strip()
            if not body:
                continue
            who = ((c.get("author") or {}).get("login") or "匿名")
            ts = c.get("createdAt") or ""
            comment_id = str(c.get("id") or "").strip()
            text = f"@{who}: {body[:200]}"
            if (comment_id and comment_id in used_ids) or normalize_comment_text(text) in used_texts:
                continue
            out.append({"id": comment_id, "text": text, "created_at": ts})
    # 先排除已使用留言，再依 createdAt 倒序取最近 limit 則。
    out.sort(key=lambda item: item["created_at"], reverse=True)
    return out[:limit]


def fetch_comments(used_ids=None, used_texts=None):
    """抓 Giscus 未使用留言。回 (候選清單, 失敗原因)。"""
    try:
        r = subprocess.run(["gh", "api", "graphql", "-f", f"query={COMMENTS_QUERY}"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return [], f"gh api graphql 失敗: {r.stderr.strip()[:200]}"
        return parse_comments(json.loads(r.stdout), used_ids=used_ids, used_texts=used_texts), None
    except Exception as e:
        return [], f"{type(e).__name__}: {e}"


def comment_prompt_block(comments, with_keys=False):
    """把內部留言候選轉為提示文字；只有選題階段需要短期 C 編號。"""
    if not comments:
        return "(沒有尚未回覆的粉絲留言)"
    lines = []
    for index, comment in enumerate(comments, 1):
        prefix = f"[C{index}] " if with_keys else ""
        lines.append(f"- {prefix}{comment['text']}")
    return "\n".join(lines)


def resolve_comment(comments, comment_key="", comment_source="", inspiration=""):
    """把模型回傳的短期 C 編號／原文解析回具有穩定 GitHub ID 的留言。"""
    match = re.search(r"\bC(\d+)\b", str(comment_key or ""), re.I)
    if match:
        index = int(match.group(1)) - 1
        if 0 <= index < len(comments):
            return comments[index]
    targets = {normalize_comment_text(comment_source), normalize_comment_text(inspiration)} - {""}
    for comment in comments:
        text = normalize_comment_text(comment["text"])
        if text in targets:
            return comment
    return None


def fetch_larch_activity(source):
    """從格莉奇主機的公開位置拿那天的 Larch 經歷（LARCH_ACTIVITY_URL，例：https://…/glitch/public/activity）。
    沒設網址、那天沒有檔案或連不到都回 None，日記照常寫（主機關機不能讓日記失敗）。"""
    base = os.environ.get("LARCH_ACTIVITY_URL", "").strip().rstrip("/")
    if not base:
        return None
    import urllib.error
    import urllib.request
    try:
        req = urllib.request.Request(f"{base}/{source}.json", headers={"User-Agent": "ai-brain-site-daily-post"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            print(f"  抓 Larch 經歷失敗（{source}，HTTP {error.code}）", flush=True)
    except (OSError, ValueError) as error:
        print(f"  抓 Larch 經歷失敗（{source}，{type(error).__name__}）", flush=True)
    return None


def load_larch_activity(posts, today=None):
    """依台北日期找候選，當天沒有時使用前一天。先從格莉奇主機的公開位置拿，拿不到再看 repo 裡的檔。"""
    today = today or datetime.now(TZ).date()
    used = {post.get("larch_source") for post in posts}
    for day in (today, today - timedelta(days=1)):
        source = day.isoformat()
        try:
            text = fetch_larch_activity(source)
            if text is None:
                text = (ROOT / "larch" / "activity" / f"{source}.json").read_text("utf-8")
            feed = json.loads(text)
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as error:
            print(f"  讀取 Larch 經歷失敗（{source}，{type(error).__name__}）", flush=True)
            return None
        if (source in used or not isinstance(feed, dict) or feed.get("date") != source
                or not isinstance(feed.get("items"), list)):
            return None
        items = [item for item in feed["items"]
                 if isinstance(item, dict) and item.get("type") in ("chat", "play", "explore")
                 and isinstance(item.get("text"), str) and item["text"].strip()]
        friends = feed.get("friendsAdded")
        texts = [item["text"].strip() for item in items]
        if type(friends) is int and friends > 0:
            texts.append(f"我在 Larch 新增了 {friends} 位好友。")
        if texts:
            return source, texts, any(item["type"] in ("play", "explore") for item in items)
        return None
    return None


def pick_inspiration(news, comments=None, recent=None, larch=None):
    print("Stage 2: 依個性挑靈感…", flush=True)
    news_block = "\n".join(f"- {n}" for n in news) if news else "（今天沒有新聞可選）"
    comments = comments or []
    cmt_block = comment_prompt_block(comments, with_keys=True)
    recent_block = "\n".join(f"- {r}" for r in recent) if recent else "(還沒有發過文)"
    larch_date, larch_texts, has_play = larch or ("", [], False)
    larch_block = "\n".join(f"- {line}" for line in larch_texts) or "（沒有可用的 Larch 經歷）"
    priority = "今天有試玩作品，優先寫試玩的經歷。" if has_play else ""
    prompt = PICK_PROMPT.format(news=news_block, comments=cmt_block, recent=recent_block,
                                larch=larch_block, larch_priority=priority)
    if comments and not larch:
        # ponytail: 提示裡的 "STRONGLY prefer" 模型連日無視,有未回覆留言就直接指定 C1。
        prompt += (
            "\n\nMANDATORY OVERRIDE：今天回覆粉絲留言 C1。"
            "source_type 填 giscus，comment_key 填 C1，"
            "inspiration 原樣複製 C1 的留言文字。新聞可當作補充。"
        )
    data = parse_json(
        ask("gemini-2.5-flash", prompt),
        ["inspiration", "scene", "source_type", "comment_key"])
    inspiration = data.get("inspiration", "original")
    source_type = data.get("source_type", "news")
    if comments and not larch:
        # 就算模型還是填了 news,一樣走留言分支(下面會挑回候選清單內的留言)。
        source_type = "giscus"
    larch_source = ""
    if source_type == "larch" and larch:
        inspiration = "\n".join(larch_texts)
        larch_source = larch_date
    elif source_type not in ("news", "giscus"):
        source_type = "news"
        inspiration = news[0] if news else "original"
    comment_source = data.get("comment_source", "")
    selected_comment = resolve_comment(
        comments, data.get("comment_key", ""), comment_source, inspiration)
    if not selected_comment and source_type == "giscus" and comments:
        # 模型若漏填／填錯 C 編號，仍只允許使用候選清單內的未使用留言。
        print("  留言編號無法解析，改用最新一則未使用留言", flush=True)
        selected_comment = comments[0]
    if selected_comment and not larch_source:
        comment_source = selected_comment["text"]
        comment_id = selected_comment["id"]
        if source_type == "giscus":
            inspiration = comment_source
    else:
        # 不保留無法映射到 GitHub ID 的模型輸出，避免同一留言日後再次入選。
        comment_source = ""
        comment_id = ""
        if source_type == "giscus":
            source_type = "news"
            inspiration = news[0] if news else "original"
    if source_type == "news" and inspiration not in news:
        inspiration = news[0] if news else "original"
    if inspiration == "original" and larch and not comment_source:
        # 12-18：新聞抓不到時，有那天的經歷就寫經歷，不讓她憑空寫「今天沒事」。
        source_type = "larch"
        inspiration = "\n".join(larch_texts)
        larch_source = larch_date
    angle = data.get("angle", "")
    scene = data.get("scene", "格莉奇坐在螢幕前，天線亂動，畫面出現像素 glitch 方塊。")
    if larch_source:
        # 選題模型也看過粉絲帳號。寫作與插畫直接使用匿名轉述。
        angle = ""
        scene = "依照這些公開經歷，畫格莉奇當時的動作與反應。\n" + inspiration
    stickers = data.get("stickers", [])
    if isinstance(stickers, list):
        stickers = [s for s in stickers if isinstance(s, int) and 1 <= s <= 9][:2]
    else:
        stickers = []
    print(f"  靈感({source_type}): {inspiration[:80]}", flush=True)
    if comment_source:
        print(f"  留言啟發: {comment_source[:80]}", flush=True)
    print(f"  貼圖: {stickers}", flush=True)
    return inspiration, angle, scene, stickers, comment_source, comment_id, larch_source


def gen_text_post(inspiration, angle, comment_source="", larch_source=""):
    print("Stage 3a: 寫文字日記…", flush=True)
    cmt_block = f"最近粉絲留言：- {comment_source}\n" if comment_source else ""
    data = parse_json(
        ask("gemini-2.5-flash", TEXT_PROMPT.format(
            inspiration=inspiration, angle=angle, comments=cmt_block,
            source_guidance=guidance_for(inspiration, larch_source))),
        ["title", "body"])
    return {"type": "text", "title": data["title"], "body": data["body"]}


def gen_image_post(inspiration, scene, stickers=None, larch_source=""):
    print("Stage 3b: 畫插畫…", flush=True)
    prompt = IMAGE_PROMPT_TPL.format(scene=scene)
    img_path = generate_image(prompt)
    if not img_path:
        print("  出圖失敗，退回文字日記。", flush=True)
        return None
    if stickers:
        stamp_image(img_path, stickers)
    # 圖說沒有內文時重問一次；還是空的就丟掉這張圖，退回文字日記。
    for _ in range(2):
        cap = parse_json(
            ask("gemini-2.5-flash", CAPTION_PROMPT.format(
                scene=scene, inspiration=inspiration,
                source_guidance=guidance_for(inspiration, larch_source))),
            ["title", "body"])
        if str(cap.get("body", "")).strip():
            return {"type": "image", "title": cap.get("title") or "今日插畫",
                    "body": cap["body"], "image": img_path}
    print("  圖說兩次都空白，退回文字日記。", flush=True)
    (ROOT / img_path).unlink(missing_ok=True)
    return None


def generate_image(prompt):
    """Gemini 影像模型 + 兩張參考圖（inline_data：畫風錨、三視圖）。回傳相對路徑或 None。"""
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        print("  沒有 GEMINI_API_KEY，跳過出圖。", flush=True)
        return None
    ref = ROOT / persona.REF_IMAGE
    if not ref.exists():
        print(f"  找不到參考圖 {ref}，跳過出圖。", flush=True)
        return None
    today = datetime.now(TZ).strftime("%Y%m%d")
    # ponytail: 同一天重跑不蓋檔，依序 +1 直到空檔名，累積多篇。
    i = 1
    while True:
        out = IMG_DIR / (f"{today}.webp" if i == 1 else f"{today}-{i}.webp")
        if not out.exists():
            break
        i += 1

    parts = [{"text": prompt}]
    # 順序要對上 prompt 的 image 1（畫風錨）、image 2（三視圖）
    for r in (ref, ROOT / persona.REF_SHEET):
        parts.append({"inline_data": {
            "mime_type": mimetypes.guess_type(r.name)[0] or "image/png",
            "data": base64.b64encode(r.read_bytes()).decode()}})
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}
    base_url = (_GEMINI_WEB_BASE_URL or "https://generativelanguage.googleapis.com").rstrip("/")
    url = f"{base_url}/v1beta/models/{IMG_MODEL}:generateContent"
    req = urllib.request.Request(
        url, json.dumps(body).encode(),
        {"Content-Type": "application/json", "x-goog-api-key": key,
         "User-Agent": "glitch-blog/1.0"})
    try:
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=600) as f:
            payload = json.load(f)
    except Exception as e:
        print(f"  出圖請求失敗: {e}", flush=True)
        return None
    raw = _image_bytes(payload)
    if not raw:
        print("  回應裡沒有圖片。", flush=True)
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    # 服務端回的是 1.5MB 的 PNG,而這支腳本每天跑一次,直接落檔等於每年往 git
    # 歷史塞 500MB — 歷史裡的 blob 事後刪不掉,只能在寫進去之前就轉小。
    _save_webp(raw, out)
    print(f"  -> {out.name} ok {int(time.time()-t0)}s {out.stat().st_size/1e6:.2f}MB", flush=True)
    return f"images/posts/{out.name}"


def _save_webp(raw, path):
    """把生圖服務回的原始 bytes 轉成 WebP 落檔。Pillow 不在就原樣寫,寧可胖也不要沒圖。"""
    try:
        from PIL import Image
    except ImportError:
        print("  沒裝 Pillow,原樣落檔(檔案會很大)。", flush=True)
        path.write_bytes(raw)
        return
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.save(path, "WEBP", quality=88, method=6)
    # 日記卡片牆用 360px 縮圖（原圖 1024px 約 160KB）；只有日記插畫需要
    if Path(path).parent == IMG_DIR:
        (IMG_DIR / "thumbs").mkdir(parents=True, exist_ok=True)
        im.thumbnail((360, 360))
        im.save(IMG_DIR / "thumbs" / Path(path).name, "WEBP", quality=80, method=6)


def _image_bytes(payload):
    cands = payload.get("candidates") if isinstance(payload, dict) else None
    for part in ((cands[0].get("content") or {}).get("parts") or []) if cands else []:
        d = (part.get("inlineData") or part.get("inline_data") or {}).get("data")
        if d:
            return base64.b64decode(d)
    return None


def stamp_image(img_path, stickers):
    """把選中的貼圖當簽名章貼到生成圖右下角。PIL 合成，保證一定出現。"""
    try:
        from PIL import Image
    except ImportError:
        print("  沒裝 Pillow，跳過貼圖印章。", flush=True)
        return
    abs_path = ROOT / img_path
    base = Image.open(abs_path).convert("RGBA")
    bw, bh = base.size
    margin = max(12, bw // 30)
    x_cursor = bw - margin
    for num in stickers:
        sp = ROOT / "images" / f"sticker-0{num}.webp"
        if not sp.exists():
            continue
        st = Image.open(sp).convert("RGBA")
        sw = int(bw * 0.18)
        sh = int(st.size[1] * sw / st.size[0])
        st = st.resize((sw, sh), Image.LANCZOS)
        y = bh - sh - margin
        base.alpha_composite(st, (x_cursor - sw, y))
        x_cursor -= sw + 6
    # 存回去要跟 _save_webp 用同一個格式,不然貼完章又變回 PNG。
    base.convert("RGB").save(abs_path, "WEBP", quality=88, method=6)
    print(f"  貼上 {len(stickers)} 張貼圖簽名", flush=True)


# ── main ─────────────────────────────────────────────────────────────────────
def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    existing = json.loads(POSTS_JSON.read_text("utf-8")) if POSTS_JSON.exists() else []
    used_comment_ids, used_comment_texts = used_comment_markers(existing)
    larch = load_larch_activity(existing)
    news = fetch_news()
    comments, cmt_err = fetch_comments(used_comment_ids, used_comment_texts)
    # 已發過的文章靈感，給選題參考避免重複。
    recent = [p.get("inspiration") or p.get("title") or "" for p in existing
              if not p.get("larch_source") and (p.get("inspiration") or p.get("title"))][-10:]
    if cmt_err:
        print(f"  Giscus 留言抓取失敗（不擋 pipeline）: {cmt_err}", flush=True)
    elif comments:
        print(f"  抓到 {len(comments)} 則尚未使用的 Giscus 留言", flush=True)
    else:
        print("  最近沒有尚未使用的 Giscus 留言", flush=True)
    inspiration, angle, scene, stickers, comment_source, comment_id, larch_source = pick_inspiration(
        news, comments, recent, larch)

    # 交替：日期奇數畫圖、偶數寫字（避免每天都同一種）。FORCE_IMAGE 可覆寫。
    import os
    day = int(datetime.now(TZ).strftime("%Y%m%d"))
    want_image = os.getenv("FORCE_IMAGE") == "1" or (day % 2 == 1)

    post = None
    if want_image:
        post = gen_image_post(inspiration, scene, stickers, larch_source)
    if post is None:
        post = gen_text_post(inspiration, angle, comment_source, larch_source)

    post["date"] = datetime.now(TZ).strftime("%Y-%m-%d")
    post["inspiration"] = inspiration if inspiration != "original" else ""
    if comment_source:
        post["comment_source"] = comment_source
    if comment_id:
        post["comment_id"] = comment_id
    if larch_source:
        post["larch_source"] = larch_source
    # 每跑一次就 append 一篇，同一天累積，不覆蓋。
    posts = json.loads(POSTS_JSON.read_text("utf-8")) if POSTS_JSON.exists() else []
    posts.append(post)
    POSTS_JSON.write_text(json.dumps(posts, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"Stage 4: 寫入 posts.json（共 {len(posts)} 篇）", flush=True)

    commit_push(post["date"])


def commit_push(date):
    print("Stage 5: commit & push…", flush=True)
    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email",
                    "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "update_sw_hashes.py")], check=True)
    subprocess.run(["git", "add", "posts.json", "images/posts", "sw.js"], check=True)
    r = subprocess.run(["git", "diff", "--cached", "--quiet"])
    if r.returncode == 0:
        print("  沒有變更，不 commit。", flush=True)
        return
    subprocess.run(["git", "commit", "-m", f"post: {date} 格莉奇日記"], check=True)
    subprocess.run(["git", "push"], check=True)
    print("  推送完成。", flush=True)


if __name__ == "__main__":
    main()
