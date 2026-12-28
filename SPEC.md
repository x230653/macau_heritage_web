# 澳門世遺 AI 語音導覽 Podcast（v2）技術規格書

## 1. 系統架構與升級重點
本專案為純靜態、零建置、行動優先（Mobile-First）的澳門景點語音導覽 Web App，專為直接掛載於現有網域 Subdomain 設計：

1. **去字幕化 × 商業廣告位**：移除同步字幕面板，將播放器下方黃金視覺區改為「周邊精選 · 廣告合作位」（支援區域精準配對、優惠碼一鍵複製、輪播及 Google AdSense 擴充）。
2. **6 集 GPS 標記景點 Podcast**：從路線導覽升級為 6 集獨立地理座標景點對談（媽閣廟、鄭家大屋、崗頂前地與劇院、議事亭前地與玫瑰堂、大三巴與大炮台、東望洋炮台與燈塔），主打普通話輕鬆口語聊在地八卦、冷知識、打卡彩蛋與近期活動。
3. **智能距離排序（Smart Proximity Sort）**：透過瀏覽器 `Geolocation API` 搭配 Haversine 公式即時計算距離與預估步行時間，將最近景點自動置頂；同時內建 4 組澳門模擬定位點供異地測試與展示。
4. **雙層零伺服器自動更新機制**：
   - `pipeline/01b_fetch_events.py` 抓取澳門旅遊局盛事月曆（含容錯 fallback）並輸出 `data/raw_events.json` 與 `web/data/events.json`。
   - `pipeline/02_generate_scripts.py` 自動將相關活動注入對應景點腳本的「最新活動速報」段落。
   - `pipeline/03_synthesize_audio.py` 使用 `data/build_cache.json` 記錄每集腳本與語音設定之 SHA-256 雜湊，僅重新合成內容變更之 MP3，加快自動化更新速度。
   - `.github/workflows/auto-update-podcast.yml` 每週定時（及支援手動觸發）執行管線並提交更新，觸發 Cloudflare Pages / Netlify / Vercel 自動部署。

---

## 2. 目錄結構

```text
macao-heritage-podcast/
├── .github/workflows/
│   └── auto-update-podcast.yml      # 每週定時自動抓活動、增量合成 MP3 並推送部署
├── pipeline/
│   ├── 01_fetch_heritage.py         # 抓取 MGTO 世遺景點（內建 9 景點 fallback）
│   ├── 01b_fetch_events.py          # 抓取 MGTO 近期活動（輸出 raw_events.json 與 web/data/events.json）
│   ├── 02_generate_scripts.py       # 生成 6 集八卦/冷知識/活動雙人普通話腳本（seed / llm）
│   ├── 03_synthesize_audio.py       # edge-tts + pydub 增量雜湊合成 MP3 並輸出 episodes.json
│   └── run_all.py                   # 一鍵管線入口（支援 --mode / --only / --force）
├── data/
│   ├── raw_heritage.json
│   ├── raw_events.json
│   ├── build_cache.json             # 增量語音合成 SHA-256 快取
│   └── scripts/ep01.json ~ ep06.json
└── web/                             # 純靜態部署根目錄（全相對路徑 ./）
    ├── index.html
    ├── assets/css/style.css
    ├── assets/js/player.js
    ├── audio/ep01.mp3 ~ ep06.mp3
    └── data/
        ├── episodes.json            # 6 集景點 GPS、話題標籤、廣告位、模擬定位與打卡卡片
        └── events.json              # 自動同步之澳門近期活動清單
```
