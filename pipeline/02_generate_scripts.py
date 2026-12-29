#!/usr/bin/env python3
"""Step 02: Generate 6 south-to-north Macao Peninsula walking Podcast scripts
covering all 22 core buildings + 8 squares (30 UNESCO sites), with UX_SPEC fields
(street_sign_zh, street_sign_pt, walking_minutes, highlight_quote),
--mode seed|llm, LLM anti-hallucination validation, --only ep01 ep04, and --skip-existing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_HERITAGE_PATH = PROJECT_ROOT / "data" / "raw_heritage.json"
RAW_EVENTS_PATH = PROJECT_ROOT / "data" / "raw_events.json"
SCRIPTS_DIR = PROJECT_ROOT / "data" / "scripts"


def maps_search_url(query: str) -> str:
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(query)}"


def build_seed_episodes() -> list[dict[str, Any]]:
    """Return 6 crafted south-to-north Mandarin dual-host scripts (~95–115s each).
    Every card title strictly matches a canonical site name in data/raw_heritage.json.
    """
    return [
        {
            "id": "ep01",
            "order": 1,
            "number": "EP 01",
            "route_tag": "南端海事起點",
            "attraction_name": "媽閣廟 · 港務局 · 亞婆井",
            "street_sign_zh": "媽閣街",
            "street_sign_pt": "RUA DA BARRA",
            "walking_minutes": 15,
            "highlight_quote": "在明代洋船石刻前停一停，看看澳門英文名是怎麼傳出去的。",
            "ad_zone": "south",
            "topics": ["Macao由來", "摩爾式外廊", "亞婆井水"],
            "title": "媽閣街漫步：從媽閣廟、港務局大樓到亞婆井前地",
            "summary": "從海邊的媽閣廟與媽閣廟前地出發，順坡經過鵝黃異國風的港務局大樓，一路散步到老樹成蔭的亞婆井前地。",
            "language": "普通話",
            "location": {
                "name": "媽閣廟",
                "district": "風順堂區 · 南端起點",
                "lat": 22.1862,
                "lng": 113.5312,
                "maps_url": maps_search_url("澳門 媽閣廟"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "哈囉大家好，我是阿欣！今天跟阿明從澳門最南端的媽閣街出發，帶你走進歷史城區起點。",
                },
                {
                    "speaker": "host_b",
                    "text": "大家好我是阿明。說真的，站在媽閣廟前地的黑白波浪石磚上，眼前這座媽閣廟已經五百多歲了。",
                },
                {
                    "speaker": "host_a",
                    "text": "聽說澳門的英文名 Macao，就是當年葡萄牙人靠岸問地名，聽到「媽閣」順口記下來的對吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯！而且千萬別錯過廟裡的明代洋船石刻，上面刻著「利涉大川」，盤香煙霧繞著特別好拍。",
                },
                {
                    "speaker": "host_a",
                    "text": "拜完媽閣廟順著斜巷往上走五分鐘，左邊那棟鵝黃色、滿滿拱門的建築好有異國風，那是什麼地方？",
                },
                {
                    "speaker": "host_b",
                    "text": "那就是港務局大樓，以前叫嚤囉兵營！一百五十年前專給駐澳印度警隊住，所以做成伊斯蘭尖拱外廊。",
                },
                {
                    "speaker": "host_a",
                    "text": "怪不得走在外廊下像一秒飛到北非或印度！其實很多人會忽略這裡光影超美，連柱子都很上鏡。",
                },
                {
                    "speaker": "host_b",
                    "text": "再順路往前走三四分鐘，看到那幾棵大榕樹跟粉彩老洋房，咱們就到亞婆井前地啦。",
                },
                {
                    "speaker": "host_a",
                    "text": "我超愛亞婆井前地的氣氛！老澳門不是有句俗話說，喝過亞婆井的水，就再也忘不掉澳門嗎？",
                },
                {
                    "speaker": "host_b",
                    "text": "對呀，這裡以前是全城最重要的天然山泉，也是最早葡萄牙人的生活圈，現在坐在樹蔭下特別愜意。",
                },
                {
                    "speaker": "host_a",
                    "text": "這一段海邊到斜坡只走十五分鐘，卻把中式廟宇、印度兵營跟葡式廣場一次串起來，下一站轉角就進豪宅囉！",
                },
            ],
            "cards": [
                {
                    "id": "ep01-poi-1",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "世遺起點",
                    "title": "媽閣廟",
                    "subtitle": "五百年護海古廟，必看明代洋船石刻與媽閣廟前地波浪石磚",
                    "meta": "步行起點 · 建議停留 20 分鐘",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 媽閣廟"),
                },
                {
                    "id": "ep01-poi-2",
                    "type": "poi",
                    "trigger_index": 5,
                    "badge": "異國建築",
                    "title": "港務局大樓",
                    "subtitle": "1874 年印度摩爾式外廊建築，鵝黃尖拱長廊極具特色",
                    "meta": "距媽閣廟步行約 5 分鐘 · 免費開放外廊",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 港務局大樓"),
                },
                {
                    "id": "ep01-poi-3",
                    "type": "poi",
                    "trigger_index": 7,
                    "badge": "靜謐前地",
                    "title": "亞婆井前地",
                    "subtitle": "早期葡人聚居地與百年大榕樹，細味「飲過亞婆井水」老故事",
                    "meta": "距港務局步行約 4 分鐘 · 全天開放",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 亞婆井前地"),
                },
            ],
        },
        {
            "id": "ep02",
            "order": 2,
            "number": "EP 02",
            "route_tag": "名宅與教堂斜坡",
            "attraction_name": "鄭家大屋 · 聖老楞佐堂 · 聖若瑟修院",
            "street_sign_zh": "風順堂街",
            "street_sign_pt": "RUA DE SÃO LOURENÇO",
            "walking_minutes": 12,
            "highlight_quote": "抬頭看看打磨過的天然蠔殼窗，再沿著風順堂石階吹一陣海風。",
            "ad_zone": "south",
            "topics": ["蠔殼窗黑科技", "風順堂", "三巴仔穹頂"],
            "title": "風順堂街散步：從鄭家大屋走過聖老楞佐堂與聖若瑟修院",
            "summary": "轉進龍頭左巷探訪澳門最大嶺南豪宅鄭家大屋，再順風順堂街仰望鵝黃雙鐘樓的聖老楞佐堂，收尾在巴洛克秘境聖若瑟修院及聖堂。",
            "language": "普通話",
            "location": {
                "name": "鄭家大屋",
                "district": "風順堂區 · 龍頭左巷",
                "lat": 22.1890,
                "lng": 113.5342,
                "maps_url": maps_search_url("澳門 鄭家大屋"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "從亞婆井前地轉個彎，一分鐘就到龍頭左巷！門口看著挺低調，裡面居然是澳門最大的中式豪宅鄭家大屋。",
                },
                {
                    "speaker": "host_b",
                    "text": "說真的，晚清思想家鄭觀應就是住這兒寫出《盛世危言》的。更好玩的是，這棟豪宅後來一度住了三百多戶房客！",
                },
                {
                    "speaker": "host_a",
                    "text": "幸好後來完整修回來了！其實很多人會忽略屋裡的窗戶，看著像磨砂玻璃，竟然是用天然生蠔殼一片片打磨的。",
                },
                {
                    "speaker": "host_b",
                    "text": "既透光又隔熱，旁邊還混搭了葡式百葉窗跟灰塑門楣，把中西合璧玩得特別自然。",
                },
                {
                    "speaker": "host_a",
                    "text": "逛完鄭家大屋再順坡往上走五分鐘，風順堂街左邊這座高台鵝黃色雙鐘樓教堂，就是聖老楞佐堂對吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯，老街坊都叫它風順堂。以前海員出海，家人都會來這兒祈求風調雨順，走上對稱大石階吹風特別舒服。",
                },
                {
                    "speaker": "host_a",
                    "text": "教堂裡頭的木拱頂跟彩繪玻璃也非常氣派！那再往上走兩三分鐘，巷子裡還藏著一座更低調的巴洛克教堂吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "對，就是聖若瑟修院及聖堂，本地人親切地喊它「三巴仔」，因為跟大三巴一樣是耶穌會建的！",
                },
                {
                    "speaker": "host_a",
                    "text": "推門走進去真的會哇一聲！頭頂那座快二十公尺高的羅馬式大穹頂，加上螺旋柱子，簡直像走進歐洲小羅馬。",
                },
                {
                    "speaker": "host_b",
                    "text": "而且旁邊的修院藏珍館還能免費看百年宗教藝術品，遊客少、氣氛靜，千萬別錯過這顆隱藏版寶石。",
                },
                {
                    "speaker": "host_a",
                    "text": "這段風順堂街十二分鐘腳程，從嶺南大宅一路看到巴洛克穹頂，下一集咱們直接踏上最優雅的崗頂前地！",
                },
            ],
            "cards": [
                {
                    "id": "ep02-poi-1",
                    "type": "poi",
                    "trigger_index": 0,
                    "badge": "嶺南大宅",
                    "title": "鄭家大屋",
                    "subtitle": "鄭觀應故居，必看青磚月洞門、灰塑門楣與透光天然蠔殼窗",
                    "meta": "免費入場 · 週三休館（公眾假期照常）",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 鄭家大屋"),
                },
                {
                    "id": "ep02-poi-2",
                    "type": "poi",
                    "trigger_index": 4,
                    "badge": "三大古堂",
                    "title": "聖老楞佐堂",
                    "subtitle": "俗稱風順堂，高台雙石階與鵝黃新古典雙鐘樓極為典雅",
                    "meta": "距鄭家大屋步行約 5 分鐘 · 免費參觀",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 聖老楞佐堂"),
                },
                {
                    "id": "ep02-poi-3",
                    "type": "poi",
                    "trigger_index": 7,
                    "badge": "巴洛克秘境",
                    "title": "聖若瑟修院及聖堂",
                    "subtitle": "俗稱三巴仔，壯麗羅馬式大穹頂與螺旋立柱令人驚豔",
                    "meta": "距風順堂步行約 4 分鐘 · 附設藏珍館",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 聖若瑟修院及聖堂"),
                },
            ],
        },
        {
            "id": "ep03",
            "order": 3,
            "number": "EP 03",
            "route_tag": "崗頂藝文廣場",
            "attraction_name": "崗頂前地 · 崗頂劇院 · 何東圖書館",
            "street_sign_zh": "崗頂前地",
            "street_sign_pt": "LARGO DE SANTO AGOSTINHO",
            "walking_minutes": 10,
            "highlight_quote": "四座世界遺產圍成一座安靜小廣場，隨手一拍都像南歐明信片。",
            "ad_zone": "south",
            "topics": ["第一座西式劇院", "首富後花園", "龍嵩廟典故"],
            "title": "崗頂前地慢遊：崗頂劇院、何東圖書館與聖奧斯定教堂",
            "summary": "踩上樹影婆娑的崗頂前地葡式碎石路，一次逛完中國第一座西式劇院、香港首富避暑洋房變身的何東圖書館，以及趣味典故滿滿的聖奧斯定教堂。",
            "language": "普通話",
            "location": {
                "name": "崗頂前地",
                "district": "風順堂區 · 崗頂高地",
                "lat": 22.1924,
                "lng": 113.5378,
                "maps_url": maps_search_url("澳門 崗頂前地"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "走過三巴仔往上幾步，畫面瞬間切換到南歐小鎮！咱們現在踩著的碎石廣場，就是私心最愛的崗頂前地。",
                },
                {
                    "speaker": "host_b",
                    "text": "老實說，全澳門世遺密度最高又最安靜的就是這兒，一轉身全是世界遺產，完全沒有大三巴的人擠人。",
                },
                {
                    "speaker": "host_a",
                    "text": "右手邊這棟薄荷綠配白羅馬柱的建築特別搶眼，它就是中國第一座西式劇院——崗頂劇院對吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯！一八六零年為了慶祝葡萄牙國王登基蓋的。早年名流不光來看歌劇，還特別愛在後面大鏡廳開舞會聊八卦。",
                },
                {
                    "speaker": "host_a",
                    "text": "裡面復古紅絲絨座椅保留得超完整，冷氣又涼！那旁邊這棟鵝黃色配綠百葉窗的洋房，就是何東圖書館囉？",
                },
                {
                    "speaker": "host_b",
                    "text": "對，它原本是香港首富何東爵士的避暑別墅，後來依遺囑捐成公共圖書館。其實很多人會忽略，穿過前樓往後走有座超仙的後花園！",
                },
                {
                    "speaker": "host_a",
                    "text": "真的耶，坐在二樓露台看老樹吹風超治癒！那廣場對面那座淡黃色外牆的聖奧斯定教堂，怎麼還叫「龍嵩廟」？",
                },
                {
                    "speaker": "host_b",
                    "text": "哈哈，這名字超可愛！早年教堂屋頂用蒲葵葉蓋著，大風一吹葉子狂飄，老街坊覺得像長長龍鬚，就喊它龍嵩廟了。",
                },
                {
                    "speaker": "host_a",
                    "text": "原來這麼有畫面感！這裡下午陽光斜灑在黑白波浪碎石上特別好拍，逛完一圈大概只要十分鐘，卻會想發呆半小時。",
                },
                {
                    "speaker": "host_b",
                    "text": "歇夠了咱們就順著龍嵩正街往山下走，下一集直接闖進全澳門最熱鬧的中區心臟——議事亭前地！",
                },
            ],
            "cards": [
                {
                    "id": "ep03-poi-1",
                    "type": "poi",
                    "trigger_index": 0,
                    "badge": "南歐廣場",
                    "title": "崗頂前地",
                    "subtitle": "四座世界遺產環抱的靜謐葡式碎石廣場，樹影長椅特別好拍",
                    "meta": "全天開放 · 午後光影最美",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 崗頂前地"),
                },
                {
                    "id": "ep03-poi-2",
                    "type": "poi",
                    "trigger_index": 2,
                    "badge": "百年劇院",
                    "title": "崗頂劇院",
                    "subtitle": "中國第一座西式劇院，薄荷綠新古典立面與復古鏡廳舞廳必訪",
                    "meta": "免費入場 · 週二休館",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 崗頂劇院"),
                },
                {
                    "id": "ep03-poi-3",
                    "type": "poi",
                    "trigger_index": 4,
                    "badge": "花園書房",
                    "title": "何東圖書館",
                    "subtitle": "何東爵士避暑洋房改建，記得穿過前棟探訪靜謐空中後花園",
                    "meta": "免費開放 · 週一上午休館",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 何東圖書館"),
                },
                {
                    "id": "ep03-poi-4",
                    "type": "poi",
                    "trigger_index": 6,
                    "badge": "龍嵩古堂",
                    "title": "聖奧斯定教堂",
                    "subtitle": "因昔日蒲葵葉屋頂如龍鬚獲稱龍嵩廟，氣氛莊嚴寧靜",
                    "meta": "免費參觀 · 位於崗頂前地東側",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 聖奧斯定教堂"),
                },
            ],
        },
        {
            "id": "ep04",
            "order": 4,
            "number": "EP 04",
            "route_tag": "中區心臟商街",
            "attraction_name": "議事亭 · 民政總署 · 盧家大屋 · 玫瑰堂",
            "street_sign_zh": "議事亭前地",
            "street_sign_pt": "LARGO DO SENADO",
            "walking_minutes": 18,
            "highlight_quote": "踩上手工敲砌的黑白海浪碎石路，別錯過藏在熱鬧巷弄裡的青花瓷花園與彩色滿洲窗。",
            "ad_zone": "central",
            "topics": ["青花瓷後花園", "三街華商", "滿洲窗與板樟堂"],
            "title": "議事亭前地巡禮：從民政總署、仁慈堂、大堂與盧家大屋到玫瑰堂",
            "summary": "一次串起澳門中區密度最高的 9 處世遺：議事亭前地、民政總署大樓、三街會館、仁慈堂大樓、大堂前地與大堂、盧家大屋、板樟堂前地及玫瑰堂。",
            "language": "普通話",
            "location": {
                "name": "議事亭前地",
                "district": "澳門市中心 · 噴水池",
                "lat": 22.1935,
                "lng": 113.5398,
                "maps_url": maps_search_url("澳門 議事亭前地"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "一走進議事亭前地，滿滿的熱鬧煙火氣撲面而來！腳下這片黑白波浪碎石路，竟然全是當年葡萄牙師傅手工敲出來的。",
                },
                {
                    "speaker": "host_b",
                    "text": "對呀！而且馬路對面的民政總署大樓，現在叫市政署大樓，千萬別錯過走進去免費看葡式青花瓷磚牆跟小後花園。",
                },
                {
                    "speaker": "host_a",
                    "text": "往西邊巷口轉兩步還有座青磚廟宇三街會館，以前是三條華人商街的議事中心，跟對面葡式市政廳隔街相望超有意思！",
                },
                {
                    "speaker": "host_b",
                    "text": "廣場東側那棟純白色拱廊就是仁慈堂大樓，一五六九年創立的中國最早西式慈善機構，二樓露台拍廣場視野一絕。",
                },
                {
                    "speaker": "host_a",
                    "text": "從仁慈堂旁邊的小路往上走兩分鐘，原來還藏著一片超安靜的大堂前地，正對著澳門教區的主教座堂——大堂！",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯，過去歷任澳督上任都要到大堂行禮。順著旁邊大堂巷走下來，左邊青磚老門就是晚清富商的盧家大屋。",
                },
                {
                    "speaker": "host_a",
                    "text": "走進盧家大屋真的驚呆！廣府三進天井格局配上繽紛的彩色滿洲窗、西式百葉跟灰塑天花，陽光透進來美得像萬花筒。",
                },
                {
                    "speaker": "host_b",
                    "text": "巷口順路買份熱騰騰的牛雜，再走兩步就回到板樟堂前地，眼前這棟鵝黃配墨綠百葉窗的教堂就是玫瑰堂！",
                },
                {
                    "speaker": "host_a",
                    "text": "我知道！因為四百多年前最初是用樟木板蓋的，所以才叫板樟堂，而且澳門第一份近代報紙竟然也是在裡面印的！",
                },
                {
                    "speaker": "host_b",
                    "text": "內行喔！有時間別忘記上玫瑰堂後方的三層聖物寶庫看看。中區這九處世遺十八分鐘串起來超充實，下一站直奔大三巴！",
                },
            ],
            "cards": [
                {
                    "id": "ep04-poi-1",
                    "type": "poi",
                    "trigger_index": 0,
                    "badge": "城市心臟",
                    "title": "議事亭前地",
                    "subtitle": "黑白波浪葡式碎石廣場，周邊匯聚仁慈堂大樓與三街會館",
                    "meta": "中區起點 · 建議早晚拍攝避人潮",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 議事亭前地"),
                },
                {
                    "id": "ep04-poi-2",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "青花瓷秘境",
                    "title": "民政總署大樓",
                    "subtitle": "現市政署大樓，必看葡式藍白瓷磚壁畫與鬧中取靜的後花園",
                    "meta": "免費入內 · 議事亭正對面",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 市政署大樓"),
                },
                {
                    "id": "ep04-poi-3",
                    "type": "poi",
                    "trigger_index": 5,
                    "badge": "彩窗名宅",
                    "title": "盧家大屋",
                    "subtitle": "廣府三進大宅揉合彩色滿洲窗與西式灰塑，就在大堂前地旁",
                    "meta": "免費參觀 · 鄰近大堂與牛雜街",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 盧家大屋"),
                },
                {
                    "id": "ep04-poi-4",
                    "type": "poi",
                    "trigger_index": 7,
                    "badge": "巴洛克教堂",
                    "title": "玫瑰堂",
                    "subtitle": "板樟堂前地明黃地標，後方三層聖物寶庫珍藏百年宗教文物",
                    "meta": "免費參觀 · 距議事亭步行 3 分鐘",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 玫瑰堂"),
                },
            ],
        },
        {
            "id": "ep05",
            "order": 5,
            "number": "EP 05",
            "route_tag": "大三巴與舊城防線",
            "attraction_name": "大三巴 · 哪吒廟 · 舊城牆 · 大炮台",
            "street_sign_zh": "大三巴街",
            "street_sign_pt": "RUA DE SÃO PAULO",
            "walking_minutes": 16,
            "highlight_quote": "拍完大三巴正面別急著走，轉個身就是哪吒廟、四百年夯土舊城牆與大炮台視野。",
            "ad_zone": "central",
            "topics": ["浮雕漢字彩蛋", "中西一牆之隔", "四百年舂牆"],
            "title": "大三巴街探索：牌坊浮雕密碼、哪吒廟、舊城牆遺址與大炮台",
            "summary": "走上耶穌會紀念廣場 68 級石階解鎖大三巴牌坊雕刻彩蛋，轉進側面探訪一牆之隔的哪吒廟與四百年舊城牆遺址，最後搭手扶梯登頂大炮台。",
            "language": "普通話",
            "location": {
                "name": "大三巴牌坊",
                "district": "花王堂區 · 耶穌會紀念廣場",
                "lat": 22.1974,
                "lng": 113.5408,
                "maps_url": maps_search_url("澳門 大三巴牌坊"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "沿著飄滿肉乾香的大三巴街走上耶穌會紀念廣場，仰望這六十八級石階頂端的大三巴牌坊，真的百看不膩！",
                },
                {
                    "speaker": "host_b",
                    "text": "說真的，它其實是聖保祿教堂歷經三次大火後僅存的花崗岩前壁，一八三五年還是因為廚房失火把木頭全燒光了。",
                },
                {
                    "speaker": "host_a",
                    "text": "但我最愛細看第三跟第四層雕刻！歐洲巴洛克架構裡竟然藏著中式石獅子、菊花、漢字銘文，甚至還有七頭蛇！",
                },
                {
                    "speaker": "host_b",
                    "text": "拍完正面千萬別轉身就走，一定要繞到背面參觀地下墓室，然後再往牌坊左側斜坡多走十步！",
                },
                {
                    "speaker": "host_a",
                    "text": "哇，這裡竟然緊貼著一座超迷你的中式哪吒廟！西洋大教堂遺址跟傳統中式小廟只隔一道牆，太神奇了。",
                },
                {
                    "speaker": "host_b",
                    "text": "當年為了求神驅除鼠疫建的，小巧卻香火不斷。而且再往哪吒廟後面一瞄，那堵灰黃色的土牆就是舊城牆遺址！",
                },
                {
                    "speaker": "host_a",
                    "text": "我湊近看牆體裡居然混著碎石、細砂跟稻草！這是四百年前的「舂牆」夯土技術對吧？居然比水泥還耐用。",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯！看完舊城牆，順路往大三巴右側搭手扶梯上柿山，三分鐘就能輕鬆登頂十七世紀建起來的大炮台。",
                },
                {
                    "speaker": "host_a",
                    "text": "一上平台視野直接打開！聽說一六二二年荷蘭艦隊打過來，就是神父在這兒開了一炮打中對方火藥庫才逆轉戰局的？",
                },
                {
                    "speaker": "host_b",
                    "text": "正是！現在把古炮炮口對準遠處金色的新葡京大樓拍一張，新舊澳門一次同框，順道還能進澳門博物館吹冷氣。",
                },
                {
                    "speaker": "host_a",
                    "text": "這十六分鐘走完大三巴核心防線超充實，壓軸最後一集咱們往北端白鴿巢一路登頂東望洋燈塔！",
                },
            ],
            "cards": [
                {
                    "id": "ep05-poi-1",
                    "type": "poi",
                    "trigger_index": 0,
                    "badge": "必訪地標",
                    "title": "大三巴牌坊",
                    "subtitle": "耶穌會紀念廣場 68 級石階頂端，細看五層東西合璧浮雕與後方墓室",
                    "meta": "全天開放 · 建議繞至背面參觀",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 大三巴牌坊"),
                },
                {
                    "id": "ep05-poi-2",
                    "type": "poi",
                    "trigger_index": 4,
                    "badge": "中西比鄰",
                    "title": "哪吒廟",
                    "subtitle": "1888 年驅疫所建中式小廟，與大三巴僅一牆之隔的奇特風景",
                    "meta": "大三巴左側步行 1 分鐘 · 免費入場",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 哪吒廟 大三巴"),
                },
                {
                    "id": "ep05-poi-3",
                    "type": "poi",
                    "trigger_index": 5,
                    "badge": "四百年夯土",
                    "title": "舊城牆遺址",
                    "subtitle": "哪吒廟後方現存 18.5 米古城殘牆，見證泥砂蠔殼粉「舂牆」工藝",
                    "meta": "全天開放 · 緊鄰哪吒廟",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 舊城牆遺址"),
                },
                {
                    "id": "ep05-poi-4",
                    "type": "poi",
                    "trigger_index": 7,
                    "badge": "古堡視野",
                    "title": "大炮台",
                    "subtitle": "柿山之巔防禦堡壘，捕捉古炮瞄準新葡京經典視角並順逛澳門博物館",
                    "meta": "可由大三巴旁手扶梯輕鬆登頂",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 大炮台"),
                },
            ],
        },
        {
            "id": "ep06",
            "order": 6,
            "number": "EP 06",
            "route_tag": "北端花園與半島之巔",
            "attraction_name": "白鴿巢 · 東方基金會 · 基督教墳場 · 東望洋",
            "street_sign_zh": "東望洋斜巷",
            "street_sign_pt": "CALÇADA DA GUIA",
            "walking_minutes": 22,
            "highlight_quote": "從浪漫花王堂與靜謐百年莊園出發，再搭最短松山纜車登頂百年燈塔看日落。",
            "ad_zone": "heights",
            "topics": ["花王堂婚禮", "錢納利與馬禮遜", "百年燈塔壁畫"],
            "title": "北端秘境到東望洋之巔：聖安多尼教堂、東方基金會、基督教墳場與東望洋燈塔",
            "summary": "漫步白鴿巢前地周邊三座最清幽的世遺——花王堂聖安多尼教堂、東方基金會會址與基督教墳場，最後搭松山纜車登頂東望洋炮台及燈塔收尾。",
            "language": "普通話",
            "location": {
                "name": "東望洋炮台及燈塔",
                "district": "花王堂區 → 松山最高點",
                "lat": 22.1966,
                "lng": 113.5494,
                "maps_url": maps_search_url("澳門 東望洋炮台"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "來到歷史城區最後一集！從大三巴往北走五分鐘，就能躲開人潮，來到充滿老街坊生活感的白鴿巢前地。",
                },
                {
                    "speaker": "host_b",
                    "text": "轉角先會遇見澳門三大古堂之一的聖安多尼教堂。因為聖安多尼保佑婚姻，以前葡人常來這兒辦婚禮，老街坊就叫它「花王堂」！",
                },
                {
                    "speaker": "host_a",
                    "text": "花王堂這名字也太浪漫了吧！再往前走幾步，白鴿巢公園旁邊這棟白色兩層歐式別墅，就是東方基金會會址嗎？",
                },
                {
                    "speaker": "host_b",
                    "text": "對，兩百五十年前是葡籍富商的豪華莊園，還曾租給英國東印度公司，院子草坪跟畫廊都可以免費進去散步。",
                },
                {
                    "speaker": "host_a",
                    "text": "緊鄰隔壁大門的就是基督教墳場，裡面那座馬禮遜教堂可是澳門最早的新教禮拜堂，氣氛特別莊重清幽。",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯，第一位把聖經翻成中文的傳教士馬禮遜，還有英國大畫家錢納利都長眠在這裡，愛看近代史的人會很有感觸。",
                },
                {
                    "speaker": "host_a",
                    "text": "逛完北端三座花園世遺，咱們往東散步去二龍喉公園搭松山纜車，一分多鐘輕鬆衝上最高點——東望洋炮台及燈塔！",
                },
                {
                    "speaker": "host_b",
                    "text": "這座紅頂白身的燈塔一八六五年就開始點燈，是中國海岸第一座現代燈塔，以前颱風天全澳門都抬頭看它掛幾號風球。",
                },
                {
                    "speaker": "host_a",
                    "text": "其實很多人會忽略旁邊小小的聖母雪地殿聖堂，裡頭藏著三百多年前中式獅子配西洋天使的濕壁畫，千萬別錯過，記得不能拍照喔！",
                },
                {
                    "speaker": "host_b",
                    "text": "站在松山山頂吹風看跨海大橋跟日落，二十二座古建築跟八個前地咱們六集全部走透了，祝大家在澳門逛得開心，下回見！",
                },
            ],
            "cards": [
                {
                    "id": "ep06-poi-1",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "浪漫花王堂",
                    "title": "聖安多尼教堂",
                    "subtitle": "白鴿巢前地旁三大古堂之一，以傳統婚禮獲稱「花王堂」",
                    "meta": "距大三巴步行約 6 分鐘 · 免費參觀",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 聖安多尼教堂"),
                },
                {
                    "id": "ep06-poi-2",
                    "type": "poi",
                    "trigger_index": 2,
                    "badge": "百年莊園",
                    "title": "東方基金會會址",
                    "subtitle": "18 世紀白色歐式莊園與藝廊，昔日英國東印度公司駐澳門辦事處",
                    "meta": "白鴿巢前地 13 號 · 免費入園",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 東方基金會會址"),
                },
                {
                    "id": "ep06-poi-3",
                    "type": "poi",
                    "trigger_index": 4,
                    "badge": "歷史墓園",
                    "title": "基督教墳場",
                    "subtitle": "內設澳門首座新教馬禮遜教堂，畫家錢納利與馬禮遜長眠地",
                    "meta": "東方基金會旁 · 請保持安靜莊重",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 基督教墳場"),
                },
                {
                    "id": "ep06-poi-4",
                    "type": "poi",
                    "trigger_index": 6,
                    "badge": "半島最高點",
                    "title": "東望洋炮台及燈塔",
                    "subtitle": "中國海岸第一座現代燈塔，必看聖母雪地殿珍貴中西合璧壁畫",
                    "meta": "建議由二龍喉公園搭松山纜車登頂",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 東望洋炮台"),
                },
            ],
        },
    ]


def build_valid_heritage_names(raw_heritage: dict[str, Any] | None) -> set[str]:
    """Collect all canonical attraction names & aliases from raw_heritage.json for anti-hallucination."""
    names: set[str] = set()
    if not raw_heritage:
        return names
    for item in raw_heritage.get("attractions", []):
        if item.get("name"):
            names.add(str(item["name"]).strip())
        for alias in item.get("aliases", []):
            if alias:
                names.add(str(alias).strip())
    return names


def validate_episode_script(
    episode: dict[str, Any],
    valid_heritage_names: set[str],
) -> list[str]:
    """Anti-hallucination & UX_SPEC schema validator. Returns list of error messages (empty == valid)."""
    errors: list[str] = []

    for req_str in ("id", "title", "summary", "street_sign_zh", "street_sign_pt", "highlight_quote"):
        val = episode.get(req_str)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"Missing or empty required string field: {req_str}")

    wm = episode.get("walking_minutes")
    if not isinstance(wm, int) or isinstance(wm, bool) or wm <= 0:
        errors.append(f"walking_minutes must be a positive integer, got: {wm!r}")

    dialogue = episode.get("dialogue")
    if not isinstance(dialogue, list) or not (8 <= len(dialogue) <= 18):
        errors.append(f"dialogue must be a list of 8–18 lines, got: {len(dialogue) if isinstance(dialogue, list) else type(dialogue)}")
        dialogue_len = 0
    else:
        dialogue_len = len(dialogue)
        for idx, turn in enumerate(dialogue):
            if not isinstance(turn, dict):
                errors.append(f"dialogue[{idx}] is not an object")
                continue
            if turn.get("speaker") not in ("host_a", "host_b"):
                errors.append(f"dialogue[{idx}].speaker invalid: {turn.get('speaker')!r}")
            if not isinstance(turn.get("text"), str) or not turn["text"].strip():
                errors.append(f"dialogue[{idx}].text is empty")

    cards = episode.get("cards")
    if not isinstance(cards, list) or len(cards) == 0:
        errors.append("cards must be a non-empty list")
    else:
        for c_idx, card in enumerate(cards):
            if not isinstance(card, dict):
                errors.append(f"cards[{c_idx}] is not an object")
                continue
            title = str(card.get("title") or "").strip()
            if not title:
                errors.append(f"cards[{c_idx}].title is empty")
            elif valid_heritage_names and title not in valid_heritage_names:
                errors.append(
                    f"Hallucination check failed: cards[{c_idx}].title='{title}' "
                    f"does not exist in data/raw_heritage.json"
                )
            trig = card.get("trigger_index")
            if not isinstance(trig, int) or isinstance(trig, bool):
                errors.append(f"cards[{c_idx}].trigger_index must be an int, got {trig!r}")
            elif dialogue_len > 0 and not (0 <= trig < dialogue_len):
                errors.append(
                    f"cards[{c_idx}].trigger_index={trig} out of bounds [0, {dialogue_len - 1}]"
                )

    return errors


def attach_related_events(episode: dict[str, Any], raw_events: dict[str, Any] | None) -> dict[str, Any]:
    """Attach related_event_ids from data/raw_events.json without inflating dialogue past 120s."""
    ep = dict(episode)
    event_ids: list[str] = []
    if raw_events and isinstance(raw_events.get("events"), list):
        for evt in raw_events["events"]:
            if ep["id"] in evt.get("related_episodes", []):
                event_ids.append(evt["id"])
    ep["related_event_ids"] = event_ids
    return ep


def generate_episode_with_llm(
    seed_ep: dict[str, Any],
    raw_heritage: dict[str, Any],
    valid_heritage_names: set[str],
    api_key: str,
    max_retries: int = 2,
) -> dict[str, Any]:
    """Generate/rewrite an episode via google-genai with strict anti-hallucination validation & retries."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    ep_sites = [
        a for a in raw_heritage.get("attractions", []) if a.get("route_ep") == seed_ep["id"]
    ]
    if not ep_sites:
        ep_sites = raw_heritage.get("attractions", [])

    allowed_names = [a["name"] for a in ep_sites]
    heritage_context = json.dumps(
        [
            {
                "name": a["name"],
                "category": a["category"],
                "summary": a.get("live_detail_summary") or a.get("summary"),
                "highlights": a.get("highlights", []),
                "maps_url": a.get("maps_url"),
            }
            for a in ep_sites
        ],
        ensure_ascii=False,
        indent=2,
    )

    feedback_note = ""
    last_errors: list[str] = []

    for attempt in range(1, max_retries + 2):
        prompt = f"""你是一位擅長撰寫城市漫步 Podcast 的專業華語編劇。
請依據以下「官方澳門歷史城區世遺資料」，撰寫一集約 90–120 秒（10–12 句對話，每句約 30–45 字）的普通話雙人對談腳本。

硬性規範：
1. 全文使用「繁體中文」，但語氣必須是道地、輕鬆自然的「普通話口語」（如「說真的」「千萬別錯過」「順路走過去」「特別好拍」「其實很多人會忽略」），禁止粵語口語字（佢、咗、嘢、啲、咁、冇、唔、睇、喺、嘅）。
2. 保留以下路線欄位：
   - street_sign_zh: "{seed_ep['street_sign_zh']}"
   - street_sign_pt: "{seed_ep['street_sign_pt']}"
   - walking_minutes: {seed_ep['walking_minutes']}
3. 防幻覺強制規則：
   - cards 陣列中每一張卡片的 "title" 必須「完全逐字」出自這個清單：{json.dumps(allowed_names, ensure_ascii=False)}，嚴禁自行發明或修改景點名稱！
   - 每張卡片的 "trigger_index" 必須是 0 到 (dialogue 長度 - 1) 之間的整數，對應對話中首次提到該景點的句子索引。
4. 只輸出合法 JSON 物件，包含欄位：
   title, summary, highlight_quote, street_sign_zh, street_sign_pt, walking_minutes, dialogue (每項含 speaker: "host_a"|"host_b", text), cards (每項含 id, type: "poi", trigger_index, badge, title, subtitle, meta, cta_label, cta_url)。
{feedback_note}

官方世遺景點事實資料：
{heritage_context}

參考結構（請沿用 id="{seed_ep['id']}" 與正確 Google Maps cta_url）：
{json.dumps({"id": seed_ep["id"], "cards": seed_ep["cards"]}, ensure_ascii=False, indent=2)}
"""

        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.65,
            ),
        )
        candidate = json.loads((resp.text or "").strip())

        merged = dict(seed_ep)
        for key in ("title", "summary", "highlight_quote", "street_sign_zh", "street_sign_pt", "walking_minutes"):
            if key in candidate:
                merged[key] = candidate[key]
        if "dialogue" in candidate:
            merged["dialogue"] = candidate["dialogue"]
        if "cards" in candidate:
            # Attach verified maps_url from raw_heritage if LLM omitted or altered it
            maps_by_name = {a["name"]: a.get("maps_url", "") for a in raw_heritage.get("attractions", [])}
            cleaned_cards = []
            for idx, c in enumerate(candidate["cards"]):
                if not isinstance(c, dict):
                    continue
                c_title = str(c.get("title") or "").strip()
                cleaned_cards.append(
                    {
                        "id": str(c.get("id") or f"{seed_ep['id']}-poi-{idx + 1}"),
                        "type": "poi",
                        "trigger_index": c.get("trigger_index"),
                        "badge": str(c.get("badge") or "世遺景點"),
                        "title": c_title,
                        "subtitle": str(c.get("subtitle") or ""),
                        "meta": str(c.get("meta") or "澳門歷史城區世遺"),
                        "cta_label": str(c.get("cta_label") or "打開地圖"),
                        "cta_url": maps_by_name.get(c_title) or str(c.get("cta_url") or maps_search_url(f"澳門 {c_title}")),
                    }
                )
            merged["cards"] = cleaned_cards

        errs = validate_episode_script(merged, valid_heritage_names)
        if not errs:
            print(f"[02_generate_scripts] LLM output passed schema & anti-hallucination checks (attempt {attempt}).")
            return merged

        last_errors = errs
        print(f"[02_generate_scripts] Validation failed on attempt {attempt} for {seed_ep['id']}: {errs}")
        feedback_note = "\n上一次生成未通過自動事實核對，請務必修正以下錯誤：\n- " + "\n- ".join(errs)

    raise ValueError(f"LLM anti-hallucination validation failed after {max_retries + 1} attempts: {last_errors}")


