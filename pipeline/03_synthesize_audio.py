#!/usr/bin/env python3
"""Step 03: Synthesize dual-host Mandarin audio with content-hash incremental caching,
export web/audio/{ep_id}.mp3, and output UX_SPEC-compliant web/data/episodes.json
(including street_sign_zh, street_sign_pt, walking_minutes, highlight_quote,
synchronized transcript, cards[].trigger_sec, GPS, sim_locations, and ads).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import edge_tts
import zhconv

AudioSegment: Any = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "data" / "scripts"
PRONUNCIATION_PATH = Path(__file__).resolve().parent / "tts_pronunciation.json"
BUILD_CACHE_PATH = PROJECT_ROOT / "data" / "build_cache.json"
AUDIO_DIR = PROJECT_ROOT / "web" / "audio"
EPISODES_JSON_PATH = PROJECT_ROOT / "web" / "data" / "episodes.json"
MGTO_URL = "https://www.macaotourism.gov.mo/zh-hant/sightseeing/macao-world-heritage"
MACAO_TZ = timezone(timedelta(hours=8))

PAUSE_MS = 320
TARGET_DBFS = -16.0
MAX_GAIN_DB = 6.0
MP3_BITRATE = "128k"

VOICE_CONFIG: dict[str, dict[str, str]] = {
    "host_a": {
        "name": "阿欣",
        "role": "漫步主理人",
        "voice": "zh-CN-XiaoxiaoNeural",
        "rate": "+5%",
    },
    "host_b": {
        "name": "阿明",
        "role": "在地歷史控",
        "voice": "zh-CN-YunxiNeural",
        "rate": "+4%",
    },
}

AD_SLOTS: list[dict[str, Any]] = [
    {
        "id": "ad-south-coffee",
        "type": "offer",
        "zones": ["south"],
        "sponsor_label": "精選合作 · 媽閣 / 崗頂商圈",
        "badge": "聽眾專屬 9 折",
        "title": "下環老街手沖咖啡 × 手工葡撻套組",
        "subtitle": "逛完媽閣廟、鄭家大屋走累了？出示本導覽畫面享現烤葡撻配手沖咖啡 9 折優惠。",
        "promo_code": "MACAO90",
        "cta_label": "查看周邊咖啡廳",
        "cta_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 媽閣 咖啡廳 葡撻')}",
    },
    {
        "id": "ad-central-souvenir",
        "type": "offer",
        "zones": ["central"],
        "sponsor_label": "精選合作 · 議事亭 / 大三巴商圈",
        "badge": "滿額贈禮",
        "title": "大三巴手信街老字號杏仁餅試吃券",
        "subtitle": "中區必逛手信伴手禮！憑語音導覽頁面進店免費試吃現烤炭燒杏仁餅，滿額再贈限定帆布袋。",
        "promo_code": "STPAUL2026",
        "cta_label": "搜尋周邊手信街",
        "cta_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 大三巴 手信街')}",
    },
    {
        "id": "ad-heights-dining",
        "type": "offer",
        "zones": ["heights"],
        "sponsor_label": "精選合作 · 白鴿巢 / 松山片區",
        "badge": "日落特調",
        "title": "松山文創咖啡館 × 葡國菜晚間訂位",
        "subtitle": "東望洋看完日落下山剛好吃晚餐！精選塔石周邊人氣土生葡菜與文創小店。",
        "promo_code": "GUIAVIEW",
        "cta_label": "探索松山周邊美食",
        "cta_url": f"https://www.google.com/maps/search/?api=1&query={quote_plus('澳門 塔石 葡國菜 餐廳')}",
    },
    {
        "id": "ad-slot-partner-open",
        "type": "ad",
        "zones": ["south", "central", "heights"],
        "sponsor_label": "品牌廣告位 · 招商合作示範",
        "badge": "黃金曝光位",
        "title": "你的澳門門店、餐廳或展覽，也能出現在這裡！",
        "subtitle": "依旅客即時 GPS 所在景點精準推送周邊優惠券、體驗票券或品牌資訊。",
        "promo_code": "",
        "cta_label": "查看官方旅遊資訊",
        "cta_url": MGTO_URL,
    },
]

SIM_LOCATIONS: list[dict[str, Any]] = [
    {"id": "sim-ama", "label": "媽閣廟前地", "lat": 22.1860, "lng": 113.5310},
    {"id": "sim-senado", "label": "議事亭噴水池", "lat": 22.1936, "lng": 113.5396},
    {"id": "sim-stpauls", "label": "大三巴牌坊口", "lat": 22.1972, "lng": 113.5409},
    {"id": "sim-guia", "label": "松山纜車站", "lat": 22.1975, "lng": 113.5488},
]


def find_ffmpeg_binary() -> tuple[str | None, str | None]:
    env_ffmpeg = os.getenv("FFMPEG_BINARY")
    ffmpeg_path = env_ffmpeg if (env_ffmpeg and Path(env_ffmpeg).is_file()) else shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")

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

    if ffmpeg_path and not ffprobe_path:
        sibling = Path(ffmpeg_path).with_name("ffprobe.exe" if os.name == "nt" else "ffprobe")
        if sibling.is_file():
            ffprobe_path = str(sibling)

    return ffmpeg_path, ffprobe_path


def ensure_ffmpeg_available() -> None:
    ffmpeg_path, ffprobe_path = find_ffmpeg_binary()
    if not ffmpeg_path:
        print(
            "\n[ERROR] 找不到 ffmpeg！請先安裝 ffmpeg 後重跑：\n"
            "  • Windows (WinGet):  winget install --id Gyan.FFmpeg -e\n"
            "  • macOS (Homebrew):  brew install ffmpeg\n"
            "  • Ubuntu / Debian:   sudo apt update && sudo apt install -y ffmpeg\n",
            file=sys.stderr,
        )
        raise SystemExit(1)

    ffmpeg_dir = str(Path(ffmpeg_path).parent)
    if ffmpeg_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")

    global AudioSegment
    from pydub import AudioSegment as _AudioSegment

    AudioSegment = _AudioSegment
    AudioSegment.converter = ffmpeg_path
    if ffprobe_path:
        AudioSegment.ffprobe = ffprobe_path
    print(f"[03_synthesize_audio] Using ffmpeg: {ffmpeg_path}")


def load_pronunciation_rules() -> dict[str, str]:
    """Load pipeline/tts_pronunciation.json and normalize keys to zh-cn for reliable matching."""
    if not PRONUNCIATION_PATH.is_file():
        return {}
    raw = json.loads(PRONUNCIATION_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise SystemExit(f"[03_synthesize_audio] Invalid JSON object in {PRONUNCIATION_PATH}")
    normalized: dict[str, str] = {}
    for k, v in raw.items():
        if not isinstance(k, str) or not isinstance(v, str) or not k.strip():
            continue
        key_cn = zhconv.convert(k.strip(), "zh-cn")
        normalized[key_cn] = v.strip()
    return normalized


def build_tts_text(display_text: str, rules: dict[str, str]) -> str:
    """Convert Traditional Chinese display text to zh-cn and apply longest-first pronunciation fixes."""
    simplified = zhconv.convert(display_text, "zh-cn")
    if not rules:
        return simplified
    sorted_keys = sorted(rules.keys(), key=len, reverse=True)
    pattern = re.compile("|".join(re.escape(k) for k in sorted_keys))
    return pattern.sub(lambda m: rules[m.group(0)], simplified)


def compute_content_hash(dialogue: list[dict[str, Any]], tts_texts: list[str]) -> str:
    """Compute stable SHA-256 content hash over display dialogue, post-pronunciation TTS texts, & voice settings.
    Updating tts_pronunciation.json automatically invalidates only episodes whose TTS text changes.
    """
    payload = json.dumps(
        {
            "voices": VOICE_CONFIG,
            "pause_ms": PAUSE_MS,
            "bitrate": MP3_BITRATE,
            "dialogue": dialogue,
            "tts_texts": tts_texts,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


async def synthesize_line(text: str, voice: str, rate: str, out_file: Path, retries: int = 3) -> None:
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
            await communicate.save(str(out_file))
            if out_file.exists() and out_file.stat().st_size > 0:
                return
            raise RuntimeError("Generated audio file was empty")
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                await asyncio.sleep(1.2 * attempt)
    raise RuntimeError(f"edge-tts failed after {retries} attempts: {last_err}")


def gentle_normalize(audio: Any) -> Any:
    if len(audio) == 0 or audio.dBFS == float("-inf"):
        return audio
    needed_gain = TARGET_DBFS - audio.dBFS
    gain = max(-MAX_GAIN_DB, min(MAX_GAIN_DB, needed_gain))
    if audio.max_dBFS != float("-inf"):
        gain = min(gain, -1.0 - audio.max_dBFS)
    return audio.apply_gain(gain)


def is_valid_cached_transcript(cached_transcript: Any, expected_len: int) -> bool:
    if not isinstance(cached_transcript, list) or len(cached_transcript) != expected_len:
        return False
    prev_end = 0.0
    for item in cached_transcript:
        if not isinstance(item, dict):
            return False
        s = item.get("start_sec")
        e = item.get("end_sec")
        if not isinstance(s, (int, float)) or not isinstance(e, (int, float)):
            return False
        if s < prev_end or e <= s or not str(item.get("text") or "").strip():
            return False
        prev_end = float(e)
    return True


async def build_or_reuse_episode(
    script: dict[str, Any],
    cache: dict[str, Any],
    pronunciation_rules: dict[str, str],
    force: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    ep_id = script["id"]
    dialogue: list[dict[str, Any]] = script["dialogue"]
    tts_texts = [build_tts_text(str(turn["text"]).strip(), pronunciation_rules) for turn in dialogue]
    content_hash = compute_content_hash(dialogue, tts_texts)
    output_mp3 = AUDIO_DIR / f"{ep_id}.mp3"

    cached = cache.get(ep_id)
    if (
        not force
        and cached
        and cached.get("hash") == content_hash
        and output_mp3.is_file()
        and output_mp3.stat().st_size > 1024
        and is_valid_cached_transcript(cached.get("transcript"), len(dialogue))
    ):
        duration_sec = float(cached["duration_sec"])
        transcript: list[dict[str, Any]] = cached["transcript"]
        print(
            f"[03_synthesize_audio] Cache HIT for {ep_id} "
            f"(hash={content_hash}, {duration_sec:.2f}s, {len(transcript)} cues) — reused MP3 & timeline."
        )
    else:
        print(f"[03_synthesize_audio] Synthesizing {ep_id}: {script['title']} ({len(dialogue)} lines)")
        AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        pause_segment = AudioSegment.silent(duration=PAUSE_MS)
        combined = AudioSegment.empty()
        cursor_ms = 0
        transcript = []

        with tempfile.TemporaryDirectory(prefix=f"macao_{ep_id}_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            for idx, turn in enumerate(dialogue):
                speaker = turn["speaker"]
                cfg = VOICE_CONFIG[speaker]
                display_text = str(turn["text"]).strip()
                tts_text = tts_texts[idx]
                simplified_raw = zhconv.convert(display_text, "zh-cn")
                if tts_text != simplified_raw:
                    print(f"  - [{ep_id} #{idx:02d}] Pronunciation override applied -> {tts_text}")

                line_mp3 = tmp_path / f"{ep_id}_{idx:03d}.mp3"
                await synthesize_line(text=tts_text, voice=cfg["voice"], rate=cfg["rate"], out_file=line_mp3)

                segment = AudioSegment.from_file(str(line_mp3), format="mp3")
                start_ms = cursor_ms
                end_ms = start_ms + len(segment)

                transcript.append(
                    {
                        "index": idx,
                        "speaker": speaker,
                        "speaker_name": cfg["name"],
                        "text": display_text,
                        "start_sec": round(start_ms / 1000.0, 2),
                        "end_sec": round(end_ms / 1000.0, 2),
                    }
                )

                combined += segment
                if idx < len(dialogue) - 1:
                    combined += pause_segment
                    cursor_ms = end_ms + PAUSE_MS
                else:
                    cursor_ms = end_ms

        normalized = gentle_normalize(combined)
        normalized.export(str(output_mp3), format="mp3", bitrate=MP3_BITRATE)
        duration_sec = round(len(normalized) / 1000.0, 2)
        # Ensure final cue end_sec never exceeds duration_sec due to rounding
        if transcript and transcript[-1]["end_sec"] > duration_sec:
            transcript[-1]["end_sec"] = duration_sec

        file_kb = round(output_mp3.stat().st_size / 1024.0, 1)
        print(
            f"[03_synthesize_audio] Exported {output_mp3.relative_to(PROJECT_ROOT)} "
            f"({duration_sec:.2f}s, {file_kb} KB, hash={content_hash})"
        )

        cache[ep_id] = {
            "hash": content_hash,
            "duration_sec": duration_sec,
            "line_starts": [c["start_sec"] for c in transcript],
            "transcript": transcript,
        }

    cards_out: list[dict[str, Any]] = []
    max_idx = max(0, len(transcript) - 1)
    for card in script.get("cards", []):
        trig_idx = max(0, min(max_idx, int(card.get("trigger_index", 0))))
        trig_sec = transcript[trig_idx]["start_sec"] if transcript else 0.0
        cards_out.append(
            {
                "id": card["id"],
                "type": card.get("type", "poi"),
                "trigger_index": trig_idx,
                "trigger_sec": trig_sec,
                "badge": card["badge"],
                "title": card["title"],
                "subtitle": card["subtitle"],
                "meta": card["meta"],
                "cta_label": card["cta_label"],
                "cta_url": card["cta_url"],
            }
        )

    ep_entry = {
        "id": ep_id,
        "order": int(script.get("order", 99)),
        "number": script.get("number", ep_id.upper()),
        "route_tag": script.get("route_tag", "澳門世遺"),
        "attraction_name": script.get("attraction_name", script["title"]),
        "street_sign_zh": script.get("street_sign_zh", ""),
        "street_sign_pt": script.get("street_sign_pt", ""),
        "walking_minutes": int(script["walking_minutes"]) if script.get("walking_minutes") else None,
        "highlight_quote": script.get("highlight_quote", ""),
        "ad_zone": script.get("ad_zone", "central"),
        "topics": script.get("topics", []),
        "title": script["title"],
        "summary": script["summary"],
        "language": "普通話",
        "duration_sec": duration_sec,
        "audio_url": f"./audio/{ep_id}.mp3",
        "location": script["location"],
        "related_event_ids": script.get("related_event_ids", []),
        "transcript": transcript,
        "cards": cards_out,
    }
    return ep_entry, cache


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
    parser = argparse.ArgumentParser(description="Synthesize incremental Mandarin podcast MP3s and episodes.json.")
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        help="Optional episode IDs to synthesize (e.g. --only ep01 ep04).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-synthesis even when content hash matches.",
    )
    return parser.parse_args()


async def run_async(only_eps: set[str] | None, force: bool) -> None:
    ensure_ffmpeg_available()
    pronunciation_rules = load_pronunciation_rules()
    print(f"[03_synthesize_audio] Loaded {len(pronunciation_rules)} pronunciation rules from {PRONUNCIATION_PATH.name}")

    script_files = sorted(SCRIPTS_DIR.glob("ep*.json"))
    if only_eps:
        script_files = [p for p in script_files if p.stem in only_eps]
    if not script_files:
        raise SystemExit(
            f"[03_synthesize_audio] No matching scripts found in {SCRIPTS_DIR}"
            + (f" for --only {sorted(only_eps)}" if only_eps else "")
        )

    cache: dict[str, Any] = {}
    if BUILD_CACHE_PATH.exists():
        try:
            cache = json.loads(BUILD_CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    existing_by_id: dict[str, dict[str, Any]] = {}
    if only_eps and EPISODES_JSON_PATH.exists():
        try:
            old_data = json.loads(EPISODES_JSON_PATH.read_text(encoding="utf-8"))
            for ep in old_data.get("episodes", []):
                if isinstance(ep, dict) and ep.get("id"):
                    existing_by_id[ep["id"]] = ep
        except Exception:
            existing_by_id = {}

    for script_path in script_files:
        script = json.loads(script_path.read_text(encoding="utf-8"))
        ep_entry, cache = await build_or_reuse_episode(script, cache, pronunciation_rules, force=force)
        existing_by_id[ep_entry["id"]] = ep_entry

    ordered_episodes = sorted(existing_by_id.values(), key=lambda x: (x.get("order", 99), x["id"]))

    catalog = {
        "site": {
            "title": "澳門世遺漫步 Podcast",
            "subtitle": "AI 雙人普通話漫步導覽",
            "language": "普通話",
            "source_name": "澳門特別行政區政府旅遊局（MGTO）",
            "source_url": MGTO_URL,
            "generated_at": datetime.now(MACAO_TZ).isoformat(timespec="seconds"),
        },
        "hosts": {
            key: {
                "name": val["name"],
                "role": val["role"],
                "voice": val["voice"],
                "rate": val["rate"],
            }
            for key, val in VOICE_CONFIG.items()
        },
        "sim_locations": SIM_LOCATIONS,
        "ads": AD_SLOTS,
        "episodes": ordered_episodes,
    }

    BUILD_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    BUILD_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    EPISODES_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    EPISODES_JSON_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[03_synthesize_audio] Wrote {EPISODES_JSON_PATH.relative_to(PROJECT_ROOT)} "
        f"({len(ordered_episodes)} episodes, {len(AD_SLOTS)} ad/offer slots)"
    )


def main() -> None:
    args = parse_args()
    asyncio.run(run_async(normalize_only_arg(args.only), args.force))


if __name__ == "__main__":
    main()
