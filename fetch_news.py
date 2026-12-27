import os, sys, json, re, urllib.parse, html, hashlib, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from deep_translator import GoogleTranslator

def notify():
    topic = os.environ.get("NTFY_TOPIC")
    if not topic or not os.path.exists("notify.json"):
        return
    owner, repo = os.environ["GITHUB_REPOSITORY"].split("/")
    body = json.load(open("notify.json", encoding="utf-8"))
    body.update(topic=topic, click=f"https://{owner}.github.io/{repo}/")
    urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", json.dumps(body).encode()), timeout=30)

if sys.argv[1:] == ["notify"]:
    notify()
    raise SystemExit

def gnews(q, lang="en-US", country="US"):
    q = urllib.parse.quote(q + " when:7d")
    return f"https://news.google.com/rss/search?q={q}&hl={lang}&gl={country}&ceid={country}:{lang[:2]}"

# ใส่ชื่อผู้ใช้ GitHub ที่อยากติดตาม เช่น ["torvalds"]
FOLLOW = []
WEEK = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")

# เพิ่ม/ลบแหล่งข่าวได้ที่นี่
FEEDS = {
 "game": ["https://www.gamespot.com/feeds/game-news/", "https://www.eurogamer.net/feed"],
 "money": ["https://feeds.bbci.co.uk/news/business/rss.xml", "https://www.cnbc.com/id/10000664/device/rss/rss.html"],
 "anime": ["https://www.animenewsnetwork.com/news/rss.xml", "https://myanimelist.net/rss/news.xml"],
 "toon": ["https://www.cartoonbrew.com/feed", "https://www.animationmagazine.net/feed/"],
 "donghua": ["https://news.google.com/rss/search?q=donghua+when:7d&hl=en-US&gl=US&ceid=US:en"],
 "tech": ["https://www.theverge.com/rss/index.xml"],
 "movie": ["https://variety.com/feed/"],
 "music": ["https://www.billboard.com/feed/", gnews("เพลงไทย", "th", "TH")],
 "cdrama": [gnews('"Chinese drama" OR cdrama'), "https://dramapanda.com/feed"],
 "ai": ["https://techcrunch.com/category/artificial-intelligence/feed/", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"],
 "github": [f"https://api.github.com/search/repositories?q=created:>{WEEK}&sort=stars&order=desc&per_page=10"] + [f"https://github.com/{u}.atom" for u in FOLLOW],
 "free": ["https://www.gamerpower.com/api/giveaways?sort-by=date"],
 "thai": ["https://www.matichon.co.th/feed", "https://www.khaosod.co.th/feed", "https://news.google.com/rss?hl=th&gl=TH&ceid=TH:th"],
 "weather": [gnews("พยากรณ์อากาศ OR พายุ OR ฝนตกหนัก", "th", "TH")],
 "space": ["https://spacenews.com/feed/", "https://www.space.com/feeds/all", gnews("SpaceX OR Starlink OR satellite launch")],
 "viral": ["https://rss.upi.com/news/odd_news.rss", gnews("ไวรัล", "th", "TH")],
 "scam": [gnews("มิจฉาชีพ OR แก๊งคอลเซ็นเตอร์ OR หลอกลงทุน", "th", "TH")],
 "celeb": [gnews("ดารา OR บันเทิง", "th", "TH")],
 "marvel": [gnews('Marvel OR "Avengers Doomsday" OR "Doctor Doom"'), "https://www.superherohype.com/feed"],
 "sport": ["https://feeds.bbci.co.uk/sport/rss.xml"],
 "science": ["https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"],
 "world": ["https://feeds.bbci.co.uk/news/world/rss.xml"],
}
tr = GoogleTranslator(source="auto", target="th")

def clean(s):
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(s or "")).split())[:700]

def thai(s):
    try:
        return tr.translate(s) or s if s else ""
    except Exception:
        return s

def entries(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal news reader)"})
    raw = urllib.request.urlopen(req, timeout=30).read().strip()
    if "api.github.com" in url:
        for r in json.loads(raw)["items"]:
            yield {"link": r["html_url"], "title": r["full_name"],
                   "description": f'{r["description"] or ""} | ดาว {r["stargazers_count"]:,} | ภาษา {r["language"] or "-"}'}
        return
    if "gamerpower.com" in url:
        for g in json.loads(raw):
            yield {"link": g["open_giveaway_url"], "title": g["title"], "img": g.get("image", ""),
                   "description": f'หมดเขต {g.get("end_date")} | {g.get("platforms")} | {g.get("description")}'}
        return
    root = ET.fromstring(raw)
    for e in root.iter():
        if e.tag.split("}")[-1] not in ("item", "entry"):
            continue
        d = {}
        for c in e:
            k = c.tag.split("}")[-1]
            d.setdefault(k, c.text or c.get("href"))
            u = c.get("url") or ""
            if u and (k == "thumbnail" or "image" in (c.get("type", "") + c.get("medium", "")) or re.search(r"\.(jpe?g|png|webp)", u, re.I)):
                d.setdefault("img", u)
        m = re.search(r'<img[^>]+src=["\'](https://[^"\']+)', (d.get("encoded") or "") + (d.get("description") or ""))
        if m:
            d.setdefault("img", html.unescape(m.group(1)))
        yield d

