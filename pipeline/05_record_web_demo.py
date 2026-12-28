#!/usr/bin/env python3
"""Step 05: Record a real live Chrome interaction demo of the v2 web app
(Smart GPS Sorting, 6 Gossip/Trivia Episodes, Prime Ad/Offer Slot, & Live Auto-Updated Events)
and compose a 16:9 (1920x1080) product walkthrough MP4.
"""

from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
import zlib
from pathlib import Path
from typing import Any

import websockets

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"
OUTPUT_VIDEO_PATH = PROJECT_ROOT / "output" / "macao_heritage_web_v2_demo_16x9.mp4"
WORK_DIR = PROJECT_ROOT / "data" / "video_assets" / "web_v2_demo_build"

TARGET_URL = "http://127.0.0.1:4173/"
MOBILE_W = 430
MOBILE_H = 880
DPR = 2

CANVAS_W = 1920
CANVAS_H = 1080
FPS = 30

SCREEN_W = 440
SCREEN_H = 900
PHONE_PAD = 18
PHONE_X = 1265
PHONE_Y = (CANVAS_H - (SCREEN_H + PHONE_PAD * 2)) // 2  # 72
SCREEN_X = PHONE_X + PHONE_PAD  # 1283
SCREEN_Y = PHONE_Y + PHONE_PAD  # 90


def find_browser_binary() -> str:
    for p in [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]:
        if p.is_file():
            return str(p)
    raise SystemExit("Chrome or Edge not found.")


