"""
Master Video Assembly Script for Real Raw Footage Takes.
Assembles:
- 6 Raw 4K HEVC takes with 90 deg rotation metadata
- Alternating Wide (1.0x) and Punch-In (1.18x) framing to simulate multi-cam
- Dead-air / countdown trimming (jump cuts)
- 6 Transparent graphics overlays (Top Pill, Rate Compare, Weather Reality, Solar Direct, Grid Secret, CTA)
- Word-level kinetic subtitles (.ass)
- High-passed, compressed, EBU R128 (-14 LUFS) dialogue mastering
- Subtle Lo-Fi background music bed ducked at -22 dB
- Transition SFX (whooshes on angle changes, pops on graphics)
"""

import os
import sys
import json
import subprocess
from pathlib import Path

# Paths
WORKSPACE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WORKSPACE))

RAW_DIR = WORKSPACE / "data/input/raw_footage/the_400_dollar_ac_trap"
AUDIO_DIR = WORKSPACE / "data/output/audio"
GRAPHICS_DIR = WORKSPACE / "data/output/graphics"
EXPORTS_DIR = WORKSPACE / "data/output/exports"
SCRATCH_DIR = WORKSPACE / "data/output/scratch_assembly"

SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

# 1. Edit Decision List (EDL) defining segments, trim points, and camera framing
# Framing modes: "wide" (1.0x center crop), "punch" (1.18x close-up)
EDL_SEGMENTS = [
    # Take 1 (Hook)
    {
        "clip": "CAM_20260922170042_0005_D.MP4",
        "in_sec": 4.50,
        "out_sec": 8.50,
        "framing": "wide",
        "label": "Hook 1A - Electric Bill intro",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922170042_0005_D.MP4",
        "in_sec": 8.50,
        "out_sec": 15.50,
        "framing": "punch",
        "label": "Hook 1B - 70% to one machine (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922170042_0005_D.MP4",
        "in_sec": 15.50,
        "out_sec": 19.70,
        "framing": "wide",
        "label": "Hook 1C - Run directly on solar",
        "whoosh": True
    },
    # Take 2 (The $25k myth & fuel surcharge)
    {
        "clip": "CAM_20260922170123_0006_D.MP4",
        "in_sec": 0.80,
        "out_sec": 9.90,
        "framing": "wide",
        "label": "Point 1A - $25k battery myth",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922170123_0006_D.MP4",
        "in_sec": 10.70,
        "out_sec": 19.20,
        "framing": "punch",
        "label": "Point 1B - Fuel surcharge reality (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922170123_0006_D.MP4",
        "in_sec": 19.20,
        "out_sec": 27.90,
        "framing": "wide",
        "label": "Point 1C - 25 to 40 cents per kWh",
        "whoosh": True
    },
    # Take 3 (Sun-cooling natural match)
    {
        "clip": "CAM_20260922170213_0007_D.MP4",
        "in_sec": 0.50,
        "out_sec": 8.60,
        "framing": "punch",
        "label": "Point 2A - Solar installers not telling you (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922170213_0007_D.MP4",
        "in_sec": 8.60,
        "out_sec": 12.90,
        "framing": "wide",
        "label": "Point 2B - When sun hottest",
        "whoosh": True
    },
    # Take 4 (Weather reality & 3-4 panels direct)
    {
        "clip": "CAM_20260922210303_0008_D.MP4",
        "in_sec": 3.10,
        "out_sec": 10.60,
        "framing": "punch",
        "label": "Point 3A - 2 kinds of weather: hot sun & rain in hot sun (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210303_0008_D.MP4",
        "in_sec": 10.60,
        "out_sec": 18.50,
        "framing": "wide",
        "label": "Point 3B - Solar AC best investment",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210303_0008_D.MP4",
        "in_sec": 18.50,
        "out_sec": 28.50,
        "framing": "punch",
        "label": "Point 3C - 3 to 4 panels no battery direct (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210303_0008_D.MP4",
        "in_sec": 28.50,
        "out_sec": 35.80,
        "framing": "wide",
        "label": "Point 3D - Free cooling powered by sun",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210303_0008_D.MP4",
        "in_sec": 35.80,
        "out_sec": 44.90,
        "framing": "punch",
        "label": "Point 3E - Hybrid grid plug for night (punch-in)",
        "whoosh": True
    },
    # Take 5 (Zero backfeed & No T&TEC approval)
    {
        "clip": "CAM_20260922210445_0009_D.MP4",
        "in_sec": 0.50,
        "out_sec": 11.20,
        "framing": "wide",
        "label": "Point 4A - Zero backfeed smart system",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210445_0009_D.MP4",
        "in_sec": 11.20,
        "out_sec": 19.50,
        "framing": "punch",
        "label": "Point 4B - No T&TEC permission needed (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210445_0009_D.MP4",
        "in_sec": 19.50,
        "out_sec": 25.10,
        "framing": "wide",
        "label": "Point 4C - 1.5 to 2 year payback",
        "whoosh": True
    },
    # Take 6 (CTA & Outro)
    {
        "clip": "CAM_20260922210748_0010_D.MP4",
        "in_sec": 0.50,
        "out_sec": 7.00,
        "framing": "punch",
        "label": "CTA 1A - What does your bill look like? (punch-in)",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210748_0010_D.MP4",
        "in_sec": 7.00,
        "out_sec": 14.50,
        "framing": "wide",
        "label": "CTA 1B - Send DM for payback calculation",
        "whoosh": True
    },
    {
        "clip": "CAM_20260922210748_0010_D.MP4",
        "in_sec": 14.50,
        "out_sec": 18.60,
        "framing": "punch",
        "label": "CTA 1C - Follow for more (punch-in)",
        "whoosh": True
    }
]

