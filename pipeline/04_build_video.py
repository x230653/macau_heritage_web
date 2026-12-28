#!/usr/bin/env python3
"""Step 04: Render a 16:9 Full HD (1920x1080) Macao Heritage Podcast video with
Ken Burns motion, crossfades, live audio waveform, chapter badges, and ASS subtitles.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EPISODES_JSON_PATH = PROJECT_ROOT / "web" / "data" / "episodes.json"
ASSETS_BASE_DIR = PROJECT_ROOT / "data" / "video_assets"
OUTPUT_VIDEO_DIR = PROJECT_ROOT / "output"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
XFADE_SEC = 1.0

# Scene chapter definitions per episode (start_index matches transcript line index)
EPISODE_CHAPTERS: dict[str, list[dict[str, Any]]] = {
    "ep01": [
        {
            "file": "scene01_ama_temple.jpg",
            "start_index": 0,
            "step": "01 / 04",
            "title": "媽閣廟",
            "tag": "南線起點 · 澳門名字起源地",
            "motion": "zoom_in_right",
        },
        {
            "file": "scene02_mandarins_house.jpg",
            "start_index": 5,
            "step": "02 / 04",
            "title": "鄭家大屋",
            "tag": "嶺南名宅 · 中西合璧建築",
            "motion": "zoom_in_left",
        },
        {
            "file": "scene03_st_lawrence.jpg",
            "start_index": 8,
            "step": "03 / 04",
            "title": "聖老楞佐堂",
            "tag": "風順堂 · 鵝黃雙鐘樓與高台",
            "motion": "zoom_out_center",
        },
        {
            "file": "scene04_st_augustine_square.jpg",
            "start_index": 10,
            "step": "04 / 04",
            "title": "崗頂前地",
            "tag": "南歐廣場 · 葡式碎石與劇院",
            "motion": "zoom_in_center",
        },
    ]
}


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
        raise SystemExit("ffmpeg not found! Please install ffmpeg first.")
    return ffmpeg_path


def write_gradient_scrim_png(out_path: Path, width: int = WIDTH, height: int = HEIGHT) -> None:
    """Create a 1920x1080 RGBA PNG with subtle top & bottom dark-navy editorial scrims."""
    # Deep Portuguese night-navy RGB: (16, 30, 46)
    r, g, b = 16, 30, 46
    rows = bytearray()
    for y in range(height):
        alpha = 0
        if y < 145:
            # Top subtle vignette for header/chapter readability
            t = 1.0 - (y / 145.0)
            alpha = int(round(165 * (t ** 1.45)))
        elif y >= 680:
            # Bottom smooth gradient scrim for subtitles & progress bar
            t = (y - 680) / float(height - 680)
            alpha = int(round(224 * (t ** 1.25)))
        pixel = bytes((r, g, b, alpha))
        rows.append(0)  # PNG filter type 0 (None)
        rows.extend(pixel * width)

    def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
        chunk = chunk_type + data
        return (
            struct.pack(">I", len(data))
            + chunk
            + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=6)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", idat)
        + png_chunk(b"IEND", b"")
    )
    out_path.write_bytes(png_bytes)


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


def escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def wrap_cjk_subtitle(text: str, max_chars: int = 24) -> str:
    """Wrap Traditional Chinese subtitle cleanly into at most 2 balanced lines."""
    clean = text.strip()
    if len(clean) <= max_chars:
        return clean

    # Prefer breaking near the middle on natural punctuation
    mid = len(clean) // 2
    punct = set("，。！？、；：—」』")
    best_split = -1
    best_dist = 999
    for idx, ch in enumerate(clean):
        if ch in punct and 8 <= idx <= len(clean) - 5:
            dist = abs(idx - mid)
            if dist < best_dist:
                best_dist = dist
                best_split = idx + 1

    if best_split > 0:
        left = clean[:best_split].strip()
        right = clean[best_split:].strip()
        if len(left) <= max_chars + 4 and len(right) <= max_chars + 4:
            return f"{left}\\N{right}"

    return f"{clean[:mid]}\\N{clean[mid:]}"


def build_ass_file(
    episode: dict[str, Any],
    chapters: list[dict[str, Any]],
    chapter_times: list[tuple[float, float]],
    out_ass: Path,
) -> None:
    """Generate styled ASS subtitle file with brand header, chapter pills, and speaker lines."""
    duration = float(episode["duration_sec"])
    ep_num = episode.get("number", "EP 01")
    route_tag = episode.get("route_tag", "南線漫步")
    ep_title = episode["title"]

    # ASS color format is &HAABBGGRR (alpha 00=opaque, FF=transparent)
    # Portuguese Blue #1E4E79 -> &H00794E1E
    # Light Azulejo Sky #9FD3FA -> &H00FAD39F
    # Warm Ochre Gold #F4C373 -> &H0073C3F4
    # Warm Off-White #FAF7F2 -> &H00F2F7FA
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {WIDTH}
PlayResY: {HEIGHT}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: BrandTitle,Microsoft JhengHei,30,&H00F2F7FA,&H00F2F7FA,&H40101E2E,&H80101E2E,-1,0,0,0,100,100,1.5,0,1,2,1,7,54,54,36,1
Style: BrandSub,Microsoft JhengHei,21,&H0073C3F4,&H0073C3F4,&H40101E2E,&H80101E2E,0,0,0,0,100,100,1.2,0,1,1.5,1,7,54,54,74,1
Style: ChapterTop,Microsoft JhengHei,22,&H0073C3F4,&H0073C3F4,&H40101E2E,&H80101E2E,-1,0,0,0,100,100,1.5,0,1,2,1,9,54,54,34,1
Style: ChapterMain,Microsoft JhengHei,36,&H00F2F7FA,&H00F2F7FA,&H40101E2E,&H80101E2E,-1,0,0,0,100,100,1.5,0,1,2.5,1.5,9,54,54,66,1
Style: SpeakerA,Microsoft JhengHei,28,&H00FAD39F,&H00FAD39F,&H30101E2E,&H90101E2E,-1,0,0,0,100,100,1.5,0,1,2,1,2,120,120,176,1
Style: SpeakerB,Microsoft JhengHei,28,&H0073C3F4,&H0073C3F4,&H30101E2E,&H90101E2E,-1,0,0,0,100,100,1.5,0,1,2,1,2,120,120,176,1
Style: DialogueLine,Microsoft JhengHei,44,&H00FFFFFF,&H00FFFFFF,&H25101E2E,&H80101E2E,-1,0,0,0,100,100,1.2,0,1,2.8,2,2,120,120,60,1
Style: FooterNote,Microsoft JhengHei,19,&H55F2F7FA,&H55F2F7FA,&H60101E2E,&H80101E2E,0,0,0,0,100,100,0.8,0,1,1,0,1,54,54,22,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events: list[str] = []
    t_start = format_ass_time(0.0)
    t_end = format_ass_time(duration)

    # Persistent top-left brand header & bottom-left subtle AI note
    events.append(
        f"Dialogue: 2,{t_start},{t_end},BrandTitle,,0,0,0,,{{\\fad(600,600)}}澳門世遺漫步 Podcast ｜ {escape_ass_text(ep_num)} {escape_ass_text(route_tag)}"
    )
    events.append(
        f"Dialogue: 2,{t_start},{t_end},BrandSub,,0,0,0,,{{\\fad(600,600)}}AI 雙人普通話漫步導覽 · {escape_ass_text(ep_title)}"
    )
    events.append(
        f"Dialogue: 1,{t_start},{t_end},FooterNote,,0,0,0,,{{\\fad(600,600)}}AI 普通話語音合成原型 ｜ 資料參考：澳門特別行政區政府旅遊局（MGTO）"
    )

    # Dynamic top-right chapter badges
    for ch, (c_start, c_end) in zip(chapters, chapter_times):
        cs = format_ass_time(c_start)
        ce = format_ass_time(c_end)
        events.append(
            f"Dialogue: 2,{cs},{ce},ChapterTop,,0,0,0,,{{\\fad(350,350)}}正在介紹 {escape_ass_text(ch['step'])} · {escape_ass_text(ch['tag'])}"
        )
        events.append(
            f"Dialogue: 2,{cs},{ce},ChapterMain,,0,0,0,,{{\\fad(350,350)}}{escape_ass_text(ch['title'])}"
        )

    # Synchronized dual-host subtitles
    transcript = episode["transcript"]
    for idx, line in enumerate(transcript):
        ls = float(line["start_sec"])
        # Hold line slightly through pause for comfortable reading without flicker
        next_start = float(transcript[idx + 1]["start_sec"]) if idx + 1 < len(transcript) else duration
        le = min(duration, max(float(line["end_sec"]) + 0.18, next_start - 0.05))
        s_str = format_ass_time(ls)
        e_str = format_ass_time(le)

        is_b = line.get("speaker") == "host_b"
        speaker_style = "SpeakerB" if is_b else "SpeakerA"
        speaker_label = "● 阿明（在地歷史控）" if is_b else "● 阿欣（漫步主理人）"
        wrapped = wrap_cjk_subtitle(escape_ass_text(line["text"]), max_chars=24)

        events.append(
            f"Dialogue: 3,{s_str},{e_str},{speaker_style},,0,0,0,,{{\\fad(140,140)}}{speaker_label}"
        )
        events.append(
            f"Dialogue: 3,{s_str},{e_str},DialogueLine,,0,0,0,,{{\\fad(140,140)}}{wrapped}"
        )

    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8-sig")


def zoompan_expr(motion: str, frames: int) -> str:
    """Return smooth Ken Burns zoompan filter expression for a given frame count."""
    f = max(1, frames)
    if motion == "zoom_in_right":
        z = f"1+0.075*on/{f}"
        x = f"(iw-iw/zoom)*0.25 + (iw-iw/zoom)*0.55*on/{f}"
        y = "(ih-ih/zoom)*0.45"
    elif motion == "zoom_in_left":
        z = f"1+0.075*on/{f}"
        x = f"(iw-iw/zoom)*0.75 - (iw-iw/zoom)*0.55*on/{f}"
        y = "(ih-ih/zoom)*0.45"
    elif motion == "zoom_out_center":
        z = f"1.075-0.075*on/{f}"
        x = "(iw-iw/zoom)*0.5"
        y = f"(ih-ih/zoom)*0.42 + (ih-ih/zoom)*0.12*on/{f}"
    else:  # zoom_in_center
        z = f"1+0.07*on/{f}"
        x = "(iw-iw/zoom)*0.5"
        y = "(ih-ih/zoom)*0.48"

    return (
        f"scale=2160:1215:force_original_aspect_ratio=increase,"
        f"crop=2160:1215,"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={f}:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"setsar=1,format=rgba,setpts=PTS-STARTPTS"
    )


def escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape Windows path for ffmpeg ass= filter argument."""
    posix = path.resolve().as_posix()
    return posix.replace(":", "\\:").replace("'", "\\'")


