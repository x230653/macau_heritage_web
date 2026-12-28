#!/usr/bin/env python3
"""Step 02: Generate 6 geolocation-tagged Macao attraction Podcast scripts
packed with local trivia, historical gossip, insider tips, and dynamic live events.
"""

from __future__ import annotations

import argparse
import json
import os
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
    """Return 6 entertaining Mandarin dual-host scripts (Traditional Chinese, spoken Mandarin)."""
    return [
        {
            "id": "ep01",
            "order": 1,
            "number": "EP 01",
            "route_tag": "媽閣片區",
            "attraction_name": "媽閣廟",
            "ad_zone": "south",
            "topics": ["名字八卦", "洋船石冷知識", "近期活動"],
            "title": "媽閣廟冷知識：Macao 竟然是一場雞同鴨講的誤會？",
            "summary": "聊透澳門英文名由來、四百年前巨石上的福建商船彩蛋，以及老澳門人來拜媽閣廟私下最愛的許願順序！",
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
                    "text": "哈囉大家好！歡迎打開澳門世遺漫步，我是阿欣。今天咱們不背枯燥課本，直接站到媽閣廟前聊點好玩八卦！",
                },
                {
                    "speaker": "host_b",
                    "text": "大家好我是阿明。說真的，澳門最著名的歷史誤會就發生在這兒——當年葡萄牙人剛上岸，指著廟問這裡叫什麼。",
                },
                {
                    "speaker": "host_a",
                    "text": "結果當地漁民以為他們問廟的名字，就答了「媽閣」，葡萄牙人聽完順口拼成 Macao，直接把整座城市都冠名了！",
                },
                {
                    "speaker": "host_b",
                    "text": "是不是特別逗？其實很多人會忽略廟裡那塊「洋船石」，上面刻著四百多年前的大帆船，還寫著「利涉大川」四個字。",
                },
                {
                    "speaker": "host_a",
                    "text": "聽說當年福建商船遇上狂風巨浪，大家以為要完蛋了，結果遠處出現女神指路平安靠岸，才特地刻石還願的對吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯！而且跟你爆個在地小料，現在很多澳門年輕人過年來這兒不只求平安，走到高處的觀音閣摸一摸百年大石，據說求偏財跟姻緣都特別靈。",
                },
                {
                    "speaker": "host_a",
                    "text": "哈哈，難怪廟裡盤香總是煙霧繚繞，拍照光線透過香煙特別有電影感！千萬別錯過順路抬頭看看石壁上的名人題字。",
                },
                {
                    "speaker": "host_b",
                    "text": "對，下次別只在大門口拍張照就閃人，往上爬幾步吹吹海風，整片舊澳門港口的味道全回來了。",
                },
            ],
            "outro": {
                "speaker": "host_a",
                "text": "好啦，咱們這集媽閣廟八卦先聊到這兒！如果你打開了智能定位，走完這站系統會自動幫你把最近的下一站排到最前面喔！",
            },
            "cards": [
                {
                    "id": "ep01-poi-1",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "必看彩蛋",
                    "title": "媽閣廟 · 洋船石與盤香",
                    "subtitle": "尋找明代福建商船石刻，抬頭拍陽光穿過大盤香的經典光束",
                    "meta": "免費入場 · 建議停留 25 分鐘",
                    "cta_label": "導航前往",
                    "cta_url": maps_search_url("澳門 媽閣廟"),
                },
                {
                    "id": "ep01-poi-2",
                    "type": "poi",
                    "trigger_index": 5,
                    "badge": "順路彩蛋",
                    "title": "媽閣塘片區 · 舊船廠文創區",
                    "subtitle": "步行三分鐘可達的百年造船廠活化空間，常駐展覽與咖啡快閃",
                    "meta": "媽閣廟旁 · 拍工業復古大片",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 媽閣塘片區"),
                },
            ],
        },
        {
            "id": "ep02",
            "order": 2,
            "number": "EP 02",
            "route_tag": "亞婆井片區",
            "attraction_name": "鄭家大屋",
            "ad_zone": "south",
            "topics": ["豪宅八卦", "蠔殼窗冷知識", "近期活動"],
            "title": "鄭家大屋秘辛：曾擠過三百位房客的傳奇豪宅！",
            "summary": "揭秘這棟澳門最大中式豪宅如何從頂級名門淪為七十二家房客大雜院，以及屋裡超狂的「天然生蠔殼窗戶」黑科技！",
            "language": "普通話",
            "location": {
                "name": "鄭家大屋",
                "district": "龍頭左巷 · 亞婆井旁",
                "lat": 22.1890,
                "lng": 113.5342,
                "maps_url": maps_search_url("澳門 鄭家大屋"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "歡迎來到鄭家大屋！說真的，很多人路過龍頭左巷只看到一道樸素灰牆，完全猜不到裡面藏著四千平方公尺的超級豪宅。",
                },
                {
                    "speaker": "host_b",
                    "text": "我跟你講個更勁爆的八卦！這棟豪宅後來鄭家搬走後，竟然一度租給超過三百位房客，變成了真實版「七十二家房客」大雜院！",
                },
                {
                    "speaker": "host_a",
                    "text": "三百個人住在一棟古宅裡？那畫面光想就超熱鬧！聽說當時還經歷過火災，差點就被拆掉蓋高樓了對吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "對呀，幸好澳門政府後來花了好幾年一塊磚一塊瓦搶救修繕，才把這座晚清思想家鄭觀應寫《盛世危言》的故居完整留了下來。",
                },
                {
                    "speaker": "host_a",
                    "text": "其實很多人會忽略抬頭看窗戶——我剛進來還以為那是磨砂玻璃，結果導覽牌寫著那竟然是「打磨過的天然生蠔殼」！",
                },
                {
                    "speaker": "host_b",
                    "text": "這就是老廣東人的環保黑科技啦！蠔殼窗既能透光、防颱風，又能擋住酷熱陽光，旁邊還混搭了葡式百葉窗，中西混血超有品味。",
                },
                {
                    "speaker": "host_a",
                    "text": "而且走出大門一分鐘就是亞婆井前地，聽說老澳門有句俗話：喝了亞婆井水，忘不掉澳門！",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯，那邊幾棵百年大榕樹下特別涼快，逛完大宅順路過去歇個腳、拍幾張南歐風街景剛剛好。",
                },
            ],
            "outro": {
                "speaker": "host_b",
                "text": "鄭家大屋的故事就先聊到這兒！別忘了看看下面為你配對的周邊精選優惠，咱們下一站繼續邊走邊八卦！",
            },
            "cards": [
                {
                    "id": "ep02-poi-1",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "嶺南豪宅",
                    "title": "鄭家大屋 · 余慶堂與蠔殼窗",
                    "subtitle": "細看中西合璧月洞門、灰塑門楣與透光不透熱的傳統蠔殼窗",
                    "meta": "免費入場 · 週三休館（公眾假期照常）",
                    "cta_label": "導航前往",
                    "cta_url": maps_search_url("澳門 鄭家大屋"),
                },
                {
                    "id": "ep02-poi-2",
                    "type": "poi",
                    "trigger_index": 6,
                    "badge": "步行 1 分鐘",
                    "title": "亞婆井前地",
                    "subtitle": "早期葡人聚居區，大榕樹與嫩黃歐陸洋房圍繞的靜謐小廣場",
                    "meta": "全天開放 · 適合傍晚拍照乘涼",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 亞婆井前地"),
                },
            ],
        },
        {
            "id": "ep03",
            "order": 3,
            "number": "EP 03",
            "route_tag": "崗頂片區",
            "attraction_name": "崗頂前地與崗頂劇院",
            "ad_zone": "south",
            "topics": ["名流八卦", "第一座西式劇院", "近期活動"],
            "title": "崗頂前地閒聊：香港首富避暑洋房與百年神秘舞廳！",
            "summary": "帶你逛大三巴以外最愜意的歐陸小廣場：揭開中國第一座西式劇院的貴族社交八卦，以及薄荷綠豪宅變身圖書館的故事。",
            "language": "普通話",
            "location": {
                "name": "崗頂前地",
                "district": "崗頂 · 聖老楞佐堂旁",
                "lat": 22.1924,
                "lng": 113.5378,
                "maps_url": maps_search_url("澳門 崗頂前地"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "說真的，如果有人問我澳門哪裡遊客少、又像一秒飛到葡萄牙小鎮，我第一個一定推咱們現在站的崗頂前地！",
                },
                {
                    "speaker": "host_b",
                    "text": "同意！這一小圈全是重量級老建築。先看這棟淺綠色配白柱子的崗頂劇院，它可是中國第一座西式劇院，一百六十多年前蓋起來專門慶祝葡國國王登基的。",
                },
                {
                    "speaker": "host_a",
                    "text": "而且我聽說早期這邊根本是上流社會的八卦交換中心！聽歌劇只是其次，重點是後面那間大鏡廳舞廳，貴族名流全在裡面開派對。",
                },
                {
                    "speaker": "host_b",
                    "text": "哈哈沒錯，現在走進劇院裡，那些復古紅絲絨座椅跟羅馬柱還保留著當年那股貴族派頭，冷氣也很足，超適合躲太陽。",
                },
                {
                    "speaker": "host_a",
                    "text": "再看廣場旁邊那棟超上鏡的薄荷綠建築——何東圖書館，它原本居然是當年香港首富何東爵士買來度假的避暑別墅對吧？",
                },
                {
                    "speaker": "host_b",
                    "text": "對！老先生過世前在遺囑裡大方捐出來當公共圖書館。其實很多人會忽略，穿過前樓往後走，還有一個超仙的空中後花園可以免費坐著吹風看書。",
                },
                {
                    "speaker": "host_a",
                    "text": "再加上廣場對面的聖奧斯定教堂，還有順路走下來三分鐘的聖老楞佐堂，這一片隨便找個長椅坐下都特別治癒。",
                },
                {
                    "speaker": "host_b",
                    "text": "特別好拍又完全不擁擠，想避開大三巴人海的朋友，把下午留給崗頂前地準沒錯！",
                },
            ],
            "outro": {
                "speaker": "host_a",
                "text": "歇完腳就準備往熱鬧的市中心移動吧，滑一下上方集數，或者直接讓智能排序帶你找下一個最近景點！",
            },
            "cards": [
                {
                    "id": "ep03-poi-1",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "百年劇院",
                    "title": "崗頂劇院（伯多祿五世劇院）",
                    "subtitle": "中國第一座西式劇院，復古綠色立面與華麗鏡廳舞廳必看",
                    "meta": "免費入場 · 週二休館",
                    "cta_label": "導航前往",
                    "cta_url": maps_search_url("澳門 崗頂劇院"),
                },
                {
                    "id": "ep03-poi-2",
                    "type": "poi",
                    "trigger_index": 4,
                    "badge": "首富故居",
                    "title": "何東圖書館與後花園",
                    "subtitle": "薄荷綠南歐洋房建築，穿過閱讀區到二樓露台享受靜謐花園",
                    "meta": "免費開放 · 室內請保持安靜",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 何東圖書館"),
                },
            ],
        },
        {
            "id": "ep04",
            "order": 4,
            "number": "EP 04",
            "route_tag": "中區核心",
            "attraction_name": "議事亭前地與玫瑰堂",
            "ad_zone": "central",
            "topics": ["地名冷知識", "青花瓷彩蛋", "近期活動"],
            "title": "議事亭與玫瑰堂：為什麼老街坊堅持叫它「板樟堂」？",
            "summary": "踩在手工敲出的黑白波浪碎石路上，聊聊市政署大樓裡隱藏的葡式青花瓷秘密花園，以及木板搭成黃金教堂的有趣典故！",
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
                    "text": "一走到議事亭前地，整個人瞬間切換到渡假模式！腳下這片黑白波浪碎石路，每次走都覺得像踩在海面上。",
                },
                {
                    "speaker": "host_b",
                    "text": "你知道嗎，這可不是工廠印出來的地磚，當年真的是特地從葡萄牙請來老師傅，拿著小鐵鎚一顆一顆手工敲進地裡的！",
                },
                {
                    "speaker": "host_a",
                    "text": "難怪紋路這麼有立體感！對了，剛才經過馬路對面的市政署大樓，你怎麼一直叫我一定要鑽進去看看？",
                },
                {
                    "speaker": "host_b",
                    "text": "因為其實很多人會忽略那扇大門是可以免費走進去的！一樓大廳整面都是從葡萄牙運來的藍白青花瓷磚畫，再往裡走還有個超清幽的葡式噴泉小花園。",
                },
                {
                    "speaker": "host_a",
                    "text": "外面廣場人山人海，進去竟然安靜得像另一個世界！那順路走過去兩分鐘這棟鵝黃色的玫瑰堂，為什麼本地人總叫它「板樟堂」啊？",
                },
                {
                    "speaker": "host_b",
                    "text": "哈哈，答案超直白！四百多年前西班牙修士剛蓋這座教堂時經費緊張，只能先用樟木板搭起來，結果老街坊「板樟堂」一叫就叫了四百多年。",
                },
                {
                    "speaker": "host_a",
                    "text": "原來這麼接地氣！而且我剛查到一個冷知識，一八二二年澳門最早的近代報紙，竟然就是在玫瑰堂裡印刷出版的！",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯，這裡不只是拍照聖地，還是澳門文化心臟。逛完旁邊順路買份熱騰騰的牛雜或葡撻，體驗感直接拉滿。",
                },
            ],
            "outro": {
                "speaker": "host_b",
                "text": "下一站再往前走幾分鐘就是人氣王大三巴囉，走累了記得滑看看下方的周邊商戶優惠！",
            },
            "cards": [
                {
                    "id": "ep04-poi-1",
                    "type": "poi",
                    "trigger_index": 3,
                    "badge": "隱藏秘境",
                    "title": "市政署大樓 · 青花瓷牆與後花園",
                    "subtitle": "免費入內欣賞百年葡式藍白瓷磚與鬧中取靜的南歐中庭噴泉",
                    "meta": "議事亭正對面 · 避暑拍照首選",
                    "cta_label": "導航前往",
                    "cta_url": maps_search_url("澳門 市政署大樓"),
                },
                {
                    "id": "ep04-poi-2",
                    "type": "poi",
                    "trigger_index": 5,
                    "badge": "巴洛克地標",
                    "title": "玫瑰堂（板樟堂）與聖物寶庫",
                    "subtitle": "明黃色立面與墨綠百葉窗，後方鐘樓三層珍藏百年銀器與木雕",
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
            "route_tag": "大三巴片區",
            "attraction_name": "大三巴牌坊與大炮台",
            "ad_zone": "central",
            "topics": ["火災八卦", "浮雕彩蛋", "近期活動"],
            "title": "大三巴神秘彩蛋：被燒過三次？牆上還藏著七頭蛇與神射手傳說！",
            "summary": "別只拍完正面合照就離開！帶你找大三巴牆上令人驚掉下巴的東西方混搭雕刻，再聽大炮台當年一炮定勝負的歷史名場面。",
            "language": "普通話",
            "location": {
                "name": "大三巴牌坊",
                "district": "耶穌會紀念廣場 · 柿山",
                "lat": 22.1974,
                "lng": 113.5408,
                "maps_url": maps_search_url("澳門 大三巴牌坊"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "終於來到澳門頭號網紅——大三巴牌坊！不過阿明，大家都說它不是真的牌坊，這段歷史到底有多戲劇化？",
                },
                {
                    "speaker": "host_b",
                    "text": "說真的，大三巴堪稱澳門命最硬的建築！它原本是遠東最宏偉的聖保祿教堂，歷史上竟然一連遭遇三次大火，最後一次聽說是廚房煮飯不小心失火燒掉整座木結構。",
                },
                {
                    "speaker": "host_a",
                    "text": "天啊，一頓飯燒出了一個世界文化遺產！而且最魔幻的是，整座教堂燒光了，就唯獨這面花崗岩前壁屹立不倒，像極了中式牌坊。",
                },
                {
                    "speaker": "host_b",
                    "text": "千萬別錯過湊近看第三層跟第四層的浮雕彩蛋！歐洲天主教教堂的牆上，居然刻著中式石獅子、日本菊花、繁體漢字「鬼是誘人為惡」，甚至還有聖母腳踩七頭蛇的畫面。",
                },
                {
                    "speaker": "host_a",
                    "text": "這東西方文化混搭也太酷了吧！拍完正面記得一定要繞到牌坊後面走走，下面還藏著天主教藝術博物館跟百年地下墓室。",
                },
                {
                    "speaker": "host_b",
                    "text": "逛完往右邊搭手扶梯上柿山就是大炮台了！跟你講個超燃的八卦：一六二二年荷蘭艦隊進攻澳門，眼看快守不住，一位神父在大炮台開了一炮，居然精準打中對方彈藥庫直接逆轉戰局！",
                },
                {
                    "speaker": "host_a",
                    "text": "哇，根本是中世紀神射手！現在上到大炮台，把那幾門老古炮的炮口對準遠處金色的新葡京大樓，一秒拍出新舊澳門同框神圖！",
                },
                {
                    "speaker": "host_b",
                    "text": "還有旁邊的戀愛巷粉紅小房子也順路去拍兩張，這一區的密度簡直高到拍不完。",
                },
            ],
            "outro": {
                "speaker": "host_a",
                "text": "大三巴跟大炮台的彩蛋記住了嗎？接下來如果體力還夠，強烈推薦去澳門半島最高點東望洋吹風看日落！",
            },
            "cards": [
                {
                    "id": "ep05-poi-1",
                    "type": "poi",
                    "trigger_index": 3,
                    "badge": "必看彩蛋",
                    "title": "大三巴牌坊與後方墓室",
                    "subtitle": "細看漢字與七頭蛇石雕，繞至背面參觀免費天主教藝術博物館",
                    "meta": "全天開放 · 建議清晨或傍晚避人潮",
                    "cta_label": "導航前往",
                    "cta_url": maps_search_url("澳門 大三巴牌坊"),
                },
                {
                    "id": "ep05-poi-2",
                    "type": "poi",
                    "trigger_index": 5,
                    "badge": "神級機位",
                    "title": "大炮台與澳門博物館",
                    "subtitle": "從大三巴右側搭手扶梯直上，拍古炮瞄準新葡京經典同框照",
                    "meta": "炮台平台免費 · 視野極佳",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 大炮台"),
                },
            ],
        },
        {
            "id": "ep06",
            "order": 6,
            "number": "EP 06",
            "route_tag": "松山高點",
            "attraction_name": "東望洋炮台與百年燈塔",
            "ad_zone": "heights",
            "topics": ["颱風冷知識", "神秘壁畫", "近期活動"],
            "title": "東望洋登頂秘訣：幾塊錢搭最短纜車，揭開差點消失的麒麟天使壁畫！",
            "summary": "教你搭超可愛的松山迷你纜車輕鬆登頂澳門最高點，聽百年燈塔掛風球的往事，以及聖母雪地殿裡震驚考古界的神秘密碼。",
            "language": "普通話",
            "location": {
                "name": "東望洋炮台與燈塔",
                "district": "松山山頂 · 半島最高點",
                "lat": 22.1966,
                "lng": 113.5494,
                "maps_url": maps_search_url("澳門 東望洋炮台"),
            },
            "dialogue": [
                {
                    "speaker": "host_a",
                    "text": "壓軸登場的是澳門半島最高點——東望洋炮台！先跟大家說個省力秘訣，千萬別傻傻從山下硬爬上來喔。",
                },
                {
                    "speaker": "host_b",
                    "text": "沒錯！直接去二龍喉公園門口搭松山纜車，據說是世界上最短的觀光纜車之一，只要一分多鐘、花幾塊錢就能輕飄飄飛上山頂！",
                },
                {
                    "speaker": "host_a",
                    "text": "一上到炮台視野直接開掛，整片澳門老城、跨海大橋跟珠江口全在腳下！旁邊那座紅頂白身的東望洋燈塔也特別好拍。",
                },
                {
                    "speaker": "host_b",
                    "text": "它可是中國海岸第一座現代燈塔，一八六五年就開始點燈啦。還有個有趣冷知識：以前沒有手機氣象預報，颱風一來全澳門都得抬頭看這座燈塔掛幾號風球！",
                },
                {
                    "speaker": "host_a",
                    "text": "哈哈，簡直是百年歷史版實時天氣 App！不過最讓我起雞皮疙瘩的，還是燈塔旁邊那座小小的聖母雪地殿聖堂。",
                },
                {
                    "speaker": "host_b",
                    "text": "其實很多人會忽略走進去抬頭看——裡面牆壁上竟然藏著三百多年前的珍貴濕壁畫，而且畫風超神奇：西洋天使旁邊畫著中式獅子、牡丹跟雙頭鷹！",
                },
                {
                    "speaker": "host_a",
                    "text": "聽說這些壁畫以前被刷上白漆蓋住好久，修繕時才意外重見天日，難怪裡面嚴格禁止拍照，一定要親眼進去看才值回票價。",
                },
                {
                    "speaker": "host_b",
                    "text": "另外炮台底下還有以前用來防空的松山軍用隧道，時間夠的話順路逛一圈，再等一場絕美日落，整個澳門旅程直接滿分收尾！",
                },
            ],
            "outro": {
                "speaker": "host_a",
                "text": "這就是咱們澳門世遺漫步的高點篇！希望這些冷知識跟八卦讓你的旅程更有趣，咱們下次澳門街頭再見啦！",
            },
            "cards": [
                {
                    "id": "ep06-poi-1",
                    "type": "poi",
                    "trigger_index": 1,
                    "badge": "省力秘訣",
                    "title": "松山纜車（二龍喉公園站）",
                    "subtitle": "只需約 80 秒即可輕鬆登頂松山，俯瞰林蔭步道與城景",
                    "meta": "票價親民 · 週一例行維護休息",
                    "cta_label": "導航前往",
                    "cta_url": maps_search_url("澳門 松山纜車"),
                },
                {
                    "id": "ep06-poi-2",
                    "type": "poi",
                    "trigger_index": 3,
                    "badge": "百年燈塔",
                    "title": "東望洋燈塔與聖母雪地殿聖堂",
                    "subtitle": "中國海岸第一座現代燈塔，聖堂內珍藏中西合璧珍貴濕壁畫",
                    "meta": "聖堂內部請保持安靜且勿拍照",
                    "cta_label": "打開地圖",
                    "cta_url": maps_search_url("澳門 東望洋燈塔"),
                },
            ],
        },
    ]