try:
    news = json.load(open("news.json", encoding="utf-8"))
except (FileNotFoundError, ValueError):
    news = []
seen = {n["id"] for n in news}
before = len(news)
now = datetime.now(timezone(timedelta(hours=7)))
ok = 0
for cat, urls in FEEDS.items():
    for url in urls:
        try:
            for d in list(entries(url))[:6]:
                link, title = (d.get("link") or "").strip(), clean(d.get("title"))
                i = "n" + hashlib.sha1(link.encode()).hexdigest()[:12]
                if not link or not title or i in seen:
                    continue
                seen.add(i)
                detail = "" if "news.google" in url else clean(d.get("description") or d.get("summary"))
                news.append({"id": i, "cat": cat, "orig": title, "title": title if "api.github" in url else thai(title), "detail": thai(detail),
                             "url": link, "feedimg": d.get("img", ""), "source": url.split("/")[2], "day": now.strftime("%Y-%m-%d"), "at": int(time.time() * 1000)})
            ok += 1
        except Exception as ex:
            print("ข้าม", url, ex)
if not ok:
    raise SystemExit("ดึงข่าวไม่ได้เลยสักแหล่ง")
news.sort(key=lambda n: n["at"], reverse=True)

def media(n):
    img, vid = n.pop("feedimg", ""), ""
    if "news.google" not in n["url"]:
        try:
            req = urllib.request.Request(n["url"], headers={"User-Agent": "Mozilla/5.0 (personal news reader)"})
            page = urllib.request.urlopen(req, timeout=15).read(800000).decode("utf-8", "ignore")
            for tag in re.findall(r"<meta[^>]+>", page):
                if re.search(r'["\']og:image["\']', tag):
                    m = re.search(r'content=["\']([^"\']+)', tag)
                    if m:
                        img = html.unescape(m.group(1))
                        break
            m = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]{11})", page)
            vid = m.group(1) if m else ""
        except Exception as ex:
            print("ไม่ได้รูป", n["url"], ex)
    n["img"], n["vid"] = img, vid

# เติมรูปและวิดีโอให้ข่าวใหม่ รวมถึงข่าวเก่าที่ยังไม่มี
with ThreadPoolExecutor(8) as pool:
    list(pool.map(media, [n for n in news if "img" not in n][:200]))
json.dump(news[:3000], open("news.json", "w", encoding="utf-8"), ensure_ascii=False)

# คำค้นมาแรง เก็บย้อนหลัง 7 วัน
try:
    trends = json.load(open("trends.json", encoding="utf-8"))
except (FileNotFoundError, ValueError):
    trends = {}
today, oldest = now.strftime("%Y-%m-%d"), (now - timedelta(days=6)).strftime("%Y-%m-%d")
for geo in ("TH", "US"):
    days = {d: v for d, v in trends.get(geo, {}).items() if d >= oldest}
    try:
        req = urllib.request.Request(f"https://trends.google.com/trending/rss?geo={geo}", headers={"User-Agent": "Mozilla/5.0"})
        for item in ET.fromstring(urllib.request.urlopen(req, timeout=30).read()).iter("item"):
            f = {}
            for e in item.iter():
                f.setdefault(e.tag.split("}")[-1], (e.text or "").strip())
            raw = f.get("approx_traffic", "0").upper().replace(",", "").rstrip("+")
            mult = {"K": 1000, "M": 1000000}.get(raw[-1:], 1)
            count = int(float(raw.rstrip("KM") or 0) * mult)
            day = days.setdefault(today, {})
            old = day.get(f["title"], [0])[0]
            headline = f.get("news_item_title", "")
            day[f["title"]] = [max(count, old), thai(headline) if geo == "US" else headline, f.get("news_item_url", "")]
    except Exception as ex:
        print("ข้าม trends", geo, ex)
    trends[geo] = days
json.dump(trends, open("trends.json", "w", encoding="utf-8"), ensure_ascii=False)

added = len(news) - before
if added:
    hot = sorted(trends["TH"].get(today, {}).items(), key=lambda x: -x[1][0])[:3]
    msg = "คำค้นมาแรง: " + ", ".join(t for t, _ in hot) if hot else "เปิดดูข่าวได้เลย"
    json.dump({"title": f"ข่าวใหม่ {added} เรื่อง", "message": msg}, open("notify.json", "w", encoding="utf-8"), ensure_ascii=False)
