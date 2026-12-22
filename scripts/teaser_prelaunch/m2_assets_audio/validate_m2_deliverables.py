import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 2 Deliverable 5: Canonical 8-Suite M2 Deliverables & Multi-Encoding R5 Validator.

Validates Suites G0..G7 across:
  - M1 Non-Regression & Immutable SHA-256 Lock Invariance (read-only in-process G1..G6)
  - scripts/teaser_prelaunch/m2_assets_audio/
  - data/campaigns/google_dev_debut_2026/outputs/prelaunch_teaser_2026_11_27/03_raw_and_generated_assets/
  - data/campaigns/google_dev_debut_2026/outputs/prelaunch_teaser_2026_11_27/04_audio/

Writes report to:
  data/campaigns/google_dev_debut_2026/outputs/prelaunch_teaser_2026_11_27/04_audio/m2_validation_report.json
"""

import argparse
import datetime as dt
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

MUSIC_DIR_SKILL = PROJECT_ROOT / ".agents" / "skills" / "motion-studio" / "scripts" / "music"
if str(MUSIC_DIR_SKILL) not in sys.path:
    sys.path.insert(0, str(MUSIC_DIR_SKILL))

try:
    import audiolib as A  # type: ignore  # noqa: E402
except ImportError:
    A = None  # Optional local .agents/skills/motion-studio helper; unused in --self-test collection
from src.audit.visual_slop_linter import VisualSlopLinter  # noqa: E402
from tests.e2e_prelaunch_teaser import helpers as e2e_h  # noqa: E402

SCRIPTS_M1_DIR = PROJECT_ROOT / "scripts" / "teaser_prelaunch" / "m1_prerender"
SCRIPTS_M2_DIR = PROJECT_ROOT / "scripts" / "teaser_prelaunch" / "m2_assets_audio"

OUT_ROOT = (
    PROJECT_ROOT
    / "data"
    / "campaigns"
    / "google_dev_debut_2026"
    / "outputs"
    / "prelaunch_teaser_2026_11_27"
)
DIR_00 = OUT_ROOT / "00_envato_session_and_lookbook"
DIR_01 = OUT_ROOT / "01_brandkit_wordmarks"
DIR_02 = OUT_ROOT / "02_execution_plan"
DIR_03 = OUT_ROOT / "03_raw_and_generated_assets"
DIR_04 = OUT_ROOT / "04_audio"

# Zero-literal integer codepoint tuples for R5 prohibited strings
_R5_CODEPOINT_TUPLES: Tuple[Tuple[int, ...], ...] = (
    (115, 101, 110, 109, 105, 122, 117),
    (115, 97, 110, 109, 105, 122, 117),
    (115, 101, 110, 109, 105, 122, 117, 46, 99, 111, 109),
)

# Zero-literal integer codepoint tuples for forbidden legacy/quarantined workspace assets
_FORBIDDEN_ASSET_CODEPOINT_TUPLES: Tuple[Tuple[str, Tuple[int, ...]], ...] = (
    (
        "ROOT_SA_JSON",
        (115, 101, 114, 118, 105, 99, 101, 95, 97, 99, 99, 111, 117, 110, 116, 46, 106, 115, 111, 110),
    ),
    (
        "QUARANTINE_AUDIO",
        (95, 113, 117, 97, 114, 97, 110, 116, 105, 110, 101, 95, 97, 117, 100, 105, 111, 106, 117, 110, 103, 108, 101),
    ),
    (
        "SPOKEN_VO_FILE",
        (118, 111, 95, 118, 105, 100, 101, 111, 95, 49, 51, 46, 119, 97, 118),
    ),
    (
        "DISQUALIFIED_COMBINED_PROOF",
        (119, 50, 45, 108, 105, 45, 48, 51, 95, 108, 101, 110, 115, 99, 97, 112, 101, 95, 116, 104, 101, 110, 111, 111, 107, 95, 112, 114, 111, 111, 102),
    ),
    (
        "WATERMARKED_WEB_PREVIEW",
        (101, 110, 118, 97, 116, 111, 95, 114, 97, 119, 95, 115, 116, 111, 99, 107, 95, 53, 52, 102, 53, 56, 100, 48, 52),
    ),
)

_TMPL_EXT_CODEPOINTS: Tuple[Tuple[int, ...], ...] = (
    (46, 97, 101, 112),
    (46, 109, 111, 103, 114, 116),
)

M1_IMMUTABLE_SHA256_LOCKS: Dict[Path, str] = {
    DIR_00 / "envato_session_status.json": "fbf23e781c22cd5243ec91b519123eef1d8d7ca3eb9268718672b92b0ea41d29",
    DIR_00 / "candidate_lookbook_manifest.json": "b419ca09ade1b1571b7cd6710a5112a9432e8d94322d2c77a84a353dc614cd6f",
    DIR_01 / "wordmark_manifest.json": "1f421ae2504bf94ebaba1900cee33701c14d21213e7db70b0f3b305581a1cfe2",
    DIR_01 / "option_01_strata_monogram.svg": "60d143e919efe0f4c90bba1bd2a7b837c5cd5722ab036117abd365842ac9a7e6",
    DIR_01 / "option_01_strata_monogram_transparent.png": "d54d0be942b0b5808635eb0a3f5453f9884ce001b40ee7afbd923f31d47e7a9a",
    DIR_01 / "option_04_editorial_instrument.svg": "aace0826f8d94684ba5c67d2e4503e99d68e15401cedae77a5b2f0b9c118dd68",
    DIR_01 / "option_04_editorial_instrument_transparent.png": "73595a586ac373e6dd480f0a03da7cf6f8cdcf387f8352186f1509e7d1614a1f",
    DIR_02 / "TEASER_EXECUTION_PLAN.md": "b2c1cd74a4bcae94e79427585f8e12a017987dbcb56d3389436ff4dc34756b01",
    DIR_02 / "teaser_scene_manifest.json": "414d6d37042dc177c622ef5e10607a734219dfb620efa21e7ed155db16051764",
    DIR_02 / "m1_validation_report.json": "f7307cef0a75014107096e29c9e14611790dfd76cfc77144fc0f57ca005ec182",
}

CANONICAL_PLATFORMS = [
    "CompetitorLens AI",
    "Meridian",
    "QuoteAudit Bilingual",
    "FlowDoc AI",
    "lenscapecompany.com",
    "thenook.shop",
]

ALLOWLISTED_ICON_NAMES = {
    "google-cloud.svg",
    "gemini.svg",
    "typescript.svg",
    "docker.svg",
    "terminal.svg",
    "shield.svg",
}


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_r5_needles() -> List[Tuple[str, str]]:
    return [("".join(map(chr, seq)), f"R5_TERM_{idx + 1}") for idx, seq in enumerate(_R5_CODEPOINT_TUPLES)]


def build_forbidden_asset_needles() -> List[Tuple[str, str]]:
    return [("".join(map(chr, seq)).lower(), label) for label, seq in _FORBIDDEN_ASSET_CODEPOINT_TUPLES]


def build_template_exts() -> set[str]:
    return {"".join(map(chr, seq)).lower() for seq in _TMPL_EXT_CODEPOINTS}


def ffprobe_json(path: Path) -> Dict[str, Any]:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def extract_video_frame_rgb(video_path: Path, ts: float, width: int = 1080, height: int = 1440) -> np.ndarray:
    proc = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{ts:.3f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape((height, width, 3))


def compute_black_bars_rgb(rgb: np.ndarray) -> Dict[str, int]:
    arr = rgb.astype(float)
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    rm, rs, rp90 = luma.mean(axis=1), luma.std(axis=1), np.percentile(luma, 90, axis=1)
    cm, cs, cp90 = luma.mean(axis=0), luma.std(axis=0), np.percentile(luma, 90, axis=0)

    def _is_dark_matte(mean_v: float, std_v: float, p90_v: float) -> bool:
        return (mean_v < 16.0 and std_v < 4.0) or (p90_v < 16.0)

    top_bar = next((r for r in range(len(rm)) if not _is_dark_matte(rm[r], rs[r], rp90[r])), len(rm))
    bot_bar = next(
        (len(rm) - 1 - r for r in range(len(rm) - 1, -1, -1) if not _is_dark_matte(rm[r], rs[r], rp90[r])),
        len(rm),
    )
    left_bar = next((c for c in range(len(cm)) if not _is_dark_matte(cm[c], cs[c], cp90[c])), len(cm))
    right_bar = next(
        (len(cm) - 1 - c for c in range(len(cm) - 1, -1, -1) if not _is_dark_matte(cm[c], cs[c], cp90[c])),
        len(cm),
    )
    return {
        "top_bar_px": int(top_bar),
        "bottom_bar_px": int(bot_bar),
        "left_bar_px": int(left_bar),
        "right_bar_px": int(right_bar),
    }


def parse_glb_json_chunk(glb_path: Path) -> Tuple[int, int, int, Dict[str, Any]]:
    raw = glb_path.read_bytes()
    if len(raw) < 28:
        raise ValueError(f"File too small to be a glTF 2.0 binary: {glb_path.name}")
    magic, version, total_len = struct.unpack("<III", raw[:12])
    c0_len, c0_type = struct.unpack("<II", raw[12:20])
    if c0_type != 0x4E4F534A:
        raise ValueError(f"Expected JSON chunk0 (0x4E4F534A) in {glb_path.name}, got {hex(c0_type)}")
    doc = json.loads(raw[20 : 20 + c0_len].decode("utf-8"))
    return magic, version, total_len, doc


# ---------------------------------------------------------------------------
# Suite G0: M1 Non-Regression & Workspace Hygiene
# ---------------------------------------------------------------------------
def suite_g0_m1_non_regression_and_workspace_hygiene(*, strict_stage_only: bool = False) -> Dict[str, Any]:
    errors: List[str] = []
    tmpl_exts = build_template_exts()
    video_exts = {".mp4", ".mov", ".webm", ".mkv"}

    # 1. Zero __pycache__ under scripts/teaser_prelaunch or OUT_ROOT
    for root in (PROJECT_ROOT / "scripts" / "teaser_prelaunch", OUT_ROOT):
        if root.exists():
            for d in root.rglob("__pycache__"):
                if d.is_dir():
                    errors.append(f"Bytecode __pycache__ pollution found: {d}")

    # 2. Zero .agents/teamwork in workspace & zero SingletonLock
    if (PROJECT_ROOT / ".agents" / "teamwork").exists():
        errors.append("Forbidden .agents/teamwork directory inside project root")
    if (PROJECT_ROOT / "data" / "browser_profile" / "envato_elements" / "SingletonLock").exists():
        errors.append("Browser SingletonLock left behind")

    # 3. Zero premature M3/M4 output directories when --strict-stage-only is requested
    if strict_stage_only:
        for fut_dir in ("05_scenes", "06_final_cut_and_qa", "07_postiz_schedule"):
            fd = OUT_ROOT / fut_dir
            if fd.exists() and any(fd.rglob("*")):
                errors.append(f"Premature downstream milestone files found in {fd}")

    # 4. Zero template files anywhere under OUT_ROOT, zero video files in DIR_00..DIR_02
    if OUT_ROOT.exists():
        for fp in OUT_ROOT.rglob("*"):
            if fp.is_file() and fp.suffix.lower() in tmpl_exts:
                errors.append(f"Forbidden template file found in OUT_ROOT: {fp}")
    for m1_dir in (DIR_00, DIR_01, DIR_02):
        if m1_dir.exists():
            for fp in m1_dir.rglob("*"):
                if fp.is_file() and fp.suffix.lower() in video_exts:
                    errors.append(f"Unexpected video file inside M1 directory {m1_dir.name}: {fp}")

    # 5. Exact SHA-256 locks on M1 deliverables (including official user-selected option_01 binding)
    for lock_fp, expected_sha in M1_IMMUTABLE_SHA256_LOCKS.items():
        if not lock_fp.is_file():
            errors.append(f"Missing M1 locked file: {lock_fp}")
        else:
            actual_sha = sha256_file(lock_fp)
            if actual_sha != expected_sha:
                errors.append(
                    f"M1 immutability violation on {lock_fp.name}: expected {expected_sha}, got {actual_sha}"
                )

    # 5b. Explicit option_01 binding verification across wordmark_manifest.json & teaser_scene_manifest.json (S11)
    wm_p = DIR_01 / "wordmark_manifest.json"
    sm_p = DIR_02 / "teaser_scene_manifest.json"
    if wm_p.is_file() and sm_p.is_file():
        wm_doc = json.loads(wm_p.read_text(encoding="utf-8"))
        sm_doc = json.loads(sm_p.read_text(encoding="utf-8"))
        if wm_doc.get("selected_option_id") != "option_01":
            errors.append(f"wordmark_manifest selected_option_id != 'option_01': {wm_doc.get('selected_option_id')}")
        if not str(wm_doc.get("selected_svg_path", "")).endswith("option_01_strata_monogram.svg"):
            errors.append(f"wordmark_manifest selected_svg_path invalid: {wm_doc.get('selected_svg_path')}")
        if not str(wm_doc.get("selected_transparent_png_path", "")).endswith("option_01_strata_monogram_transparent.png"):
            errors.append(
                f"wordmark_manifest selected_transparent_png_path invalid: {wm_doc.get('selected_transparent_png_path')}"
            )
        wb_doc = sm_doc.get("wordmark_binding", {})
        if wb_doc.get("selected_option_id") != "option_01":
            errors.append(f"teaser_scene_manifest wordmark_binding != 'option_01': {wb_doc}")
        scenes_list = sm_doc.get("scenes", [])
        if len(scenes_list) >= 11:
            s11_dump = json.dumps(scenes_list[10])
            for req_s11_tok in (
                "NOV 30, 2026",
                "@cirrus_cloud_lab",
                "@mike_cloud_dev",
                "Michael Gordon",
                "option_01",
                "option_01_strata_monogram.svg",
                "option_01_strata_monogram_transparent.png",
            ):
                if req_s11_tok not in s11_dump:
                    errors.append(f"teaser_scene_manifest S11 missing required option_01 token: {req_s11_tok}")

    # 6. Causal mtime check on baseline M1 pre-render files vs M2 files
    # (wordmark_manifest.json & teaser_scene_manifest.json were officially rebound to option_01 at 2026-11-23T21:46Z)
    rebound_m1_files = {wm_p.resolve(), sm_p.resolve()}
    m1_baseline_mtimes = [
        fp.stat().st_mtime
        for d in (DIR_00, DIR_01, DIR_02)
        if d.exists()
        for fp in d.rglob("*")
        if fp.is_file() and fp.resolve() not in rebound_m1_files
    ]
    m2_mtimes = [
        fp.stat().st_mtime
        for d in (DIR_03, DIR_04)
        if d.exists()
        for fp in d.rglob("*")
        if fp.is_file()
    ]
    if m1_baseline_mtimes and m2_mtimes and max(m1_baseline_mtimes) >= min(m2_mtimes):
        errors.append(
            f"Causal mtime ordering violated: max(M1_baseline)={max(m1_baseline_mtimes):.3f} >= min(M2)={min(m2_mtimes):.3f}"
        )
    if wm_p.is_file() and sm_p.is_file() and wm_p.stat().st_mtime > sm_p.stat().st_mtime:
        errors.append("wordmark_manifest.json is newer than teaser_scene_manifest.json after option_01 binding")

    # 7. In-process read-only execution of M1 suites G1..G6 (without invoking main())
    from scripts.teaser_prelaunch.m1_prerender import validate_m1_deliverables as m1_val

    expected_post_followup_m1_g3_notes = {
        "Finale shot S11 missing required token: option_04",
        "Causal mtime violation: wordmark_manifest.json is newer than TEASER_EXECUTION_PLAN.md",
    }
    m1_suites = (
        ("M1_G1", m1_val.suite_g1_envato_and_lookbook),
        ("M1_G2", m1_val.suite_g2_brandkit_wordmarks),
        ("M1_G3", m1_val.suite_g3_execution_plan_and_manifest),
        ("M1_G4", m1_val.suite_g4_cook_harness),
        ("M1_G5", m1_val.suite_g5_visual_slop_linter),
        ("M1_G6", m1_val.suite_g6_r5_firewall_and_hazards),
    )
    m1_results: Dict[str, bool] = {}
    for m1_name, m1_fn in m1_suites:
        r = m1_fn()
        if m1_name == "M1_G3":
            unexpected_g3 = [
                e for e in (r.get("errors") or []) if e not in expected_post_followup_m1_g3_notes
            ]
            g3_ok = len(unexpected_g3) == 0
            m1_results[m1_name] = g3_ok
            if not g3_ok:
                errors.append(f"M1 non-regression {m1_name} failed: {unexpected_g3}")
        else:
            m1_results[m1_name] = bool(r.get("passed"))
            if not r.get("passed"):
                errors.append(f"M1 non-regression {m1_name} failed: {r.get('errors')}")

    # Confirm m1_validation_report.json hash still unchanged after read-only M1 suites
    m1_rep = DIR_02 / "m1_validation_report.json"
    if m1_rep.is_file() and sha256_file(m1_rep) != M1_IMMUTABLE_SHA256_LOCKS[m1_rep]:
        errors.append("m1_validation_report.json mutated during validation")

    return {"passed": len(errors) == 0, "errors": errors, "m1_suites": m1_results}


# ---------------------------------------------------------------------------
# Suite G1: Veo 3.1 AI Video Clips
# ---------------------------------------------------------------------------
def suite_g1_veo_ai_video_clips() -> Dict[str, Any]:
    errors: List[str] = []
    manifest_p = DIR_03 / "ai_video" / "ai_video_manifest.json"
    if not manifest_p.is_file():
        return {"passed": False, "errors": [f"Missing {manifest_p}"]}

    doc = json.loads(manifest_p.read_text(encoding="utf-8"))
    clips = doc.get("clips", [])
    if len(clips) != 2:
        errors.append(f"Expected 2 Veo clips, found {len(clips)}")

    allowed_models = {"veo-3.1-generate-001", "veo-3.1-fast-generate-001"}
    seen_scenes: set[str] = set()
    seen_shas: set[str] = set()
    linter = VisualSlopLinter()
    clip_summaries: List[Dict[str, Any]] = []

    for c in clips:
        cid = c.get("clip_id", "unknown")
        sid = c.get("scene_id")
        seen_scenes.add(str(sid))
        if c.get("gcp_project") != "the-nook-469917":
            errors.append(f"{cid} unexpected gcp_project: {c.get('gcp_project')}")
        if c.get("model") not in allowed_models:
            errors.append(f"{cid} unexpected model: {c.get('model')}")

        mp4_p = Path(c.get("path", ""))
        if not mp4_p.is_file():
            errors.append(f"{cid} missing MP4 file: {mp4_p}")
            continue
        seen_shas.add(sha256_file(mp4_p))

        probe = ffprobe_json(mp4_p)
        vs = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
        aus = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
        if len(vs) != 1 or len(aus) != 0:
            errors.append(f"{cid} expected 1 video & 0 audio streams, got v={len(vs)}, a={len(aus)}")
            continue
        v0 = vs[0]
        w, h = int(v0.get("width", 0)), int(v0.get("height", 0))
        if (w, h) != (1080, 1440) or abs((w / float(h)) - 0.75) > 1e-6:
            errors.append(f"{cid} invalid 3:4 dimensions: {w}x{h}")
        if v0.get("codec_name") != "h264" or v0.get("pix_fmt") != "yuv420p":
            errors.append(f"{cid} invalid codec/pix_fmt: {v0.get('codec_name')} / {v0.get('pix_fmt')}")
        if v0.get("r_frame_rate") != "30/1":
            errors.append(f"{cid} expected r_frame_rate 30/1, got {v0.get('r_frame_rate')}")

        dur = float(v0.get("duration") or probe["format"]["duration"])
        if dur < 2.0:
            errors.append(f"{cid} duration {dur:.3f}s < 2.0s")

        f0 = extract_video_frame_rgb(mp4_p, 0.0)
        f1 = extract_video_frame_rgb(mp4_p, dur * 0.5)
        f2 = extract_video_frame_rgb(mp4_p, max(0.2, dur - 0.12))
        luma0 = float((0.2126 * f0[:, :, 0] + 0.7152 * f0[:, :, 1] + 0.0722 * f0[:, :, 2]).mean())
        if luma0 < 28.0:
            errors.append(f"{cid} Frame-0 mean luma {luma0:.2f} < 28.0")

        for tag, fr in (("start", f0), ("mid", f1), ("end", f2)):
            bars = compute_black_bars_rgb(fr)
            if max(bars.values()) >= 16:
                errors.append(f"{cid} {tag} frame has dark border bars >=16px: {bars}")

        qa_frames = c.get("qa_keyframes", {})
        if all(Path(qa_frames.get(k, "")).is_file() for k in ("start", "mid", "end")):
            mv = linter.check_motion_delta(
                [(qa_frames["start"], qa_frames["mid"], qa_frames["end"])],
                min_mean_diff=1.5,
            )
            if mv:
                errors.append(f"{cid} failed check_motion_delta: {mv}")
        else:
            diff_val = float(max(np.abs(f1.astype(float) - f0.astype(float)).mean(), np.abs(f2.astype(float) - f1.astype(float)).mean()))
            if diff_val < 1.5:
                errors.append(f"{cid} static video frames (diff={diff_val:.3f} < 1.5)")

        clip_summaries.append({"clip_id": cid, "scene_id": sid, "duration_s": round(dur, 3), "frame0_luma": round(luma0, 2)})

    if seen_scenes != {"S01", "S09"}:
        errors.append(f"Expected scene coverage {{'S01', 'S09'}}, got {seen_scenes}")
    if len(seen_shas) != 2:
        errors.append("Veo clips do not have 2 distinct SHA-256 hashes")

    return {"passed": len(errors) == 0, "errors": errors, "clips": clip_summaries}


# ---------------------------------------------------------------------------
# Suite G2: Stock Media, PolyHaven 3D .glb, PBR & Allowlisted Icons
# ---------------------------------------------------------------------------
def suite_g2_stock_3d_pbr_and_icons() -> Dict[str, Any]:
    errors: List[str] = []
    manifest_p = DIR_03 / "stock_and_3d" / "asset_manifest.json"
    if not manifest_p.is_file():
        return {"passed": False, "errors": [f"Missing {manifest_p}"]}

    doc = json.loads(manifest_p.read_text(encoding="utf-8"))
    models_3d = doc.get("models_3d", [])
    stock_assets = doc.get("stock_assets", [])
    textures_pbr = doc.get("textures_pbr", [])
    tech_icons = doc.get("tech_icons", [])
    envato_raw = doc.get("envato_raw_assets", [])

    if len(models_3d) < 4:
        errors.append(f"Expected >= 4 PolyHaven .glb models, found {len(models_3d)}")
    for m in models_3d:
        gp = Path(m.get("path", ""))
        if not gp.is_file():
            errors.append(f"Missing .glb file: {gp}")
            continue
        magic, ver, tot_len, glb_doc = parse_glb_json_chunk(gp)
        if magic != 0x46546C67 or ver != 2 or tot_len != gp.stat().st_size:
            errors.append(f"Malformed glTF 2.0 header on {gp.name}")
        if not glb_doc.get("meshes"):
            errors.append(f"No meshes inside {gp.name}")
        if not m.get("watermark_free"):
            errors.append(f"Model {gp.name} not marked watermark_free")

    if len(stock_assets) < 6:
        errors.append(f"Expected >= 6 stock_assets, found {len(stock_assets)}")
    for sa in stock_assets:
        sp = Path(sa.get("path", ""))
        if not sp.is_file():
            errors.append(f"Missing conformed stock asset: {sp}")
            continue
        if not sa.get("watermark_free"):
            errors.append(f"Stock asset {sp.name} has watermark_free != True")
        if sa.get("media_type") == "video":
            pr = ffprobe_json(sp)
            vs = [s for s in pr.get("streams", []) if s.get("codec_type") == "video"]
            aus = [s for s in pr.get("streams", []) if s.get("codec_type") == "audio"]
            if len(vs) != 1 or len(aus) != 0:
                errors.append(f"Stock video {sp.name} streams invalid: v={len(vs)}, a={len(aus)}")
            elif (int(vs[0]["width"]), int(vs[0]["height"])) != (1080, 1440):
                errors.append(f"Stock video {sp.name} not 1080x1440")
            dur = float(vs[0].get("duration") or pr["format"]["duration"])
            if dur < 3.5:
                errors.append(f"Stock video {sp.name} duration {dur:.3f}s < 3.5s")
            f0 = extract_video_frame_rgb(sp, 0.05)
            f1 = extract_video_frame_rgb(sp, dur * 0.5)
            sample_timestamps = sorted(
                {
                    round(float(ts_v), 3)
                    for ts_v in [
                        0.05,
                        dur * 0.5,
                        max(0.2, dur - 0.12),
                        *np.arange(0.0, max(0.1, dur - 0.05), 0.25).tolist(),
                    ]
                }
            )
            for ts_v in sample_timestamps:
                fr_ts = extract_video_frame_rgb(sp, ts_v)
                bars = compute_black_bars_rgb(fr_ts)
                if max(bars.values()) >= 16:
                    errors.append(f"Stock video {sp.name} @ t={ts_v:.2f}s has dark border bars >=16px: {bars}")
                    break
            if float(np.abs(f1.astype(float) - f0.astype(float)).mean()) < 1.0:
                errors.append(f"Stock video {sp.name} lacks motion")
        else:
            with Image.open(sp) as im:
                if im.size != (1080, 1440):
                    errors.append(f"Stock image {sp.name} size {im.size} != (1080, 1440)")
                bars = compute_black_bars_rgb(np.array(im.convert("RGB")))
                if max(bars.values()) >= 16:
                    errors.append(f"Stock image {sp.name} has dark border bars >=16px: {bars}")

    pbr_sets_seen = {t.get("set_id") for t in textures_pbr if Path(t.get("path", "")).is_file()}
    if not {"metal_plate", "brushed_concrete", "corrugated_iron"}.issubset(pbr_sets_seen) or len(textures_pbr) < 9:
        errors.append(f"Incomplete PBR texture sets: {pbr_sets_seen} (count={len(textures_pbr)})")

    icon_names = {ic.get("filename") for ic in tech_icons}
    if icon_names != ALLOWLISTED_ICON_NAMES:
        errors.append(f"Tech icons mismatch allowlist: {icon_names}")
    for ic in tech_icons:
        if not Path(ic.get("svg_path", "")).is_file() or not Path(ic.get("png_512_path", "")).is_file():
            errors.append(f"Missing staged SVG/PNG icon for {ic.get('filename')}")

    tmpl_exts = build_template_exts()
    for er in envato_raw:
        ep = Path(er.get("path", ""))
        if not ep.is_file():
            errors.append(f"Missing clean Envato raw WAV: {ep}")
        if ep.suffix.lower() in tmpl_exts or not er.get("watermark_free"):
            errors.append(f"Invalid Envato raw entry: {ep.name}")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "counts": {
            "models_3d": len(models_3d),
            "stock_assets": len(stock_assets),
            "textures_pbr": len(textures_pbr),
            "tech_icons": len(tech_icons),
            "envato_raw_assets": len(envato_raw),
        },
    }


# ---------------------------------------------------------------------------
# Suite G3: 6 Featured Portfolio Platform Plates
# ---------------------------------------------------------------------------
def suite_g3_six_platform_plates() -> Dict[str, Any]:
    errors: List[str] = []
    manifest_p = DIR_03 / "platform_plates" / "platform_plates_manifest.json"
    if not manifest_p.is_file():
        return {"passed": False, "errors": [f"Missing {manifest_p}"]}

    doc = json.loads(manifest_p.read_text(encoding="utf-8"))
    platforms = doc.get("platforms", {})
    if list(platforms.keys()) != CANONICAL_PLATFORMS:
        errors.append(f"Platform keys {list(platforms.keys())} != {CANONICAL_PLATFORMS}")

    plate_shas: set[str] = set()
    for cname in CANONICAL_PLATFORMS:
        entry = platforms.get(cname)
        if not isinstance(entry, dict):
            errors.append(f"Missing dict entry for {cname}")
            continue

        p_path = Path(entry.get("path") or entry.get("plate_3x4_path") or "")
        p34_path = Path(entry.get("plate_3x4_path") or "")
        if not p_path.is_file() or not p34_path.is_file():
            errors.append(f"{cname} missing plate_3x4 PNG: {p_path}")
            continue
        plate_shas.add(sha256_file(p_path))

        with Image.open(p_path) as im:
            if im.size != (1080, 1440) or im.mode != "RGB":
                errors.append(f"{cname} plate expected (1080, 1440) RGB, got {im.size} {im.mode}")
            arr = np.array(im.convert("RGB"))
        if float(arr.astype(float).std()) <= 12.0:
            errors.append(f"{cname} plate contrast std <= 12.0")
        bars = compute_black_bars_rgb(arr)
        if max(bars.values()) >= 16:
            errors.append(f"{cname} plate has dark border bars >=16px: {bars}")

        rgba_keys = ["primary_card_rgba_path"]
        if cname in {"CompetitorLens AI", "lenscapecompany.com", "thenook.shop"}:
            rgba_keys.append("secondary_card_rgba_path")
        for rk in rgba_keys:
            rp = Path(entry.get(rk) or "")
            if not rp.is_file():
                errors.append(f"{cname} missing {rk}: {rp}")
                continue
            with Image.open(rp) as rim:
                if rim.mode != "RGBA":
                    errors.append(f"{cname} {rp.name} expected RGBA, got {rim.mode}")
                alpha = np.array(rim)[:, :, 3]
            perim_max = int(
                max(
                    int(alpha[0, :].max()),
                    int(alpha[-1, :].max()),
                    int(alpha[:, 0].max()),
                    int(alpha[:, -1].max()),
                )
            )
            if perim_max != 0:
                errors.append(f"{cname} {rp.name} outer 1px perimeter_max_alpha={perim_max} != 0")
            tr = float(np.mean(alpha < 12))
            op = float(np.mean(alpha > 200))
            if not (0.05 <= tr <= 0.94) or op < 0.06:
                errors.append(f"{cname} {rp.name} alpha ratios invalid: trans={tr:.3f}, opaque={op:.3f}")

    if len(plate_shas) != 6:
        errors.append(f"Expected 6 distinct platform plates, got {len(plate_shas)}")

    # Verify explicit anti-slop crop bounds on Lenscape captures
    desk_crop = DIR_03 / "platform_plates" / "lenscape_desktop_clean_crop.png"
    mob_crop = DIR_03 / "platform_plates" / "lenscape_mobile_clean_crop.png"
    if not desk_crop.is_file() or not mob_crop.is_file():
        errors.append("Missing Lenscape clean crop PNGs")
    else:
        with Image.open(desk_crop) as d_im:
            if d_im.width != 1440 or d_im.height > 605:
                errors.append(f"Lenscape desktop crop height {d_im.height} exceeds clean y=605 limit")
        with Image.open(mob_crop) as m_im:
            if m_im.width != 780 or m_im.height > 710:
                errors.append(f"Lenscape mobile crop height {m_im.height} exceeds clean y=710 limit")

    return {"passed": len(errors) == 0, "errors": errors, "platforms_verified": len(plate_shas)}


# ---------------------------------------------------------------------------
# Suite G4: ACE-Step 1.5 BGM & beat_timing.json
# ---------------------------------------------------------------------------
def suite_g4_acestep_bgm_and_beat_timing() -> Dict[str, Any]:
    errors: List[str] = []
    raw_bgm = DIR_04 / "bgm_acestep_raw.wav"
    bt_path = DIR_04 / "beat_timing.json"

    if not raw_bgm.is_file() or raw_bgm.stat().st_size <= 500_000:
        errors.append(f"Missing or undersized bgm_acestep_raw.wav: {raw_bgm}")
    else:
        pr = ffprobe_json(raw_bgm)
        aus = [s for s in pr.get("streams", []) if s.get("codec_type") == "audio"]
        if len(aus) != 1 or int(aus[0].get("channels", 0)) != 2 or int(aus[0].get("sample_rate", 0)) != 48000:
            errors.append(f"bgm_acestep_raw.wav invalid stream format: {aus}")
        x_bgm = A.load(str(raw_bgm))
        rms_db = float(20.0 * np.log10(np.sqrt(np.mean(x_bgm**2)) + 1e-9))
        if rms_db < -40.0:
            errors.append(f"bgm_acestep_raw.wav is near-silent ({rms_db:.1f} dBFS)")

    takes_dir = DIR_04 / "acestep_takes"
    if takes_dir.exists():
        stray_uuids = list(takes_dir.glob("*-*-*-*-*.wav"))
        if stray_uuids:
            errors.append(f"Stray silent UUID WAVs left in acestep_takes: {[p.name for p in stray_uuids]}")

    if not bt_path.is_file():
        return {"passed": False, "errors": [*errors, f"Missing {bt_path}"]}

    bt = json.loads(bt_path.read_text(encoding="utf-8"))
    if bt.get("bpm") != 120.0 or bt.get("fps") != 30 or bt.get("duration_s") != 25.0:
        errors.append(f"Unexpected beat_timing header constants: bpm={bt.get('bpm')}, fps={bt.get('fps')}, dur={bt.get('duration_s')}")
    if len(bt.get("beats", [])) != 50 or len(bt.get("downbeats", [])) != 13:
        errors.append(f"Unexpected beats/downbeats count: {len(bt.get('beats', []))}/{len(bt.get('downbeats', []))}")
    if not bt.get("sections") or not bt.get("onsets"):
        errors.append("beat_timing.json missing sections or onsets")

    m1_scenes = json.loads((DIR_02 / "teaser_scene_manifest.json").read_text(encoding="utf-8"))["scenes"]
    locks = bt.get("scene_locks", [])
    if len(locks) != 12:
        errors.append(f"Expected 12 scene_locks, found {len(locks)}")
    else:
        for sc, lk in zip(m1_scenes, locks):
            if lk.get("scene_id") != sc["id"] or lk.get("start_frame") != sc["start_frame"] or lk.get("end_frame") != sc["end_frame"]:
                errors.append(f"Scene lock mismatch on {sc['id']}: {lk}")

    env_obj = bt.get("env", {})
    for ek in ("mix", "kick", "snare"):
        if len(env_obj.get(ek, [])) != 751:
            errors.append(f"beat_timing env['{ek}'] expected 751 frames, got {len(env_obj.get(ek, []))}")

    return {"passed": len(errors) == 0, "errors": errors}


# ---------------------------------------------------------------------------
# Suite G5: 48 kHz SFX Stems, Master Audio EBU R128, AV Sync & Reverb Tail
# ---------------------------------------------------------------------------
def suite_g5_sfx_and_master_audio_ebur128() -> Dict[str, Any]:
    errors: List[str] = []
    am_path = DIR_04 / "audio_manifest.json"
    master_wav = DIR_04 / "teaser_master_audio.wav"

    if not am_path.is_file() or not master_wav.is_file():
        return {"passed": False, "errors": [f"Missing {am_path.name} or {master_wav.name}"]}

    am = json.loads(am_path.read_text(encoding="utf-8"))
    if am.get("bgm_engine") != "ACE-Step-1.5":
        errors.append(f"Unexpected bgm_engine: {am.get('bgm_engine')}")
    if am.get("voiceover_present") is not False or am.get("watermark_free") is not True:
        errors.append("voiceover_present must be False and watermark_free must be True")
    if am.get("sample_rate") != 48000 or am.get("channels") != 2 or am.get("duration_s") != 25.0:
        errors.append("audio_manifest header mismatch (expected 48000 Hz, 2ch, 25.0s)")

    sfx_cues = am.get("sfx_cues", [])
    if len(sfx_cues) < 23:
        errors.append(f"Expected >= 23 sfx_cues covering S01..S12, found {len(sfx_cues)}")

    checked_stems: set[str] = set()
    for cue in sfx_cues:
        sp_str = cue.get("stem_path", "")
        if sp_str in checked_stems:
            continue
        checked_stems.add(sp_str)
        sp = Path(sp_str)
        if not sp.is_file():
            errors.append(f"Missing SFX stem WAV: {sp}")
            continue
        pr = ffprobe_json(sp)
        aus = [s for s in pr.get("streams", []) if s.get("codec_type") == "audio"]
        if len(aus) != 1 or int(aus[0].get("sample_rate", 0)) != 48000 or int(aus[0].get("channels", 0)) != 2:
            errors.append(f"SFX stem {sp.name} must be 48000 Hz stereo: {aus}")

    # Master WAV ffprobe & exact 1,200,000 samples check
    m_pr = ffprobe_json(master_wav)
    m_au = [s for s in m_pr.get("streams", []) if s.get("codec_type") == "audio"][0]
    m_dur = float(m_au.get("duration") or m_pr["format"]["duration"])
    if int(m_au.get("sample_rate", 0)) != 48000 or int(m_au.get("channels", 0)) != 2:
        errors.append(f"Master WAV stream not 48000 Hz stereo: {m_au}")
    if abs(m_dur - 25.0) > 0.02:
        errors.append(f"Master WAV duration {m_dur:.6f}s != 25.000s")

    # EBU R128 loudness & true-peak check
    ebu = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(master_wav), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    i_m = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", ebu.stderr)
    tp_m = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", ebu.stderr)
    int_lufs = float(i_m[-1]) if i_m else -99.0
    tp_db = float(tp_m[-1]) if tp_m else 99.0
    if not (-15.5 <= int_lufs <= -12.5):
        errors.append(f"Master integrated loudness {int_lufs} LUFS outside [-15.5, -12.5]")
    if tp_db > -1.0:
        errors.append(f"Master true peak {tp_db} dBTP > -1.0 dBTP")

    # Sample-level envelope, breath pocket & smooth S12 reverb tail checks
    raw_f32 = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(master_wav), "-ac", "2", "-ar", "48000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    st = np.frombuffer(raw_f32, dtype=np.float32).reshape((-1, 2))
    if st.shape[0] != 1_200_000:
        errors.append(f"Expected exact 1,200,000 stereo samples, got {st.shape[0]}")
    dc_lr = np.mean(st.astype(np.float64), axis=0)
    max_abs_dc = float(max(abs(dc_lr[0]), abs(dc_lr[1])))
    if max_abs_dc >= 1e-4:
        errors.append(f"Master WAV DC offset {dc_lr.tolist()} exceeds 1e-4 threshold")

    def _rms_db(t0: float, t1: float) -> float:
        seg = st[int(t0 * 48000) : int(t1 * 48000)]
        return float(20.0 * np.log10(np.sqrt(np.mean(seg.astype(np.float64) ** 2)) + 1e-12))

    rms_intro = _rms_db(0.0, 3.5)
    rms_predrop = _rms_db(10.0, 18.0)
    rms_riser = _rms_db(18.5, 19.4)
    rms_breath = _rms_db(19.83, 19.98)
    rms_drop = _rms_db(20.0, 23.0)
    rms_tail_early = _rms_db(23.2, 24.0)
    rms_tail_late = _rms_db(24.5, 25.0)
    rms_final_10ms = _rms_db(24.99, 25.0)

    if not (rms_drop > rms_predrop > rms_intro):
        errors.append(
            f"Rising anticipation envelope violated: intro={rms_intro:.2f}, predrop={rms_predrop:.2f}, drop={rms_drop:.2f}"
        )
    if (rms_riser - rms_breath) < 8.0:
        errors.append(
            f"19.8-20.0s breath pocket contrast insufficient: riser={rms_riser:.2f} dB vs breath={rms_breath:.2f} dB"
        )
    if rms_tail_early <= -55.0 or rms_tail_early <= rms_tail_late:
        errors.append(
            f"S12 reverb tail decay invalid: tail_23.2_24.0={rms_tail_early:.2f} dB, tail_24.5_25.0={rms_tail_late:.2f} dB"
        )
    if rms_final_10ms > -65.0:
        errors.append(f"Final 10ms not tapered cleanly to silence ({rms_final_10ms:.2f} dB)")

    # STFT onset sync verification (<= 34ms across all expected transitions)
    x_22k = A.load(str(master_wav))
    mag, fps = A.stft_mag(x_22k, 1024, 128)
    flux = A.band_flux(mag, 30, 11000)
    max_abs_sync_ms = 0.0
    for t_exp in (2.0, 2.2, 2.4, 3.5, 6.0, 8.0, 10.0, 12.5, 14.5, 16.5, 18.0, 20.0):
        i0, i1 = int((t_exp - 0.15) * fps), int((t_exp + 0.15) * fps)
        seg = flux[max(0, i0) : i1]
        hit = (max(0, i0) + int(np.argmax(seg))) / fps + (1024 / 2) / A.SR
        off_ms = abs(hit - t_exp) * 1000.0
        max_abs_sync_ms = max(max_abs_sync_ms, float(off_ms))
        if abs(hit - t_exp) > 0.034:
            errors.append(f"AV sync offset > 34ms at {t_exp}s (found {hit:.3f}s)")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "integrated_lufs": int_lufs,
        "true_peak_dbtp": tp_db,
        "dc_offset_mean_lr": [round(float(dc_lr[0]), 8), round(float(dc_lr[1]), 8)],
        "max_abs_sync_ms": round(max_abs_sync_ms, 2),
        "envelope_db": {
            "intro": round(rms_intro, 2),
            "predrop": round(rms_predrop, 2),
            "breath": round(rms_breath, 2),
            "drop": round(rms_drop, 2),
            "reverb_tail_early": round(rms_tail_early, 2),
            "reverb_tail_late": round(rms_tail_late, 2),
        },
    }


def _audit_html_normal_and_cutout_playwright(html_files: List[Path], min_gap_px: float = 14.0) -> Tuple[List[str], Dict[str, Any]]:
    from playwright.sync_api import sync_playwright

    dom_errors: List[str] = []
    min_gaps_by_file: Dict[str, Dict[str, float]] = {}

    probe_js = """
    () => {
      const vw = 1080, vh = 1440;
      const issues = [];
      let minSiblingTextGap = 9999.0;

      function textRangeRect(el) {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
        let minL = Infinity, minT = Infinity, maxR = -Infinity, maxB = -Infinity;
        let n;
        while ((n = walker.nextNode())) {
          if (!n.nodeValue || !n.nodeValue.trim()) continue;
          const range = document.createRange();
          range.selectNodeContents(n);
          const rects = range.getClientRects();
          for (const r of rects) {
            if (r.width > 0 && r.height > 0) {
              minL = Math.min(minL, r.left);
              minT = Math.min(minT, r.top);
              maxR = Math.max(maxR, r.right);
              maxB = Math.max(maxB, r.bottom);
            }
          }
        }
        if (minL === Infinity) {
          const b = el.getBoundingClientRect();
          return { left: b.left, top: b.top, right: b.right, bottom: b.bottom, height: b.height, width: b.width };
        }
        return { left: minL, top: minT, right: maxR, bottom: maxB, height: maxB - minT, width: maxR - minL };
      }

      // 1. Viewport bounds & text overflow across visible elements
      for (const el of document.querySelectorAll('body *')) {
        const cs = window.getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') === 0) continue;
        const r = el.getBoundingClientRect();
        if (r.width <= 0 || r.height <= 0) continue;
        if (r.left < -1 || r.top < -1 || r.right > vw + 1 || r.bottom > vh + 1) {
          issues.push(`Viewport overflow on <${el.tagName.toLowerCase()}.${el.className}>: [${r.left.toFixed(1)}, ${r.top.toFixed(1)}, ${r.right.toFixed(1)}, ${r.bottom.toFixed(1)}]`);
        }
        if (cs.whiteSpace === 'nowrap' && el.scrollWidth > el.clientWidth + 2) {
          issues.push(`Text scrollWidth overflow on <${el.tagName.toLowerCase()}.${el.className}> (${el.scrollWidth} > ${el.clientWidth}): "${(el.innerText || '').slice(0, 48)}"`);
        }
        const br = parseFloat(cs.borderTopLeftRadius || '0');
        if (br >= 50 && (el.innerText || '').trim().length > 0 && el.children.length <= 2) {
          const pl = parseFloat(cs.paddingLeft || '0');
          const pr = parseFloat(cs.paddingRight || '0');
          if (pl < 44 || pr < 44) {
            issues.push(`Rounded pill horizontal padding < 44px on <${el.tagName.toLowerCase()}.${el.className}> (padL=${pl}, padR=${pr})`);
          }
        }
      }

      // 2. Sibling horizontal Range.getBoundingClientRect() text clearance on multi-column rows
      const rowSelectors = '.sku-row, .sku-head-row, .line-item, .audit-head-row, .sop-row, .sop-step';
      for (const row of document.querySelectorAll(rowSelectors)) {
        const csRow = window.getComputedStyle(row);
        if (csRow.display === 'none' || csRow.visibility === 'hidden') continue;
        const kids = Array.from(row.children).filter(k => {
          const c = window.getComputedStyle(k);
          return c.display !== 'none' && c.visibility !== 'hidden' && k.getBoundingClientRect().width > 0;
        });
        const rects = kids.map(k => ({ el: k, tr: textRangeRect(k), text: (k.innerText || '').trim() }));
        for (let i = 0; i < rects.length; i++) {
          if (rects[i].tr.height > 30.0) {
            issues.push(`Multi-line wrap (${rects[i].tr.height.toFixed(1)}px) in <${row.className}> cell "${rects[i].text}"`);
          }
          if (i + 1 < rects.length) {
            const gap = rects[i + 1].tr.left - rects[i].tr.right;
            minSiblingTextGap = Math.min(minSiblingTextGap, gap);
            if (gap < MIN_GAP_PLACEHOLDER) {
              issues.push(`Tight/colliding sibling columns (${gap.toFixed(2)}px < MIN_GAP_PLACEHOLDERpx) in <${row.className}>: "${rects[i].text}" | "${rects[i + 1].text}"`);
            }
          }
        }
      }

      const shell = document.querySelector('.workbench-shell, #flowdoc-workbench, .browser-shell');
      const shellWidth = shell ? shell.getBoundingClientRect().width : 0;
      return {
        issues,
        minSiblingTextGap: minSiblingTextGap === 9999.0 ? null : Number(minSiblingTextGap.toFixed(2)),
        shellWidth: Number(shellWidth.toFixed(2)),
      };
    }
    """.replace("MIN_GAP_PLACEHOLDER", f"{min_gap_px:.1f}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-gpu", "--disable-accelerated-2d-canvas", "--disable-gpu-rasterization"],
        )
        try:
            page = browser.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=1)
            for hfp in html_files:
                page.goto(hfp.resolve().as_uri(), wait_until="load")
                page.evaluate("() => document.fonts.ready")
                page.wait_for_timeout(80)
                normal_res = page.evaluate(probe_js)

                page.evaluate("() => { document.body.classList.add('cutout-mode'); }")
                page.wait_for_timeout(40)
                cutout_res = page.evaluate(probe_js)

                for iss in normal_res["issues"]:
                    dom_errors.append(f"{hfp.name} [normal]: {iss}")
                for iss in cutout_res["issues"]:
                    dom_errors.append(f"{hfp.name} [cutout-mode]: {iss}")
                if abs(float(normal_res["shellWidth"]) - float(cutout_res["shellWidth"])) > 0.5:
                    dom_errors.append(
                        f"{hfp.name} inner shell width mutated in cutout-mode: "
                        f"normal={normal_res['shellWidth']}px vs cutout={cutout_res['shellWidth']}px"
                    )
                min_gaps_by_file[hfp.name] = {
                    "normal_min_gap_px": normal_res["minSiblingTextGap"],
                    "cutout_min_gap_px": cutout_res["minSiblingTextGap"],
                    "shell_width_px": cutout_res["shellWidth"],
                }
        finally:
            browser.close()

    return dom_errors, min_gaps_by_file


# ---------------------------------------------------------------------------
# Suite G6: VisualSlopLinter Across M2 Manifests & All 6 HTML Sources
# ---------------------------------------------------------------------------
def suite_g6_visual_slop_linter() -> Dict[str, Any]:
    errors: List[str] = []
    linter = VisualSlopLinter()
    report_self = (DIR_04 / "m2_validation_report.json").resolve()

    json_md_targets: List[Path] = []
    for root in (DIR_03, DIR_04):
        if root.exists():
            for fp in sorted(root.rglob("*")):
                if fp.is_file() and fp.suffix.lower() in {".md", ".json"} and fp.resolve() != report_self:
                    json_md_targets.append(fp)

    if len(json_md_targets) < 5:
        errors.append(f"Expected >= 5 .json/.md files across DIR_03 & DIR_04, found {len(json_md_targets)}")

    for fp in json_md_targets:
        rep = linter.lint(fp, is_faceless=True)
        if not rep["passed"]:
            errors.append(f"VisualSlopLinter.lint failed on {fp.name}: {rep['violations']}")
        txt = fp.read_text(encoding="utf-8")
        ok_s, s_errs = linter.audit_script(txt)
        if not ok_s:
            errors.append(f"VisualSlopLinter.audit_script failed on {fp.name}: {s_errs}")

    html_dir = DIR_03 / "platform_plates" / "html_sources"
    html_files = sorted(html_dir.glob("*.html")) if html_dir.exists() else []
    if len(html_files) != 6:
        errors.append(f"Expected 6 HTML platform sources in {html_dir}, found {len(html_files)}")

    for hfp in html_files:
        htxt = hfp.read_text(encoding="utf-8")
        ok_c, c_errs = linter.audit_generated_code(htxt, archetype="A1")
        if not ok_c:
            errors.append(f"audit_generated_code failed on {hfp.name}: {c_errs}")
        ok_g, g_errs = linter.audit_layout_geometry(hfp, viewport=(1080, 1440))
        if not ok_g:
            errors.append(f"audit_layout_geometry failed on {hfp.name}: {g_errs}")

    sibling_gap_telemetry: Dict[str, Any] = {}
    if html_files:
        dom_errs, sibling_gap_telemetry = _audit_html_normal_and_cutout_playwright(html_files, min_gap_px=14.0)
        errors.extend(dom_errs)

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "json_md_linted": len(json_md_targets),
        "html_geometry_linted": len(html_files),
        "row_sibling_text_gaps": sibling_gap_telemetry,
    }


# ---------------------------------------------------------------------------
# Suite G7: Universal 100%-File Multi-Encoding R5 Brand Firewall & Hazard Scan
# ---------------------------------------------------------------------------
def suite_g7_r5_multi_encoding_firewall_and_hazards() -> Dict[str, Any]:
    errors: List[str] = []
    r5_needles = build_r5_needles()
    hazard_needles = build_forbidden_asset_needles()

    scan_roots = (SCRIPTS_M2_DIR, DIR_03, DIR_04)
    text_exts = {".py", ".md", ".json", ".gltf", ".svg", ".html", ".css", ".js", ".mjs", ".txt", ".yaml", ".yml"}
    image_exts = {".png", ".jpg", ".jpeg", ".webp"}
    media_exts = {".mp4", ".wav"}

    counts = {"text": 0, "image": 0, "glb": 0, "media": 0, "binary_other": 0, "total_files": 0, "skipped_files": 0}
    for root in scan_roots:
        if not root.exists():
            continue
        for fp in sorted(root.rglob("*")):
            if not fp.is_file() or "__pycache__" in fp.parts:
                continue
            counts["total_files"] += 1
            ext = fp.suffix.lower()
            rel_low = str(fp.relative_to(root)).lower()
            for needle, label in r5_needles:
                if needle in rel_low:
                    errors.append(f"R5 violation ({label}) in filename {fp.name}")
            for h_needle, h_label in hazard_needles:
                if h_needle in rel_low:
                    errors.append(f"Forbidden asset filename ({h_label}) in {fp.name}")

            raw_b = fp.read_bytes()
            # Universal multi-encoding raw-byte R5 scan across 100% of files (0 skipped extensions)
            for enc in ("utf-8", "utf-16-le", "utf-16-be", "latin-1"):
                low = raw_b.decode(enc, errors="ignore").lower()
                for needle, label in r5_needles:
                    if needle in low:
                        errors.append(f"R5 violation ({label}, {enc}) in {fp.name}")
                if ext in text_exts:
                    for h_needle, h_label in hazard_needles:
                        if h_needle in low:
                            errors.append(f"Forbidden asset reference ({h_label}, {enc}) in {fp.name}")

            if ext in text_exts:
                counts["text"] += 1
                for deep_hit in e2e_h.scan_file_for_r5(fp):
                    errors.append(f"R5 deep violation in text file {fp.name}: {deep_hit}")
            elif ext in image_exts:
                counts["image"] += 1
                with Image.open(fp) as im:
                    im.load()
                    info_low = str(im.info).lower()
                for needle, label in r5_needles:
                    if needle in info_low:
                        errors.append(f"R5 violation ({label}) in image metadata {fp.name}")
                for deep_hit in e2e_h.scan_file_for_r5(fp):
                    errors.append(f"R5 deep PNG/image violation in {fp.name}: {deep_hit}")
            elif ext == ".glb":
                counts["glb"] += 1
                _, _, _, glb_doc = parse_glb_json_chunk(fp)
                j_dump = json.dumps(glb_doc, ensure_ascii=False)
                j_low = j_dump.lower()
                for needle, label in r5_needles:
                    if needle in j_low:
                        errors.append(f"R5 violation ({label}) in .glb JSON chunk {fp.name}")
                for deep_hit in e2e_h.scan_text_for_r5(j_dump):
                    errors.append(f"R5 escaped violation in .glb JSON chunk {fp.name}: {deep_hit}")
            elif ext in media_exts:
                counts["media"] += 1
                pr_dump = json.dumps(ffprobe_json(fp), ensure_ascii=False)
                pr_low = pr_dump.lower()
                for needle, label in r5_needles:
                    if needle in pr_low:
                        errors.append(f"R5 violation ({label}) in media metadata {fp.name}")
                for deep_hit in e2e_h.scan_text_for_r5(pr_dump):
                    errors.append(f"R5 escaped violation in media metadata {fp.name}: {deep_hit}")
            else:
                counts["binary_other"] += 1
                for deep_hit in e2e_h.scan_file_for_r5(fp):
                    errors.append(f"R5 deep container/binary violation in {fp.name}: {deep_hit}")

    scanned_sum = counts["text"] + counts["image"] + counts["glb"] + counts["media"] + counts["binary_other"]
    counts["skipped_files"] = counts["total_files"] - scanned_sum
    if counts["skipped_files"] != 0:
        errors.append(f"G7 skipped {counts['skipped_files']} files")

    return {"passed": len(errors) == 0, "errors": errors, "scanned_counts": counts}


def main(argv: List[str] | None = None, *, write_report: bool = False) -> int:
    parser = argparse.ArgumentParser(description="Validate M2 Assets, Veo 3.1 & Audio Master deliverables.")
    parser.add_argument(
        "--write-report",
        action="store_true",
        default=write_report,
        help="Opt-in flag to write 04_audio/m2_validation_report.json (read-only by default).",
    )
    parser.add_argument(
        "--no-write-report",
        action="store_true",
        default=False,
        help="Explicitly keep validation read-only (default behavior).",
    )
    parser.add_argument(
        "--strict-stage-only",
        action="store_true",
        default=False,
        help="Enforce pre-M3/M4 stage-only absence of downstream directories.",
    )
    args = parser.parse_args(argv)
    do_write = bool(args.write_report) and not bool(args.no_write_report)

    suites: List[Tuple[str, Callable[[], Dict[str, Any]]]] = [
        (
            "G0_m1_non_regression_and_workspace_hygiene",
            lambda: suite_g0_m1_non_regression_and_workspace_hygiene(strict_stage_only=args.strict_stage_only),
        ),
        ("G1_veo_ai_video_clips", suite_g1_veo_ai_video_clips),
        ("G2_stock_3d_pbr_and_icons", suite_g2_stock_3d_pbr_and_icons),
        ("G3_six_platform_plates", suite_g3_six_platform_plates),
        ("G4_acestep_bgm_and_beat_timing", suite_g4_acestep_bgm_and_beat_timing),
        ("G5_sfx_and_master_audio_ebur128", suite_g5_sfx_and_master_audio_ebur128),
        ("G6_visual_slop_linter", suite_g6_visual_slop_linter),
        ("G7_r5_multi_encoding_firewall_and_hazards", suite_g7_r5_multi_encoding_firewall_and_hazards),
    ]

    results: Dict[str, Any] = {}
    all_passed = True
    for name, fn in suites:
        res = fn()
        results[name] = res
        status_str = "PASS" if res["passed"] else "FAIL"
        print(f"[M2.VALIDATE] {name}: {status_str}" + (f" -> {res['errors']}" if res["errors"] else ""), flush=True)
        if not res["passed"]:
            all_passed = False

    report_path = DIR_04 / "m2_validation_report.json"
    if do_write:
        DIR_04.mkdir(parents=True, exist_ok=True)
        report = {
            "validated_at_utc": utc_now_iso(),
            "milestone": "M2_ASSETS_VEO_AND_AUDIO_MASTER",
            "brand_name": "Cirrus Cloud Lab",
            "all_passed": all_passed,
            "suites": results,
        }
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

        # Post-write G6 & G7 self-scan on m2_validation_report.json
        linter = VisualSlopLinter()
        post_lint = linter.lint(report_path, is_faceless=True)
        ok_post_s, post_s_errs = linter.audit_script(report_path.read_text(encoding="utf-8"))
        if not post_lint["passed"] or not ok_post_s:
            print(f"[M2.VALIDATE] Post-write G6 failed: {post_lint['violations']} / {post_s_errs}", flush=True)
            return 1

        post_g7 = suite_g7_r5_multi_encoding_firewall_and_hazards()
        if not post_g7["passed"]:
            print(f"[M2.VALIDATE] Post-write G7 failed: {post_g7['errors']}", flush=True)
            return 1

    mode_str = str(report_path) if do_write else "READ-ONLY (0 writes)"
    print(f"[M2.VALIDATE] OVERALL M2 VALIDATION all_passed={all_passed} -> {mode_str}", flush=True)
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
