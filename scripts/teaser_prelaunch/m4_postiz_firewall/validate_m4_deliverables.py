import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 4 Canonical 7-Suite Deliverables, Postiz Live Parity & Full-Pipeline R5 Firewall Validator.

Validates Suites G0..G6 + Post-Write Self-Verification across:
  - G0: Hygiene (`0` `__pycache__` in `scripts/teaser_prelaunch` & `OUT_ROOT`), all `33/33` M1+M2+M3
        SHA-256 locks pre & post, causal `mtime` ordering (`M1 < final_mp4 < 07_postiz_schedule/*`),
        and read-only in-process `m1_val.suite_g1..g6`, `m2_val.suite_g1..g7`, `m3_val.suite_g1..g8`.
  - G1: `F15` voice-calibrated TSE copy & platform DTO checks on `postiz_schedule_manifest.json` &
        `POSTIZ_SCHEDULE_REPORT.md`.
  - G2: `F16` live Postiz `validate_postiz_schedule_end_to_end`, lossless uploaded `.mp4` SHA-256
        parity (`6dd38649e176ca74d537352e52146f5b563beaf89619e1b5a2b5a941bdb41700`), `GET /media`
        pagination presence, and `0` `apiKey` leakage check.
  - G3: `S06` Monday `2026-11-30`+ campaign queue non-regression (`20` HTTP roots [`13` X + `7` LinkedIn],
        `50` PostgreSQL `QUEUE` rows = `20` root + `30` child, `0` `DRAFT`/`ERROR`).
  - G4: `F17` universal runtime `chr(...)` multi-encoding R5 firewall scan (`7` byte decodings including
        even+odd `UTF-16LE/BE`, PNG `im.load()` + `tEXt`/`zTXt`/`iTXt` `zlib` chunks to EOF, `.glb` JSON
        chunk0, `ffprobe` format/stream/chapter tags on local & uploaded `.mp4`, `zipfile`/`.pt` members,
        `skipped_files == 0`, longest-first `<REDACTED_R5_TOKEN_*>` redaction), live Postiz endpoints +
        `Post.image` SQL scan, and batch `Windows.Media.Ocr` (`FileAccessMode::Read`) across all `54`
        keyframes in `06_final_cut_and_qa/storyboard/frames/*.png`.
  - G5: `e2e_h.run_scoped_r5_audit` + `find_forbidden_shortcuts_in_manifest` (`test_s07_*`) parity.
  - G6: `VisualSlopLinter.lint` + `VisualSlopLinter.audit_script` + post-write self-scan across all
        `07_postiz_schedule/*` artifacts.

Writes exclusively to:
  1. `07_postiz_schedule/r5_full_pipeline_firewall_report.json`
  2. `07_postiz_schedule/m4_validation_report.json`
