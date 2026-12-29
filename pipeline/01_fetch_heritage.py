#!/usr/bin/env python3
"""Step 01: Fetch the complete Historic Centre of Macao UNESCO World Heritage sites
from MGTO (index + detail pages) with a full 30-site offline fallback
(22 core historic buildings + 8 squares).
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "data" / "raw_heritage.json"
MGTO_URL = "https://www.macaotourism.gov.mo/zh-hant/sightseeing/macao-world-heritage"
MACAO_TZ = timezone(timedelta(hours=8))

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "zh-Hant,zh;q=0.9,en;q=0.8",
}


def maps_url(query: str) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(query)}"


# Complete Historic Centre of Macao UNESCO World Heritage catalog:
# 22 core historic buildings + 8 squares = 30 sites, ordered south-to-north along walking routes.
COMPLETE_HERITAGE_FALLBACK: list[dict[str, Any]] = [
    # --- EP 01: 媽閣街 RUA DA BARRA (南端海事起點) ---
    {
        "id": "a-ma-temple",
        "name": "媽閣廟",
        "aliases": ["媽祖閣"],
        "category": "building",
        "english_name": "A-Ma Temple",
        "portuguese_name": "Templo de A-Má",
        "route_ep": "ep01",
        "lat": 22.1862,
        "lng": 113.5312,
        "summary": "始建於明朝弘治元年（1488年），是澳門現存最古老的廟宇，背山面海供奉護海女神媽祖。葡萄牙人初抵澳門詢問地名，相傳英文名「Macao」便源自「媽閣」音譯。",
        "highlights": ["明代洋船石刻", "正覺禪林與弘仁殿", "古榕樹與盤香煙霧"],
        "address": "澳門媽閣廟前地",
        "maps_url": maps_url("澳門 媽閣廟"),
        "source_url": MGTO_URL,
    },
    {
        "id": "barra-square",
        "name": "媽閣廟前地",
        "aliases": [],
        "category": "square",
        "english_name": "Barra Square",
        "portuguese_name": "Largo do Pagode da Barra",
        "route_ep": "ep01",
        "lat": 22.1860,
        "lng": 113.5308,
        "summary": "位於媽閣廟正前方的海濱廣場，以黑白葡式碎石鋪出波浪圖案，是中國傳統廟宇與葡式海事廣場交會的起點。",
        "highlights": ["波浪紋葡式碎石地磚", "昔日漁港與內港海岸線", "媽祖誕戲棚慶典場地"],
        "address": "澳門媽閣廟前地",
        "maps_url": maps_url("澳門 媽閣廟前地"),
        "source_url": MGTO_URL,
    },
    {
        "id": "moorish-barracks",
        "name": "港務局大樓",
        "aliases": ["嚤囉兵營"],
        "category": "building",
        "english_name": "Moorish Barracks",
        "portuguese_name": "Quartel dos Mouros",
        "route_ep": "ep01",
        "lat": 22.1877,
        "lng": 113.5326,
        "summary": "建於1874年，由意大利建築師卡蘇托設計，原為駐守澳門的印度警隊兵營，現為海事及水務局辦公地。鵝黃色建築結合阿拉伯伊斯蘭拱券與寬闊外廊，充滿異國情調。",
        "highlights": ["鵝黃與白色伊斯蘭尖拱外廊", "花崗岩高台基座", "澳門罕見的印度摩爾式建築"],
        "address": "澳門媽閣斜巷",
        "maps_url": maps_url("澳門 港務局大樓"),
        "source_url": MGTO_URL,
    },
    {
        "id": "lilau-square",
        "name": "亞婆井前地",
        "aliases": [],
        "category": "square",
        "english_name": "Lilau Square",
        "portuguese_name": "Largo do Lilau",
        "route_ep": "ep01",
        "lat": 22.1886,
        "lng": 113.5343,
        "summary": "昔日澳門主要天然泉水源頭，也是早期葡萄牙人聚居地。老澳門俗語「飲過亞婆井水，忘不掉澳門」正出於此，百年大榕樹與粉彩南歐老宅圍繞出極為清幽的街角。",
        "highlights": ["百年大榕樹蔭", "南歐粉彩老宅立面", "「飲過亞婆井水」在地民諺"],
        "address": "澳門亞婆井前地",
        "maps_url": maps_url("澳門 亞婆井前地"),
        "source_url": MGTO_URL,
    },
    # --- EP 02: 風順堂街 RUA DE SÃO LOURENÇO (嶺南名宅與古老教堂) ---
    {
        "id": "mandarins-house",
        "name": "鄭家大屋",
        "aliases": [],
        "category": "building",
        "english_name": "Mandarin's House",
        "portuguese_name": "Casa do Mandarim",
        "route_ep": "ep02",
        "lat": 22.1890,
        "lng": 113.5342,
        "summary": "晚清思想家鄭觀應故居，建於1869年前，佔地約4,000平方米，是澳門現存最大的嶺南傳統中式大宅。屋內融合中式青磚院落、月洞門與西式百葉窗、印度雲母蠔殼窗及灰塑門楣。",
        "highlights": ["余慶堂與積善堂", "中西合璧蠔殼窗與灰塑", "《盛世危言》誕生地"],
        "address": "澳門龍頭左巷10號",
        "maps_url": maps_url("澳門 鄭家大屋"),
        "source_url": MGTO_URL,
    },
    {
        "id": "st-lawrences-church",
        "name": "聖老楞佐堂",
        "aliases": ["風順堂"],
        "category": "building",
        "english_name": "St. Lawrence's Church",
        "portuguese_name": "Igreja de São Lourenço",
        "route_ep": "ep02",
        "lat": 22.1905,
        "lng": 113.5366,
        "summary": "澳門三大古老教堂之一，華人俗稱「風順堂」。昔日葡籍海員家屬常來此祈求風調雨順，現貌為1846年重建的新古典主義風格，對稱高台雙石階與鵝黃雙鐘樓氣勢典雅。",
        "highlights": ["對稱雙石階與高台棕櫚庭院", "鵝黃色雙鐘樓立面", "彩繪玻璃與華麗木拱頂"],
        "address": "澳門風順堂街",
        "maps_url": maps_url("澳門 聖老楞佐堂"),
        "source_url": MGTO_URL,
    },
    {
        "id": "st-josephs-seminary-and-church",
        "name": "聖若瑟修院及聖堂",
        "aliases": ["聖若瑟修院聖堂", "三巴仔"],
        "category": "building",
        "english_name": "St. Joseph's Seminary and Church",
        "portuguese_name": "Seminário e Igreja de São José",
        "route_ep": "ep02",
        "lat": 22.1917,
        "lng": 113.5372,
        "summary": "由耶穌會士於1728年創辦、聖堂建於1758年，俗稱「三巴仔」。是澳門最具代表性的巴洛克建築之一，內部設有宏偉的羅馬式穹頂與螺旋紋飾柱，修院藏珍館典藏大量宗教藝術文物。",
        "highlights": ["巴洛克弧形山花立面", "19米高羅馬式大穹頂", "聖方濟各‧沙勿略手骨聖髑"],
        "address": "澳門三巴仔橫街",
        "maps_url": maps_url("澳門 聖若瑟修院及聖堂"),
        "source_url": MGTO_URL,
    },
    # --- EP 03: 崗頂前地 LARGO DE SANTO AGOSTINHO (南歐藝文廣場) ---
    {
        "id": "st-augustines-square",
        "name": "崗頂前地",
        "aliases": [],
        "category": "square",
        "english_name": "St. Augustine's Square",
        "portuguese_name": "Largo de Santo Agostinho",
        "route_ep": "ep03",
        "lat": 22.1924,
        "lng": 113.5378,
        "summary": "古木參天、鋪滿黑白葡式碎石波浪紋的寧靜高地小廣場，四周罕見地匯聚劇院、圖書館、教堂與修院四座世界遺產建築，宛如南歐小鎮縮影。",
        "highlights": ["四座世遺環繞的碎石廣場", "老樹林蔭與復古路燈長椅", "遠離喧囂的文藝散步角落"],
        "address": "澳門崗頂前地",
        "maps_url": maps_url("澳門 崗頂前地"),
        "source_url": MGTO_URL,
    },
    {
        "id": "dom-pedro-v-theatre",
        "name": "崗頂劇院",
        "aliases": ["伯多祿五世劇院"],
        "category": "building",
        "english_name": "Dom Pedro V Theatre",
        "portuguese_name": "Teatro Dom Pedro V",
        "route_ep": "ep03",
        "lat": 22.1925,
        "lng": 113.5375,
        "summary": "始建於1860年，原名伯多祿五世劇院，是中國第一座西式劇院。薄荷綠配白色新古典立面與三角形山花極具辨識度，內部設有貝殼形觀眾廳、二樓包廂及典雅鏡廳舞廳。",
        "highlights": ["中國第一座西式劇院", "薄荷綠新古典羅馬柱立面", "復古紅絨座椅與鏡廳舞廳"],
        "address": "澳門崗頂前地",
        "maps_url": maps_url("澳門 崗頂劇院"),
        "source_url": MGTO_URL,
    },
    {
        "id": "sir-robert-ho-tung-library",
        "name": "何東圖書館",
        "aliases": ["何東圖書館大樓"],
        "category": "building",
        "english_name": "Sir Robert Ho Tung Library",
        "portuguese_name": "Biblioteca Sir Robert Ho Tung",
        "route_ep": "ep03",
        "lat": 22.1922,
        "lng": 113.5376,
        "summary": "建於1894年前，原為香港紳商何東爵士的避暑別墅，1958年依其遺囑改作公共圖書館。鵝黃外牆配墨綠百葉窗與前庭拱廊，穿過主樓後更藏有一座清幽雅致的庭園花園。",
        "highlights": ["鵝黃色歐陸別墅拱廊", "隱藏版靜謐後花園", "古籍藏書室與現代閱讀空間"],
        "address": "澳門崗頂前地3號",
        "maps_url": maps_url("澳門 何東圖書館"),
        "source_url": MGTO_URL,
    },
    {
        "id": "st-augustines-church",
        "name": "聖奧斯定教堂",
        "aliases": ["龍嵩廟"],
        "category": "building",
        "english_name": "St. Augustine's Church",
        "portuguese_name": "Igreja de Santo Agostinho",
        "route_ep": "ep03",
        "lat": 22.1926,
        "lng": 113.5381,
        "summary": "由西班牙奧斯定會修士於1591年創建，早年曾以蒲葵葉覆頂，風吹時宛如龍鬚飄動，故華人稱之為「龍嵩廟」。現今教堂為1874年改建，供奉苦難耶穌像，為每年苦難善耶穌聖像出遊起點。",
        "highlights": ["「龍嵩廟」趣味地名典故", "淡黃與白色石柱立面", "苦難耶穌聖像祭壇"],
        "address": "澳門崗頂前地2號",
        "maps_url": maps_url("澳門 聖奧斯定教堂"),
        "source_url": MGTO_URL,
    },
    # --- EP 04: 議事亭前地 LARGO DO SENADO (中區心臟與古老商街) ---
    {
        "id": "senado-square",
        "name": "議事亭前地",
        "aliases": ["噴水池"],
        "category": "square",
        "english_name": "Senado Square",
        "portuguese_name": "Largo do Senado",
        "route_ep": "ep04",
        "lat": 22.1935,
        "lng": 113.5398,
        "summary": "數百年來澳門的城市中心與節慶核心，廣場鋪設由葡萄牙工匠手工敲砌的黑白波浪紋碎石路，四周環繞粉彩南歐新古典建築群。",
        "highlights": ["黑白波浪葡式碎石地磚", "南歐粉彩騎樓建築群", "節慶燈飾與市民聚集地"],
        "address": "澳門議事亭前地",
        "maps_url": maps_url("澳門 議事亭前地"),
        "source_url": MGTO_URL,
    },
    {
        "id": "leal-senado-building",
        "name": "民政總署大樓",
        "aliases": ["市政署大樓", "議事亭"],
        "category": "building",
        "english_name": "Leal Senado Building",
        "portuguese_name": "Edifício do Leal Senado",
        "route_ep": "ep04",
        "lat": 22.1932,
        "lng": 113.5395,
        "summary": "始建於1784年，現稱市政署大樓，是澳門最具代表性的市政建築。一樓大廳牆面鑲嵌精美的葡式藍白青花瓷磚畫，後方設有靜謐的葡式石階中庭後花園，二樓藏有歷史悠久的議事廳圖書館。",
        "highlights": ["葡式藍白青花瓷磚牆", "鬧中取靜的後花園噴泉", "古典木雕圖書館與畫廊"],
        "address": "澳門亞美打利庇盧大馬路（新馬路）163號",
        "maps_url": maps_url("澳門 市政署大樓"),
        "source_url": MGTO_URL,
    },
    {
        "id": "sam-kai-vui-kun",
        "name": "三街會館",
        "aliases": ["關帝古廟"],
        "category": "building",
        "english_name": "Sam Kai Vui Kun (Kuan Tai Temple)",
        "portuguese_name": "Templo de Sam Kai Vui Kun",
        "route_ep": "ep04",
        "lat": 22.1941,
        "lng": 113.5391,
        "summary": "建於清乾隆年間，昔日是營地大街、關前街與草堆街三大華人商街的議事中心，內設關帝廟。緊鄰議事亭前地西側，展現華商自治機構與葡式市政廣場比鄰而居的獨特歷史。",
        "highlights": ["清代三街華商議事公所", "青磚紅柱嶺南廟宇立面", "見證中西社區共存格局"],
        "address": "澳門公局新市南街10號",
        "maps_url": maps_url("澳門 三街會館"),
        "source_url": MGTO_URL,
    },
    {
        "id": "holy-house-of-mercy",
        "name": "仁慈堂大樓",
        "aliases": [],
        "category": "building",
        "english_name": "Holy House of Mercy",
        "portuguese_name": "Santa Casa da Misericórdia",
        "route_ep": "ep04",
        "lat": 22.1938,
        "lng": 113.5401,
        "summary": "由澳門首任主教賈尼路於1569年創立，是中國境內最早的西式慈善機構。純白色新古典主義拱廊立面坐落於議事亭前地東側，二樓設有仁慈堂博物館。",
        "highlights": ["純白對稱新古典拱廊", "議事亭前地最佳二樓俯拍視角", "16世紀慈善機構歷史文物"],
        "address": "澳門仁慈堂右巷2號",
        "maps_url": maps_url("澳門 仁慈堂大樓"),
        "source_url": MGTO_URL,
    },
    {
        "id": "cathedral-square",
        "name": "大堂前地",
        "aliases": [],
        "category": "square",
        "english_name": "Cathedral Square",
        "portuguese_name": "Largo da Sé",
        "route_ep": "ep04",
        "lat": 22.1934,
        "lng": 113.5416,
        "summary": "位於議事亭前地東側高地上的開闊廣場，中央設有十字架石座與歐式噴泉，緊鄰天主教澳門教區主教座堂與主教公署，氣氛莊嚴而靜謐。",
        "highlights": ["十字架與碎石噴泉廣場", "教區主教座堂與主教公署", "俯瞰舊城巷弄的靜謐平台"],
        "address": "澳門大堂前地",
        "maps_url": maps_url("澳門 大堂前地"),
        "source_url": MGTO_URL,
    },
    {
        "id": "cathedral",
        "name": "大堂",
        "aliases": ["主教座堂", "望德聖母堂"],
        "category": "building",
        "english_name": "Cathedral of the Nativity of Our Lady",
        "portuguese_name": "Igreja da Sé",
        "route_ep": "ep04",
        "lat": 22.1935,
        "lng": 113.5419,
        "summary": "天主教澳門教區的主教座堂，始建於1622年前，現貌為1937年以鋼筋混凝土重建的新古典外觀。外牆飾有上海批盪石材與不對稱雙塔，過去歷任澳督上任皆須至此行禮。",
        "highlights": ["澳門教區最高等級教堂", "花崗岩雙塔與彩繪玻璃窗", "昔日澳督就職傳統儀式地"],
        "address": "澳門大堂前地1號",
        "maps_url": maps_url("澳門 大堂 主教座堂"),
        "source_url": MGTO_URL,
    },
    {
        "id": "lou-kau-mansion",
        "name": "盧家大屋",
        "aliases": ["金玉堂"],
        "category": "building",
        "english_name": "Lou Kau Mansion",
        "portuguese_name": "Casa de Lou Kau",
        "route_ep": "ep04",
        "lat": 22.1941,
        "lng": 113.5413,
        "summary": "落成於1889年，為晚清澳門富商盧華紹（盧九）家族舊宅。典型廣府西關大屋三間三進格局，卻大膽融入葡式百葉窗、彩色滿洲窗與西式石膏假天花，精雕細琢堪稱嶺南工藝教科書。",
        "highlights": ["三間三進天井採光設計", "繽紛彩色滿洲窗與磚雕", "中式屏風與西式灰塑混搭"],
        "address": "澳門大堂巷7號",
        "maps_url": maps_url("澳門 盧家大屋"),
        "source_url": MGTO_URL,
    },
    {
        "id": "st-dominics-square",
        "name": "板樟堂前地",
        "aliases": [],
        "category": "square",
        "english_name": "St. Dominic's Square",
        "portuguese_name": "Largo de São Domingos",
        "route_ep": "ep04",
        "lat": 22.1946,
        "lng": 113.5405,
        "summary": "連接議事亭前地與大三巴手信街的必經步行廣場，因玫瑰堂昔日木板搭建而得名「板樟堂」，是中區最熱鬧的街頭文化與商業交匯點。",
        "highlights": ["連接議事亭與大三巴的樞紐", "鵝黃玫瑰堂正前方取景位", "百年老街商鋪林立"],
        "address": "澳門板樟堂前地",
        "maps_url": maps_url("澳門 板樟堂前地"),
        "source_url": MGTO_URL,
    },
    {
        "id": "st-dominics-church",
        "name": "玫瑰堂",
        "aliases": ["聖母玫瑰堂", "板樟堂"],
        "category": "building",
        "english_name": "St. Dominic's Church",
        "portuguese_name": "Igreja de São Domingos",
        "route_ep": "ep04",
        "lat": 22.1949,
        "lng": 113.5407,
        "summary": "由西班牙道明會修士於1587年興建，因最初以樟木板搭建而獲稱「板樟堂」。明黃色巴洛克立面配墨綠百葉窗格外亮眼，1822年澳門第一份近代報紙亦在此創刊，後方鐘樓設有聖物寶庫。",
        "highlights": ["鵝黃立面與墨綠百葉窗", "三層樓聖物寶庫珍藏", "1822年澳門首份報紙印刷地"],
        "address": "澳門板樟堂前地",
        "maps_url": maps_url("澳門 玫瑰堂"),
        "source_url": MGTO_URL,
    },
    # --- EP 05: 大三巴街 RUA DE SÃO PAULO (大三巴與舊城防線) ---
    {
        "id": "company-of-jesus-square",
        "name": "耶穌會紀念廣場",
        "aliases": [],
        "category": "square",
        "english_name": "Company of Jesus Square",
        "portuguese_name": "Largo da Companhia de Jesus",
        "route_ep": "ep05",
        "lat": 22.1971,
        "lng": 113.5408,
        "summary": "位於大三巴牌坊68級花崗岩大石階正下方的紀念廣場，得名於當年興建聖保祿學院與教堂的耶穌會，是仰望大三巴全景的最佳起點。",
        "highlights": ["68級花崗岩大石階", "中葡友誼雕像「男女與狗」", "大三巴全景仰拍位置"],
        "address": "澳門耶穌會紀念廣場",
        "maps_url": maps_url("澳門 耶穌會紀念廣場"),
        "source_url": MGTO_URL,
    },
    {
        "id": "ruins-of-st-pauls",
        "name": "大三巴牌坊",
        "aliases": ["聖保祿教堂遺址"],
        "category": "building",
        "english_name": "Ruins of St. Paul's",
        "portuguese_name": "Ruínas de São Paulo",
        "route_ep": "ep05",
        "lat": 22.1974,
        "lng": 113.5408,
        "summary": "聖保祿教堂正面前壁遺址，歷經三次大火，於1835年廚房失火燒毀木構後僅餘花崗岩前壁。五層雕刻融合歐洲巴洛克架構與中式石獅、日本菊花、漢字銘文與七頭蛇彩蛋，後方設有墓室與天主教藝術博物館。",
        "highlights": ["五層東西合璧花崗岩浮雕", "漢字銘文與七頭蛇雕刻細節", "牌坊後方鋼架步道與地下墓室"],
        "address": "澳門大三巴斜巷",
        "maps_url": maps_url("澳門 大三巴牌坊"),
        "source_url": MGTO_URL,
    },
    {
        "id": "na-tcha-temple",
        "name": "哪吒廟",
        "aliases": ["大三巴哪吒廟"],
        "category": "building",
        "english_name": "Na Tcha Temple",
        "portuguese_name": "Templo de Na Tcha",
        "route_ep": "ep05",
        "lat": 22.1977,
        "lng": 113.5405,
        "summary": "建於1888年，緊貼大三巴牌坊右側山坡。當年澳門鼠疫流行，附近居民求神驅疫而建。小巧玲瓏的傳統中式單開間廟宇與高聳的西洋教堂遺址僅一牆之隔，是澳門中西文化和平共處的最佳縮影。",
        "highlights": ["與大三巴僅一牆之隔的奇景", "驅疫歷史背景與哪吒展館", "簡樸歇山頂灰雕工藝"],
        "address": "澳門大三巴右鄰",
        "maps_url": maps_url("澳門 哪吒廟 大三巴"),
        "source_url": MGTO_URL,
    },
    {
        "id": "old-city-walls",
        "name": "舊城牆遺址",
        "aliases": [],
        "category": "building",
        "english_name": "Section of the Old City Walls",
        "portuguese_name": "Troço das Antigas Muralhas de Defesa",
        "route_ep": "ep05",
        "lat": 22.1977,
        "lng": 113.5404,
        "summary": "就在哪吒廟後方，現存長約18.5米、建於16世紀末至17世紀初的古城牆殘段。牆體以泥土、細砂、稻草、碎石及蠔殼粉夯築而成（俗稱「舂牆」），歷經四百年風雨仍堅硬如石。",
        "highlights": ["四百年前「舂牆」夯土工藝", "肉眼可見的細砂碎石與蠔殼粉", "明末清初澳門防禦體系見證"],
        "address": "澳門大三巴哪吒廟側",
        "maps_url": maps_url("澳門 舊城牆遺址"),
        "source_url": MGTO_URL,
    },
    {
        "id": "mount-fortress",
        "name": "大炮台",
        "aliases": ["聖保祿炮台", "中央炮台"],
        "category": "building",
        "english_name": "Mount Fortress",
        "portuguese_name": "Fortaleza do Monte",
        "route_ep": "ep05",
        "lat": 22.1971,
        "lng": 113.5422,
        "summary": "坐落大三巴旁柿山之巔，建於1617至1626年，原為耶穌會防禦堡壘。1622年荷蘭艦隊進攻時，炮台精準擊中敵軍火藥桶扭轉戰局。如今平台綠樹成蔭，內部嵌入澳門博物館，古炮瞄準新葡京成為必拍機位。",
        "highlights": ["1622年擊退荷蘭艦隊傳奇", "古炮瞄準新葡京新舊同框視角", "城牆內的澳門博物館"],
        "address": "澳門博物館前地大炮台",
        "maps_url": maps_url("澳門 大炮台"),
        "source_url": MGTO_URL,
    },
    # --- EP 06: 東望洋斜巷 CALÇADA DA GUIA (北端花園與半島之巔) ---
    {
        "id": "camoes-square",
        "name": "白鴿巢前地",
        "aliases": [],
        "category": "square",
        "english_name": "Camões Square",
        "portuguese_name": "Praça de Luís de Camões",
        "route_ep": "ep06",
        "lat": 22.1997,
        "lng": 113.5403,
        "summary": "位於歷史城區西北端、緊鄰白鴿巢公園的社區廣場，周圍聚集聖安多尼教堂、東方基金會會址與基督教墳場，充滿濃厚的在地老街生活感。",
        "highlights": ["澳門最古老公園白鴿巢入口", "三座北端世遺必經起點", "老街坊晨運下棋的真實日常"],
        "address": "澳門白鴿巢前地",
        "maps_url": maps_url("澳門 白鴿巢前地"),
        "source_url": MGTO_URL,
    },
    {
        "id": "st-anthonys-church",
        "name": "聖安多尼教堂",
        "aliases": ["花王堂"],
        "category": "building",
        "english_name": "St. Anthony's Church",
        "portuguese_name": "Igreja de Santo António",
        "route_ep": "ep06",
        "lat": 22.1991,
        "lng": 113.5402,
        "summary": "始建於1558至1560年，是澳門三大古老教堂之一。聖安多尼被奉為婚姻主保聖人，昔日葡人婚禮多於此舉行、新娘手捧鮮花，因而獲華人暱稱為「花王堂」。",
        "highlights": ["浪漫的「花王堂」婚禮傳統", "澳門三大古老教堂之一", "1930年重建的新古典灰白石牆"],
        "address": "澳門花王堂前地",
        "maps_url": maps_url("澳門 聖安多尼教堂"),
        "source_url": MGTO_URL,
    },
    {
        "id": "casa-garden",
        "name": "東方基金會會址",
        "aliases": ["賈梅士博物院舊址"],
        "category": "building",
        "english_name": "Casa Garden",
        "portuguese_name": "Sede da Fundação Oriente",
        "route_ep": "ep06",
        "lat": 22.2001,
        "lng": 113.5404,
        "summary": "建於1770年代，原是葡籍富商的豪華花園別墅，後曾租予英國東印度公司駐澳門辦事處，現為東方基金會會址與藝廊。兩層高白色歐式莊園配上大片綠蔭草坪與噴泉，格外優雅。",
        "highlights": ["18世紀葡籍富商豪華別墅", "曾為英國東印度公司駐地", "免費參觀的幽靜莊園草坪與畫廊"],
        "address": "澳門白鴿巢前地13號",
        "maps_url": maps_url("澳門 東方基金會會址"),
        "source_url": MGTO_URL,
    },
    {
        "id": "protestant-cemetery",
        "name": "基督教墳場",
        "aliases": ["馬禮遜教堂"],
        "category": "building",
        "english_name": "Protestant Cemetery",
        "portuguese_name": "Cemitério Protestante",
        "route_ep": "ep06",
        "lat": 22.2002,
        "lng": 113.5401,
        "summary": "設立於1821年，緊鄰東方基金會會址，內有澳門首座基督教新教禮拜堂「馬禮遜教堂」。墓園長眠著第一位將聖經譯成中文的傳教士馬禮遜與英國著名畫家錢納利等歷史人物。",
        "highlights": ["馬禮遜教堂（澳門最早新教禮拜堂）", "英國名畫家錢納利長眠地", "百年古樹掩映的歷史石碑群"],
        "address": "澳門白鴿巢前地（東方基金會旁）",
        "maps_url": maps_url("澳門 基督教墳場"),
        "source_url": MGTO_URL,
    },
    {
        "id": "guia-fortress",
        "name": "東望洋炮台及燈塔",
        "aliases": ["東望洋炮台", "東望洋燈塔", "聖母雪地殿聖堂"],
        "category": "building",
        "english_name": "Guia Fortress (including Guia Chapel and Lighthouse)",
        "portuguese_name": "Fortaleza da Guia",
        "route_ep": "ep06",
        "lat": 22.1966,
        "lng": 113.5494,
        "summary": "雄踞澳門半島最高點松山之巔，包含17世紀東望洋炮台、聖母雪地殿聖堂與1865年啟用的中國海岸第一座現代燈塔。聖堂內藏有極珍貴的中西合璧濕壁畫，可搭松山纜車輕鬆登頂俯瞰全景。",
        "highlights": ["中國海岸第一座現代燈塔（昔日掛風球地標）", "聖母雪地殿中西合璧珍貴濕壁畫", "二龍喉松山迷你纜車與360度日落視野"],
        "address": "澳門松山東望洋炮台",
        "maps_url": maps_url("澳門 東望洋炮台"),
        "source_url": MGTO_URL,
    },
]


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def fetch_detail_summary(session: requests.Session, detail_url: str) -> str | None:
    """Best-effort fetch of a clean introductory paragraph from an MGTO attraction detail page."""
    try:
        r = session.get(detail_url, headers=HEADERS, timeout=8)
        if r.status_code != 200 or len(r.text) < 400:
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        for p in soup.find_all("p"):
            txt = normalize_space(p.get_text(" ", strip=True))
            if 35 <= len(txt) <= 280 and not any(
                bad in txt for bad in ["Cookie", "瀏覽器", "版權所有", "旅遊熱線", "私隱聲明"]
            ):
                return txt
    except requests.RequestException:
        return None
    return None


def scrape_mgto_heritage() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Scrape MGTO World Heritage index & detail links, merging cleanly with the complete 30-site catalog."""
    session = requests.Session()
    merged_list = [dict(item) for item in COMPLETE_HERITAGE_FALLBACK]

    # Map canonical names + aliases to catalog entries
    lookup: dict[str, dict[str, Any]] = {}
    for entry in merged_list:
        lookup[entry["name"]] = entry
        for alias in entry.get("aliases", []):
            lookup[alias] = entry

    stats = {
        "index_reachable": False,
        "matched_from_index": 0,
        "detail_pages_fetched": 0,
        "fallback_reason": None,
    }

    try:
        resp = session.get(MGTO_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        stats["index_reachable"] = True
    except requests.RequestException as exc:
        stats["fallback_reason"] = f"HTTP request failed: {exc}"
        return merged_list, stats

    soup = BeautifulSoup(resp.text, "html.parser")
    matched_ids: set[str] = set()
    detail_urls_by_id: dict[str, str] = {}

    for tag in soup.find_all(["a", "h2", "h3", "h4", "article", "div", "li"]):
        txt = normalize_space(tag.get_text(" ", strip=True))
        if not txt or len(txt) > 260:
            continue
        for key_name, entry in lookup.items():
            if key_name in txt and entry["id"] not in matched_ids:
                matched_ids.add(entry["id"])
                href = ""
                if tag.name == "a" and tag.get("href"):
                    href = urljoin(MGTO_URL, str(tag["href"]))
                else:
                    a_tag = tag.find("a", href=True)
                    if a_tag:
                        href = urljoin(MGTO_URL, str(a_tag["href"]))
                if href and href != MGTO_URL and "/sightseeing/" in href:
                    entry["source_url"] = href
                    detail_urls_by_id[entry["id"]] = href
                p_tag = tag.find("p") if tag.name != "a" else None
                if p_tag:
                    desc = normalize_space(p_tag.get_text(" ", strip=True))
                    if 30 <= len(desc) <= 280:
                        entry["summary"] = desc

    stats["matched_from_index"] = len(matched_ids)

    # Fetch up to 12 detail pages politely to enrich live descriptions without slowing pipeline down
    fetched_count = 0
    for entry in merged_list:
        d_url = detail_urls_by_id.get(entry["id"])
        if not d_url or fetched_count >= 12:
            continue
        live_desc = fetch_detail_summary(session, d_url)
        if live_desc:
            entry["live_detail_summary"] = live_desc
            fetched_count += 1
    stats["detail_pages_fetched"] = fetched_count

    if len(matched_ids) < 10:
        stats["fallback_reason"] = (
            f"Index page returned {len(matched_ids)} matched heritage names (< 10); "
            "enriched with complete 30-site UNESCO Historic Centre of Macao fallback."
        )

    return merged_list, stats


def main() -> None:
    print(f"[01_fetch_heritage] Fetching MGTO World Heritage catalog: {MGTO_URL}")
    attractions, stats = scrape_mgto_heritage()

    buildings_count = sum(1 for a in attractions if a["category"] == "building")
    squares_count = sum(1 for a in attractions if a["category"] == "square")

    print(
        f"[01_fetch_heritage] Index matched: {stats['matched_from_index']} sites | "
        f"Detail pages fetched: {stats['detail_pages_fetched']} | "
        f"Total catalog: {len(attractions)} ({buildings_count} buildings + {squares_count} squares)"
    )
    if stats["fallback_reason"]:
        print(f"[01_fetch_heritage] Fallback note: {stats['fallback_reason']}")

    payload = {
        "source_name": "澳門特別行政區政府旅遊局（MGTO）",
        "source_url": MGTO_URL,
        "fetched_at": datetime.now(MACAO_TZ).isoformat(timespec="seconds"),
        "used_fallback": stats["fallback_reason"] is not None or stats["matched_from_index"] < len(attractions),
        "fallback_reason": stats["fallback_reason"],
        "stats": {
            "total": len(attractions),
            "buildings": buildings_count,
            "squares": squares_count,
            "matched_from_live_index": stats["matched_from_index"],
            "detail_pages_fetched": stats["detail_pages_fetched"],
        },
        "attractions": attractions,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[01_fetch_heritage] Saved -> {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