def render_episode_video(ep_id: str) -> Path:
    ffmpeg = find_ffmpeg_binary()
    catalog = json.loads(EPISODES_JSON_PATH.read_text(encoding="utf-8"))
    episode = next((e for e in catalog["episodes"] if e["id"] == ep_id), None)
    if not episode:
        raise SystemExit(f"Episode {ep_id} not found in {EPISODES_JSON_PATH}")

    chapters = EPISODE_CHAPTERS.get(ep_id)
    if not chapters:
        raise SystemExit(f"No chapter scene mapping defined for {ep_id}")

    assets_dir = ASSETS_BASE_DIR / ep_id
    audio_path = PROJECT_ROOT / "web" / episode["audio_url"].lstrip("./")
    if not audio_path.is_file():
        raise SystemExit(f"Audio file missing: {audio_path}")

    for ch in chapters:
        img = assets_dir / ch["file"]
        if not img.is_file():
            raise SystemExit(f"Scene image missing: {img}")

    duration = float(episode["duration_sec"])
    transcript = episode["transcript"]

    # Compute chapter boundaries from transcript indices
    starts: list[float] = []
    for idx, ch in enumerate(chapters):
        if idx == 0:
            starts.append(0.0)
        else:
            line_idx = min(len(transcript) - 1, int(ch["start_index"]))
            starts.append(float(transcript[line_idx]["start_sec"]))

    chapter_times: list[tuple[float, float]] = []
    for i in range(len(chapters)):
        c_start = starts[i]
        c_end = starts[i + 1] if i + 1 < len(chapters) else duration
        chapter_times.append((c_start, c_end))

    # Compute overlapped clip durations & xfade offsets so total == exact audio duration
    half_fade = XFADE_SEC / 2.0
    clip_durations: list[float] = []
    xfade_offsets: list[float] = []
    for i, (c_start, c_end) in enumerate(chapter_times):
        pad_left = 0.0 if i == 0 else half_fade
        pad_right = 0.0 if i == len(chapter_times) - 1 else half_fade
        clip_durations.append((c_end - c_start) + pad_left + pad_right)
        if i > 0:
            xfade_offsets.append(c_start - half_fade)

    OUTPUT_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    work_dir = assets_dir / "_build"
    work_dir.mkdir(parents=True, exist_ok=True)

    scrim_png = work_dir / "scrim.png"
    ass_path = work_dir / f"{ep_id}.ass"
    output_mp4 = OUTPUT_VIDEO_DIR / f"macao_heritage_{ep_id}_16x9.mp4"

    print(f"[04_build_video] Generating gradient scrim & ASS subtitles for {ep_id}...")
    write_gradient_scrim_png(scrim_png)
    build_ass_file(episode, chapters, chapter_times, ass_path)

    # Assemble ffmpeg filter_complex
    inputs: list[str] = []
    for ch in chapters:
        inputs += ["-i", str(assets_dir / ch["file"])]
    # Input N: audio, Input N+1: scrim.png
    audio_idx = len(chapters)
    scrim_idx = len(chapters) + 1
    inputs += ["-i", str(audio_path), "-loop", "1", "-i", str(scrim_png)]

    fc_parts: list[str] = []

    # 1. Ken Burns for each scene
    for i, (ch, clip_dur) in enumerate(zip(chapters, clip_durations)):
        frames = int(round(clip_dur * FPS))
        fc_parts.append(f"[{i}:v]{zoompan_expr(ch['motion'], frames)}[v{i}]")

    # 2. Crossfade chain
    prev_label = "v0"
    for i in range(1, len(chapters)):
        out_label = f"xf{i}"
        offset = xfade_offsets[i - 1]
        fc_parts.append(
            f"[{prev_label}][v{i}]xfade=transition=fade:duration={XFADE_SEC:.2f}:offset={offset:.2f}[{out_label}]"
        )
        prev_label = out_label

    # 3. Overlay gradient scrim
    fc_parts.append(f"[{prev_label}][{scrim_idx}:v]overlay=0:0:shortest=1[with_scrim]")

    # 4. Live warm-gold audio waveform in bottom-right corner
    fc_parts.append(
        f"[{audio_idx}:a]showwaves=s=320x48:mode=cline:rate={FPS}:colors=0xF2C272@0.88:scale=sqrt,"
        f"format=rgba[waves]"
    )
    fc_parts.append("[with_scrim][waves]overlay=x=W-374:y=H-64:shortest=1[with_waves]")

    # 5. Smooth bottom warm-ochre progress bar (height 6px)
    fc_parts.append(f"color=c=0xC88A3B@0.95:s={WIDTH}x6:r={FPS}:d={duration:.2f}[pbar]")
    fc_parts.append(
        f"[with_waves][pbar]overlay=x='-W+(W*t/{duration:.2f})':y=H-6:shortest=1[with_bar]"
    )

    # 6. ASS subtitles + gentle intro/outro fade
    ass_escaped = escape_ffmpeg_filter_path(ass_path)
    fade_out_start = max(0.0, duration - 0.8)
    fc_parts.append(
        f"[with_bar]ass='{ass_escaped}',"
        f"fade=t=in:st=0:d=0.6,fade=t=out:st={fade_out_start:.2f}:d=0.8,"
        f"format=yuv420p[vout]"
    )

    filter_complex = ";\n".join(fc_parts)

    cmd = [
        ffmpeg,
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        f"{audio_idx}:a",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "19",
        "-r",
        str(FPS),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-t",
        f"{duration:.2f}",
        str(output_mp4),
    ]

    print(f"[04_build_video] Rendering 1920x1080 30fps MP4 -> {output_mp4.relative_to(PROJECT_ROOT)} ...")
    subprocess.run(cmd, check=True)
    size_mb = output_mp4.stat().st_size / (1024 * 1024)
    print(f"[04_build_video] Done! {output_mp4} ({size_mb:.2f} MB)")
    return output_mp4


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build 16:9 Macao Heritage Podcast video.")
    parser.add_argument("--episode", default="ep01", help="Episode ID to render (default: ep01).")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    render_episode_video(args.episode)


if __name__ == "__main__":
    main()