def normalize_only_arg(raw_only: list[str] | None) -> set[str] | None:
    if not raw_only:
        return None
    result: set[str] = set()
    for token in raw_only:
        for part in token.split(","):
            cleaned = part.strip()
            if cleaned:
                result.add(cleaned)
    return result or None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate 6 Macao World Heritage podcast scripts.")
    parser.add_argument(
        "--mode",
        choices=["seed", "llm"],
        default="seed",
        help="Generation mode: seed (default) or llm (uses GEMINI_API_KEY + anti-hallucination verification).",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        help="Optional episode IDs to generate (e.g. --only ep01 ep04).",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip writing if data/scripts/{ep_id}.json already exists (preserves manual edits).",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    args = parse_args()

    if not RAW_HERITAGE_PATH.exists():
        raise SystemExit(
            f"[02_generate_scripts] Missing {RAW_HERITAGE_PATH}. Run pipeline/01_fetch_heritage.py first."
        )

    raw_heritage = json.loads(RAW_HERITAGE_PATH.read_text(encoding="utf-8"))
    valid_heritage_names = build_valid_heritage_names(raw_heritage)
    raw_events = json.loads(RAW_EVENTS_PATH.read_text(encoding="utf-8")) if RAW_EVENTS_PATH.exists() else None

    only_ids = normalize_only_arg(args.only)
    episodes = [attach_related_events(ep, raw_events) for ep in build_seed_episodes()]
    if only_ids:
        episodes = [ep for ep in episodes if ep["id"] in only_ids]
        unknown = only_ids - {ep["id"] for ep in episodes}
        if unknown:
            raise SystemExit(f"[02_generate_scripts] Unknown episode IDs: {sorted(unknown)}")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    use_llm = args.mode == "llm"
    if use_llm and not api_key:
        print(
            "[02_generate_scripts] WARNING: --mode llm requested, but GEMINI_API_KEY is not set. "
            "Falling back to verified seed scripts."
        )
        use_llm = False

    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    had_validation_error = False

    for ep in episodes:
        out_path = SCRIPTS_DIR / f"{ep['id']}.json"
        if args.skip_existing and out_path.exists():
            print(f"[02_generate_scripts] SKIP {out_path.relative_to(PROJECT_ROOT)} (--skip-existing)")
            continue

        ep_data = ep
        if use_llm:
            print(f"[02_generate_scripts] Generating {ep['id']} via Gemini LLM with anti-hallucination checks...")
            try:
                ep_data = generate_episode_with_llm(ep, raw_heritage, valid_heritage_names, api_key)
            except Exception as exc:
                print(
                    f"[02_generate_scripts] ERROR: LLM generation/validation failed for {ep['id']}: {exc}",
                    file=sys.stderr,
                )
                had_validation_error = True
                continue
        else:
            errs = validate_episode_script(ep_data, valid_heritage_names)
            if errs:
                print(
                    f"[02_generate_scripts] ERROR: Seed script validation failed for {ep['id']}: {errs}",
                    file=sys.stderr,
                )
                had_validation_error = True
                continue

        out_path.write_text(json.dumps(ep_data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"[02_generate_scripts] Wrote {out_path.relative_to(PROJECT_ROOT)} "
            f"({len(ep_data['dialogue'])} lines, {len(ep_data['cards'])} cards, "
            f"sign='{ep_data['street_sign_zh']} / {ep_data['street_sign_pt']}', walk={ep_data['walking_minutes']}m)"
        )

    if had_validation_error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