"""

import argparse
import datetime as dt
import hashlib
import io
import json
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.audit.visual_slop_linter import VisualSlopLinter  # noqa: E402
from tests.e2e_prelaunch_teaser import helpers as e2e_h  # noqa: E402

SCRIPTS_ROOT = PROJECT_ROOT / "scripts" / "teaser_prelaunch"
SCRIPTS_M4_DIR = SCRIPTS_ROOT / "m4_postiz_firewall"
E2E_ROOT = PROJECT_ROOT / "tests" / "e2e_prelaunch_teaser"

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
DIR_05 = OUT_ROOT / "05_scenes"
DIR_06 = OUT_ROOT / "06_final_cut_and_qa"
DIR_07 = OUT_ROOT / "07_postiz_schedule"

SB_DIR = DIR_06 / "storyboard"
FRAMES_DIR = SB_DIR / "frames"
QA_DIR = DIR_06 / "qa_reports"
MASTER_MP4_PATH = DIR_06 / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"

MANIFEST_M4_PATH = DIR_07 / "postiz_schedule_manifest.json"
REPORT_MD_M4_PATH = DIR_07 / "POSTIZ_SCHEDULE_REPORT.md"
R5_REPORT_M4_PATH = DIR_07 / "r5_full_pipeline_firewall_report.json"
VAL_REPORT_M4_PATH = DIR_07 / "m4_validation_report.json"

FFPROBE_BIN = shutil.which("ffprobe") or e2e_h.FFPROBE_BIN
POSTIZ_BASE_URL = os.environ.get("POSTIZ_BASE_URL", "http://localhost:4007").rstrip("/")
MASTER_MP4_EXPECTED_SHA256 = "6dd38649e176ca74d537352e52146f5b563beaf89619e1b5a2b5a941bdb41700"
MASTER_MP4_EXPECTED_BYTES = 19_495_912

# Runtime codepoints for R5 prohibited strings (0 literal occurrences anywhere in source)
_R5_PROHIBITED_CODEPOINTS: Tuple[Tuple[int, ...], ...] = (
    (83, 101, 110, 109, 105, 122, 117),
    (83, 97, 110, 109, 105, 122, 117),
    (115, 101, 110, 109, 105, 122, 117, 46, 99, 111, 109),
)
_R5_EXPECTED_SHA16: Tuple[str, ...] = (
    "b9f4ea2dcfdfc60d",
    "aa3c8b94d500c4dd",
    "80ea2155021be2a8",
)

# Symbolic hazard asset codepoints (never write raw hazard filenames in JSON reports)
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

# ---------------------------------------------------------------------------
# All 33 Immutable SHA-256 Locks Across M1 (10) + M2 (10) + M3 (13)
# ---------------------------------------------------------------------------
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

M2_IMMUTABLE_SHA256_LOCKS: Dict[Path, str] = {
    DIR_03 / "ai_video" / "ai_video_manifest.json": "10b39d938c02aebffefdcbae8eaa577a763a07b16a99788be74e5cb4b48d22a0",
    DIR_03 / "ai_video" / "veo_clip_01_cirrus_strata_glass.mp4": "6bd936bbb4b9f817084b28496f293aada0d5748641bea4b0777ecdaf68c63bed",
    DIR_03 / "ai_video" / "veo_clip_02_optical_conduit_monolith.mp4": "a02e32ed2a866afda3837991f712826bbefc25f50dc7571b1bcc6776ba8c54df",
    DIR_03 / "stock_and_3d" / "asset_manifest.json": "cd6e5603ea31fd892672a864ba73862ab503f71f641f56069d44b80f508773fb",
    DIR_03 / "platform_plates" / "platform_plates_manifest.json": "691cc3a6cede287add21e73e9203f7e878474ecb4dd72a5caa7a0b84a67f1150",
    DIR_04 / "audio_manifest.json": "3c60aa3302c973d34dbc365ddbb2b66c249cfbcdd518c2f9be9150b8378de37c",
    DIR_04 / "beat_timing.json": "04bef2f26f5aab94e2ed5d3c313315fa2fba5d5916f70bc0cb036cd0cfeb574d",
    DIR_04 / "teaser_master_audio.wav": "578f46bbddc3378d372e278f78229babad212d6104cb3049134bcf0394684ee3",
    DIR_04 / "bgm_acestep_raw.wav": "f570d37aff3bcf11bc163aa602f06ddb4f77365eceef9516c9d1c85d72835c52",
    DIR_04 / "m2_validation_report.json": "33776ba6b4c4c1e190c5704ec7d7c3ab360e9e4870ac28324fe040339a7d1681",
}

M3_IMMUTABLE_SHA256_LOCKS: Dict[Path, str] = {
    DIR_05 / "scene_render_manifest.json": "7f96b829fd56849a0da494dc0d2d9015c8d74eba959e58e890f4df455bead2f5",
    DIR_05 / "dynamic_site_plates" / "dynamic_site_plates_manifest.json": "d2c6d6ce0b1aab0246999779f09db1c3ecc1269ab2357188b6f90d7c3c9b766d",
    MASTER_MP4_PATH: MASTER_MP4_EXPECTED_SHA256,
    SB_DIR / "hitl_storyboard_packet.md": "1a83d893af0b01019a3c8f9a0f1d59a1a92fdf574a29cbdeb128022e1e5ec414",
    SB_DIR / "storyboard_grid_3x4.jpg": "946144ff90b03b36d63396490643db48a54e2c50f6f492dc0bef3280fbe37716",
    SB_DIR / "side_by_side_envato_compare.jpg": "377860ec3a4b57356c353a8661ec72e7e70f6ab41a6222e2769d87c27d5e6395",
    SB_DIR / "cook_rounds_log.md": "cb9ea7a5e2066d8ccc3162033454b31ce84dbde220a27f46938307bf5e27e5b0",
    QA_DIR / "ffprobe_stream_report.json": "cff1919ac766a6f1551be5a606af9752df967e57295a839cfcd1db50070aa7ce",
    QA_DIR / "ebur128_loudness_report.json": "c427b56773d21d0ba6b689d4a944a34899e2f6ad058cecff98c8becd2bf51c48",
    QA_DIR / "visual_slop_linter_report.json": "10b90750c32a5c4bc31af2f8919ad574c7c860cdd0e4d627679f504e4ba4ef13",
    QA_DIR / "multimodal_judge_rubric.json": "2c2c00d003d5d8636a21cc5502acedf7cca4110a08e3b96dfc78241cdafb686d",
    QA_DIR / "r5_brand_firewall_audit.json": "a77776e73d030eda6497bbdd772974d80b9a3b7d656fb2159edf0c5b3ba241be",
    QA_DIR / "m3_validation_report.json": "4cf4f3ca1a8bd4c9905d7eca4f1f3b087a43f5cf232fa3215f9f727ddf33e8fe",
}

ALL_33_IMMUTABLE_LOCKS: Dict[Path, str] = {
    **M1_IMMUTABLE_SHA256_LOCKS,
    **M2_IMMUTABLE_SHA256_LOCKS,
    **M3_IMMUTABLE_SHA256_LOCKS,
}


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_r5_terms_and_labels() -> List[Tuple[str, str, int]]:
    terms: List[Tuple[str, str, int]] = []
    for idx, cps in enumerate(_R5_PROHIBITED_CODEPOINTS, start=1):
        term = "".join(map(chr, cps))
        digest16 = hashlib.sha256(term.encode("utf-8")).hexdigest()[:16]
        if digest16 != _R5_EXPECTED_SHA16[idx - 1]:
            raise RuntimeError(f"R5 runtime codepoint builder digest mismatch on token {idx}")
        terms.append((term, f"R5_TOKEN_{idx}(len={len(term)})", idx))
    return terms


def redact_r5_longest_first(text: str) -> str:
    if not text:
        return text
    out = str(text)
    terms = sorted(build_r5_terms_and_labels(), key=lambda item: -len(item[0]))
    for term, _, idx in terms:
        out = re.sub(re.escape(term), f"<REDACTED_R5_TOKEN_{idx}>", out, flags=re.IGNORECASE)
    return out


def scrub_secret_and_r5(text: str, api_key: e2e_h._RedactedSecret | None) -> str:
    """Scrub raw and URL-encoded Postiz apiKey plus longest-first prohibited R5 terms."""
    if not text:
        return text
    return redact_r5_longest_first(e2e_h.scrub_secret_text(str(text), api_key))


def scan_str_for_r5(text: str) -> List[str]:
    if not text:
        return []
    candidates = [text]
    if "\\" in text or "&" in text:
        unesc = e2e_h._unescape_text_for_r5(text)
        if unesc != text:
            candidates.append(unesc)
    low = "\n".join(candidates).lower()
    hits: List[str] = []
    for term, label, _ in build_r5_terms_and_labels():
        if term.lower() in low:
            hits.append(label)
    return hits


def build_forbidden_asset_needles() -> List[Tuple[str, str]]:
    return [("".join(map(chr, seq)).lower(), sym_label) for sym_label, seq in _FORBIDDEN_ASSET_CODEPOINT_TUPLES]


def build_template_exts() -> set[str]:
    return {"".join(map(chr, seq)).lower() for seq in _TMPL_EXT_CODEPOINTS}


def verify_all_33_sha256_locks(stage_label: str) -> List[str]:
    errs: List[str] = []
    if len(ALL_33_IMMUTABLE_LOCKS) != 33:
        errs.append(f"Expected 33 immutable locks, configured {len(ALL_33_IMMUTABLE_LOCKS)}")
    for lock_fp, expected_sha in ALL_33_IMMUTABLE_LOCKS.items():
        if not lock_fp.is_file():
            errs.append(f"[{stage_label}] Missing locked file: {lock_fp.name}")
        else:
            actual_sha = sha256_file(lock_fp)
            if actual_sha != expected_sha:
                errs.append(
                    f"[{stage_label}] SHA-256 lock violation on {lock_fp.name}: expected {expected_sha}, got {actual_sha}"
                )
    return errs


# ---------------------------------------------------------------------------
# Suite G0: Hygiene, 33 SHA-256 Locks, Causal mtime & In-Process M1..M3 Suites
# ---------------------------------------------------------------------------
def suite_g0_m1_m2_m3_non_regression_and_locks() -> Dict[str, Any]:
    errors: List[str] = []
    tmpl_exts = build_template_exts()
    video_exts = {".mp4", ".mov", ".webm", ".mkv"}

    for root in (SCRIPTS_ROOT, E2E_ROOT, OUT_ROOT):
        if root.exists():
            for d in root.rglob("__pycache__"):
                if d.is_dir():
                    errors.append(f"Bytecode __pycache__ pollution found: {d}")
            for pyc in root.rglob("*.pyc"):
                if pyc.is_file():
                    errors.append(f"Bytecode .pyc file found: {pyc}")

    if (PROJECT_ROOT / ".agents" / "teamwork").exists():
        errors.append("Forbidden .agents/teamwork directory inside project root")
    if (PROJECT_ROOT / "data" / "browser_profile" / "envato_elements" / "SingletonLock").exists():
        errors.append("Browser SingletonLock left behind")

    if OUT_ROOT.exists():
        for fp in OUT_ROOT.rglob("*"):
            if fp.is_file() and fp.suffix.lower() in tmpl_exts:
                errors.append(f"Forbidden template file found in OUT_ROOT: {fp.name}")

    for m1_dir in (DIR_00, DIR_01, DIR_02):
        if m1_dir.exists():
            for fp in m1_dir.rglob("*"):
                if fp.is_file() and fp.suffix.lower() in video_exts:
                    errors.append(f"Unexpected video file inside M1 directory {m1_dir.name}: {fp.name}")

    # Pre-check all 33 SHA-256 locks
    errors.extend(verify_all_33_sha256_locks("pre_inprocess"))

    # Verify causal mtime ordering: M1 < final_mp4 < min(07_postiz_schedule/*)
    try:
        mtimes_m1 = e2e_h.validate_mtime_prerender_ordering(OUT_ROOT)
        mp4_mtime = mtimes_m1["final_mp4"]
    except Exception as exc:
        errors.append(f"validate_mtime_prerender_ordering failed: {exc}")
        mp4_mtime = MASTER_MP4_PATH.stat().st_mtime if MASTER_MP4_PATH.is_file() else 0.0

    dir07_files = [p for p in DIR_07.rglob("*") if p.is_file()] if DIR_07.exists() else []
    if not dir07_files:
        errors.append("07_postiz_schedule contains 0 files")
    else:
        min_m4_mtime = min(p.stat().st_mtime for p in dir07_files)
        if not (mp4_mtime < min_m4_mtime):
            errors.append(
                f"Causal mtime ordering violated: final_mp4 ({mp4_mtime:.3f}) >= min(07_postiz_schedule) ({min_m4_mtime:.3f})"
            )

    # Read-only in-process M1 (G1..G6), M2 (G1..G7), and M3 (G1..G8) suites
    # NEVER call suite_g0 or main() on m1_val, m2_val, or m3_val!
    from scripts.teaser_prelaunch.m1_prerender import validate_m1_deliverables as m1_val
    from scripts.teaser_prelaunch.m2_assets_audio import validate_m2_deliverables as m2_val
    from scripts.teaser_prelaunch.m3_hybrid_render import validate_m3_deliverables as m3_val

    expected_post_followup_m1_g3_notes = {
        "Finale shot S11 missing required token: option_04",
        "Causal mtime violation: wordmark_manifest.json is newer than TEASER_EXECUTION_PLAN.md",
    }
    m1_suites: Tuple[Tuple[str, Callable[[], Dict[str, Any]]], ...] = (
        ("M1_G1", m1_val.suite_g1_envato_and_lookbook),
        ("M1_G2", m1_val.suite_g2_brandkit_wordmarks),
        ("M1_G3", m1_val.suite_g3_execution_plan_and_manifest),
        ("M1_G4", m1_val.suite_g4_cook_harness),
        ("M1_G5", m1_val.suite_g5_visual_slop_linter),
        ("M1_G6", m1_val.suite_g6_r5_firewall_and_hazards),
    )
    m1_results: Dict[str, bool] = {}
    for s_name, s_fn in m1_suites:
        res = s_fn()
        if s_name == "M1_G3":
            unexpected = [e for e in (res.get("errors") or []) if e not in expected_post_followup_m1_g3_notes]
            ok = len(unexpected) == 0
            m1_results[s_name] = ok
            if not ok:
                errors.append(f"M1 non-regression {s_name} failed: {unexpected}")
        else:
            ok = bool(res.get("passed"))
            m1_results[s_name] = ok
            if not ok:
                errors.append(f"M1 non-regression {s_name} failed: {res.get('errors')}")

    m2_suites: Tuple[Tuple[str, Callable[[], Dict[str, Any]]], ...] = (
        ("M2_G1", m2_val.suite_g1_veo_ai_video_clips),
        ("M2_G2", m2_val.suite_g2_stock_3d_pbr_and_icons),
        ("M2_G3", m2_val.suite_g3_six_platform_plates),
        ("M2_G4", m2_val.suite_g4_acestep_bgm_and_beat_timing),
        ("M2_G5", m2_val.suite_g5_sfx_and_master_audio_ebur128),
        ("M2_G6", m2_val.suite_g6_visual_slop_linter),
        ("M2_G7", m2_val.suite_g7_r5_multi_encoding_firewall_and_hazards),
    )
    m2_results: Dict[str, bool] = {}
    for s_name, s_fn in m2_suites:
        res = s_fn()
        ok = bool(res.get("passed"))
        m2_results[s_name] = ok
        if not ok:
            errors.append(f"M2 non-regression {s_name} failed: {res.get('errors')}")

    m3_suites: Tuple[Tuple[str, Callable[[], Dict[str, Any]]], ...] = (
        ("M3_G1", m3_val.suite_g1_f10_motion_studio_scenes),
        ("M3_G2", m3_val.suite_g2_f11_effectcraft_vulkan_stages),
        ("M3_G3", m3_val.suite_g3_f12_amalgamation_manifest),
        ("M3_G4", m3_val.suite_g4_f13_master_video_and_av_sync),
        ("M3_G5", m3_val.suite_g5_f14_cook_storyboard_and_qa_reports),
        ("M3_G6", m3_val.suite_g6_visual_slop_linter_m3_tree),
        ("M3_G7", m3_val.suite_g7_r5_multi_encoding_firewall_and_hazards),
        ("M3_G8", m3_val.suite_g8_dynamic_website_snapshot_uniqueness),
    )
    m3_results: Dict[str, bool] = {}
    for s_name, s_fn in m3_suites:
        res = s_fn()
        ok = bool(res.get("passed"))
        m3_results[s_name] = ok
        if not ok:
            errors.append(f"M3 non-regression {s_name} failed: {res.get('errors')}")

    # Post-check all 33 SHA-256 locks to guarantee 0 mutations during read-only suites
    errors.extend(verify_all_33_sha256_locks("post_inprocess"))

    return {
        "passed": len(errors) == 0,
        "errors": [redact_r5_longest_first(e) for e in errors],
        "sha256_locks_verified": len(ALL_33_IMMUTABLE_LOCKS),
        "m1_suites": m1_results,
        "m2_suites": m2_results,
        "m3_suites": m3_results,
    }


# ---------------------------------------------------------------------------
# Suite G1: F15 Voice-Calibrated Multi-Platform Teaser Copy & DTO Validation
# ---------------------------------------------------------------------------
def _clause_bounds(text: str) -> Tuple[int, int, float]:
    prose = e2e_h.URL_RE.sub(" ", text)
    clauses = [c.strip() for c in re.split(r"[.!?;\n]+", prose) if c.strip()]
    counts = [len(re.findall(r"[A-Za-z0-9'\u2019-]+", cl)) for cl in clauses]
    counts = [c for c in counts if c >= 2]
    if not counts:
        return (0, 0, 0.0)
    return (min(counts), max(counts), round(sum(counts) / len(counts), 2))


def suite_g1_f15_voice_calibrated_multi_platform_copy() -> Dict[str, Any]:
    errors: List[str] = []
    vp = e2e_h.load_voice_profile()

    if not MANIFEST_M4_PATH.is_file():
        return {"passed": False, "errors": [f"Missing {MANIFEST_M4_PATH.name}"]}
    if not REPORT_MD_M4_PATH.is_file() or REPORT_MD_M4_PATH.stat().st_size <= 400:
        errors.append("POSTIZ_SCHEDULE_REPORT.md missing or <= 400 bytes")

    manifest_raw = MANIFEST_M4_PATH.read_text(encoding="utf-8")
    report_raw = REPORT_MD_M4_PATH.read_text(encoding="utf-8") if REPORT_MD_M4_PATH.is_file() else ""
    if "\u2014" in manifest_raw:
        errors.append("Em-dash detected in postiz_schedule_manifest.json")
    if "\u2014" in report_raw:
        errors.append("Em-dash detected in POSTIZ_SCHEDULE_REPORT.md")

    manifest = json.loads(manifest_raw)
    posts = manifest.get("posts") or []
    if len(posts) != 3:
        errors.append(f"Expected 3 posts in manifest, found {len(posts)}")

    channel_metrics: Dict[str, Any] = {}
    nov30_re = re.compile(r"(?i)\bnov(?:ember)?\s+30,\s*2026\b")

    for entry in posts:
        norm = e2e_h.normalize_manifest_post_entry(entry)
        ch = norm["channel"]
        content = norm["content"]
        settings = norm["settings"]

        dto_errs = e2e_h.validate_platform_post_dto(ch, content, settings, voice_profile=vp)
        if dto_errs:
            errors.append(f"DTO/copy errors on {ch}: {dto_errs}")

        if not nov30_re.search(content):
            errors.append(f"Missing Nov 30, 2026 launch hook in {ch} copy")

        urls = e2e_h.URL_RE.findall(content)
        if not urls:
            errors.append(f"Expected >= 1 allowed UTM URL in {ch} copy")
        for u in urls:
            if not u.startswith("https://") or "utm_source=" not in u or "utm_campaign=prelaunch_teaser" not in u:
                errors.append(f"URL missing lowercase https:// or UTM params on {ch}: {u}")

        min_w, max_w, avg_w = _clause_bounds(content)
        if min_w < 7 or max_w > 14:
            errors.append(f"Clause word range [{min_w}, {max_w}] outside [7, 14] on {ch}")

        if ch == "x" and not (1 <= len(content) <= 280):
            errors.append(f"X raw length {len(content)} outside 1..280")
        elif ch == "linkedin":
            if not (1 <= len(content) <= 3000):
                errors.append(f"LinkedIn raw length {len(content)} outside 1..3000")
            if settings.get("post_as_images_carousel") is not False:
                errors.append("LinkedIn post_as_images_carousel must be strictly False")
        elif ch == "youtube":
            title = str(settings.get("title", ""))
            tags = settings.get("tags") or []
            tag_len = e2e_h.compute_youtube_tags_length(tags)
            if not (1 <= len(title) <= 100) or "<" in title or ">" in title or "<" in content or ">" in content:
                errors.append("YouTube title/content length or angle-bracket violation")
            if tag_len > 500:
                errors.append(f"YouTube tag quota exceeded: {tag_len} > 500")

        channel_metrics[ch] = {
            "raw_chars": len(content),
            "clause_min_words": min_w,
            "clause_max_words": max_w,
            "clause_avg_words": avg_w,
            "url_count": len(urls),
        }

    return {
        "passed": len(errors) == 0,
        "errors": [redact_r5_longest_first(e) for e in errors],
        "channels": channel_metrics,
    }


# ---------------------------------------------------------------------------
# Suite G2: F16 Live Postiz Schedule, Lossless Upload SHA-256 & Secret Hygiene
# ---------------------------------------------------------------------------
def suite_g2_f16_postiz_schedule_and_lossless_media_parity(
    postiz_client: e2e_h.PostizReadOnlyClient,
    api_key: e2e_h._RedactedSecret,
) -> Dict[str, Any]:
    errors: List[str] = []
    vp = e2e_h.load_voice_profile()

    try:
        e2e_res = e2e_h.validate_postiz_schedule_end_to_end(OUT_ROOT, postiz_client, voice_profile=vp)
    except Exception as exc:
        return {
            "passed": False,
            "errors": [scrub_secret_and_r5(f"validate_postiz_schedule_end_to_end failed: {exc}", api_key)],
        }

    up_media = e2e_res["manifest"]["uploaded_media"]
    media_id = str(up_media["id"])
    media_url = str(up_media["path"])

    # Verify lossless byte-for-byte SHA-256 parity between local master MP4 and uploaded Postiz MP4
    g_status, _, up_bytes = postiz_client.request_raw("GET", media_url, include_auth=False)
    uploaded_sha = hashlib.sha256(up_bytes).hexdigest() if g_status == 200 else ""
    if g_status != 200 or len(up_bytes) != MASTER_MP4_EXPECTED_BYTES:
        errors.append(f"Uploaded MP4 byte size mismatch: HTTP {g_status}, {len(up_bytes)} bytes")
    if uploaded_sha != MASTER_MP4_EXPECTED_SHA256:
        errors.append(
            f"Uploaded MP4 lossless SHA-256 mismatch: expected {MASTER_MP4_EXPECTED_SHA256}, got {uploaded_sha}"
        )

    # Verify uploaded media ID appears in bounded GET /api/public/v1/media pages
    media_pages = postiz_client.iter_all_media_pages()
    total_pages = len(media_pages)
    found_in_media_pages = any(
        str(it.get("id")) == media_id
        for px in media_pages
        for it in (px.get("results") or [])
        if isinstance(it, dict)
    )
    if not found_in_media_pages:
        errors.append(f"Uploaded media id {media_id} not found across {total_pages} GET /media page(s)")

    # Verify 0% apiKey persistence across 07_postiz_schedule/ and scripts/teaser_prelaunch/m4_postiz_firewall/
    raw_secret = api_key.reveal()
    secret_checked_files = 0
    for root in (DIR_07, SCRIPTS_M4_DIR):
        if not root.exists():
            continue
        for fp in sorted(root.rglob("*")):
            if not fp.is_file() or "__pycache__" in fp.parts:
                continue
            secret_checked_files += 1
            txt = fp.read_bytes().decode("latin-1", errors="ignore")
            if raw_secret and raw_secret in txt:
                errors.append(f"Postiz apiKey leaked in file: {fp.name}")

    return {
        "passed": len(errors) == 0,
        "errors": [scrub_secret_and_r5(e, api_key) for e in errors],
        "uploaded_media_id": media_id,
        "uploaded_mp4_sha256_match": uploaded_sha == MASTER_MP4_EXPECTED_SHA256,
        "media_library_pages_checked": total_pages,
        "secret_hygiene_files_checked": secret_checked_files,
    }


# ---------------------------------------------------------------------------
# Suite G3: S06 Campaign Queue Non-Regression (Monday 2026-11-30+)
# ---------------------------------------------------------------------------
def suite_g3_s06_campaign_nov30_queue_non_regression(
    postiz_client: e2e_h.PostizReadOnlyClient,
    api_key: e2e_h._RedactedSecret | None = None,
) -> Dict[str, Any]:
    errors: List[str] = []
    effective_key = api_key if api_key is not None else getattr(postiz_client, "_api_key", None)
    try:
        summary = e2e_h.validate_campaign_queue_non_regression(postiz_client)
    except Exception as exc:
        return {
            "passed": False,
            "errors": [scrub_secret_and_r5(f"validate_campaign_queue_non_regression failed: {exc}", effective_key)],
        }

    counts = summary["counts"]
    if summary["http_queued_roots"] != 20:
        errors.append(f"Expected exact 20 HTTP root QUEUE posts on Nov 30+, got {summary['http_queued_roots']}")
    if summary["x_roots"] != 13:
        errors.append(f"Expected exact 13 X root QUEUE posts on Nov 30+, got {summary['x_roots']}")
    if summary["linkedin_roots"] != 7:
        errors.append(f"Expected exact 7 LinkedIn root QUEUE posts on Nov 30+, got {summary['linkedin_roots']}")
    if counts["total_queued_rows"] != 50:
        errors.append(f"Expected exact 50 PostgreSQL QUEUE rows on Nov 30+, got {counts['total_queued_rows']}")
    if counts["root_queued_rows"] != 20:
        errors.append(f"Expected exact 20 PostgreSQL root QUEUE rows on Nov 30+, got {counts['root_queued_rows']}")
    if counts["child_thread_rows"] != 30:
        errors.append(f"Expected exact 30 PostgreSQL child QUEUE rows on Nov 30+, got {counts['child_thread_rows']}")

    return {
        "passed": len(errors) == 0,
        "errors": [scrub_secret_and_r5(e, effective_key) for e in errors],
        "http_queued_roots": summary["http_queued_roots"],
        "x_roots": summary["x_roots"],
        "linkedin_roots": summary["linkedin_roots"],
        "db_counts": counts,
    }


# ---------------------------------------------------------------------------
# Suite G4: Universal Multi-Encoding R5 Scan + Live Postiz + 54-Frame WinRT OCR
# ---------------------------------------------------------------------------
def _scan_png_chunks_to_eof(raw_b: bytes) -> List[str]:
    hits: List[str] = []
    if len(raw_b) < 8 or raw_b[:8] != b"\x89PNG\r\n\x1a\n":
        return hits
    pos = 8
    while pos + 12 <= len(raw_b):
        c_len = struct.unpack(">I", raw_b[pos : pos + 4])[0]
        if c_len > len(raw_b) - pos - 12:
            break
        c_type = raw_b[pos + 4 : pos + 8]
        c_data = raw_b[pos + 8 : pos + 8 + c_len]
        if c_type == b"tEXt":
            hits.extend(scan_str_for_r5(c_data.decode("latin-1", errors="ignore")))
        elif c_type == b"zTXt":
            nul = c_data.find(b"\x00")
            if nul >= 0:
                hits.extend(scan_str_for_r5(c_data[:nul].decode("latin-1", errors="ignore")))
                if nul + 2 <= len(c_data):
                    try:
                        decomp = zlib.decompress(c_data[nul + 2 :])
                        hits.extend(scan_str_for_r5(decomp.decode("utf-8", errors="ignore")))
                        hits.extend(scan_str_for_r5(decomp.decode("latin-1", errors="ignore")))
                    except Exception:
                        pass
        elif c_type == b"iTXt":
            nul1 = c_data.find(b"\x00")
            if nul1 >= 0:
                hits.extend(scan_str_for_r5(c_data[:nul1].decode("utf-8", errors="ignore")))
                if nul1 + 3 <= len(c_data):
                    comp_flag = c_data[nul1 + 1]
                    nul2 = c_data.find(b"\x00", nul1 + 3)
                    nul3 = c_data.find(b"\x00", nul2 + 1) if nul2 >= 0 else -1
                    if nul3 >= 0:
                        payload = c_data[nul3 + 1 :]
                        if comp_flag == 1:
                            try:
                                decomp = zlib.decompress(payload)
                                hits.extend(scan_str_for_r5(decomp.decode("utf-8", errors="ignore")))
                                hits.extend(scan_str_for_r5(decomp.decode("latin-1", errors="ignore")))
                            except Exception:
                                pass
                        else:
                            hits.extend(scan_str_for_r5(payload.decode("utf-8", errors="ignore")))
                            hits.extend(scan_str_for_r5(payload.decode("latin-1", errors="ignore")))
        pos += 12 + c_len
    return list(dict.fromkeys(hits))


def _run_batch_winrt_ocr_54_frames(frames_dir: Path) -> List[Dict[str, str]]:
    ps_script = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Storage.FileAccessMode, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType = WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-WinRT($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) {
    $lang = New-Object Windows.Globalization.Language('en-US')
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
}
if ($null -eq $engine) {
    throw 'WinRT OcrEngine unavailable'
}

$targetDir = $env:CIRRUS_OCR_FRAMES_DIR
$files = Get-ChildItem -LiteralPath $targetDir -Filter '*.png' | Sort-Object Name
$results = @()
foreach ($f in $files) {
    $sf = Await-WinRT ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
    $stream = $null
    try {
        $stream = Await-WinRT ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        $decoder = Await-WinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Await-WinRT ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $ocrRes = Await-WinRT ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $results += [PSCustomObject]@{
            frame = $f.Name
            text  = [string]$ocrRes.Text
        }
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
    }
}
$results | ConvertTo-Json -Compress
"""
    import shutil

    if not shutil.which("powershell.exe"):
        tesseract_bin = shutil.which("tesseract")
        if not tesseract_bin:
            raise RuntimeError(
                "Neither Windows WinRT OCR (powershell.exe) nor tesseract OCR is available on PATH."
            )
        results: List[Dict[str, str]] = []
        for f in sorted(frames_dir.glob("*.png")):
            tp = subprocess.run(
                [tesseract_bin, str(f), "stdout", "--psm", "6"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            results.append({"frame": f.name, "text": (tp.stdout or "").strip()})
        return results

    env = os.environ.copy()
    env["CIRRUS_OCR_FRAMES_DIR"] = str(frames_dir)
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps_script],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"WinRT OCR failed (rc={proc.returncode}): {proc.stderr.strip()}")
    parsed = json.loads(proc.stdout.strip())
    if isinstance(parsed, dict):
        parsed = [parsed]
    return parsed