def inject_live_events_into_episode(
    episode: dict[str, Any],
    events_data: dict[str, Any] | None,
) -> dict[str, Any]:
    """Automatically weave relevant current Macao events into the dialogue before the outro."""
    ep = dict(episode)
    dialogue = list(ep["dialogue"])
    outro = ep.pop("outro", None)

    matched_events: list[dict[str, Any]] = []
    if events_data and isinstance(events_data.get("events"), list):
        for evt in events_data["events"]:
            if ep["id"] in evt.get("related_episodes", []):
                matched_events.append(evt)

    if matched_events:
        top_evt = matched_events[0]
        audio_tip = str(top_evt.get("audio_tip") or "").strip()
        if audio_tip:
            dialogue.append(
                {
                    "speaker": "host_b",
                    "text": f"對了，趁著咱們聊到這一片，插播一個最新活動速報！{audio_tip}",
                }
            )
            dialogue.append(
                {
                    "speaker": "host_a",
                    "text": f"太讚了！大家可以直接看頁面下方的「本區近期活動」卡片，裡面有「{top_evt['title']}」的最新時間跟地點喔！",
                }
            )

    if outro:
        dialogue.append(outro)

    ep["dialogue"] = dialogue
    ep["related_event_ids"] = [e["id"] for e in matched_events]
    return ep


