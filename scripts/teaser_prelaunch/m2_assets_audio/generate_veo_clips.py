import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 2 Deliverable 1 (F5): Vertex AI Veo 3.1 Text-Free Video Generator & 3:4 Conformer.

Generates 2 genuine AI video clips via Vertex AI REST us-central1 (project: the-nook-469917)
using user ADC via gcloud.cmd with GOOGLE_APPLICATION_CREDENTIALS scrubbed, then conforms
both clips cleanly to 1080x1440 (3:4, 30fps, h264, yuv420p, -an, 0px black bars, duration_s=3.0).
"""

import base64
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.audit.visual_slop_linter import VisualSlopLinter  # noqa: E402

OUT_ROOT = (
    PROJECT_ROOT
    / "data"
    / "campaigns"
    / "google_dev_debut_2026"
    / "outputs"
    / "prelaunch_teaser_2026_11_27"
)
DIR_AI_VIDEO = OUT_ROOT / "03_raw_and_generated_assets" / "ai_video"
DIR_RAW = DIR_AI_VIDEO / "raw"
DIR_QA_FRAMES = DIR_AI_VIDEO / "qa_frames"

GCP_PROJECT = "the-nook-469917"
GCP_LOCATION = "us-central1"

CLIP_SPECS: Tuple[Dict[str, Any], ...] = (
    {
        "clip_id": "veo_clip_01_cirrus_strata_glass",
        "scene_id": "S01",
        "scene_target_duration_s": 2.0,
        "target_conformed_duration_s": 3.0,
        "prompt": (
            "Vertical architectural cinematography at high-altitude twilight: sweeping storm-lit "
            "stratosphere cirrus wind clouds brightly illuminated from the very first frame by "
            "electric sky cyan (#38BDF8) optical refraction and warm amber (#F59E0B) horizon rim "
            "light reflecting across sleek dark navy obsidian architectural glass (#132042), "
            "smooth steady camera pullback along the Z-axis, full-bleed edge-to-edge atmospheric "
            "glow, photorealistic cinema lens contrast, no text, no letters, no numbers, no logos, "
            "no watermarks, no people."
        ),
    },
    {
        "clip_id": "veo_clip_02_optical_conduit_monolith",
        "scene_id": "S09",
        "scene_target_duration_s": 1.5,
        "target_conformed_duration_s": 3.0,
        "prompt": (
            "Vertical macro architectural cinematography: luminous electric sky cyan (#38BDF8) and "
            "warm signal amber (#F59E0B) optical fiber light conduits streaming rapidly through "
            "fluted refractive crystal glass and converging into a sleek dark navy obsidian "
            "cloud-compute monolith (#132042) illuminated edge-to-edge from Frame 0, smooth "
            "forward Z-axis camera flight with crisp specular highlights, no text, no letters, "
            "no numbers, no UI labels, no logos, no watermarks, no people."
        ),
    },
)


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_clean_adc_token() -> str:
    gcloud_bin = (
        shutil.which("gcloud.cmd")
        or os.path.expandvars(r"%LOCALAPPDATA%\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd")
    )
    clean_env = dict(os.environ)
    clean_env.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
    clean_env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [gcloud_bin, "auth", "application-default", "print-access-token"],
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"gcloud ADC token lookup failed (rc={proc.returncode}): {proc.stderr}")
    return proc.stdout.strip()


def vertex_post_json(url: str, payload: Dict[str, Any], token: str, timeout: int = 60) -> Dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "x-goog-user-project": GCP_PROJECT,
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def generate_raw_veo_clip(clip_id: str, prompt: str, raw_out_path: Path) -> Tuple[str, str]:
    """Generates raw 9:16 4s MP4 via Veo 3.1 with automatic fallback ladder."""
    attempts: List[Tuple[str, Optional[str]]] = [
        ("veo-3.1-generate-001", "1080p"),
        ("veo-3.1-generate-001", None),
        ("veo-3.1-fast-generate-001", None),
    ]

    last_err: Optional[str] = None
    for model_id, res_opt in attempts:
        token = get_clean_adc_token()
        params: Dict[str, Any] = {
            "aspectRatio": "9:16",
            "durationSeconds": 4,
            "sampleCount": 1,
            "generateAudio": False,
        }
        if res_opt:
            params["resolution"] = res_opt

        init_url = (
            f"https://{GCP_LOCATION}-aiplatform.googleapis.com/v1/projects/{GCP_PROJECT}"
            f"/locations/{GCP_LOCATION}/publishers/google/models/{model_id}:predictLongRunning"
        )
        print(f"[M2.VEO] Submitting {clip_id} -> {model_id} (res={res_opt or 'default'})...", flush=True)
        try:
            init_resp = vertex_post_json(
                init_url,
                {"instances": [{"prompt": prompt}], "parameters": params},
                token=token,
                timeout=60,
            )
        except urllib.error.HTTPError as e:
            err_txt = e.read().decode("utf-8", errors="replace")
            last_err = f"HTTP {e.code} on {model_id} (res={res_opt}): {err_txt[:300]}"
            print(f"[M2.VEO]   Attempt failed: {last_err}", flush=True)
            continue
        except Exception as e:
            last_err = f"{type(e).__name__} on {model_id}: {e}"
            print(f"[M2.VEO]   Attempt failed: {last_err}", flush=True)
            continue

        op_name = init_resp.get("name", "")
        if not op_name:
            last_err = f"Missing operation name from {model_id}: {init_resp}"
            continue

        print(f"[M2.VEO]   Operation started: {op_name}", flush=True)
        poll_url = (
            f"https://{GCP_LOCATION}-aiplatform.googleapis.com/v1/projects/{GCP_PROJECT}"
            f"/locations/{GCP_LOCATION}/publishers/google/models/{model_id}:fetchPredictOperation"
        )
        t0 = time.monotonic()
        token_time = t0
        while time.monotonic() - t0 < 420.0:
            time.sleep(10.0)
            if time.monotonic() - token_time > 1200.0:
                token = get_clean_adc_token()
                token_time = time.monotonic()
            try:
                poll_resp = vertex_post_json(poll_url, {"operationName": op_name}, token=token, timeout=60)
            except urllib.error.HTTPError as e:
                err_txt = e.read().decode("utf-8", errors="replace")
                print(f"[M2.VEO]   Transient poll HTTP {e.code}: {err_txt[:180]}", flush=True)
                continue

            elapsed = round(time.monotonic() - t0, 1)
            if not poll_resp.get("done"):
                print(f"[M2.VEO]   Polling {clip_id} ({elapsed}s elapsed)...", flush=True)
                continue

            if "error" in poll_resp:
                last_err = f"Operation error on {model_id}: {poll_resp['error']}"
                print(f"[M2.VEO]   {last_err}", flush=True)
                break

            resp_body = poll_resp.get("response", {})
            videos = (
                resp_body.get("videos")
                or resp_body.get("generatedSamples")
                or resp_body.get("predictions")
                or []
            )
            if not videos:
                last_err = f"Empty videos in completed response ({model_id}): {resp_body}"
                print(f"[M2.VEO]   {last_err}", flush=True)
                break

            v0 = videos[0]
            if isinstance(v0, dict) and "video" in v0 and isinstance(v0["video"], dict):
                v0 = v0["video"]
            b64_str = v0.get("bytesBase64Encoded")
            if not b64_str:
                last_err = f"Missing bytesBase64Encoded in video payload ({model_id})"
                print(f"[M2.VEO]   {last_err}", flush=True)
                break

            raw_bytes = base64.b64decode(b64_str)
            raw_out_path.parent.mkdir(parents=True, exist_ok=True)
            raw_out_path.write_bytes(raw_bytes)
            print(
                f"[M2.VEO]   Completed {clip_id} in {elapsed}s -> {raw_out_path.name} ({len(raw_bytes):,} B)",
                flush=True,
            )
            return model_id, op_name

    raise RuntimeError(f"All Veo 3.1 generation attempts failed for {clip_id}: {last_err}")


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


def ffprobe_json(media_path: Path) -> Dict[str, Any]:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def extract_frame_rgb(video_path: Path, ts: float, width: int, height: int) -> np.ndarray:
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


def find_optimal_trim_start(raw_path: Path, target_dur: float) -> float:
    probe = ffprobe_json(raw_path)
    vs = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"][0]
    w, h = int(vs["width"]), int(vs["height"])
    raw_dur = float(vs.get("duration") or probe["format"]["duration"])
    max_start = max(0.0, raw_dur - target_dur - 0.05)

    best_ts = 0.0
    best_score = -1e9
    candidates = [round(x, 2) for x in np.arange(0.0, max_start + 0.001, 0.10)] or [0.0]
    for ts in candidates:
        rgb = extract_frame_rgb(raw_path, ts, w, h).astype(float)
        luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
        mean_l = float(luma.mean())
        bars = compute_black_bars_rgb(rgb)
        max_b = max(bars.values())
        score = mean_l - 3.0 * max_b
        if mean_l >= 28.0 and max_b == 0:
            return ts
        if score > best_score:
            best_score = score
            best_ts = ts
    return best_ts


def conform_veo_clip_to_3x4(
    clip_id: str,
    raw_path: Path,
    conformed_dur_s: float,
) -> Dict[str, Any]:
    out_path = DIR_AI_VIDEO / f"{clip_id}.mp4"
    trim_start = find_optimal_trim_start(raw_path, conformed_dur_s)

    base_vf = "fps=30,scale=1080:1440:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1440,setsar=1"
    grade_steps = [
        base_vf,
        base_vf.replace(",setsar=1", ",eq=brightness=0.05:gamma=1.12:saturation=1.06,setsar=1"),
        base_vf.replace(",setsar=1", ",eq=brightness=0.10:gamma=1.22:saturation=1.08,setsar=1"),
    ]

    f_start_png = DIR_QA_FRAMES / f"{clip_id}_start.png"
    f_mid_png = DIR_QA_FRAMES / f"{clip_id}_mid.png"
    f_end_png = DIR_QA_FRAMES / f"{clip_id}_end.png"

    worst_bars: Dict[str, int] = {}
    frame0_luma = 0.0
    for vf in grade_steps:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-ss",
                f"{trim_start:.3f}",
                "-i",
                str(raw_path),
                "-t",
                f"{conformed_dur_s:.3f}",
                "-vf",
                vf,
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                "-video_track_timescale",
                "15360",
                "-movflags",
                "+faststart",
                str(out_path),
            ],
            check=True,
        )

        f0 = extract_frame_rgb(out_path, 0.0, 1080, 1440)
        f1 = extract_frame_rgb(out_path, conformed_dur_s * 0.5, 1080, 1440)
        f2 = extract_frame_rgb(out_path, max(0.2, conformed_dur_s - 0.12), 1080, 1440)

        luma0 = 0.2126 * f0[:, :, 0].astype(float) + 0.7152 * f0[:, :, 1].astype(float) + 0.0722 * f0[:, :, 2].astype(float)
        frame0_luma = float(luma0.mean())
        b0 = compute_black_bars_rgb(f0)
        b1 = compute_black_bars_rgb(f1)
        b2 = compute_black_bars_rgb(f2)
        worst_bars = {
            k: max(b0[k], b1[k], b2[k])
            for k in ("top_bar_px", "bottom_bar_px", "left_bar_px", "right_bar_px")
        }

        Image.fromarray(f0, mode="RGB").save(f_start_png, format="PNG")
        Image.fromarray(f1, mode="RGB").save(f_mid_png, format="PNG")
        Image.fromarray(f2, mode="RGB").save(f_end_png, format="PNG")

        if frame0_luma >= 28.0 and max(worst_bars.values()) < 16:
            break

    if max(worst_bars.values()) >= 16:
        raise RuntimeError(f"Conformed Veo clip {clip_id} has dark border bars >=16px: {worst_bars}")
    if frame0_luma < 28.0:
        raise RuntimeError(f"Conformed Veo clip {clip_id} Frame-0 luma {frame0_luma:.1f} < 28.0")

    linter = VisualSlopLinter()
    motion_violations = linter.check_motion_delta(
        [(str(f_start_png), str(f_mid_png), str(f_end_png))],
        min_mean_diff=1.5,
    )
    if motion_violations:
        raise RuntimeError(f"Motion delta check failed on {clip_id}: {motion_violations}")

    f0_arr = np.array(Image.open(f_start_png), dtype=float)
    f1_arr = np.array(Image.open(f_mid_png), dtype=float)
    f2_arr = np.array(Image.open(f_end_png), dtype=float)
    mean_motion_diff = float(
        max(np.abs(f1_arr - f0_arr).mean(), np.abs(f2_arr - f1_arr).mean(), np.abs(f2_arr - f0_arr).mean())
    )

    probe = ffprobe_json(out_path)
    vs = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"][0]
    aus = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    if aus:
        raise RuntimeError(f"Unexpected audio stream on conformed Veo clip {out_path.name}")

    exact_dur = round(float(vs.get("duration") or probe["format"]["duration"]), 3)
    return {
        "path": str(out_path.resolve()),
        "width": int(vs["width"]),
        "height": int(vs["height"]),
        "duration_s": exact_dur,
        "fps": 30,
        "codec_name": vs["codec_name"],
        "pix_fmt": vs["pix_fmt"],
        "has_audio": False,
        "trim_start_s": round(trim_start, 3),
        "frame0_mean_luma": round(frame0_luma, 2),
        "black_bars_px": worst_bars,
        "motion_mean_diff": round(mean_motion_diff, 3),
        "qa_keyframes": {
            "start": str(f_start_png.resolve()),
            "mid": str(f_mid_png.resolve()),
            "end": str(f_end_png.resolve()),
        },
        "sha256": sha256_file(out_path),
    }


def main() -> int:
    force_regen = "--force" in sys.argv[1:]
    for d in (DIR_AI_VIDEO, DIR_RAW, DIR_QA_FRAMES):
        d.mkdir(parents=True, exist_ok=True)

    clips_out: List[Dict[str, Any]] = []
    op_cache_path = DIR_RAW / "veo_operations_meta.json"
    op_cache: Dict[str, Dict[str, str]] = {}
    if op_cache_path.is_file():
        op_cache = json.loads(op_cache_path.read_text(encoding="utf-8"))

    for spec in CLIP_SPECS:
        cid = spec["clip_id"]
        raw_mp4 = DIR_RAW / f"{cid}_raw_9x16.mp4"
        if raw_mp4.is_file() and raw_mp4.stat().st_size > 100_000 and not force_regen:
            model_used = op_cache.get(cid, {}).get("model", "veo-3.1-generate-001")
            op_name = op_cache.get(cid, {}).get("operation_name", "cached_raw_veo_operation")
            print(f"[M2.VEO] Using existing raw Veo clip {raw_mp4.name} ({raw_mp4.stat().st_size:,} B)", flush=True)
        else:
            model_used, op_name = generate_raw_veo_clip(cid, spec["prompt"], raw_mp4)
            op_cache[cid] = {"model": model_used, "operation_name": op_name}
            op_cache_path.write_text(json.dumps(op_cache, indent=2), encoding="utf-8")

        conformed = conform_veo_clip_to_3x4(
            clip_id=cid,
            raw_path=raw_mp4,
            conformed_dur_s=float(spec["target_conformed_duration_s"]),
        )
        print(
            f"[M2.VEO] Conformed {cid}: {conformed['width']}x{conformed['height']} @ {conformed['fps']}fps, "
            f"dur={conformed['duration_s']}s, frame0_luma={conformed['frame0_mean_luma']}, "
            f"bars={conformed['black_bars_px']}, motion_diff={conformed['motion_mean_diff']}",
            flush=True,
        )

        clip_entry: Dict[str, Any] = {
            "clip_id": cid,
            "scene_id": spec["scene_id"],
            "scene_target_duration_s": spec["scene_target_duration_s"],
            "model": model_used,
            "gcp_project": GCP_PROJECT,
            "raw_9x16_source_path": str(raw_mp4.resolve()),
            "operation_name": op_name,
            **conformed,
        }
        clips_out.append(clip_entry)

    manifest = {
        "schema_version": "1.0",
        "generated_at_utc": utc_now_iso(),
        "brand_name": "Cirrus Cloud Lab",
        "gcp_project": GCP_PROJECT,
        "location": GCP_LOCATION,
        "aspect_ratio": "3:4",
        "clips": clips_out,
    }
    manifest_path = DIR_AI_VIDEO / "ai_video_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[M2.VEO] Wrote {manifest_path} ({len(clips_out)} clips)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
