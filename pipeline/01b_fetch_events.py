#!/usr/bin/env python3
"""Step 01b: Fetch current & upcoming Macao events from MGTO with curated fallback.
Outputs both data/raw_events.json (for script injection) and web/data/events.json (for live UI).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_EVENTS_PATH = PROJECT_ROOT / "data" / "raw_events.json"
WEB_EVENTS_PATH = PROJECT_ROOT / "web" / "data" / "events.json"
MGTO_EVENTS_URL = "https://www.macaotourism.gov.mo/zh-hant/events/calendar"
MACAO_TZ = timezone(timedelta(hours=8))

# Keyword-to-episode matching so scraped live events automatically attach to nearby attractions
EPISODE_KEYWORDS: dict[str, list[str]] = {
    "ep01": ["媽閣", "媽祖", "娘媽", "海事", "下環", "南灣", "土地誕"],
    "ep02": ["鄭家", "亞婆井", "龍頭", "嶺南", "西灣", "醉龍"],
    "ep03": ["崗頂", "劇院", "何東", "聖奧斯定", "音樂", "藝術節", "藝穗"],
    "ep04": ["議事亭", "玫瑰堂", "市政署", "板樟堂", "花車", "巡遊", "土地誕", "燈飾"],
    "ep05": ["大三巴", "大炮台", "耶穌會", "戀愛巷", "光影", "幻彩", "花車", "博物館"],
    "ep06": ["東望洋", "松山", "二龍喉", "大賽車", "煙花", "燈塔", "塔石", "北帝誕"],
}

# Reliable seasonal Macao heritage & city events fallback (used if live page is JS-only or unreachable)
FALLBACK_EVENTS: list[dict[str, Any]] = [
    {
        "id": "evt-light-up-macao",
        "title": "幻彩耀濠江 · 歷史城區光影裝置",
        "date_text": "冬季限定 · 每晚 19:00 – 22:00",
        "venue": "議事亭前地、大三巴、媽閣廟前地",
        "tag": "夜間光影",
        "summary": "澳門冬季人氣光雕與互動燈飾展，把古老教堂立面與石板廣場變成戶外夜遊打卡點。",
        "audio_tip": "最近剛好趕上澳門晚間的光影燈飾季，傍晚逛完老街先別急著走，晚上七點點燈後整個廣場氣氛完全不一樣！",
        "related_episodes": ["ep01", "ep04", "ep05"],
        "url": MGTO_EVENTS_URL,
    },
    {
        "id": "evt-heritage-concert",
        "title": "世遺古蹟室內樂與藝文導賞",
        "date_text": "週末精選場次 · 免費或現場領票",
        "venue": "崗頂劇院、鄭家大屋、玫瑰堂",
        "tag": "古蹟藝文",
        "summary": "在百年劇院與嶺南大宅裡欣賞中樂、弦樂四重奏與限定主題展覽，感受活起來的世界遺產。",
        "audio_tip": "順帶一提，週末這裡不定期會有古蹟小型音樂會跟藝文導賞，走進百年老建築裡聽現場演出特別有儀式感，記得看看門口公告喔！",
        "related_episodes": ["ep02", "ep03", "ep04"],
        "url": MGTO_EVENTS_URL,
    },
    {
        "id": "evt-tap-siac-market",
        "title": "藝墟文創市集與松山慢活散步",
        "date_text": "每週五至週日 · 下午至晚間",
        "venue": "塔石廣場及松山周邊",
        "tag": "文創市集",
        "summary": "匯集澳門在地手作、插畫明信片、精品手沖咖啡與現場彈唱，從東望洋下山後順路逛超愜意。",
        "audio_tip": "如果剛好是週末下午，從東望洋下山後還可以順路去塔石一帶逛逛文創市集，喝杯在地手沖咖啡再買幾張手作明信片！",
        "related_episodes": ["ep05", "ep06"],
        "url": MGTO_EVENTS_URL,
    },
    {
        "id": "evt-ama-cultural-fair",
        "title": "媽閣塘片區文創市集與海事主題展",
        "date_text": "近期展出 · 免費入場",
        "venue": "媽閣廟旁海事工房及媽閣塘片區",
        "tag": "社區活化",
        "summary": "百年造船廠活化而成的文創空間，定期舉辦特色展覽、咖啡快閃與週末市集，就在媽閣廟步行三分鐘處。",
        "audio_tip": "對了，拜完媽閣廟先別急著搭車離開，旁邊步行三分鐘的媽閣塘片區最近常有文創展跟快閃咖啡市集，順路去逛超好拍！",
        "related_episodes": ["ep01", "ep02"],
        "url": MGTO_EVENTS_URL,
    },
]


def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def infer_related_episodes(text: str) -> list[str]:
    matched: list[str] = []
    for ep_id, kws in EPISODE_KEYWORDS.items():
        if any(kw in text for kw in kws):
            matched.append(ep_id)
    return matched or ["ep04", "ep05"]


def fetch_mgto_events() -> tuple[list[dict[str, Any]], str | None]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "zh-Hant,zh;q=0.9,en;q=0.8",
    }
    try:
        resp = requests.get(MGTO_EVENTS_URL, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return [], f"HTTP request failed: {exc}"

    soup = BeautifulSoup(resp.text, "html.parser")
    events: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    # Attempt to extract event cards/links containing /events/ in href
    for a in soup.find_all("a", href=True):
        href = str(a["href"])
        if "/events/" not in href or href.rstrip("/").endswith("/calendar"):
            continue
        raw_label = clean_text(a.get_text(" ", strip=True))
        if len(raw_label) < 5 or len(raw_label) > 85:
            continue
        # Skip generic nav links & plain public holiday notices
        if any(skip in raw_label for skip in ["盛事月曆", "全部活動", "查看更多", "主頁", "搜尋", "公眾假期"]):
            continue

        # Strip category prefix and extract leading date if present (e.g. "盛事推介 2月19及28日 活動名")
        cleaned = re.sub(r"^(盛事推介|精選盛事|節慶盛事)\s*", "", raw_label).strip()
        date_text = "澳門旅遊局近期盛事"
        m = re.match(r"^(\d{1,2}月[^\s]{1,14}日?)\s+(.+)$", cleaned)
        if m:
            date_text = m.group(1).strip()
            title = m.group(2).strip()
        else:
            title = cleaned

        if len(title) < 3 or title in seen_titles:
            continue
        seen_titles.add(title)
        rel_eps = infer_related_episodes(title)
        full_url = urljoin(MGTO_EVENTS_URL, href)
        events.append(
            {
                "id": f"evt-live-{len(events) + 1}",
                "title": title,
                "date_text": date_text,
                "venue": "澳門歷史城區及周邊",
                "tag": "官方盛事",
                "summary": f"澳門旅遊局官方推介活動「{title}」（{date_text}），點擊查看最新場次與交通資訊。",
                "audio_tip": f"近期澳門還有官方人氣盛事「{title}」，時間在{date_text}，行程搭得上的話千萬別錯過！",
                "related_episodes": rel_eps,
                "url": full_url,
            }
        )
        if len(events) >= 6:
            break

    if len(events) < 2:
        return [], f"Parsed only {len(events)} live events (calendar may be JS-rendered)."
    return events, None


def main() -> None:
    print(f"[01b_fetch_events] Fetching Macao events: {MGTO_EVENTS_URL}")
    live_events, reason = fetch_mgto_events()

    if reason is None and len(live_events) >= 2:
        events = live_events
        used_fallback = False
        print(f"[01b_fetch_events] Live events scrape succeeded: {len(events)} events.")
    else:
        events = FALLBACK_EVENTS
        used_fallback = True
        print(f"[01b_fetch_events] Fallback triggered: {reason}")
        print(f"[01b_fetch_events] Using {len(events)} curated seasonal Macao events.")

    now_iso = datetime.now(MACAO_TZ).isoformat(timespec="seconds")
    payload = {
        "source_name": "澳門特別行政區政府旅遊局（MGTO）盛事月曆",
        "source_url": MGTO_EVENTS_URL,
        "updated_at": now_iso,
        "used_fallback": used_fallback,
        "fallback_reason": reason,
        "events": events,
    }

    for out_path in (RAW_EVENTS_PATH, WEB_EVENTS_PATH):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[01b_fetch_events] Saved -> {out_path.relative_to(PROJECT_ROOT)} ({len(events)} events)")


if __name__ == "__main__":
    main()
