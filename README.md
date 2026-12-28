# 澳門世遺 AI 語音導覽 Podcast（macao-heritage-podcast）

一個**純靜態、手機優先（Mobile-First）、可商業化且支援每週全自動更新**的澳門景點 AI 雙人普通話 Podcast 專案。旅客打開網站即可依 **GPS 智能距離排序**收聽離自己最近的景點八卦、冷知識與最新活動，中間黃金版位專留作**周邊商戶優惠／廣告合作位**，並可直接將 `web/` 資料夾部署至現有網域的 Subdomain。

---

## 核心功能（v2 商業擴充版）

- **6 集獨立景點普通話雙人對談（冷知識＋在地八卦＋近期活動）**：
  - `EP 01` **媽閣廟**：Macao 英文名誤會史、四百年洋船石彩蛋、老澳門拜拜秘辛
  - `EP 02` **鄭家大屋**：曾住 300 位房客的豪宅八卦、嶺南天然生蠔殼窗戶黑科技
  - `EP 03` **崗頂前地與崗頂劇院**：中國第一座西式劇院貴族舞廳八卦、首富何東避暑洋房後花園
  - `EP 04` **議事亭前地與玫瑰堂**：手工敲出的波浪碎石路、市政署隱藏青花瓷花園、板樟堂由來
  - `EP 05` **大三巴牌坊與大炮台**：三次大火秘辛、漢字與七頭蛇石雕彩蛋、荷蘭艦隊神射手傳說
  - `EP 06` **東望洋炮台與燈塔**：幾塊錢搭最短松山纜車、百年掛風球往事、麒麟天使壁畫密碼
- **GPS 智能距離排序（附澳門定位模擬器）**：
  - 透過瀏覽器 `Geolocation API` + Haversine 球面距離公式，自動將離用戶最近的景點排至第 1 集，顯示距離（`m` / `km`）與預估步行分鐘數。
  - 內建 4 組澳門模擬定位按鈕（大三巴牌坊口、媽閣廟前地、議事亭噴水池、松山纜車站），不在澳門現場也能一鍵測試與展示智能排序。
- **黃金廣告／商戶合作位（取代字幕區）**：
  - 播放器正下方預留為高曝光推廣版位，依當前收聽景點所屬商圈自動配對周邊優惠卡（支援一鍵複製優惠碼、手動輪播，也可直接替換為 Google AdSense 或品牌橫幅）。
- **零伺服器成本「雙層全自動更新」活動機制**：
  - **即時活動層**：`pipeline/01b_fetch_events.py` 自動抓取澳門旅遊局盛事月曆（含季節 fallback）輸出 `web/data/events.json`，前端自動顯示「本區近期活動速報」。
  - **語音增量重產層**：`02_generate_scripts.py` 自動把對應活動穿插進該景點雙人對談；`03_synthesize_audio.py` 透過 `data/build_cache.json` 比對 SHA-256 雜湊，**只重新合成內容有變動的集數**。
  - **全自動排程**：[.github/workflows/auto-update-podcast.yml](file:///e:/AIPodcast/.github/workflows/auto-update-podcast.yml) 每週一凌晨自動執行管線並推送更新，串接 Cloudflare Pages / Netlify / Vercel 即可實現全自動靜態重部署。

---

## 安裝與執行

### 1. 環境需求
- Python 3.10+
- FFmpeg（Windows：`winget install --id Gyan.FFmpeg -e`；macOS：`brew install ffmpeg`；Linux：`sudo apt install -y ffmpeg`）

### 2. 安裝相依套件
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. 一鍵執行管線（含最新活動抓取與增量語音合成）
```powershell
# 預設 seed 模式（增量快取：只重產內容變動的集數）
python pipeline/run_all.py --mode seed

# 強制全部重產（忽略快取）
python pipeline/run_all.py --mode seed --force

# 使用 Gemini LLM 動態改寫腳本（需在 .env 設定 GEMINI_API_KEY）
python pipeline/run_all.py --mode llm
```

### 4. 本機預覽
```powershell
python -m http.server 4173 --bind 127.0.0.1 -d web
```
瀏覽器開啟 `http://127.0.0.1:4173`（建議開 Chrome DevTools 手機模式檢視）。

---

## Subdomain 部署與自動更新串接

1. 將整個專案推送至 GitHub 倉庫。
2. 至 **Cloudflare Pages**（或 Netlify / Vercel）連接該 GitHub 倉庫：
   - Build command：**留空**（純靜態零建置）
   - Build output directory：**`web`**
   - Custom domains：綁定您的 Subdomain（如 `podcast.yourdomain.com`）。
3. （選填）於 GitHub 倉庫 **Settings → Secrets → Actions** 新增 `GEMINI_API_KEY`（若未設定亦會自動以高品質口語範本＋最新活動自動更新）。
4. 之後每週一凌晨 GitHub Actions 會自動抓最新活動 → 更新有變動的 MP3 與 JSON → Push → Cloudflare Pages 自動秒級發布至您的 Subdomain！