def rewrite_episode_with_llm(
    episode: dict[str, Any],
    raw_heritage: dict[str, Any] | None,
    events_data: dict[str, Any] | None,
    api_key: str,
) -> dict[str, Any]:
    """Use google-genai to dynamically refresh gossip/trivia + latest events in spoken Mandarin."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    matched_events = []
    if events_data:
        matched_events = [
            e for e in events_data.get("events", []) if episode["id"] in e.get("related_episodes", [])
        ]

    prompt = f"""你是一位超會說故事、懂澳門在地八卦與冷知識的華語旅遊 Podcast 編劇。
請把以下單集景點腳本潤飾得更生動有趣，保留原本 GPS、卡片結構，並自然融入近期活動資訊。

硬性規範：
1. 全文必須使用「繁體中文」，語氣是道地、輕鬆幽默的「普通話口語」（如「說真的」「跟你爆個料」「千萬別錯過」「其實很多人會忽略」「特別好拍」）。
2. 嚴禁混入任何粵語口語字（佢、咗、嘢、啲、咁、冇、唔、睇、喺、嘅），避免普通話 TTS 讀音異常。
3. 多聊景點趣聞、歷史八卦、建築彩蛋與拍照/美食小貼士，絕不要寫成枯燥百科！
4. 若有提供近期活動，請在結尾前自然穿插 2 句活動速報。
5. 對話總句數維持在 10 到 13 句之間，阿欣（host_a）與阿明（host_b）輪流發言。
6. 只輸出合法 JSON，包含 "title", "summary", "dialogue" (每項含 speaker, text)。

