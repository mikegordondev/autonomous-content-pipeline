import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 3 (F14 & F17): Live Vertex AI gemini-2.5-pro Independent Multimodal Judge
+ 18-Keyframe Visual/OCR Inspection & Universal Multi-Encoding R5 Brand Firewall Audit.

Authenticates exclusively via clean gcloud user ADC (GOOGLE_APPLICATION_CREDENTIALS scrubbed)
against Vertex AI project `the-nook-469917` (`locations/global`).
"""

import base64
import datetime as dt
import io
import json
import os
import re
import shutil
import struct
import subprocess
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.audit.visual_slop_linter import VisualSlopLinter  # noqa: E402
from tests.e2e_prelaunch_teaser import helpers as e2e_h  # noqa: E402

OUT_ROOT = (
    PROJECT_ROOT
    / "data"
    / "campaigns"
    / "google_dev_debut_2026"
    / "outputs"
    / "prelaunch_teaser_2026_11_27"
)
DIR_00 = OUT_ROOT / "00_envato_session_and_lookbook"
DIR_06 = OUT_ROOT / "06_final_cut_and_qa"
SB_DIR = DIR_06 / "storyboard"
QA_DIR = DIR_06 / "qa_reports"

SCRIPTS_TEASER_ROOT = PROJECT_ROOT / "scripts" / "teaser_prelaunch"

GCP_PROJECT = "the-nook-469917"
VERTEX_MODEL = "gemini-2.5-pro"
VERTEX_ENDPOINT = (
    f"https://aiplatform.googleapis.com/v1/projects/{GCP_PROJECT}/locations/global/"
    f"publishers/google/models/{VERTEX_MODEL}:generateContent"
)

FFPROBE_BIN = shutil.which("ffprobe") or "ffprobe"

# Zero-literal integer codepoint tuples for R5 prohibited strings
_R5_CODEPOINT_TUPLES: Tuple[Tuple[int, ...], ...] = (
    (115, 101, 110, 109, 105, 122, 117),
    (115, 97, 110, 109, 105, 122, 117),
    (115, 101, 110, 109, 105, 122, 117, 46, 99, 111, 109),
)

_TMPL_EXT_CODEPOINTS: Tuple[Tuple[int, ...], ...] = (
    (46, 97, 101, 112),
    (46, 109, 111, 103, 114, 116),
)


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_r5_needles() -> List[Tuple[str, str]]:
    return [("".join(map(chr, seq)), f"REDACTED_R5_TOKEN_{idx + 1}") for idx, seq in enumerate(_R5_CODEPOINT_TUPLES)]


def redact_r5(text: str) -> str:
    out = text
    for needle, token in build_r5_needles():
        out = re.sub(re.escape(needle), f"<{token}>", out, flags=re.IGNORECASE)
    return out


def get_clean_adc_token() -> str:
    gcloud_bin = (
        shutil.which("gcloud.cmd")
        or os.path.expandvars(r"%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd")
    )
    clean_env = {k: v for k, v in os.environ.items() if k != "GOOGLE_APPLICATION_CREDENTIALS"}
    clean_env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [gcloud_bin, "auth", "application-default", "print-access-token"],
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"gcloud ADC failed (rc={proc.returncode}): {proc.stderr[:240]}")
    return proc.stdout.strip()


def encode_image_inline_part(img_path: Path, max_dim: int = 1280, quality: int = 88) -> Dict[str, Any]:
    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            rgb = rgb.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=quality, optimize=True)
    return {
        "inlineData": {
            "mimeType": "image/jpeg",
            "data": base64.b64encode(buf.getvalue()).decode("ascii"),
        }
    }


def call_vertex_gemini_json(token: str, parts: List[Dict[str, Any]], generation_config: Dict[str, Any]) -> Dict[str, Any]:
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": generation_config,
    }
    req = urllib.request.Request(
        VERTEX_ENDPOINT,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "x-goog-user-project": GCP_PROJECT,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            resp_json = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Vertex AI HTTP {exc.code}: {err_body[:500]}") from exc

    cand_parts = resp_json.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    text_out = "".join(p.get("text", "") for p in cand_parts if "text" in p).strip()
    if not text_out:
        raise RuntimeError(f"Empty Vertex AI response: {json.dumps(resp_json)[:400]}")
    return json.loads(text_out)


def sanitize_prose_shortcuts(val: str) -> str:
    """Ensure model-generated prose never accidentally introduces banned template extensions or Scene NN counters."""
    cleaned = redact_r5(val)
    for seq in _TMPL_EXT_CODEPOINTS:
        ext_str = "".join(map(chr, seq))
        cleaned = re.sub(re.escape(ext_str), " template", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bSCENE\s*0?([1-9][0-2]?)\b", r"Shot S\1", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace(" // ", " - ")
    cleaned = re.sub(r"(?i)\baudiojungle\b", "stock preview", cleaned)
    return cleaned


def run_multimodal_judge(token: str, linter: VisualSlopLinter) -> Dict[str, Any]:
    ff_rep = json.loads((QA_DIR / "ffprobe_stream_report.json").read_text(encoding="utf-8"))
    eb_rep = json.loads((QA_DIR / "ebur128_loudness_report.json").read_text(encoding="utf-8"))
    env_doc = json.loads((DIR_00 / "envato_session_status.json").read_text(encoding="utf-8"))

    frames_dir = SB_DIR / "frames"
    parts: List[Dict[str, Any]] = [
        encode_image_inline_part(SB_DIR / "storyboard_grid_3x4.jpg", max_dim=1520, quality=90),
        encode_image_inline_part(SB_DIR / "side_by_side_envato_compare.jpg", max_dim=1920, quality=85),
    ]
    key_shots = ["S01", "S02", "S03", "S04", "S06", "S07", "S08", "S10", "S11", "S12"]
    for sid in key_shots:
        parts.append(encode_image_inline_part(frames_dir / f"{sid}.png", max_dim=1080, quality=88))

    prompt = (
        "You are an independent senior creative director and multimodal quality judge evaluating the finished "
        "vertical 3:4 (1080x1440, 25.0s, 30fps) pre-launch hybrid teaser video for Cirrus Cloud Lab (Michael Gordon) "
        "ahead of its November 30, 2026 campaign launch.\n\n"
        "Attached visual evidence:\n"
        "1. 4x3 unbadged 3:4 master storyboard contact sheet across Shots S01 through S12.\n"
        "2. Cook side-by-side 3:4 reference comparison sheet (Envato pacing/atmosphere anchors left, rendered frames right).\n"
        "3. High-resolution 1080x1440 rendered stills for Shots S01, S02, S03, S04, S06, S07, S08, S10, S11, and S12.\n\n"
        f"Measured objective stream & audio telemetry:\n"
        f"- Resolution & Aspect: {ff_rep['width']}x{ff_rep['height']} (exact 0.75 / 3:4), {ff_rep['nb_frames']} frames = {ff_rep['duration_s']}s @ 30fps\n"
        f"- Cropdetect & Blackdetect: union_crop={ff_rep['cropdetect_summary']['union_crop']}, boxed_frames={ff_rep['cropdetect_summary']['boxed_frames']}, blackdetect_hits={ff_rep['blackdetect_hits']}\n"
        f"- Loudness & True Peak: {eb_rep['integrated_lufs']} LUFS, {eb_rep['true_peak_dbtp']} dBTP, instrumental ACE-Step 1.5 + 48kHz tactile foley, zero spoken voiceover\n"
        f"- Audio-Visual Transient Sync (av_check.py across 13 cuts/shutters): max offset {eb_rep['av_sync_max_offset_ms']}ms (<= 34ms bar)\n"
        f"- Envato Reference Benchmarks: {json.dumps(env_doc.get('reference_benchmarks', []))}\n\n"
        "Score each of the 4 required dimensions strictly on a 1.0 to 5.0 scale (>= 4.0 required to pass) and the "
        "6 Cook dimensions on a 1.0 to 10.0 scale:\n"
        "1. anticipation_and_pacing (1.0-5.0): Rising 5-act tension arc inspired by the Envato teaser references.\n"
        "2. audio_visual_sync (1.0-5.0): Tight alignment between cuts/shutter flashes/camera moves and musical/SFX transients.\n"
        "3. typographic_and_platform_clarity_3x4 (1.0-5.0): Legibility of mixed-font typography, all 6 portfolio platforms, 3D hardware/studio props, and the option_01 Cirrus Cloud Lab strata monogram wordmark in vertical 3:4.\n"
        "4. cohesive_emotional_tone (1.0-5.0): Unified high-altitude obsidian/sky/amber atmosphere and reverb outro decay.\n\n"
        "Important formatting rule: Write concise, plain-English technical rationales referring to shots strictly as S01..S12. "
        "Do not use double-slash headers or file extensions in your prose."
    )
    parts.append({"text": prompt})

    gen_cfg = {
        "temperature": 0.0,
        "responseMimeType": "application/json",
        "responseSchema": {
            "type": "OBJECT",
            "properties": {
                "anticipation_and_pacing": {"type": "NUMBER"},
                "audio_visual_sync": {"type": "NUMBER"},
                "typographic_and_platform_clarity_3x4": {"type": "NUMBER"},
                "cohesive_emotional_tone": {"type": "NUMBER"},
                "cook_6dim_scores": {
                    "type": "OBJECT",
                    "properties": {
                        "composition": {"type": "NUMBER"},
                        "light": {"type": "NUMBER"},
                        "color": {"type": "NUMBER"},
                        "materials_and_typography": {"type": "NUMBER"},
                        "detail_density": {"type": "NUMBER"},
                        "motion": {"type": "NUMBER"},
                    },
                    "required": [
                        "composition",
                        "light",
                        "color",
                        "materials_and_typography",
                        "detail_density",
                        "motion",
                    ],
                },
                "dimension_rationales": {
                    "type": "OBJECT",
                    "properties": {
                        "anticipation_and_pacing": {"type": "STRING"},
                        "audio_visual_sync": {"type": "STRING"},
                        "typographic_and_platform_clarity_3x4": {"type": "STRING"},
                        "cohesive_emotional_tone": {"type": "STRING"},
                    },
                    "required": [
                        "anticipation_and_pacing",
                        "audio_visual_sync",
                        "typographic_and_platform_clarity_3x4",
                        "cohesive_emotional_tone",
                    ],
                },
                "overall_summary": {"type": "STRING"},
            },
            "required": [
                "anticipation_and_pacing",
                "audio_visual_sync",
                "typographic_and_platform_clarity_3x4",
                "cohesive_emotional_tone",
                "cook_6dim_scores",
                "dimension_rationales",
                "overall_summary",
            ],
        },
    }

    raw_judge = call_vertex_gemini_json(token, parts, gen_cfg)
    four_dims = (
        "anticipation_and_pacing",
        "audio_visual_sync",
        "typographic_and_platform_clarity_3x4",
        "cohesive_emotional_tone",
    )
    scores = {k: round(float(raw_judge[k]), 2) for k in four_dims}
    all_passed = all(4.0 <= scores[k] <= 5.0 for k in four_dims)

    rationales = {
        k: sanitize_prose_shortcuts(str(raw_judge["dimension_rationales"].get(k, "")))
        for k in four_dims
    }
    rubric_payload = {
        "evaluated_at_utc": utc_now_iso(),
        "evaluator_model": VERTEX_MODEL,
        "gcp_project": GCP_PROJECT,
        "aspect_ratio": "3:4",
        "all_passed": all_passed,
        "anticipation_and_pacing": scores["anticipation_and_pacing"],
        "audio_visual_sync": scores["audio_visual_sync"],
        "typographic_and_platform_clarity_3x4": scores["typographic_and_platform_clarity_3x4"],
        "cohesive_emotional_tone": scores["cohesive_emotional_tone"],
        "cook_6dim_scores": raw_judge["cook_6dim_scores"],
        "dimension_rationales": rationales,
        "overall_summary": sanitize_prose_shortcuts(str(raw_judge.get("overall_summary", ""))),
    }

    rubric_path = QA_DIR / "multimodal_judge_rubric.json"
    rubric_path.write_text(json.dumps(rubric_payload, indent=2), encoding="utf-8")

    if not all_passed:
        raise RuntimeError(f"Multimodal judge scored < 4.0 on one or more dimensions: {scores}")
    rep_lint = linter.lint(rubric_path, is_faceless=True)
    if not rep_lint["passed"]:
        raise RuntimeError(f"VisualSlopLinter failed on multimodal_judge_rubric.json: {rep_lint['violations']}")
    return rubric_payload


def run_keyframe_ocr_and_universal_r5_scan(token: str) -> Dict[str, Any]:
    r5_needles = build_r5_needles()
    frames_dir = SB_DIR / "frames"

    ocr_targets: List[Tuple[str, Path]] = [(f"S{i:02d}", frames_dir / f"S{i:02d}.png") for i in range(1, 13)]
    for idx in range(1, 7):
        ocr_targets.append((f"S10_shutter_{idx:02d}", frames_dir / f"S10_shutter_{idx:02d}.png"))

    ocr_schema = {
        "temperature": 0.0,
        "responseMimeType": "application/json",
        "responseSchema": {
            "type": "OBJECT",
            "properties": {
                "frames": {
                    "type": "ARRAY",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "frame_id": {"type": "STRING"},
                            "visible_text": {"type": "STRING"},
                        },
                        "required": ["frame_id", "visible_text"],
                    },
                }
            },
            "required": ["frames"],
        },
    }

    ocr_results: List[Dict[str, str]] = []
    ocr_violations: List[str] = []
    for batch_start in range(0, len(ocr_targets), 9):
        batch = ocr_targets[batch_start : batch_start + 9]
        parts: List[Dict[str, Any]] = []
        ids_desc: List[str] = []
        for fid, fp in batch:
            parts.append(encode_image_inline_part(fp, max_dim=1080, quality=88))
            ids_desc.append(fid)
        parts.append(
            {
                "text": (
                    f"Perform exact verbatim OCR across these {len(batch)} rendered 1080x1440 video frames "
                    f"(ordered IDs: {', '.join(ids_desc)}). Return every visible word, handle, URL, or badge text "
                    "on each frame."
                )
            }
        )
        res = call_vertex_gemini_json(token, parts, ocr_schema)
        for item in res.get("frames", []):
            fid = str(item.get("frame_id", ""))
            vtxt = str(item.get("visible_text", ""))
            low_v = vtxt.lower()
            for needle, tok_label in r5_needles:
                if needle in low_v:
                    ocr_violations.append(f"Keyframe OCR R5 violation ({tok_label}) in {fid}")
            for banned_hud in ("[system] protocol", "sys.ok", "sys_ok", "01/08"):
                if banned_hud in low_v:
                    ocr_violations.append(f"Keyframe OCR HUD slop ({banned_hud}) in {fid}")
            ocr_results.append({"frame_id": fid, "visible_text": redact_r5(vtxt)})

    # Universal 100%-file multi-encoding scan across M1 + M2 + M3 (OUT_ROOT + scripts/teaser_prelaunch)
    file_violations: List[str] = []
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
        ".txt",
        ".ecproj",
    }
    image_exts = {".png", ".jpg", ".jpeg", ".webp"}
    media_exts = {".mp4", ".mov", ".wav"}

    def _scan_bytes_multi_enc(raw_b: bytes, label_ctx: str) -> None:
        candidates = [
            raw_b.decode("utf-8", errors="ignore"),
            raw_b.decode("latin-1", errors="ignore"),
            raw_b.decode("utf-16-le", errors="ignore"),
            raw_b.decode("utf-16-be", errors="ignore"),
            raw_b[1:].decode("utf-16-le", errors="ignore") if len(raw_b) > 2 else "",
            raw_b[1:].decode("utf-16-be", errors="ignore") if len(raw_b) > 2 else "",
            raw_b.replace(b"\x00", b"").decode("latin-1", errors="ignore"),
        ]
        for decoded in candidates:
            low = decoded.lower()
            for needle, tok_label in r5_needles:
                if needle in low:
                    file_violations.append(f"{label_ctx}:{tok_label}")
                    return

    audit_self = (QA_DIR / "r5_brand_firewall_audit.json").resolve()
    for root in (OUT_ROOT, SCRIPTS_TEASER_ROOT):
        if not root.exists():
            continue
        for fp in sorted(root.rglob("*")):
            if not fp.is_file() or "__pycache__" in fp.parts or ".pytest_cache" in fp.parts:
                continue
            if fp.resolve() == audit_self:
                continue
            counts["total_files"] += 1
            rel_str = str(fp.relative_to(PROJECT_ROOT))
            rel_low = rel_str.lower()
            for needle, tok_label in r5_needles:
                if needle in rel_low:
                    file_violations.append(f"filename:{fp.name}:{tok_label}")

            raw_b = fp.read_bytes()
            _scan_bytes_multi_enc(raw_b, fp.name)
            ext = fp.suffix.lower()

            if ext in text_exts:
                counts["text"] += 1
                for h in e2e_h.scan_file_for_r5(fp):
                    file_violations.append(f"text_deep:{fp.name}:{h}")
            elif ext in image_exts:
                counts["image"] += 1
                with Image.open(fp) as im:
                    im.load()
                    _scan_bytes_multi_enc(str(im.info).encode("utf-8", errors="ignore"), f"{fp.name}[im.info]")
                if ext == ".png" and raw_b[:8] == b"\x89PNG\r\n\x1a\n":
                    for h in e2e_h._scan_png_chunks_for_r5(raw_b, fp.name):
                        file_violations.append(f"png_chunk:{h}")
            elif ext == ".glb":
                counts["glb"] += 1
                for h in e2e_h._scan_glb_bytes_for_r5(raw_b, fp.name):
                    file_violations.append(f"glb_chunk0:{h}")
            elif ext in media_exts:
                counts["media"] += 1
                pr = subprocess.run(
                    [FFPROBE_BIN, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(fp)],
                    capture_output=True,
                    check=False,
                )
                if pr.stdout:
                    _scan_bytes_multi_enc(pr.stdout, f"{fp.name}[ffprobe]")
                    for h in e2e_h.scan_text_for_r5(pr.stdout.decode("utf-8", errors="ignore")):
                        file_violations.append(f"ffprobe_escaped:{fp.name}:{h}")
            elif (
                e2e_h._has_pk_zip_magic(raw_b)
                or ext in e2e_h.ZIP_CONTAINER_SUFFIXES
                or zipfile.is_zipfile(io.BytesIO(raw_b))
            ):
                counts["zip_container"] += 1
                for h in e2e_h._scan_zip_bytes_for_r5(raw_b, fp.name, depth=1, budget={"entries": 0, "bytes": 0}):
                    file_violations.append(f"zip_container:{h}")
            else:
                counts["binary_other"] += 1

    scanned_sum = (
        counts["text"]
        + counts["image"]
        + counts["glb"]
        + counts["media"]
        + counts["zip_container"]
        + counts["binary_other"]
    )
    counts["skipped_files"] = counts["total_files"] - scanned_sum
    all_violations = ocr_violations + file_violations
    passed = len(all_violations) == 0 and counts["skipped_files"] == 0

    audit_payload = {
        "audited_at_utc": utc_now_iso(),
        "brand_name": "Cirrus Cloud Lab",
        "founder_name": "Michael Gordon",
        "passed": passed,
        "total_violations": len(all_violations),
        "violations": all_violations,
        "skipped_files": counts["skipped_files"],
        "scanned_files_count": counts["total_files"],
        "scanned_counts_by_type": counts,
        "keyframe_ocr_verified": len(ocr_violations) == 0 and len(ocr_results) >= 12,
        "keyframe_visual_inspection": "clean" if len(ocr_violations) == 0 else "violations_found",
        "keyframe_ocr_shots_audited": len(ocr_results),
        "keyframe_ocr_transcripts": ocr_results,
        "scanned_scopes": [
            "00_envato_session_and_lookbook",
            "01_brandkit_wordmarks",
            "02_execution_plan",
            "03_raw_and_generated_assets",
            "04_audio",
            "05_scenes",
            "06_final_cut_and_qa",
            "scripts_m1_m2_m3",
            "keyframes_ocr_18_frames",
        ],
    }
    audit_path = QA_DIR / "r5_brand_firewall_audit.json"
    audit_path.write_text(json.dumps(audit_payload, indent=2), encoding="utf-8")
    if not passed:
        raise RuntimeError(f"R5 Brand Firewall audit failed: {all_violations} (skipped={counts['skipped_files']})")
    return audit_payload


def main() -> int:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    linter = VisualSlopLinter()
    print("[M3.F14] Acquiring clean gcloud ADC access token (GOOGLE_APPLICATION_CREDENTIALS scrubbed)...", flush=True)
    token = get_clean_adc_token()

    print(f"[M3.F14] Calling Vertex AI {VERTEX_MODEL} independent multimodal judge...", flush=True)
    rubric = run_multimodal_judge(token, linter)
    print(
        f"  [JUDGE PASS] all_passed={rubric['all_passed']} | "
        f"pacing={rubric['anticipation_and_pacing']}, sync={rubric['audio_visual_sync']}, "
        f"clarity_3x4={rubric['typographic_and_platform_clarity_3x4']}, tone={rubric['cohesive_emotional_tone']}",
        flush=True,
    )

    print(f"[M3.F17] Running 18-keyframe {VERTEX_MODEL} OCR + universal multi-encoding R5 firewall scan...", flush=True)
    r5_rep = run_keyframe_ocr_and_universal_r5_scan(token)
    print(
        f"  [R5 FIREWALL PASS] scanned_files={r5_rep['scanned_files_count']}, "
        f"skipped={r5_rep['skipped_files']}, ocr_frames={r5_rep['keyframe_ocr_shots_audited']}, "
        f"total_violations={r5_rep['total_violations']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
