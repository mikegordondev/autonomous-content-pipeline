"""
Demonstration script integrating Dialect-Aware Whisper Post-Processor
into the Pre-Render HITL Storyboard Checkpoint for 'The $400 AC Trap'.
Extracts real keyframes, detects all dialect/phonetic candidate tokens,
and generates the complete interactive Storyboard Review UI with Transcript Inspector.
"""

import os
import sys
import json
import shutil
from pathlib import Path

# Add project root to path
WORKSPACE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE))

from src.production.dialect_whisper_processor import DialectWhisperProcessor
from src.production.storyboard_generator import StoryboardGenerator
from src.production.pre_render_checkpoint import PreRenderCheckpointManager


def main():
    print("=" * 75)
    print("DEMO: HITL CHECKPOINT WITH FULL TRANSCRIPT & DIALECT INSPECTOR")
    print("=" * 75)

    transcripts_path = WORKSPACE / "data/output/audio/raw_takes_transcripts.json"
    if not transcripts_path.exists():
        print(f"Error: {transcripts_path} not found.")
        return

    with open(transcripts_path, "r", encoding="utf-8") as f:
        raw_takes = json.load(f)

    # 1. Analyze Transcripts for Dialect & Phonetic Hallucinations
    print("\n>>> 1. Scanning Raw Footage Audio Transcripts for Dialect & Brand Tokens...")
    processor = DialectWhisperProcessor()
    all_candidates = []

    clips_to_process = [
        ("CAM_20260922170042_0005_D", "CAM_20260922170042_0005_D.MP4", "hook"),
        ("CAM_20260922170123_0006_D", "CAM_20260922170123_0006_D.MP4", "myth_bust"),
        ("CAM_20260922170213_0007_D", "CAM_20260922170213_0007_D.MP4", "explainer"),
        ("CAM_20260922210303_0008_D", "CAM_20260922210303_0008_D.MP4", "weather_reality"),
        ("CAM_20260922210445_0009_D", "CAM_20260922210445_0009_D.MP4", "grid_mechanism"),
        ("CAM_20260922210748_0010_D", "CAM_20260922210748_0010_D.MP4", "cta")
    ]

    for clip_id, mp4_name, beat in clips_to_process:
        take_data = raw_takes.get(clip_id, {})
        words = []
        for seg in take_data.get("segments", []):
            words.extend(seg.get("words", []))

        analysis = processor.analyze_take_transcript(
            clip_name=mp4_name,
            take_id=clip_id,
            words=words,
            full_text=take_data.get("full_text", "")
        )

        for cand in analysis["candidates"]:
            cand["beat"] = beat
            all_candidates.append(cand)
            print(f"  [{beat.upper()}] Detected: \"{cand['matched_raw']}\" ({cand['category']})")
            print(f"      Option A (Vernacular): \"{cand['vernacular_option']}\"")
            print(f"      Option B (Standard):   \"{cand['standard_option']}\"")

    print(f"\n>>> Total Dialect Tokens Identified Across Project: {len(all_candidates)}")

    # 2. Build EDL with Real Media Assets & Dynamic Layouts
    footage_dir = WORKSPACE / "data/input/raw_footage/the_400_dollar_ac_trap"
    overlay_path = WORKSPACE / "data/output/scratch_assembly/rate_comparison_card.png"

    edl = [
        {
            "shot_index": 1,
            "clip": str(footage_dir / "CAM_20260922170042_0005_D.MP4"),
            "in_sec": 4.45,
            "out_sec": 8.50,
            "layout": "A_ROLL_WIDE",
            "dialogue": "If you check electric bill in the Caribbean...",
            "sfx": ["sfx_whoosh.wav"]
        },
        {
            "shot_index": 2,
            "clip": str(footage_dir / "CAM_20260922170042_0005_D.MP4"),
            "in_sec": 8.50,
            "out_sec": 13.00,
            "layout": "A_ROLL_PUNCH",
            "dialogue": "70% of your money goes into one single machine: the AC.",
            "sfx": ["sfx_punch.wav"]
        },
        {
            "shot_index": 3,
            "clip": str(footage_dir / "CAM_20260922170123_0006_D.MP4"),
            "in_sec": 0.00,
            "out_sec": 5.00,
            "layout": "A_ROLL_PUNCH",
            "dialogue": "Most people think they need a $25,000 solar system with huge batteries...",
            "graphic": str(overlay_path) if overlay_path.exists() else None,
            "sfx": ["sfx_pop.wav"]
        },
        {
            "shot_index": 4,
            "clip": str(footage_dir / "CAM_20260922170213_0007_D.MP4"),
            "in_sec": 0.00,
            "out_sec": 4.50,
            "layout": "SPLIT_SCREEN",
            "dialogue": "AC is the only appliance whose power demand peaks when the sun is hottest.",
            "sfx": ["sfx_whoosh.wav"]
        },
        {
            "shot_index": 5,
            "clip": str(footage_dir / "CAM_20260922210303_0008_D.MP4"),
            "in_sec": 3.01,
            "out_sec": 8.00,
            "layout": "A_ROLL_WIDE",
            "dialogue": "In the Caribbean we only have two kinds of weather: hot sun, and rain in hot sun.",
            "sfx": ["sfx_whoosh.wav"]
        },
        {
            "shot_index": 6,
            "clip": str(footage_dir / "CAM_20260922210445_0009_D.MP4"),
            "in_sec": 0.00,
            "out_sec": 6.00,
            "layout": "PIP_EXPLAINER",
            "dialogue": "Zero net metering, zero permission needed from T&TEC, pays for itself in 18 months.",
            "sfx": ["sfx_pop.wav"]
        }
    ]

    # 3. Initiate Checkpoint with Full Transcript Review Data
    print("\n>>> 2. Initiating Pre-Render Checkpoint with Visuals & Transcript Review...")
    checkpoint_mgr = PreRenderCheckpointManager(output_root=str(WORKSPACE / "data/output/storyboards"))

    manifest = checkpoint_mgr.initiate_checkpoint(
        project_id="The_400_Dollar_AC_Trap",
        edl_or_timeline=edl,
        transcript_review={"candidates": all_candidates}
    )

    print(f"  Storyboard Status: {manifest['status']}")
    print(f"  HTML Gallery:      {manifest['html_gallery']}")
    print(f"  Contact Sheet:     {manifest['contact_sheet']}")
    print(f"  Markdown Summary:  {manifest['markdown_summary']}")

    # 4. Optional artifact mirror if ARTIFACTS_DIR is provided
    artifacts_env = os.environ.get("ARTIFACTS_DIR")
    artifacts_dir = Path(artifacts_env) if artifacts_env else None
    if artifacts_dir and artifacts_dir.exists():
        html_src = Path(manifest["html_gallery"])
        cs_src = Path(manifest["contact_sheet"])
        if html_src.exists():
            shutil.copy(html_src, artifacts_dir / "storyboard_review.html")
        if cs_src.exists():
            shutil.copy(cs_src, artifacts_dir / "contact_sheet.jpg")
        print(f"\n>>> 3. Copied artifacts to brain folder for direct inspection.")

    print("\n" + "=" * 75)
    print("DEMO COMPLETE! READY FOR HUMAN INSPECTION.")
    print("=" * 75)


if __name__ == "__main__":
    main()
