#!/usr/bin/env python3
"""Run the full self-updating Macao Heritage Podcast pipeline:
01 (heritage) -> 01b (live events) -> 02 (6 gossip/trivia scripts) -> 03 (incremental TTS).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent


def run_step(script_name: str, extra_args: list[str] | None = None) -> None:
    script_path = PIPELINE_DIR / script_name
    cmd = [sys.executable, str(script_path)] + (extra_args or [])
    print(f"\n{'=' * 60}\n>>> Running: {' '.join(cmd)}\n{'=' * 60}")
    subprocess.run(cmd, check=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="One-click runner for Macao Heritage Podcast pipeline.")
    parser.add_argument("--mode", choices=["seed", "llm"], default="seed")
    parser.add_argument("--only", default=None, help="Optional single episode id (e.g. ep01).")
    parser.add_argument("--force", action="store_true", help="Force re-synthesizing MP3s ignoring cache.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Step 01: Fetch heritage attractions (with 9-site fallback)
    run_step("01_fetch_heritage.py")

    # Step 01b: Fetch latest Macao events (outputs data/raw_events.json & web/data/events.json)
    run_step("01b_fetch_events.py")

    # Step 02: Generate 6 trivia/gossip/event-enriched scripts
    step02_args = ["--mode", args.mode]
    if args.only:
        step02_args += ["--only", args.only]
    run_step("02_generate_scripts.py", step02_args)

    # Step 03: Synthesize MP3 audio incrementally & build web/data/episodes.json
    step03_args: list[str] = []
    if args.only:
        step03_args += ["--only", args.only]
    if args.force:
        step03_args.append("--force")
    run_step("03_synthesize_audio.py", step03_args)

    print(
        "\n============================================================\n"
        "Pipeline completed successfully!\n"
        "Preview locally with: python -m http.server 4173 --bind 127.0.0.1 -d web\n"
        "============================================================"
    )


if __name__ == "__main__":
    main()
