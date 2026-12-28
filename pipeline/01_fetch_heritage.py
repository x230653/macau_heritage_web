#!/usr/bin/env python3
"""Step 01: Fetch Macao World Heritage attractions from MGTO with 9-site fallback."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "data" / "raw_heritage.json"
MGTO_URL = "https://www.macaotourism.gov.mo/zh-hant/sightseeing/macao-world-heritage"
MIN_REQUIRED_ATTRACTIONS = 5
MACAO_TZ = timezone(timedelta(hours=8))

# Built-in 9 classic Historic Centre of Macao World Heritage attractions (Fallback)
FALLBACK_ATTRACTIONS: list[dict[str, Any]] = [
    {
        "id": "a-ma-temple",
        "name": "媽閣廟",
        "english_name": "A-Ma Temple",
        "route_group": "south",
        "summary": "始建於明朝弘治年間，是澳門現存最古老的廟宇之一，供奉護海女神媽祖。葡萄牙人登陸時詢問地名，相傳澳門英文名「Macao」即源自「媽閣」音譯。",
        "highlights": ["洋船石浮雕", "弘仁殿與觀音閣", "背山面海的古樹石階"],
        "address": "澳門媽閣廟前地",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 媽閣廟')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "mandarins-house",
        "name": "鄭家大屋",
        "english_name": "Mandarin's House",
        "route_group": "south",
        "summary": "近代著名思想家鄭觀應的故居，也是澳門現存規模最大的嶺南中式大宅，巧妙融合中式青磚院落與西式百葉窗、灰塑門楣等元素。",
        "highlights": ["余慶堂與積善堂", "中西合璧蠔殼窗與灰塑", "《盛世危言》歷史背景"],
        "address": "澳門龍頭左巷10號",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 鄭家大屋')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "st-lawrences-church",
        "name": "聖老楞佐堂",
        "english_name": "St. Lawrence's Church",
        "route_group": "south",
        "summary": "俗稱「風順堂」，是澳門三大古老教堂之一。昔日葡國海員家屬常到此祈求風調雨順，雙鐘樓鵝黃色外觀與高台石階極具新古典主義氣派。",
        "highlights": ["雙鐘樓鵝黃立面", "高台對稱石階與庭院", "教堂內精緻彩色玻璃與木拱頂"],
        "address": "澳門風順堂街",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 聖老楞佐堂')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "st-augustines-square",
        "name": "崗頂前地",
        "english_name": "St. Augustine's Square",
        "route_group": "south",
        "summary": "鋪滿葡式碎石波浪紋的靜謐歐陸小廣場，周邊匯聚崗頂劇院、何東圖書館、聖奧斯定教堂與聖若瑟修院，是感受澳門南歐慢步調的絕佳角落。",
        "highlights": ["中國第一座西式劇院——崗頂劇院", "薄荷綠外牆的何東圖書館", "黑白葡式碎石廣場"],
        "address": "澳門崗頂前地",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 崗頂前地')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "senado-square",
        "name": "議事亭前地",
        "english_name": "Senado Square",
        "route_group": "central",
        "summary": "澳門數百年來的城市心臟，地面以黑白碎石鋪成起伏海浪紋，四周環繞市政署大樓、仁慈堂大樓等粉彩色南歐新古典建築。",
        "highlights": ["標誌性波浪形葡式碎石路", "仁慈堂白色拱廊", "市政署大樓青花瓷磚壁畫"],
        "address": "澳門議事亭前地",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 議事亭前地')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "st-dominics-church",
        "name": "玫瑰堂",
        "english_name": "St. Dominic's Church",
        "route_group": "central",
        "summary": "正式名稱為聖母玫瑰堂，由西班牙道明會修士於1587年興建，明黃色巴洛克外牆配墨綠色百葉窗極為亮眼，後方鐘樓設有聖物寶庫。",
        "highlights": ["明亮鵝黃與墨綠百葉窗外牆", "巴洛克式主祭壇", "三層聖物寶庫珍藏宗教文物"],
        "address": "澳門板樟堂前地",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 玫瑰堂')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "ruins-of-st-pauls",
        "name": "大三巴牌坊",
        "english_name": "Ruins of St. Paul's",
        "route_group": "central",
        "summary": "聖保祿教堂正面前壁遺址，歷經大火後屹立至今。花崗岩立面分為五層，融合歐洲文藝復興巴洛克風格與中式獅子、菊花及漢字刻紋。",
        "highlights": ["五層花崗岩浮雕與東方元素細節", "68級花崗岩大石階", "牌坊後方天主教藝術博物館與墓室"],
        "address": "澳門耶穌會紀念廣場",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 大三巴牌坊')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "mount-fortress",
        "name": "大炮台",
        "english_name": "Mount Fortress",
        "route_group": "heights",
        "summary": "位於大三巴旁柿山之巔，建於17世紀初，原為保護聖保祿教堂與城市防務的核心堡壘。現今炮台平台綠樹成蔭，內部設有澳門博物館，可俯瞰舊城與新葡京天際線。",
        "highlights": ["古炮台俯瞰舊城與新葡京同框視角", "城牆內嵌入的澳門博物館", "昔日氣象台與古炮群"],
        "address": "澳門博物館前地大炮台",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 大炮台')}",
        "source_url": MGTO_URL,
    },
    {
        "id": "guia-fortress",
        "name": "東望洋炮台",
        "english_name": "Guia Fortress",
        "route_group": "heights",
        "summary": "坐落於澳門半島最高點松山之巔，包含東望洋炮台、聖母雪地殿聖堂及中國海岸第一座現代燈塔「東望洋燈塔」，是俯瞰半島、大橋與珠江口的絕佳高點。",
        "highlights": ["中國海岸第一座現代燈塔", "聖母雪地殿中西合璧濕壁畫", "松山纜車登頂與360度全景視野"],
        "address": "澳門松山東望洋炮台",
        "maps_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 東望洋炮台')}",
        "source_url": MGTO_URL,
    },
]

KNOWN_HERITAGE_NAMES = [item["name"] for item in FALLBACK_ATTRACTIONS]


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def fetch_from_mgto() -> tuple[list[dict[str, Any]], str | None]:
    """Attempt to scrape Macao World Heritage spots from MGTO website."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "zh-Hant,zh;q=0.9,en;q=0.8",
    }
    try:
        resp = requests.get(MGTO_URL, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return [], f"HTTP request failed: {exc}"

    html = resp.text
    if len(html) < 500:
        return [], "Response HTML too short (likely JS-rendered shell)"

    soup = BeautifulSoup(html, "html.parser")
    fallback_by_name = {item["name"]: item for item in FALLBACK_ATTRACTIONS}
    found: dict[str, dict[str, Any]] = {}

    # Strategy 1: Scan headings / cards / links for known Macao World Heritage names
    candidates = soup.find_all(["a", "h2", "h3", "h4", "article", "div", "li"])
    for tag in candidates:
        text = normalize_space(tag.get_text(" ", strip=True))
        if not text or len(text) > 220:
            continue
        for known_name in KNOWN_HERITAGE_NAMES:
            if known_name in text and known_name not in found:
                href = ""
                if tag.name == "a" and tag.get("href"):
                    href = urljoin(MGTO_URL, str(tag["href"]))
                else:
                    link = tag.find("a", href=True)
                    if link:
                        href = urljoin(MGTO_URL, str(link["href"]))

                base = dict(fallback_by_name[known_name])
                if href:
                    base["source_url"] = href
                # Try extracting a clean sibling/child paragraph if meaningful
                p_tag = tag.find("p") if tag.name != "a" else None
                if p_tag:
                    desc = normalize_space(p_tag.get_text(" ", strip=True))
                    if len(desc) >= 20:
                        base["summary"] = desc
                found[known_name] = base

    # Keep consistent route ordering
    ordered = [found[name] for name in KNOWN_HERITAGE_NAMES if name in found]
    if len(ordered) < MIN_REQUIRED_ATTRACTIONS:
        return (
            ordered,
            f"Only parsed {len(ordered)} attractions (< {MIN_REQUIRED_ATTRACTIONS}); "
            "page may rely on JS rendering or updated DOM structure.",
        )

    return ordered, None


def main() -> None:
    print(f"[01_fetch_heritage] Fetching MGTO page: {MGTO_URL}")
    scraped, fallback_reason = fetch_from_mgto()

    if fallback_reason is None and len(scraped) >= MIN_REQUIRED_ATTRACTIONS:
        attractions = scraped
        used_fallback = False
        print(f"[01_fetch_heritage] Live scrape succeeded: {len(attractions)} attractions extracted.")
    else:
        attractions = FALLBACK_ATTRACTIONS
        used_fallback = True
        print(f"[01_fetch_heritage] Live scrape fallback triggered: {fallback_reason}")
        print(f"[01_fetch_heritage] Using built-in 9 classic Macao World Heritage attractions.")

    payload = {
        "source_name": "澳門特別行政區政府旅遊局（MGTO）",
        "source_url": MGTO_URL,
        "fetched_at": datetime.now(MACAO_TZ).isoformat(timespec="seconds"),
        "used_fallback": used_fallback,
        "fallback_reason": fallback_reason,
        "count": len(attractions),
        "attractions": attractions,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[01_fetch_heritage] Saved -> {OUTPUT_PATH.relative_to(PROJECT_ROOT)} ({len(attractions)} items)")


if __name__ == "__main__":
    main()
