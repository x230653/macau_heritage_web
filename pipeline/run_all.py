#!/usr/bin/env python3
"""Run the Macao Historic Centre World Heritage Podcast pipeline:
01 (30 UNESCO sites) -> 02 (6 walking route scripts) -> 03 (incremental hash TTS & episodes.json).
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
    parser = argparse.ArgumentParser(
        description="One-click runner for Macao Historic Centre Podcast pipeline."
    )
    parser.add_argument(
        "--mode",
        choices=["seed", "llm"],
        default="seed",
        help="Script generation mode passed to step 02 (default: seed).",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        default=None,
        help="Optional episode IDs (e.g. --only ep01 ep04) for targeted runs.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Passed to step 02: do not overwrite existing data/scripts/epXX.json.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Passed to step 03: force MP3 re-synthesis ignoring content-hash cache.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Step 01: Fetch complete 30 UNESCO World Heritage sites (22 buildings + 8 squares)
    run_step("01_fetch_heritage.py")

    # Step 02: Generate 6 walking route scripts (with UX_SPEC fields & anti-hallucination checks)
    step02_args = ["--mode", args.mode]
    if args.only:
        step02_args += ["--only", *args.only]
    if args.skip_existing:
        step02_args.append("--skip-existing")
    run_step("02_generate_scripts.py", step02_args)

    # Step 03: Synthesize MP3s incrementally via content-hash cache & export web/data/episodes.json
    step03_args: list[str] = []
    if args.only:
        step03_args += ["--only", *args.only]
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