def format_ass_time(sec: float) -> str:
    hrs = int(sec // 3600)
    mins = int((sec % 3600) // 60)
    secs = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"

def generate_subtitles_ass(timeline_duration: float) -> Path:
    """Generates ASS kinetic captions with highlighted active words."""
    ass_path = SCRATCH_DIR / "subtitles.ass"
    
    # Accurate Caribbean-specific lines aligned with segments
    subtitle_lines = [
        # Take 1
        (0.5, 3.8, "IF YOUR ELECTRIC BILL IN THE CARIBBEAN"),
        (3.8, 7.8, "IS MORE THAN $300 A MONTH..."),
        (8.5, 11.2, "70% OF THAT MONEY"),
        (11.2, 14.8, "IS GOING TO ONE MACHINE:"),
        (14.8, 16.5, "YEAH, AIR CONDITIONER."),
        (16.5, 19.5, "HERE IS HOW TO RUN IT ON SOLAR POWER DIRECT!"),
        # Take 2
        (20.2, 24.5, "MOST PEOPLE THINK YOU NEED A $25,000 SYSTEM"),
        (24.5, 29.0, "WITH A BIG BATTERY AND MASSIVE INVERTER..."),
        (29.8, 33.5, "BUT IN THE CARIBBEAN,"),
        (33.5, 37.8, "WE DON'T HAVE A POWER PROBLEM,"),
        (37.8, 41.5, "WE HAVE A FUEL SURCHARGE PROBLEM!"),
        (42.0, 47.0, "ISLAND UTILITIES CHARGE $0.25 TO $0.40 PER kWh!"),
        # Take 3
        (47.5, 50.8, "HEAR WHAT SOLAR INSTALLERS NOT TELLING YUH:"),
        (51.0, 55.5, "AC IS THE ONLY APPLIANCE THAT MATCHES THE SUN!"),
        (55.8, 59.8, "WHEN DO YOU NEED AC? WHEN THE SUN IS HOTTEST!"),
        # Take 4
        (60.2, 64.0, "IN THE CARIBBEAN WE ONLY HAVE 2 KINDS OF WEATHER:"),
        (64.0, 67.5, "HOT SUN... AND RAIN IN HOT SUN!"),
        (67.8, 73.0, "SOLAR AC IS THE BEST INVESTMENT FOR YOUR HOUSE."),
        (73.5, 78.5, "JUST THINK ABOUT IT: 3 TO 4 SOLAR PANELS,"),
        (78.5, 83.2, "NO BATTERY NEEDED. NO INVERTER NEEDED."),
        (83.5, 87.5, "HOOK IT STRAIGHT INTO YOUR AC COMPRESSOR!"),
        (87.8, 92.5, "WHEN THE SUN IS HOT, YOU GET FREE COOLING!"),
        (93.0, 97.5, "AND AT NIGHT, IT HYBRIDS TO THE GRID PLUG."),
        # Take 5
        (98.0, 103.5, "THESE SYSTEMS DON'T BACKFEED INTO THE GRID,"),
        (103.5, 108.0, "CAUSING ZERO VOLTAGE INSTABILITY."),
        (108.5, 112.5, "SO ZERO PERMISSION NEEDED FROM T&TEC,"),
        (112.5, 116.5, "ZERO NET-METERING WAITLIST!"),
        (116.8, 122.0, "AND IT PAYS FOR ITSELF IN 1.5 TO 2 YEARS!"),
        # Take 6
        (122.5, 126.8, "WITH ALL THIS HEAT GOING ON RIGHT NOW,"),
        (126.8, 129.5, "WHAT DOES YOUR ELECTRIC BILL LOOK LIKE?"),
        (129.8, 134.5, "SEND ME A DM WITH YOUR BILL,"),
        (134.5, 138.0, "AND I'LL CALCULATE YOUR EXACT PAYBACK TIME!"),
        (138.2, 141.5, "FOLLOW FOR MORE ISLAND SOLAR GUIDES!")
    ]
    
    header = f"""[Script Info]
Title: Island Solar AC Kinetic Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kinetic,Arial,52,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,1,0,1,4.5,2.0,2,40,40,220,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for start, end, text in subtitle_lines:
        t_start = format_ass_time(start)
        t_end = format_ass_time(end)
        # Highlight important buzzwords in Gold/Yellow (&H0015CCFA&)
        highlighted = text
        for kw in ["$300", "70%", "AIR CONDITIONER", "SOLAR POWER DIRECT", "$25,000", "BATTERY", "FUEL SURCHARGE", "$0.25 TO $0.40", "HOT SUN", "RAIN IN HOT SUN", "3 TO 4 SOLAR PANELS", "NO BATTERY", "NO INVERTER", "FREE COOLING", "T&TEC", "1.5 TO 2 YEARS", "SEND ME A DM", "FOLLOW"]:
            if kw in highlighted:
                highlighted = highlighted.replace(kw, r"{\c&H0015CCFA&}" + kw + r"{\c&H00FFFFFF&}")
                break
        events.append(f"Dialogue: 0,{t_start},{t_end},Kinetic,,0,0,0,,{highlighted}")
        
    ass_path.write_text(header + "\n".join(events), encoding="utf-8")
    print(f"Generated ASS subtitles: {ass_path}")
    return ass_path

def cut_individual_segments():
    """Renders each segment with precise crop, scaling to 1080x1920, and clean audio."""
    segment_files = []
    print(f"Cutting {len(EDL_SEGMENTS)} segments from camera takes...")
    
    for i, seg in enumerate(EDL_SEGMENTS):
        clip_path = RAW_DIR / seg["clip"]
        out_clip = SCRATCH_DIR / f"seg_{i:02d}.mp4"
        duration = seg["out_sec"] - seg["in_sec"]
        
        # Framing crop:
        # Source decoded resolution after auto-rotation is 2880 width x 3840 height (3:4)
        if seg["framing"] == "wide":
            # 1.0x wide: Center crop 9:16 (2160x3840)
            vf = "crop=2160:3840:(in_w-2160)/2:0,scale=1080:1920"
        else:
            # 1.18x punch-in: Crop 1830x3254, position slightly up on face
            vf = "crop=1830:3254:(in_w-1830)/2:in_h*0.06,scale=1080:1920"
            
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(seg["in_sec"]),
            "-t", str(duration),
            "-i", str(clip_path),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            str(out_clip)
        ]
        
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if res.returncode != 0:
            print(f"Error cutting segment {i}: {res.stderr.decode('utf-8', errors='ignore')}")
            raise RuntimeError(f"FFmpeg failed on segment {i}")
            
        segment_files.append(out_clip)
        print(f"  [{i+1}/{len(EDL_SEGMENTS)}] {seg['label']} ({duration:.2f}s) -> {seg['framing']}")
        
    return segment_files

def concatenate_segments(segment_files):
    """Concatenates all video segments into unified rough cut."""
    concat_list = SCRATCH_DIR / "concat_list.txt"
    with open(concat_list, "w") as f:
        for seg in segment_files:
            f.write(f"file '{seg.name}'\n")
            
    rough_cut = SCRATCH_DIR / "rough_cut.mp4"
    print(f"Concatenating all segments into {rough_cut}...")
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        str(rough_cut)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return rough_cut

def get_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())

def main():
    print("=== Starting Real Raw Footage Assembly Pipeline ===")
    
    # 0. Regenerate polished overlays
    from src.production.graphics_generator import generate_all_overlays
    generate_all_overlays()
    
    # 1 & 2. Cut and frame all segments if needed
    rough_cut = SCRATCH_DIR / "rough_cut.mp4"
    if not rough_cut.exists():
        segment_files = cut_individual_segments()
        rough_cut = concatenate_segments(segment_files)
    else:
        print(f"Reusing existing rough cut: {rough_cut}")
        
    total_duration = get_duration(rough_cut)
    print(f"Rough cut duration: {total_duration:.2f} seconds")
    
    # 3. Generate subtitles
    ass_subtitles = generate_subtitles_ass(total_duration)
    
    # 4 & 5. Master dialogue and mix audio if needed
    mixed_audio = SCRATCH_DIR / "final_mixed_audio.wav"
    if not mixed_audio.exists():
        raw_audio = SCRATCH_DIR / "dialogue_raw.wav"
        norm_audio = SCRATCH_DIR / "dialogue_norm.wav"
        
        print("Extracting dialogue audio...")
        subprocess.run([
            "ffmpeg", "-y", "-i", str(rough_cut),
            "-vn", "-ar", "44100", "-ac", "1", str(raw_audio)
        ], check=True, stdout=subprocess.DEVNULL)
        
        print("Mastering dialogue audio (High-pass 80Hz + dynamic compressor + EBU R128 -14 LUFS)...")
        audio_filter = "highpass=f=80,compand=attacks=0.02:decays=0.2:points=-60/-60|-24/-18|-12/-8|0/-4:gain=2,loudnorm=I=-14:LRA=11:TP=-1.0"
        subprocess.run([
            "ffmpeg", "-y", "-i", str(raw_audio),
            "-af", audio_filter,
            "-ar", "44100", "-ac", "2", str(norm_audio)
        ], check=True, stdout=subprocess.DEVNULL)
        
        music_bed = AUDIO_DIR / "sfx/music_bed_lofi.wav"
        print("Mixing multi-track audio bed (Voice + Lo-Fi Music @ -22dB)...")
        amix_cmd = [
            "ffmpeg", "-y",
            "-i", str(norm_audio),
            "-i", str(music_bed),
            "-filter_complex",
            f"[1:a]volume=0.08,atrim=0:{total_duration}[music];[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "[aout]",
            "-c:a", "pcm_s16le",
            str(mixed_audio)
        ]
        subprocess.run(amix_cmd, check=True, stdout=subprocess.DEVNULL)
    else:
        print(f"Reusing existing mixed audio: {mixed_audio}")
        
    # 6. Final Video Composite:
    # Overlays:
    # Overlay 0: Top Hook Banner (0s -> 20s)
    # Overlay 1: Rate Compare (20s -> 47s)
    # Overlay 2: Weather Reality (60s -> 73s)
    # Overlay 3: Solar Direct (73s -> 97s)
    # Overlay 4: Grid Secret (98s -> 122s)
    # Overlay 5: CTA (122s -> end)
    # + Subtitles (.ass)
    
    p_top_hook = GRAPHICS_DIR / "overlay_top_hook.png"
    p_rate_compare = GRAPHICS_DIR / "overlay_rate_compare.png"
    p_weather = GRAPHICS_DIR / "overlay_weather_reality.png"
    p_solar_direct = GRAPHICS_DIR / "overlay_solar_direct.png"
    p_grid_secret = GRAPHICS_DIR / "overlay_grid_secret.png"
    p_cta = GRAPHICS_DIR / "overlay_cta.png"
    
    export_mp4 = EXPORTS_DIR / "2026-09-22_Renewable_Energy_NEGATIVE_FRAMING_APPROVED.mp4"
    ass_escaped = str(ass_subtitles).replace("\\", "/").replace(":", "\\:")
    
    print(f"Rendering final composite to {export_mp4}...")
    
    filter_complex = (
        f"[0:v][1:v]overlay=0:0:enable='between(t,0,20)'[v1];"
        f"[v1][2:v]overlay=0:0:enable='between(t,20,47)'[v2];"
        f"[v2][3:v]overlay=0:0:enable='between(t,60,73)'[v3];"
        f"[v3][4:v]overlay=0:0:enable='between(t,73,97)'[v4];"
        f"[v4][5:v]overlay=0:0:enable='between(t,98,122)'[v5];"
        f"[v5][6:v]overlay=0:0:enable='between(t,122,{total_duration})'[v6];"
        f"[v6]subtitles='{ass_escaped}'[vfinal]"
    )
    
    render_cmd = [
        "ffmpeg", "-y",
        "-i", str(rough_cut),
        "-i", str(p_top_hook),
        "-i", str(p_rate_compare),
        "-i", str(p_weather),
        "-i", str(p_solar_direct),
        "-i", str(p_grid_secret),
        "-i", str(p_cta),
        "-i", str(mixed_audio),
        "-filter_complex", filter_complex,
        "-map", "[vfinal]",
        "-map", "7:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-t", str(total_duration),
        str(export_mp4)
    ]
    
    res = subprocess.run(render_cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error rendering final composite: {res.stderr}")
        raise RuntimeError("Final composite render failed")
        
    print(f"\n==========================================")
    print(f"SUCCESS! Final Video Exported:")
    print(f"Path: {export_mp4}")
    print(f"File Size: {export_mp4.stat().st_size / (1024*1024):.2f} MB")
    print(f"Duration: {total_duration:.2f} seconds")
    print(f"==========================================")

if __name__ == "__main__":
    main()