近期相關活動：
{json.dumps(matched_events, ensure_ascii=False, indent=2)}

原始腳本：
{json.dumps({"id": episode["id"], "title": episode["title"], "summary": episode["summary"], "dialogue": episode["dialogue"]}, ensure_ascii=False, indent=2)}
"""

    resp = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.75),
    )
    rewritten = json.loads((resp.text or "").strip())
    dialogue = rewritten.get("dialogue")
    if not isinstance(dialogue, list) or not (8 <= len(dialogue) <= 15):
        raise ValueError("Invalid LLM dialogue length")
    for turn in dialogue:
        if turn.get("speaker") not in ("host_a", "host_b") or not turn.get("text"):
            raise ValueError("Invalid LLM dialogue turn")

    merged = dict(episode)
    merged["title"] = rewritten.get("title") or episode["title"]
    merged["summary"] = rewritten.get("summary") or episode["summary"]
    merged["dialogue"] = [{"speaker": t["speaker"], "text": str(t["text"]).strip()} for t in dialogue]
    return merged


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate 6 Macao heritage trivia/gossip podcast scripts.")
    parser.add_argument("--mode", choices=["seed", "llm"], default="seed")
    parser.add_argument("--only", default=None, help="Optional single episode id (e.g. ep01).")
    return parser.parse_args()


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    args = parse_args()

    raw_heritage = json.loads(RAW_HERITAGE_PATH.read_text(encoding="utf-8")) if RAW_HERITAGE_PATH.exists() else None
    raw_events = json.loads(RAW_EVENTS_PATH.read_text(encoding="utf-8")) if RAW_EVENTS_PATH.exists() else None

    episodes = [inject_live_events_into_episode(ep, raw_events) for ep in build_seed_episodes()]
    if args.only:
        episodes = [ep for ep in episodes if ep["id"] == args.only]
        if not episodes:
            raise SystemExit(f"[02_generate_scripts] Unknown episode id: {args.only}")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    use_llm = args.mode == "llm"
    if use_llm and not api_key:
        print("[02_generate_scripts] WARNING: GEMINI_API_KEY not set; falling back to seed + live events.")
        use_llm = False

    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    for ep in episodes:
        ep_data = ep
        if use_llm:
            print(f"[02_generate_scripts] Rewriting {ep['id']} via Gemini LLM...")
            try:
                ep_data = rewrite_episode_with_llm(ep, raw_heritage, raw_events, api_key)
                print(f"[02_generate_scripts] LLM rewrite succeeded for {ep['id']}.")
            except Exception as exc:
                print(f"[02_generate_scripts] LLM failed for {ep['id']} ({exc}); using seed + live events.")

        out_path = SCRIPTS_DIR / f"{ep_data['id']}.json"
        out_path.write_text(json.dumps(ep_data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"[02_generate_scripts] Wrote {out_path.relative_to(PROJECT_ROOT)} "
            f"({len(ep_data['dialogue'])} lines, events={ep_data.get('related_event_ids', [])})"
        )


if __name__ == "__main__":
    main()