def find_ffmpeg_binary() -> str:
    env_ffmpeg = os.getenv("FFMPEG_BINARY")
    ffmpeg_path = env_ffmpeg if (env_ffmpeg and Path(env_ffmpeg).is_file()) else shutil.which("ffmpeg")
    if not ffmpeg_path and os.name == "nt":
        for root in [
            Path(os.getenv("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages",
            Path(os.getenv("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
            Path("C:/ffmpeg/bin"),
            Path("C:/Program Files/ffmpeg/bin"),
        ]:
            if not root.exists():
                continue
            direct = root / "ffmpeg.exe"
            if direct.is_file():
                ffmpeg_path = str(direct)
                break
            matches = list(root.glob("**/ffmpeg.exe"))
            if matches:
                ffmpeg_path = str(matches[0])
                break
    if not ffmpeg_path:
        raise SystemExit("ffmpeg not found!")
    return ffmpeg_path


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    chunk = chunk_type + data
    return (
        struct.pack(">I", len(data))
        + chunk
        + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)
    )


def save_rgba_png(path: Path, width: int, height: int, pixels_by_row: bytearray) -> None:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(pixels_by_row), level=6)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", idat)
        + png_chunk(b"IEND", b"")
    )
    path.write_bytes(png_bytes)


def generate_studio_backdrop_png(out_path: Path) -> None:
    outer_x0, outer_y0 = PHONE_X, PHONE_Y
    outer_x1 = PHONE_X + SCREEN_W + PHONE_PAD * 2
    outer_y1 = PHONE_Y + SCREEN_H + PHONE_PAD * 2
    outer_r = 46

    inner_x0, inner_y0 = SCREEN_X, SCREEN_Y
    inner_x1 = SCREEN_X + SCREEN_W
    inner_y1 = SCREEN_Y + SCREEN_H
    inner_r = 30

    card_x0, card_y0, card_x1, card_y1, card_r = 84, 308, 1136, 944, 24

    def sd_rrect(px: float, py: float, x0: float, y0: float, x1: float, y1: float, r: float) -> float:
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        hx, hy = (x1 - x0) * 0.5 - r, (y1 - y0) * 0.5 - r
        qx, qy = abs(px - cx) - hx, abs(py - cy) - hy
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r

    rows = bytearray()
    for y in range(CANVAS_H):
        rows.append(0)
        fy = y / float(CANVAS_H)
        bg_r = int(250 - 11 * fy)
        bg_g = int(247 - 16 * fy)
        bg_b = int(242 - 22 * fy)
        is_top_bar = y < 8

        row_buf = bytearray(CANVAS_W * 4)
        for x in range(CANVAS_W):
            if is_top_bar:
                m = x % 48
                if m < 32:
                    r, g, b, a = 30, 78, 121, 255
                elif m < 44:
                    r, g, b, a = 200, 138, 59, 255
                else:
                    r, g, b, a = 250, 247, 242, 255
            else:
                r, g, b, a = bg_r, bg_g, bg_b, 255

                dx_g = (x - (PHONE_X + 238)) / 420.0
                dy_g = (y - 540.0) / 520.0
                glow = max(0.0, 1.0 - (dx_g * dx_g + dy_g * dy_g))
                if glow > 0:
                    r = min(255, int(r - 12 * glow))
                    g = min(255, int(g - 4 * glow))
                    b = min(255, int(b + 10 * glow))

                if card_x0 - 2 <= x <= card_x1 + 2 and card_y0 - 2 <= y <= card_y1 + 2:
                    dc = sd_rrect(x, y, card_x0, card_y0, card_x1, card_y1, card_r)
                    if dc <= -1.5:
                        r, g, b = 255, 253, 250
                    elif dc <= 0.5:
                        r, g, b = 228, 218, 203

                if outer_x0 - 38 <= x <= outer_x1 + 48 and outer_y0 - 20 <= y <= outer_y1 + 52:
                    ds = sd_rrect(x - 10, y - 16, outer_x0, outer_y0, outer_x1, outer_y1, outer_r)
                    if ds < 34:
                        sh = max(0.0, (34.0 - max(0.0, ds)) / 34.0) ** 2 * 0.24
                        r = int(r * (1.0 - sh) + 22 * sh)
                        g = int(g * (1.0 - sh) + 40 * sh)
                        b = int(b * (1.0 - sh) + 60 * sh)

                    do = sd_rrect(x, y, outer_x0, outer_y0, outer_x1, outer_y1, outer_r)
                    if do <= 0.5:
                        if do > -3.0:
                            r, g, b = 82, 92, 104
                        else:
                            r, g, b = 24, 30, 38
                        if sd_rrect(x, y, inner_x0, inner_y0, inner_x1, inner_y1, inner_r) <= 0.0:
                            r, g, b = 250, 247, 242

            off = x * 4
            row_buf[off : off + 4] = bytes((r, g, b, a))
        rows.extend(row_buf)

    save_rgba_png(out_path, CANVAS_W, CANVAS_H, rows)


def generate_phone_bezel_overlay_png(out_path: Path) -> None:
    inner_x0, inner_y0 = SCREEN_X, SCREEN_Y
    inner_x1, inner_y1 = SCREEN_X + SCREEN_W, SCREEN_Y + SCREEN_H
    inner_r = 30

    outer_x0, outer_y0 = PHONE_X, PHONE_Y
    outer_x1 = PHONE_X + SCREEN_W + PHONE_PAD * 2
    outer_y1 = PHONE_Y + SCREEN_H + PHONE_PAD * 2
    outer_r = 46

    pill_w, pill_h = 96, 18
    pill_x0 = SCREEN_X + (SCREEN_W - pill_w) // 2
    pill_y0 = SCREEN_Y + 8
    pill_x1, pill_y1 = pill_x0 + pill_w, pill_y0 + pill_h

    def sd_rrect(px: float, py: float, x0: float, y0: float, x1: float, y1: float, r: float) -> float:
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        hx, hy = (x1 - x0) * 0.5 - r, (y1 - y0) * 0.5 - r
        qx, qy = abs(px - cx) - hx, abs(py - cy) - hy
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r

    rows = bytearray()
    for y in range(CANVAS_H):
        rows.append(0)
        row_buf = bytearray(CANVAS_W * 4)
        if outer_y0 <= y <= outer_y1:
            for x in range(outer_x0, outer_x1 + 1):
                do = sd_rrect(x, y, outer_x0, outer_y0, outer_x1, outer_y1, outer_r)
                di = sd_rrect(x, y, inner_x0, inner_y0, inner_x1, inner_y1, inner_r)
                if do <= 0.0 and di > -1.0:
                    alpha = 255 if di >= 0.5 else int(max(0, min(255, (di + 1.0) / 1.5 * 255)))
                    off = x * 4
                    row_buf[off : off + 4] = bytes((24, 30, 38, alpha))
                elif pill_x0 - 1 <= x <= pill_x1 + 1 and pill_y0 - 1 <= y <= pill_y1 + 1:
                    if sd_rrect(x, y, pill_x0, pill_y0, pill_x1, pill_y1, pill_h * 0.5) <= 0.5:
                        off = x * 4
                        row_buf[off : off + 4] = bytes((20, 24, 30, 240))
        rows.extend(row_buf)

    save_rgba_png(out_path, CANVAS_W, CANVAS_H, rows)


class CDPClient:
    def __init__(self, ws: Any) -> None:
        self.ws = ws
        self.next_id = 1
        self.pending: dict[int, asyncio.Future[Any]] = {}
        self.listeners: dict[str, list[Any]] = {}
        self._reader_task = asyncio.create_task(self._read_loop())

    async def _read_loop(self) -> None:
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                if "id" in msg:
                    fut = self.pending.pop(msg["id"], None)
                    if fut and not fut.done():
                        if "error" in msg:
                            fut.set_exception(RuntimeError(str(msg["error"])))
                        else:
                            fut.set_result(msg.get("result", {}))
                elif "method" in msg:
                    for cb in self.listeners.get(msg["method"], []):
                        cb(msg.get("params", {}))
        except Exception:
            pass

    def on(self, method: str, callback: Any) -> None:
        self.listeners.setdefault(method, []).append(callback)

    async def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        req_id = self.next_id
        self.next_id += 1
        fut: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
        self.pending[req_id] = fut
        await self.ws.send(json.dumps({"id": req_id, "method": method, "params": params or {}}))
        return await fut

    async def evaluate(self, expression: str) -> Any:
        res = await self.send(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
        )
        return res.get("result", {}).get("value")

    async def close(self) -> None:
        self._reader_task.cancel()


CURSOR_INJECT_JS = """
(() => {
  if (document.getElementById('__demo_cursor')) return;
  const style = document.createElement('style');
  style.textContent = `
    #__demo_cursor {
      position: fixed;
      left: 215px;
      top: 440px;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      background: rgba(200, 138, 59, 0.90);
      border: 3px solid #FFFFFF;
      box-shadow: 0 4px 14px rgba(20, 30, 46, 0.38);
      pointer-events: none;
      z-index: 999999;
      transform: translate(-50%, -50%) scale(1);
      transition: left 0.55s cubic-bezier(0.22, 1, 0.36, 1),
                  top 0.55s cubic-bezier(0.22, 1, 0.36, 1),
                  transform 0.14s ease;
    }
    #__demo_cursor.is-clicking {
      transform: translate(-50%, -50%) scale(0.76);
      background: rgba(30, 78, 121, 0.96);
    }
    .__demo_ripple {
      position: fixed;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      border: 3px solid #C88A3B;
      pointer-events: none;
      z-index: 999998;
      transform: translate(-50%, -50%) scale(0.6);
      opacity: 0.95;
      animation: __demoRippleAnim 0.55s ease-out forwards;
    }
    @keyframes __demoRippleAnim {
      to { transform: translate(-50%, -50%) scale(2.8); opacity: 0; }
    }
  `;
  document.head.appendChild(style);
  const el = document.createElement('div');
  el.id = '__demo_cursor';
  document.body.appendChild(el);

  window.__demoMoveTo = (x, y) => { el.style.left = `${x}px`; el.style.top = `${y}px`; };
  window.__demoClickAt = (x, y) => {
    el.style.left = `${x}px`; el.style.top = `${y}px`;
    el.classList.add('is-clicking');
    const r = document.createElement('div');
    r.className = '__demo_ripple';
    r.style.left = `${x}px`; r.style.top = `${y}px`;
    document.body.appendChild(r);
    setTimeout(() => el.classList.remove('is-clicking'), 180);
    setTimeout(() => r.remove(), 600);
  };

  let tick = 0;
  const hb = document.createElement('div');
  hb.style.cssText = 'position:fixed;right:0;bottom:0;width:1px;height:1px;pointer-events:none;z-index:1;';
  document.body.appendChild(hb);
  function pulse() {
    tick = (tick + 1) % 2;
    hb.style.background = tick ? 'rgba(250,247,242,0.02)' : 'rgba(250,247,242,0.04)';
    requestAnimationFrame(pulse);
  }
  requestAnimationFrame(pulse);
})();
"""


async def record_live_demo(frames_dir: Path) -> dict[str, Any]:
    browser_exe = find_browser_binary()
    debug_port = pick_free_port()
    user_data_dir = WORK_DIR / "chrome_profile"
    if user_data_dir.exists():
        shutil.rmtree(user_data_dir, ignore_errors=True)
    user_data_dir.mkdir(parents=True, exist_ok=True)

    chrome_cmd = [
        browser_exe,
        f"--remote-debugging-port={debug_port}",
        f"--user-data-dir={user_data_dir}",
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--autoplay-policy=no-user-gesture-required",
        "--mute-audio",
        f"--window-size={MOBILE_W},{MOBILE_H}",
        "about:blank",
    ]

    proc = subprocess.Popen(chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ws_url = None
        for _ in range(50):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{debug_port}/json", timeout=1) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                    page = next((t for t in targets if t.get("type") == "page"), None)
                    if page and page.get("webSocketDebuggerUrl"):
                        ws_url = page["webSocketDebuggerUrl"]
                        break
            except Exception:
                await asyncio.sleep(0.15)
        if not ws_url:
            raise RuntimeError("Failed to connect to Chrome DevTools WebSocket")

        frames_dir.mkdir(parents=True, exist_ok=True)
        for old in frames_dir.glob("frame_*.jpg"):
            old.unlink()

        captured: list[tuple[float, Path]] = []
        audio_events: list[dict[str, Any]] = []
        step_markers: list[dict[str, Any]] = []
        start_time = 0.0
        frame_counter = 0

        async with websockets.connect(ws_url, max_size=25 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await cdp.send("Page.enable")
            await cdp.send("Runtime.enable")
            await cdp.send(
                "Emulation.setDeviceMetricsOverride",
                {"width": MOBILE_W, "height": MOBILE_H, "deviceScaleFactor": DPR, "mobile": True},
            )

            await cdp.send("Page.navigate", {"url": TARGET_URL})
            for _ in range(40):
                ready = await cdp.evaluate(
                    "Boolean(document.getElementById('app-main') && !document.getElementById('app-main').hidden && document.querySelectorAll('.ep-tab').length >= 6)"
                )
                if ready:
                    break
                await asyncio.sleep(0.15)

            await cdp.evaluate(CURSOR_INJECT_JS)
            await asyncio.sleep(0.3)

            def on_frame(params: dict[str, Any]) -> None:
                nonlocal frame_counter
                now = time.monotonic() - start_time
                data_b64 = params.get("data", "")
                session_id = params.get("sessionId")
                if data_b64 and start_time > 0:
                    fpath = frames_dir / f"frame_{frame_counter:05d}.jpg"
                    fpath.write_bytes(base64.b64decode(data_b64))
                    captured.append((now, fpath))
                    frame_counter += 1
                if session_id is not None:
                    asyncio.create_task(cdp.send("Page.screencastFrameAck", {"sessionId": session_id}))

            cdp.on("Page.screencastFrame", on_frame)
            start_time = time.monotonic()
            await cdp.send(
                "Page.startScreencast",
                {
                    "format": "jpeg",
                    "quality": 92,
                    "maxWidth": MOBILE_W * DPR,
                    "maxHeight": MOBILE_H * DPR,
                    "everyNthFrame": 1,
                },
            )

            def t_now() -> float:
                return round(time.monotonic() - start_time, 3)

            def mark_step(step_idx: int, title: str, detail: str) -> None:
                step_markers.append({"t": t_now(), "step": step_idx, "title": title, "detail": detail})
                print(f"  [v2 demo {t_now():5.2f}s] Step {step_idx}: {title}")

            async def click_selector(selector: str, wait_before: float = 0.65) -> dict[str, float]:
                rect = await cdp.evaluate(
                    f"""(() => {{
                      const el = document.querySelector({json.dumps(selector)});
                      if (!el) return null;
                      const r = el.getBoundingClientRect();
                      return {{ x: r.left + r.width / 2, y: r.top + r.height / 2 }};
                    }})()"""
                )
                if not rect:
                    raise RuntimeError(f"Element not found: {selector}")
                x, y = float(rect["x"]), float(rect["y"])
                await cdp.evaluate(f"window.__demoMoveTo({x:.1f}, {y:.1f});")
                await asyncio.sleep(wait_before)
                await cdp.evaluate(f"window.__demoClickAt({x:.1f}, {y:.1f});")
                await cdp.evaluate(f"document.querySelector({json.dumps(selector)}).click();")
                await asyncio.sleep(0.22)
                return rect

            async def smooth_scroll_page(target_y: int, duration_s: float = 0.9) -> None:
                await cdp.evaluate(f"window.scrollTo({{ top: {target_y}, behavior: 'smooth' }});")
                await asyncio.sleep(duration_s)

            # ---- STEP 1: Initial 6-Episode Commercial Layout ----
            mark_step(
                1,
                "開站載入 6 集景點與無字幕清爽版型",
                "開啟純靜態頁面自動讀取 episodes.json 與 events.json，集結 6 集澳門冷知識與八卦導覽，版面清爽直覺。",
            )
            await asyncio.sleep(3.8)

            # ---- STEP 2: Smart Proximity Sort (Simulated at St. Paul's) + Live Play ----
            mark_step(
                2,
                "GPS 智能最近排序：自動找最近景點",
                "點擊模擬位置「大三巴牌坊口」，系統即時計算距離將 EP 05（距 20m）排到第一集並開播雙人八卦對談。",
            )
            await click_selector('.sim-chip[data-sim-id="sim-stpauls"]', wait_before=0.7)
            await asyncio.sleep(1.3)
            await click_selector("#btn-play", wait_before=0.65)
            audio_events.append({"t": t_now(), "action": "play", "ep": "ep05", "offset": 0.0, "rate": 1.0})
            await asyncio.sleep(8.2)

            # ---- STEP 3: Prime Mid-Screen Ad / Partner Offer Slot ----
            mark_step(
                3,
                "黃金廣告與周邊商戶優惠位（取代字幕區）",
                "播放器下方依所屬商圈自動推送大三巴手信優惠卡，支援一鍵複製優惠碼、手動輪播，亦可替換為 AdSense。",
            )
            await smooth_scroll_page(520, duration_s=0.95)
            await asyncio.sleep(1.0)
            await click_selector(".promo-copy-btn", wait_before=0.7)
            await asyncio.sleep(1.8)
            await click_selector("#btn-rotate-ad", wait_before=0.7)
            await asyncio.sleep(2.6)

            # ---- STEP 4: Auto-Updated Live MGTO Events + POI Cards ----
            mark_step(
                4,
                "本區近期官方活動速報 ＋ 打卡彩蛋地圖",
                "自動呈現每日/每週從澳門旅遊局同步的最新盛事卡片，搭配播放自動標亮「正在介紹」的景點導航卡。",
            )
            await smooth_scroll_page(920, duration_s=0.95)
            # Trigger a quick jump to a POI card timestamp so viewer sees it glow + jump
            await asyncio.sleep(2.4)
            await click_selector(".poi-jump-btn", wait_before=0.65)
            await asyncio.sleep(0.45)
            jumped_t = await cdp.evaluate("document.getElementById('audio-player').currentTime")
            audio_events.append(
                {"t": t_now(), "action": "play", "ep": "ep05", "offset": float(jumped_t or 28.0), "rate": 1.0}
            )
            await asyncio.sleep(3.4)

            # ---- STEP 5: Move to Another Spot -> Auto Re-Sort (Guia Cable Car -> EP 06) ----
            mark_step(
                5,
                "移動至松山纜車：即時重排切換 EP 06",
                "當旅客走到松山腳下，智能排序瞬間把東望洋炮台與燈塔（120m）置頂，同步切換該區商圈廣告與音檔！",
            )
            await smooth_scroll_page(0, duration_s=0.9)
            await cdp.evaluate(
                "document.querySelector('.sim-chip[data-sim-id=\"sim-guia\"]').scrollIntoView({ behavior: 'smooth', inline: 'end' });"
            )
            await asyncio.sleep(0.45)
            await click_selector('.sim-chip[data-sim-id="sim-guia"]', wait_before=0.65)
            audio_events.append({"t": t_now(), "action": "play", "ep": "ep06", "offset": 0.0, "rate": 1.0})
            await asyncio.sleep(6.2)

            # ---- STEP 6: Speed/Skip Controls, Classic Route Toggle & Auto-Update Footer ----
            mark_step(
                6,
                "倍速操控、經典路線切換與每週自動更新",
                "隨時切換 1.25x 倍速、±15s 快轉或切回經典順序；搭配 GitHub Actions 每週自動抓活動並增量重產 MP3。",
            )
            await click_selector("#btn-speed", wait_before=0.55)  # 1.25x
            curr_t = await cdp.evaluate("document.getElementById('audio-player').currentTime")
            audio_events.append(
                {"t": t_now(), "action": "play", "ep": "ep06", "offset": float(curr_t or 6.5), "rate": 1.25}
            )
            await asyncio.sleep(2.2)
            await click_selector("#btn-sort-route", wait_before=0.6)
            await asyncio.sleep(2.0)
            await smooth_scroll_page(1150, duration_s=0.95)
            await asyncio.sleep(2.2)

            total_dur = t_now()
            audio_events.append({"t": total_dur, "action": "stop"})
            await cdp.send("Page.stopScreencast")
            await cdp.close()

        print(f"[05_record_web_demo] Captured {len(captured)} live v2 frames over {total_dur:.2f}s")
        return {
            "total_duration": total_dur,
            "frames": [(round(t, 4), str(p)) for t, p in captured],
            "audio_events": audio_events,
            "step_markers": step_markers,
        }
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def build_synced_audio_track(audio_events: list[dict[str, Any]], total_dur: float, out_wav: Path, ffmpeg_path: str) -> None:
    ffmpeg_dir = str(Path(ffmpeg_path).parent)
    if ffmpeg_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")

    from pydub import AudioSegment

    AudioSegment.converter = ffmpeg_path
    ffprobe = Path(ffmpeg_path).with_name("ffprobe.exe")
    if ffprobe.is_file():
        AudioSegment.ffprobe = str(ffprobe)

    total_ms = int(round(total_dur * 1000))
    canvas = AudioSegment.silent(duration=total_ms, frame_rate=44100)

    loaded_eps: dict[str, AudioSegment] = {}
    for ep_id in ("ep01", "ep02", "ep03", "ep04", "ep05", "ep06"):
        mp3 = WEB_DIR / "audio" / f"{ep_id}.mp3"
        if mp3.is_file():
            loaded_eps[ep_id] = AudioSegment.from_file(str(mp3), format="mp3").set_frame_rate(44100).set_channels(2)

    for idx, ev in enumerate(audio_events):
        if ev.get("action") != "play":
            continue
        start_ms = int(round(ev["t"] * 1000))
        next_t = audio_events[idx + 1]["t"] if idx + 1 < len(audio_events) else total_dur
        seg_ms = max(0, int(round((next_t - ev["t"]) * 1000)))
        if seg_ms < 120:
            continue

        ep_audio = loaded_eps.get(ev["ep"])
        if not ep_audio:
            continue

        rate = float(ev.get("rate", 1.0))
        src_start_ms = int(round(float(ev.get("offset", 0.0)) * 1000))
        src_need_ms = int(round(seg_ms * rate))
        chunk = ep_audio[src_start_ms : src_start_ms + src_need_ms]
        if len(chunk) < 100:
            continue

        if abs(rate - 1.0) > 0.02:
            with tempfile.TemporaryDirectory() as td:
                in_w = Path(td) / "in.wav"
                out_w = Path(td) / "out.wav"
                chunk.export(str(in_w), format="wav")
                subprocess.run(
                    [ffmpeg_path, "-y", "-i", str(in_w), "-filter:a", f"atempo={rate:.2f}", str(out_w)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=True,
                )
                chunk = AudioSegment.from_file(str(out_w), format="wav")

        chunk = chunk[:seg_ms]
        fade_ms = min(80, len(chunk) // 4)
        chunk = chunk.fade_in(fade_ms).fade_out(fade_ms)
        canvas = canvas.overlay(chunk, position=start_ms)

    canvas = canvas.fade_out(600)
    canvas.export(str(out_wav), format="wav")
    print(f"[05_record_web_demo] Mixed synced live audio -> {out_wav.name} ({total_dur:.2f}s)")


def format_ass_time(seconds: float) -> str:
    sec = max(0.0, float(seconds))
    total_cs = int(round(sec * 100))
    cs = total_cs % 100
    total_s = total_cs // 100
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def build_demo_overlay_ass(step_markers: list[dict[str, Any]], total_dur: float, out_ass: Path) -> None:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {CANVAS_W}
PlayResY: {CANVAS_H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Eyebrow,Microsoft JhengHei,22,&H00256DA5,&H00256DA5,&H00FAF7F2,&H00000000,-1,0,0,0,100,100,2.0,0,1,0,0,7,96,800,72,1
Style: MainTitle,Microsoft JhengHei,50,&H005B3A15,&H005B3A15,&H00FAF7F2,&H00000000,-1,0,0,0,100,100,1.2,0,1,0,0,7,96,800,114,1
Style: SubTitle,Microsoft JhengHei,25,&H004C565E,&H004C565E,&H00FAF7F2,&H00000000,0,0,0,0,100,100,0.8,0,1,0,0,7,96,800,186,1
Style: UrlBadge,Microsoft JhengHei,21,&H00794E1E,&H00794E1E,&H00FAF7F2,&H00000000,-1,0,0,0,100,100,0.6,0,1,0,0,7,96,800,236,1
Style: StepItem,Microsoft JhengHei,26,&H0073808A,&H0073808A,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0.6,0,1,0,0,7,124,820,348,1
Style: StepActive,Microsoft JhengHei,29,&H005B3A15,&H005B3A15,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,0.8,0,1,0,0,7,124,820,348,1
Style: DetailLabel,Microsoft JhengHei,21,&H00256DA5,&H00256DA5,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,1.0,0,1,0,0,7,124,820,762,1
Style: DetailBody,Microsoft JhengHei,25,&H001B2024,&H001B2024,&H00FFFFFF,&H00000000,0,0,0,0,100,100,0.6,0,1,0,0,7,124,820,802,1
Style: FooterTech,Microsoft JhengHei,19,&H0073808A,&H0073808A,&H00FAF7F2,&H00000000,0,0,0,0,100,100,0.6,0,1,0,0,7,96,800,982,1
Style: PhoneCaption,Microsoft JhengHei,20,&H004C565E,&H004C565E,&H00FAF7F2,&H00000000,-1,0,0,0,100,100,1.0,0,1,0,0,2,1150,80,30,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    t0 = format_ass_time(0.0)
    tend = format_ass_time(total_dur)

    events: list[str] = [
        f"Dialogue: 1,{t0},{tend},Eyebrow,,0,0,0,,MACAO HERITAGE PODCAST v2  ·  LIVE FLOW DEMO",
        f"Dialogue: 1,{t0},{tend},MainTitle,,0,0,0,,澳門世遺智能導覽網站（v2）",
        f"Dialogue: 1,{t0},{tend},SubTitle,,0,0,0,,GPS 智能排序 × 黃金廣告位 × 6 集八卦冷知識 × 活動自動更新",
        f"Dialogue: 1,{t0},{tend},UrlBadge,,0,0,0,,純靜態部署：web/ 直上 Subdomain  ｜  GitHub Actions 每週自動更新活動與 MP3",
        f"Dialogue: 1,{t0},{tend},FooterTech,,0,0,0,,Geolocation Haversine 排序  ·  區域商戶優惠位  ·  MGTO 即時盛事  ·  增量雜湊合成",
        f"Dialogue: 1,{t0},{tend},PhoneCaption,,0,0,0,,●  Chrome 即時實機操作錄影（含同步 Podcast 語音）",
    ]

    all_steps = [(m["step"], m["title"]) for m in step_markers]
    for idx, marker in enumerate(step_markers):
        s_start = format_ass_time(marker["t"])
        s_end = format_ass_time(step_markers[idx + 1]["t"] if idx + 1 < len(step_markers) else total_dur)
        curr_step = marker["step"]

        for row_i, (s_num, s_title) in enumerate(all_steps):
            y_pos = 344 + row_i * 64
            if s_num == curr_step:
                prefix = f"{{\\pos(124,{y_pos})\\c&H003B8AC8&}}▶  {{\\c&H005B3A15&}}0{s_num}  {escape_ass(s_title)}"
                events.append(f"Dialogue: 3,{s_start},{s_end},StepActive,,0,0,0,,{prefix}")
            elif s_num < curr_step:
                prefix = f"{{\\pos(124,{y_pos})\\c&H00794E1E&}}✓  {{\\c&H004C565E&}}0{s_num}  {escape_ass(s_title)}"
                events.append(f"Dialogue: 2,{s_start},{s_end},StepItem,,0,0,0,,{prefix}")
            else:
                prefix = f"{{\\pos(124,{y_pos})\\c&H00B5AA9C&}}○  0{s_num}  {escape_ass(s_title)}"
                events.append(f"Dialogue: 2,{s_start},{s_end},StepItem,,0,0,0,,{prefix}")

        detail = marker["detail"]
        if len(detail) > 34:
            split_at = detail.find("，", 24)
            if split_at == -1:
                split_at = detail.find("；", 24)
            if split_at == -1:
                split_at = 34
            else:
                split_at += 1
            detail_wrapped = escape_ass(detail[:split_at]) + "\\N" + escape_ass(detail[split_at:])
        else:
            detail_wrapped = escape_ass(detail)

        events.append(
            f"Dialogue: 3,{s_start},{s_end},DetailLabel,,0,0,0,,{{\\fad(180,180)}}目前演示流程（步驟 {curr_step} / {len(all_steps)}）"
        )
        events.append(
            f"Dialogue: 3,{s_start},{s_end},DetailBody,,0,0,0,,{{\\fad(180,180)}}{detail_wrapped}"
        )

    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8-sig")


def escape_ffmpeg_filter_path(path: Path) -> str:
    return path.resolve().as_posix().replace(":", "\\:").replace("'", "\\'")


def compose_final_video(meta: dict[str, Any]) -> Path:
    ffmpeg = find_ffmpeg_binary()
    total_dur = float(meta["total_duration"])
    frames: list[tuple[float, str]] = meta["frames"]
    if len(frames) < 5:
        raise RuntimeError("Too few screencast frames captured.")

    concat_txt = WORK_DIR / "frames_concat.txt"
    lines: list[str] = []
    for i, (t, fpath) in enumerate(frames):
        next_t = frames[i + 1][0] if i + 1 < len(frames) else total_dur
        dur = max(0.015, next_t - t)
        safe_path = Path(fpath).resolve().as_posix().replace("'", "'\\''")
        lines.append(f"file '{safe_path}'")
        lines.append(f"duration {dur:.4f}")
    last_path = Path(frames[-1][1]).resolve().as_posix().replace("'", "'\\''")
    lines.append(f"file '{last_path}'")
    concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    backdrop_png = WORK_DIR / "studio_backdrop.png"
    bezel_png = WORK_DIR / "phone_bezel_overlay.png"
    ass_path = WORK_DIR / "demo_overlay.ass"
    synced_wav = WORK_DIR / "synced_audio.wav"

    print("[05_record_web_demo] Generating 1920x1080 v2 studio backdrop & annotations...")
    generate_studio_backdrop_png(backdrop_png)
    generate_phone_bezel_overlay_png(bezel_png)
    build_demo_overlay_ass(meta["step_markers"], total_dur, ass_path)
    build_synced_audio_track(meta["audio_events"], total_dur, synced_wav, ffmpeg)

    OUTPUT_VIDEO_PATH.parent.mkdir(parents=True, exist_ok=True)
    ass_escaped = escape_ffmpeg_filter_path(ass_path)
    fade_out_start = max(0.0, total_dur - 0.6)

    filter_complex = (
        f"[1:v]fps={FPS},scale={SCREEN_W}:{SCREEN_H}:flags=lanczos,setsar=1[phone];"
        f"[0:v][phone]overlay=x={SCREEN_X}:y={SCREEN_Y}:shortest=1[composed];"
        f"[composed][2:v]overlay=0:0:shortest=1[framed];"
        f"[3:a]showwaves=s=280x42:mode=cline:rate={FPS}:colors=0x1E4E79@0.85:scale=sqrt,format=rgba[waves];"
        f"[framed][waves]overlay=x=844:y=966:shortest=1[with_waves];"
        f"color=c=0xC88A3B@0.95:s={CANVAS_W}x6:r={FPS}:d={total_dur:.2f}[pbar];"
        f"[with_waves][pbar]overlay=x='-W+(W*t/{total_dur:.2f})':y=H-6:shortest=1[with_bar];"
        f"[with_bar]ass='{ass_escaped}',"
        f"fade=t=in:st=0:d=0.45,fade=t=out:st={fade_out_start:.2f}:d=0.6,"
        f"format=yuv420p[vout]"
    )

    cmd = [
        ffmpeg,
        "-y",
        "-loop", "1", "-i", str(backdrop_png),
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-loop", "1", "-i", str(bezel_png),
        "-i", str(synced_wav),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "3:a",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-r", str(FPS),
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", f"{total_dur:.2f}",
        str(OUTPUT_VIDEO_PATH),
    ]

    print(f"[05_record_web_demo] Rendering final v2 demo video -> {OUTPUT_VIDEO_PATH.relative_to(PROJECT_ROOT)} ...")
    subprocess.run(cmd, check=True)
    size_mb = OUTPUT_VIDEO_PATH.stat().st_size / (1024 * 1024)
    print(f"[05_record_web_demo] Done! {OUTPUT_VIDEO_PATH} ({size_mb:.2f} MB, {total_dur:.2f}s)")
    return OUTPUT_VIDEO_PATH


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    frames_dir = WORK_DIR / "frames"
    print(f"[05_record_web_demo] Recording live v2 interactions from {TARGET_URL} ...")
    meta = asyncio.run(record_live_demo(frames_dir))
    (WORK_DIR / "demo_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    compose_final_video(meta)


if __name__ == "__main__":
    main()