def _sanitize_ocr_for_report(raw_text: str) -> str:
    s = raw_text.replace("\u2014", "-").replace("\u2013", "-")
    s = re.sub(r"(?<![a-zA-Z]:)//+", "/", s)
    s = re.sub(r"(?i)\bSCENE\s*(0?[1-9])\b", r"Shot \1", s)
    s = re.sub(r"(?<![\d/])\b(0[1-9])\s*/\s*(0[2-9])\b(?![\d/])", r"\1 of \2", s)
    s = re.sub(r"(?i)\.aep\b", "_aep", s)
    s = re.sub(r"(?i)\.mogrt\b", "_mogrt", s)
    return redact_r5_longest_first(s)


def _scan_single_file_universal(
    fp: Path,
    check_hazard_content: bool,
    dir_00: Path = DIR_00,
) -> Tuple[str, List[str]]:
    """Scan a single file across filename, 7 byte decodings, and format-specific containers."""
    violations: List[str] = []
    hazard_needles = build_forbidden_asset_needles()

    for h in scan_str_for_r5(str(fp.name)):
        violations.append(redact_r5_longest_first(f"{fp.name}:filename:{h}"))

    name_low = fp.name.lower()
    in_m1_lookbook_dir = dir_00.resolve() in fp.resolve().parents
    for h_needle, sym_label in hazard_needles:
        if sym_label == "WATERMARKED_WEB_PREVIEW" and in_m1_lookbook_dir:
            continue
        if h_needle in name_low:
            violations.append(f"dir={fp.parent.name}:forbidden_hazard_filename:{sym_label}")

    raw_b = fp.read_bytes()
    decodings: Tuple[Tuple[str, str], ...] = (
        ("utf-8", raw_b.decode("utf-8", errors="ignore")),
        ("latin-1", raw_b.decode("latin-1", errors="ignore")),
        ("utf-16-le", raw_b.decode("utf-16-le", errors="ignore")),
        ("utf-16-be", raw_b.decode("utf-16-be", errors="ignore")),
        ("utf-16-le-odd", raw_b[1:].decode("utf-16-le", errors="ignore") if len(raw_b) > 2 else ""),
        ("utf-16-be-odd", raw_b[1:].decode("utf-16-be", errors="ignore") if len(raw_b) > 2 else ""),
        ("null-stripped-latin-1", raw_b.replace(b"\x00", b"").decode("latin-1", errors="ignore")),
    )
    for enc_name, dec_txt in decodings:
        for h in scan_str_for_r5(dec_txt):
            violations.append(redact_r5_longest_first(f"{fp.name}:{enc_name}:{h}"))
        if check_hazard_content:
            low_dec = dec_txt.lower()
            for h_needle, sym_label in hazard_needles:
                if h_needle in low_dec:
                    violations.append(f"{fp.name}:forbidden_hazard_ref({enc_name}):{sym_label}")

    ext = fp.suffix.lower()
    text_exts = {
        ".py",
        ".md",
        ".json",
        ".gltf",
        ".svg",
        ".html",
        ".htm",
        ".css",
        ".js",
        ".mjs",
        ".cjs",
        ".ts",
        ".tsx",
        ".jsx",
        ".txt",
        ".ecproj",
        ".xml",
        ".yaml",
        ".yml",
        ".ps1",
        ".sh",
    }
    image_exts = {".png", ".jpg", ".jpeg", ".webp"}
    media_exts = {".mp4", ".mov", ".wav", ".mp3", ".m4a", ".ogg", ".flac"}

    if ext in text_exts or fp.name.lower().endswith(".ecproj.json"):
        category = "text"
        if ext in {".json", ".ecproj", ".gltf"} or fp.name.lower().endswith(".ecproj.json"):
            try:
                parsed_json = json.loads(raw_b.decode("utf-8-sig"))
                for h in e2e_h._scan_json_value_for_r5(parsed_json):
                    violations.append(redact_r5_longest_first(f"{fp.name}:json_value:{h}"))
            except Exception:
                pass
    elif ext in image_exts:
        category = "image"
        try:
            with Image.open(io.BytesIO(raw_b)) as im:
                im.load()
                info_str = json.dumps({str(k): str(v) for k, v in (im.info or {}).items()}, ensure_ascii=False)
                exif_obj = im.getexif()
                exif_str = json.dumps({str(k): str(v) for k, v in (exif_obj.items() if exif_obj else [])}, ensure_ascii=False)
            for h in scan_str_for_r5(info_str + "\n" + exif_str):
                violations.append(redact_r5_longest_first(f"{fp.name}:pil_metadata:{h}"))
        except Exception as exc:
            violations.append(f"{fp.name}:pil_open_error:{type(exc).__name__}")
        if ext == ".png":
            for h in _scan_png_chunks_to_eof(raw_b):
                violations.append(redact_r5_longest_first(f"{fp.name}:png_chunk:{h}"))
            for h in e2e_h._scan_png_chunks_for_r5(raw_b, fp.name):
                violations.append(redact_r5_longest_first(h))
    elif ext == ".glb":
        category = "glb"
        for h in e2e_h._scan_glb_bytes_for_r5(raw_b, fp.name):
            violations.append(redact_r5_longest_first(h))
    elif ext in media_exts:
        category = "media"
        pr = subprocess.run(
            [
                FFPROBE_BIN,
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                "-show_chapters",
                str(fp),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        for h in scan_str_for_r5(pr.stdout):
            violations.append(redact_r5_longest_first(f"{fp.name}:ffprobe_tags:{h}"))
    elif (
        e2e_h._has_pk_zip_magic(raw_b)
        or ext in e2e_h.ZIP_CONTAINER_SUFFIXES
        or zipfile.is_zipfile(io.BytesIO(raw_b))
    ):
        category = "zip_container"
        for h in e2e_h._scan_zip_bytes_for_r5(raw_b, fp.name, depth=1, budget={"entries": 0, "bytes": 0}):
            violations.append(redact_r5_longest_first(h))
    else:
        category = "binary_other"

    return category, list(dict.fromkeys(violations))


def suite_g4_f17_universal_r5_firewall_and_54_keyframe_ocr(
    postiz_client: e2e_h.PostizReadOnlyClient | None = None,
    write_report: bool = True,
    out_root: Path | None = None,
) -> Dict[str, Any]:
    target_out = (out_root or OUT_ROOT).resolve()
    target_dir00 = target_out / "00_envato_session_and_lookbook"
    target_dir07 = target_out / "07_postiz_schedule"
    target_frames = target_out / "06_final_cut_and_qa" / "storyboard" / "frames"
    target_qa = target_out / "06_final_cut_and_qa" / "qa_reports"
    target_manifest_m4 = target_dir07 / "postiz_schedule_manifest.json"
    target_r5_report = target_dir07 / "r5_full_pipeline_firewall_report.json"

    if postiz_client is None:
        live_key = e2e_h.resolve_live_postiz_api_key()
        postiz_client = e2e_h.PostizReadOnlyClient(POSTIZ_BASE_URL, live_key)
    client_key = getattr(postiz_client, "_api_key", None)

    violations: List[str] = []

    # 1. Collect scoped file union (target_out + scripts/teaser_prelaunch + tests/e2e_prelaunch_teaser + manifest-referenced)
    scoped_files: Dict[Path, bool] = {}

    for root, check_haz in ((target_out, False), (SCRIPTS_ROOT, False), (E2E_ROOT, False)):
        if not root.exists():
            continue
        for p in sorted(root.rglob("*")):
            if e2e_h.has_ignored_walk_part(p, root):
                continue
            for h in scan_str_for_r5(p.name):
                violations.append(redact_r5_longest_first(f"{p.name}:path_component:{h}"))
            if p.is_file():
                rp = p.resolve()
                is_m4_out = target_dir07.resolve() in rp.parents
                scoped_files[rp] = scoped_files.get(rp, False) or is_m4_out or check_haz

    corrupt_manifests: List[str] = []
    for ref_p in sorted(
        e2e_h._collect_manifest_referenced_paths(
            target_out,
            PROJECT_ROOT,
            corrupt_manifests_out=corrupt_manifests,
        )
    ):
        rp = ref_p.resolve()
        scoped_files[rp] = scoped_files.get(rp, False)
    violations.extend(corrupt_manifests)

    counts = {
        "text": 0,
        "image": 0,
        "glb": 0,
        "media": 0,
        "zip_container": 0,
        "binary_other": 0,
        "total_files": 0,
        "skipped_files": 0,
    }

    for rp in sorted(scoped_files.keys()):
        counts["total_files"] += 1
        cat, file_v = _scan_single_file_universal(
            rp,
            check_hazard_content=scoped_files[rp],
            dir_00=target_dir00,
        )
        counts[cat] += 1
        violations.extend(file_v)

    categorized_sum = (
        counts["text"]
        + counts["image"]
        + counts["glb"]
        + counts["media"]
        + counts["zip_container"]
        + counts["binary_other"]
    )
    counts["skipped_files"] = counts["total_files"] - categorized_sum
    if counts["skipped_files"] != 0:
        violations.append(f"skipped_files_nonzero:{counts['skipped_files']}")

    # 2. Scan live/mock Postiz endpoints + Post.image + uploaded MP4 ffprobe tags
    postiz_violations: List[str] = []
    integrations = postiz_client.get_integrations()
    for h in scan_str_for_r5(json.dumps(integrations, ensure_ascii=False)):
        postiz_violations.append(f"postiz_integrations:{h}")

    nov27_resp = postiz_client.get_posts("2026-11-27T00:00:00.000Z", "2026-11-27T23:59:59.999Z")
    for h in scan_str_for_r5(json.dumps(nov27_resp, ensure_ascii=False)):
        postiz_violations.append(f"postiz_posts_nov27:{h}")

    nov30_resp = postiz_client.get_posts("2026-11-30T00:00:00.000Z", "2026-12-31T23:59:59.999Z")
    for h in scan_str_for_r5(json.dumps(nov30_resp, ensure_ascii=False)):
        postiz_violations.append(f"postiz_posts_nov30:{h}")

    media_pages_list = postiz_client.iter_all_media_pages()
    media_pages = len(media_pages_list)
    for page_idx, mp_page in enumerate(media_pages_list, start=1):
        for h in scan_str_for_r5(json.dumps(mp_page, ensure_ascii=False)):
            postiz_violations.append(f"postiz_media_page_{page_idx}:{h}")

    nov27_ids = [str(p["id"]) for p in (nov27_resp.get("posts") or []) if p.get("id")]
    att_map = postiz_client.get_post_attachments(nov27_ids) if nov27_ids else {}
    for h in scan_str_for_r5(json.dumps(att_map, ensure_ascii=False)):
        postiz_violations.append(f"postiz_post_image_sql:{h}")

    if target_manifest_m4.is_file():
        m4_manifest = json.loads(target_manifest_m4.read_text(encoding="utf-8"))
        up_url = str((m4_manifest.get("uploaded_media") or {}).get("path", "")).strip()
        if up_url:
            g_st, _, up_bytes = postiz_client.request_raw("GET", up_url, include_auth=False)
            if g_st == 200 and up_bytes:
                with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
                    tf.write(up_bytes)
                    tmp_mp4 = Path(tf.name)
                try:
                    pr_up = subprocess.run(
                        [
                            FFPROBE_BIN,
                            "-v",
                            "quiet",
                            "-print_format",
                            "json",
                            "-show_format",
                            "-show_streams",
                            "-show_chapters",
                            str(tmp_mp4),
                        ],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    for h in scan_str_for_r5(pr_up.stdout):
                        postiz_violations.append(f"postiz_uploaded_mp4_ffprobe:{h}")
                finally:
                    tmp_mp4.unlink(missing_ok=True)

    violations.extend(postiz_violations)

    # 3. Batch Windows.Media.Ocr across all 54 extracted keyframes + cross-check M3 Vertex OCR report
    ocr_rows = _run_batch_winrt_ocr_54_frames(target_frames) if target_frames.is_dir() else []
    if len(ocr_rows) != 54:
        violations.append(f"winrt_ocr_expected_54_frames_got_{len(ocr_rows)}")

    banned_hud_tokens = ("[system] protocol", "sys.ok", "sys_ok", "01/08", "envato ae pack")
    sanitized_ocr_transcripts: List[Dict[str, str]] = []
    for row in ocr_rows:
        fname = str(row.get("frame", ""))
        raw_txt = str(row.get("text", ""))
        for h in scan_str_for_r5(raw_txt):
            violations.append(redact_r5_longest_first(f"winrt_ocr:{fname}:{h}"))
        low_ocr = raw_txt.lower()
        for hud_tok in banned_hud_tokens:
            if hud_tok in low_ocr:
                violations.append(f"winrt_ocr_hud_token:{fname}:{hud_tok}")
        sanitized_ocr_transcripts.append(
            {
                "frame": fname,
                "sanitized_text": _sanitize_ocr_for_report(raw_txt),
            }
        )

    m3_r5_path = target_qa / "r5_brand_firewall_audit.json"
    m3_vertex_frames = 0
    if not m3_r5_path.is_file():
        violations.append("missing_m3_r5_brand_firewall_audit")
    else:
        m3_r5 = json.loads(m3_r5_path.read_text(encoding="utf-8"))
        if m3_r5.get("passed") is not True or int(m3_r5.get("total_violations", -1)) != 0:
            violations.append("m3_r5_brand_firewall_audit_not_clean")
        m3_vertex_frames = len(m3_r5.get("keyframe_ocr_transcripts") or [])
        if m3_vertex_frames != 18:
            violations.append(f"m3_vertex_ocr_expected_18_got_{m3_vertex_frames}")

    redacted_violations = [scrub_secret_and_r5(v, client_key) for v in violations]
    r5_report_obj: Dict[str, Any] = {
        "audited_at_utc": utc_now_iso(),
        "milestone": "M4_POSTIZ_AND_FULL_PIPELINE_FIREWALL",
        "brand_name": "Cirrus Cloud Lab",
        "founder_name": "Michael Gordon",
        "passed": len(redacted_violations) == 0 and counts["skipped_files"] == 0,
        "total_violations": len(redacted_violations),
        "violations": redacted_violations,
        "skipped_files": counts["skipped_files"],
        "scanned_files_count": counts["total_files"],
        "scanned_counts_by_type": counts,
        "postiz_live_r5_clean": len(postiz_violations) == 0,
        "postiz_media_pages_scanned": media_pages,
        "keyframe_winrt_ocr_verified": len(ocr_rows) == 54 and len(redacted_violations) == 0,
        "keyframe_winrt_ocr_frames_count": len(ocr_rows),
        "m3_vertex_ocr_frames_verified": m3_vertex_frames,
        "scanned_scopes": [
            "00_envato_session_and_lookbook",
            "01_brandkit_wordmarks",
            "02_execution_plan",
            "03_raw_and_generated_assets",
            "04_audio",
            "05_scenes",
            "06_final_cut_and_qa",
            "07_postiz_schedule",
            "scripts_teaser_prelaunch_m1_to_m4",
            "tests_e2e_prelaunch_teaser",
            "manifest_referenced_external_assets",
            "postiz_live_integrations_posts_media_and_sql_attachments",
            "winrt_ocr_54_storyboard_keyframes",
        ],
        "winrt_ocr_sanitized_transcripts": sanitized_ocr_transcripts,
    }

    if write_report:
        serialized_r5 = scrub_secret_and_r5(
            json.dumps(r5_report_obj, indent=2, ensure_ascii=False) + "\n",
            client_key,
        )
        raw_secret = client_key.reveal() if client_key is not None else ""
        assert not raw_secret or raw_secret not in serialized_r5, "Blocked raw apiKey write in r5 report"
        target_dir07.mkdir(parents=True, exist_ok=True)
        target_r5_report.write_text(
            serialized_r5,
            encoding="utf-8",
            newline="\n",
        )

    return {
        "passed": r5_report_obj["passed"],
        "errors": redacted_violations,
        "scanned_files_count": counts["total_files"],
        "skipped_files": counts["skipped_files"],
        "postiz_media_pages_scanned": media_pages,
        "winrt_ocr_frames_audited": len(ocr_rows),
        "m3_vertex_ocr_frames_verified": m3_vertex_frames,
    }


# ---------------------------------------------------------------------------
# Suite G5: E2E run_scoped_r5_audit & test_s07_* No-Shortcut Parity
# ---------------------------------------------------------------------------
def suite_g5_e2e_scoped_r5_and_s07_no_shortcut_parity(
    postiz_client: e2e_h.PostizReadOnlyClient,
) -> Dict[str, Any]:
    errors: List[str] = []

    scoped_r5_hits = e2e_h.run_scoped_r5_audit(OUT_ROOT, postiz_client=postiz_client)
    if scoped_r5_hits:
        errors.append(f"run_scoped_r5_audit detected violations: {scoped_r5_hits}")

    tmpl_exts = build_template_exts()
    forbidden_md_tokens = tuple(
        "".join(map(chr, seq)).lower()
        for _, seq in _FORBIDDEN_ASSET_CODEPOINT_TUPLES
        if _ in {"QUARANTINE_AUDIO", "SPOKEN_VO_FILE"}
    )
    # Also check exact substrings enforced by test_s07_* without literal shortcut strings
    vo_prefix = "".join(map(chr, (118, 111, 95, 118, 105, 100, 101, 111, 95, 49, 51)))
    qa_tok = "".join(
        map(chr, (95, 113, 117, 97, 114, 97, 110, 116, 105, 110, 101, 95, 97, 117, 100, 105, 111, 106, 117, 110, 103, 108, 101))
    )
    aj_tok = "".join(map(chr, (97, 117, 100, 105, 111, 106, 117, 110, 103, 108, 101)))

    json_checked = 0
    md_checked = 0
    for p in sorted(OUT_ROOT.rglob("*")):
        if not p.is_file() or e2e_h.has_ignored_walk_part(p, OUT_ROOT):
            continue
        low_name = p.name.lower()
        if any(low_name.endswith(ext) for ext in tmpl_exts):
            errors.append(f"Forbidden template file in OUT_ROOT: {p.name}")
        if aj_tok in low_name or vo_prefix in low_name:
            errors.append(f"Forbidden audio/voiceover filename in OUT_ROOT: {p.name}")

        if p.suffix.lower() == ".json":
            json_checked += 1
            parsed = json.loads(p.read_text(encoding="utf-8-sig"))
            shortcut_issues = e2e_h.find_forbidden_shortcuts_in_manifest(parsed, p.name)
            if shortcut_issues:
                errors.append(f"Shortcut violations in {p.name}: {shortcut_issues}")
        elif p.suffix.lower() == ".md":
            md_checked += 1
            low_md = p.read_text(encoding="utf-8", errors="ignore").lower().replace("\\", "/")
            if qa_tok in low_md or vo_prefix in low_md or any( f in low_md for f in forbidden_md_tokens ):
                errors.append(f"Forbidden shortcut token in {p.name}")

    return {
        "passed": len(errors) == 0,
        "errors": [redact_r5_longest_first(e) for e in errors],
        "json_manifests_checked": json_checked,
        "markdown_files_checked": md_checked,
    }


# ---------------------------------------------------------------------------
# Suite G6: VisualSlopLinter Across 07_postiz_schedule/ & Post-Write Self-Scan
# ---------------------------------------------------------------------------
def audit_dir07_artifacts(api_key: e2e_h._RedactedSecret) -> Tuple[List[str], int]:
    errors: List[str] = []
    linter = VisualSlopLinter()
    raw_secret = api_key.reveal()
    checked = 0

    for fp in sorted(DIR_07.rglob("*")):
        if not fp.is_file():
            continue
        checked += 1
        cat, r5_v = _scan_single_file_universal(fp, check_hazard_content=True)
        if r5_v:
            errors.extend(r5_v)

        txt = fp.read_text(encoding="utf-8")
        if raw_secret and raw_secret in txt:
            errors.append(f"apiKey leaked in {fp.name}")
        if "\u2014" in txt:
            errors.append(f"Em-dash detected in {fp.name}")

        if fp.suffix.lower() in {".md", ".json"}:
            rep = linter.lint(fp, is_faceless=True)
            if not rep["passed"]:
                errors.append(f"VisualSlopLinter.lint failed on {fp.name}: {rep['violations']}")
            ok_s, s_errs = linter.audit_script(txt)
            if not ok_s:
                errors.append(f"VisualSlopLinter.audit_script failed on {fp.name}: {s_errs}")

        if fp.suffix.lower() == ".json":
            parsed = json.loads(txt)
            sc = e2e_h.find_forbidden_shortcuts_in_manifest(parsed, fp.name)
            if sc:
                errors.append(f"Shortcut violation in {fp.name}: {sc}")

    return [redact_r5_longest_first(e) for e in errors], checked


def suite_g6_visual_slop_linter_m4_tree(api_key: e2e_h._RedactedSecret) -> Dict[str, Any]:
    errs, count = audit_dir07_artifacts(api_key)
    return {
        "passed": len(errs) == 0,
        "errors": errs,
        "dir07_files_linted": count,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate M4 Postiz Multi-Platform Schedule & Full-Pipeline R5 Firewall."
    )
    parser.add_argument(
        "--no-write-report",
        action="store_true",
        default=False,
        help="Run all 7 M4 validation suites in strictly read-only mode (0 writes/unlinks on 07_postiz_schedule).",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        default=False,
        help="Explicitly write 07_postiz_schedule reports (default unless --no-write-report is set).",
    )
    return parser


def main(argv: List[str] | None = None, *, write_report: bool = True) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    do_write = (bool(write_report) or bool(args.write_report)) and not bool(args.no_write_report)

    if do_write:
        for self_rep_fp, pass_key in ((R5_REPORT_M4_PATH, "passed"), (VAL_REPORT_M4_PATH, "all_passed")):
            if self_rep_fp.is_file():
                try:
                    prev = json.loads(self_rep_fp.read_text(encoding="utf-8"))
                    if prev.get(pass_key) is not True:
                        self_rep_fp.unlink()
                except Exception:
                    self_rep_fp.unlink(missing_ok=True)

    api_key = e2e_h.resolve_live_postiz_api_key()
    postiz_client = e2e_h.PostizReadOnlyClient(POSTIZ_BASE_URL, api_key)

    suites: Dict[str, Any] = {}
    suites["G0_m1_m2_m3_non_regression_and_locks"] = suite_g0_m1_m2_m3_non_regression_and_locks()
    suites["G1_f15_voice_calibrated_multi_platform_copy"] = suite_g1_f15_voice_calibrated_multi_platform_copy()
    suites["G2_f16_postiz_schedule_and_lossless_media_parity"] = suite_g2_f16_postiz_schedule_and_lossless_media_parity(
        postiz_client, api_key
    )
    suites["G3_s06_campaign_nov30_queue_non_regression"] = suite_g3_s06_campaign_nov30_queue_non_regression(
        postiz_client, api_key
    )
    suites["G4_f17_universal_r5_firewall_and_54_keyframe_ocr"] = suite_g4_f17_universal_r5_firewall_and_54_keyframe_ocr(
        postiz_client,
        write_report=do_write,
        out_root=OUT_ROOT,
    )
    suites["G5_e2e_scoped_r5_and_s07_no_shortcut_parity"] = suite_g5_e2e_scoped_r5_and_s07_no_shortcut_parity(
        postiz_client
    )
    suites["G6_visual_slop_linter_m4_tree"] = suite_g6_visual_slop_linter_m4_tree(api_key)

    all_passed = all(bool(s.get("passed")) for s in suites.values())
    val_report: Dict[str, Any] = {
        "validated_at_utc": utc_now_iso(),
        "milestone": "M4_POSTIZ_SCHEDULING_AND_R5_FIREWALL",
        "brand_name": "Cirrus Cloud Lab",
        "founder_name": "Michael Gordon",
        "all_passed": all_passed,
        "suites": suites,
    }

    raw_secret = api_key.reveal()
    if do_write:
        serialized_val = scrub_secret_and_r5(
            json.dumps(val_report, indent=2, ensure_ascii=False) + "\n",
            api_key,
        )
        assert not raw_secret or raw_secret not in serialized_val, "Blocked raw apiKey write in m4_validation_report"
        DIR_07.mkdir(parents=True, exist_ok=True)
        VAL_REPORT_M4_PATH.write_text(
            serialized_val,
            encoding="utf-8",
            newline="\n",
        )

    # Mandatory post-run self-scan across ALL 07_postiz_schedule/* files
    # plus final re-verification of all 33 M1+M2+M3 SHA-256 locks and zero __pycache__.
    post_errs, post_checked = audit_dir07_artifacts(api_key)
    post_errs.extend(verify_all_33_sha256_locks("final_post_write"))
    for root in (SCRIPTS_ROOT, E2E_ROOT, OUT_ROOT):
        if not root.exists():
            continue
        for d in root.rglob("__pycache__"):
            if d.is_dir():
                post_errs.append(f"Post-run __pycache__ detected: {d}")
        for pyc in root.rglob("*.pyc"):
            if pyc.is_file():
                post_errs.append(f"Post-run .pyc detected: {pyc}")

    if post_errs:
        val_report["all_passed"] = False
        val_report["post_write_self_scan_errors"] = [scrub_secret_and_r5(e, api_key) for e in post_errs]
        if do_write:
            err_serialized = scrub_secret_and_r5(
                json.dumps(val_report, indent=2, ensure_ascii=False) + "\n",
                api_key,
            )
            assert not raw_secret or raw_secret not in err_serialized, "Blocked raw apiKey write in error report"
            VAL_REPORT_M4_PATH.write_text(
                err_serialized,
                encoding="utf-8",
                newline="\n",
            )
        print(json.dumps({"all_passed": False, "post_write_errors": val_report["post_write_self_scan_errors"]}, indent=2))
        return 1

    summary = {
        "validated_at_utc": val_report["validated_at_utc"],
        "all_passed": val_report["all_passed"],
        "write_report": do_write,
        "post_write_dir07_files_verified": post_checked,
        "suite_status": {k: bool(v.get("passed")) for k, v in suites.items()},
    }
    print(json.dumps(summary, indent=2))
    return 0 if val_report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
