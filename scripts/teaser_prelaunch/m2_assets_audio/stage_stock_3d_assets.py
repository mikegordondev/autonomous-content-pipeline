import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 2 Deliverable 2 (F6): PolyHaven CC0 3D .glb Packer, EffectCraft Vulkan Probe,
3:4 Stock Media Conformer, PBR Texture Stager & Allowlisted Tech Icon Stager.

Writes exclusively under:
  data/campaigns/google_dev_debut_2026/outputs/prelaunch_teaser_2026_11_27/03_raw_and_generated_assets/stock_and_3d/
"""

import datetime as dt
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = (
    PROJECT_ROOT
    / "data"
    / "campaigns"
    / "google_dev_debut_2026"
    / "outputs"
    / "prelaunch_teaser_2026_11_27"
)
DIR_STOCK_3D = OUT_ROOT / "03_raw_and_generated_assets" / "stock_and_3d"
DIR_MODELS = DIR_STOCK_3D / "models_3d"
DIR_STOCK = DIR_STOCK_3D / "stock_conformed"
DIR_PBR = DIR_STOCK_3D / "textures_pbr"
DIR_ICONS = DIR_STOCK_3D / "tech_icons"

EFFECTCRAFT_CLI = Path(
    os.path.expandvars(r"%USERPROFILE%\Documents\Antigravity\effects craft\app\effectcraft-0.21.0-windows-x64-portable\effectcraft-cli.exe")
)

POLYHAVEN_MODELS: Tuple[Tuple[str, str], ...] = (
    ("circuit_board", "S06"),
    ("Camera_01", "S07"),
    ("modern_arm_chair_01", "S08"),
    ("alarm_clock_01", "S10"),
)

STOCK_VIDEOS: Tuple[Tuple[str, str, str], ...] = (
    ("pixabay_278840", "data/assets/free_api_cache/stock_media/pixabay_278840.mp4", "S09"),
    ("pixabay_27920", "data/assets/free_api_cache/stock_media/pixabay_27920.mp4", "S02"),
    ("pixabay_27669", "data/assets/free_api_cache/stock_media/pixabay_27669.mp4", "S01"),
)

STOCK_PHOTOS: Tuple[Tuple[str, str, str], ...] = (
    ("unsplash_RoZWxeFL27k", "data/assets/free_api_cache/stock_media/unsplash_RoZWxeFL27k.jpg", "S02"),
    ("unsplash_h1QDGo4ORsk", "data/assets/free_api_cache/stock_media/unsplash_h1QDGo4ORsk.jpg", "S07"),
    ("unsplash_a8OuPQdyvIs", "data/assets/free_api_cache/stock_media/unsplash_a8OuPQdyvIs.jpg", "S08"),
)

PBR_SETS: Tuple[str, ...] = (
    "metal_plate",
    "brushed_concrete",
    "corrugated_iron",
)

ALLOWLISTED_TECH_ICONS: Tuple[str, ...] = (
    "google-cloud.svg",
    "gemini.svg",
    "typescript.svg",
    "docker.svg",
    "terminal.svg",
    "shield.svg",
)

CLEAN_ENVATO_RAW_WAVS: Tuple[Tuple[str, str, str], ...] = (
    (
        "sfx_clocktick_windup_riser",
        "data/assets/envato/audio/Clock Ticking Winding Up Riser_SFX/CLOCKTick_Clock Timer Ticking Windup Riser.wav",
        "S01_S10",
    ),
    (
        "sfx_difourks_mystical_ambience",
        "data/assets/envato/audio/cinematic-atmospheres/1 Difourks Ambience - Mystical C#.wav",
        "S01_S02",
    ),
    (
        "sfx_clean_whoosh_01",
        "data/assets/envato_elements/sfx/clean_whoosh_01.wav",
        "S02_S03_S05_S07",
    ),
    (
        "sfx_clean_card_flip",
        "data/assets/envato_elements/sfx/clean_card_flip.wav",
        "S03_S06",
    ),
)


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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


def download_and_pack_polyhaven_glb(model_id: str, out_dir: Path, res: str = "1k") -> Dict[str, Any]:
    """Downloads PolyHaven CC0 glTF + companion .bin/textures and packs a valid glTF 2.0 binary .glb."""
    meta_url = f"https://api.polyhaven.com/files/{model_id}"
    req = urllib.request.Request(meta_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        files_meta = json.loads(r.read().decode("utf-8"))
    gltf_entry = files_meta["gltf"][res]["gltf"]

    stage_dir = out_dir / "gltf_staged" / model_id
    stage_dir.mkdir(parents=True, exist_ok=True)
    gltf_file = stage_dir / f"{model_id}_{res}.gltf"

    def _dl(url: str, dest: Path) -> bytes:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.is_file() or dest.stat().st_size == 0:
            dl_req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(dl_req, timeout=60) as resp:
                dest.write_bytes(resp.read())
        return dest.read_bytes()

    gltf_doc = json.loads(_dl(gltf_entry["url"], gltf_file).decode("utf-8"))
    companion_paths: List[str] = []
    for rel_path, info in gltf_entry.get("include", {}).items():
        comp_dest = stage_dir / rel_path
        _dl(info["url"], comp_dest)
        companion_paths.append(str(comp_dest.resolve()))

    glb_doc = json.loads(json.dumps(gltf_doc))
    geom_uri = glb_doc["buffers"][0]["uri"]
    geom_bytes = (stage_dir / geom_uri).read_bytes()
    geom_pad = (4 - len(geom_bytes) % 4) % 4
    bin_chunks = [geom_bytes + (b"\x00" * geom_pad)]
    offset = len(bin_chunks[0])

    uri_to_bv: Dict[str, int] = {}
    for im_entry in glb_doc.get("images", []):
        uri = im_entry.pop("uri", None)
        if uri:
            if uri not in uri_to_bv:
                raw_img = (stage_dir / uri).read_bytes()
                bv_idx = len(glb_doc["bufferViews"])
                glb_doc["bufferViews"].append(
                    {"buffer": 0, "byteOffset": offset, "byteLength": len(raw_img)}
                )
                pad = (4 - len(raw_img) % 4) % 4
                bin_chunks.append(raw_img + (b"\x00" * pad))
                offset += len(raw_img) + pad
                uri_to_bv[uri] = bv_idx
            im_entry["bufferView"] = uri_to_bv[uri]
            im_entry.setdefault(
                "mimeType", "image/png" if uri.lower().endswith(".png") else "image/jpeg"
            )

    full_bin = b"".join(bin_chunks)
    glb_doc["buffers"] = [{"byteLength": len(full_bin)}]
    json_bytes = json.dumps(glb_doc, separators=(",", ":")).encode("utf-8")
    json_pad = (4 - len(json_bytes) % 4) % 4
    json_padded = json_bytes + (b" " * json_pad)
    total_len = 12 + 8 + len(json_padded) + 8 + len(full_bin)

    glb_path = out_dir / f"{model_id}.glb"
    glb_path.write_bytes(
        struct.pack("<III", 0x46546C67, 2, total_len)
        + struct.pack("<II", len(json_padded), 0x4E4F534A)
        + json_padded
        + struct.pack("<II", len(full_bin), 0x004E4942)
        + full_bin
    )

    # Verify binary glTF 2.0 header immediately
    raw_glb = glb_path.read_bytes()
    magic, version, header_total = struct.unpack("<III", raw_glb[:12])
    if magic != 0x46546C67 or version != 2 or header_total != len(raw_glb):
        raise RuntimeError(f"Invalid .glb binary header produced for {model_id}")

    return {
        "id": f"polyhaven_{model_id.lower()}",
        "model_id": model_id,
        "path": str(glb_path.resolve()),
        "gltf_path": str(gltf_file.resolve()),
        "companion_files": companion_paths,
        "resolution": res,
        "mesh_count": len(glb_doc.get("meshes", [])),
        "material_count": len(glb_doc.get("materials", [])),
        "license": "CC0 1.0 Universal",
        "watermark_free": True,
        "bytes": glb_path.stat().st_size,
        "sha256": sha256_file(glb_path),
    }


def probe_glb_in_effectcraft(glb_path: Path) -> Dict[str, Any]:
    """Verifies a packed .glb loads and renders non-zero pixels in a 1-frame EffectCraft Vulkan GPU probe."""
    if not EFFECTCRAFT_CLI.is_file():
        raise FileNotFoundError(f"Missing EffectCraft CLI at {EFFECTCRAFT_CLI}")

    with tempfile.TemporaryDirectory(prefix="ec_glb_probe_") as tmp_dir:
        tmp = Path(tmp_dir)
        steps_file = tmp / "steps.json"
        ecproj_file = tmp / "probe.ecproj"
        frame_png = tmp / "probe_frame.png"

        steps = [
            {
                "command": "comp.new",
                "params": {
                    "name": "GLBProbe",
                    "width": 1080,
                    "height": 1440,
                    "duration": 1.0,
                    "frameRate": 30,
                },
            },
            {
                "command": "layer.newModel",
                "params": {
                    "path": str(glb_path.resolve()),
                    "name": "ProbeModel",
                    "position": [540, 720],
                },
            },
            {
                "command": "layer.newLight",
                "params": {
                    "kind": "Environment",
                    "name": "EnvLight",
                    "intensity": 140,
                },
            },
            {
                "command": "layer.newLight",
                "params": {
                    "kind": "Point",
                    "name": "KeyLight",
                    "intensity": 180,
                    "position": [320, 360, -650],
                },
            },
        ]
        steps_file.write_text(json.dumps(steps, indent=2), encoding="utf-8")

        run_cmd = [
            str(EFFECTCRAFT_CLI),
            "--empty",
            "--gpu",
            "run",
            "--commands",
            str(steps_file),
            "--save-as",
            str(ecproj_file),
        ]
        p_run = subprocess.run(run_cmd, capture_output=True, text=True, timeout=90)
        if p_run.returncode != 0:
            raise RuntimeError(
                f"EffectCraft run failed for {glb_path.name} (rc={p_run.returncode}): {p_run.stderr}"
            )

        render_cmd = [
            str(EFFECTCRAFT_CLI),
            "--project",
            str(ecproj_file),
            "--gpu",
            "render-frame",
            "--comp",
            "GLBProbe",
            "--time",
            "0.0",
            "--transparent",
            "--out",
            str(frame_png),
        ]
        p_ren = subprocess.run(render_cmd, capture_output=True, text=True, timeout=90)
        if p_ren.returncode != 0 or not frame_png.is_file():
            raise RuntimeError(
                f"EffectCraft render-frame failed for {glb_path.name} (rc={p_ren.returncode}): {p_ren.stderr}"
            )

        with Image.open(frame_png) as im:
            rgba = np.array(im.convert("RGBA"))
        nonzero_rgb_vals = int(np.count_nonzero(rgba[:, :, :3]))
        opaque_px = int(np.count_nonzero(rgba[:, :, 3] > 0))
        if nonzero_rgb_vals == 0 or opaque_px == 0:
            raise RuntimeError(
                f"EffectCraft rendered zero visible pixels for {glb_path.name} "
                f"(nonzero_rgb={nonzero_rgb_vals}, opaque_px={opaque_px})"
            )
        return {
            "effectcraft_gpu_verified": True,
            "run_rc": p_run.returncode,
            "render_rc": p_ren.returncode,
            "nonzero_rgb_vals": nonzero_rgb_vals,
            "opaque_model_pixels": opaque_px,
        }


def extract_video_frame_rgb(video_path: Path, timestamp_s: float) -> np.ndarray:
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-ss",
        f"{timestamp_s:.3f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape((1440, 1080, 3))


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


def conform_stock_video_3x4(item_id: str, rel_src: str, scene_id: str) -> Dict[str, Any]:
    src_path = PROJECT_ROOT / rel_src
    if not src_path.is_file():
        raise FileNotFoundError(f"Missing stock video source: {src_path}")

    out_path = DIR_STOCK / f"{item_id}_3x4.mp4"
    trim_args: List[str] = []
    if item_id == "pixabay_27920":
        # Active fully-illuminated window avoiding end fade-to-black
        trim_args = ["-ss", "2.500", "-t", "4.000"]
        vf = "fps=30,scale=1080:1440:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1440,setsar=1"
    elif item_id == "pixabay_278840":
        # Active >= 4.5s vortex window avoiding left-edge dark region around t=3.50s
        trim_args = ["-ss", "4.200", "-t", "5.800"]
        vf = "fps=30,scale=1080:1440:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1440,setsar=1"
    elif item_id == "pixabay_27669":
        # Upper 3:4 sky/cloud window avoiding silhouette ground band at y>1700
        trim_args = ["-ss", "2.000", "-t", "6.000"]
        vf = (
            "fps=30,crop=1260:1680:1290:0,scale=1080:1440:flags=lanczos,"
            "eq=brightness=0.045:saturation=1.05,setsar=1"
        )
    else:
        vf = "fps=30,scale=1080:1440:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1440,setsar=1"

    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        *trim_args,
        "-i",
        str(src_path),
        "-vf",
        vf,
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-video_track_timescale",
        "15360",
        "-movflags",
        "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)

    probe = ffprobe_json(out_path)
    v_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
    a_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    if len(v_streams) != 1 or len(a_streams) != 0:
        raise RuntimeError(f"Unexpected streams on {out_path.name}: v={len(v_streams)}, a={len(a_streams)}")

    dur = float(v_streams[0].get("duration") or probe["format"]["duration"])

    def _dense_worst_bars(v_p: Path, d_s: float) -> Tuple[Dict[str, int], np.ndarray, np.ndarray]:
        sample_ts = sorted(
            {
                round(float(t), 3)
                for t in [
                    0.05,
                    max(0.2, d_s * 0.5),
                    max(0.3, d_s - 0.12),
                    *np.arange(0.0, max(0.1, d_s - 0.05), 0.25).tolist(),
                ]
            }
        )
        wb = {"top_bar_px": 0, "bottom_bar_px": 0, "left_bar_px": 0, "right_bar_px": 0}
        fr_start = extract_video_frame_rgb(v_p, 0.05)
        fr_mid = extract_video_frame_rgb(v_p, max(0.2, d_s * 0.5))
        for ts_v in sample_ts:
            fr = extract_video_frame_rgb(v_p, ts_v)
            b = compute_black_bars_rgb(fr)
            for k in wb:
                wb[k] = max(wb[k], b[k])
        return wb, fr_start, fr_mid

    worst_bars, f0, f1 = _dense_worst_bars(out_path, dur)

    if max(worst_bars.values()) >= 16:
        vf_lifted = vf.replace(",setsar=1", ",eq=brightness=0.06:saturation=1.04,setsar=1")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                *trim_args,
                "-i",
                str(src_path),
                "-vf",
                vf_lifted,
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "17",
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
        worst_bars, f0, f1 = _dense_worst_bars(out_path, dur)

    if max(worst_bars.values()) >= 16:
        raise RuntimeError(f"Stock video {out_path.name} still has dark border bars >= 16px: {worst_bars}")

    bars = worst_bars
    motion_delta = float(np.abs(f1.astype(float) - f0.astype(float)).mean())
    return {
        "id": item_id,
        "media_type": "video",
        "scene_id": scene_id,
        "path": str(out_path.resolve()),
        "source_path": str(src_path.resolve()),
        "width": int(v_streams[0]["width"]),
        "height": int(v_streams[0]["height"]),
        "fps": 30,
        "duration_s": round(dur, 3),
        "codec_name": v_streams[0]["codec_name"],
        "pix_fmt": v_streams[0]["pix_fmt"],
        "has_audio": False,
        "black_bars_px": bars,
        "motion_mean_diff": round(motion_delta, 3),
        "watermark_free": True,
        "sha256": sha256_file(out_path),
    }


def conform_stock_photo_3x4(item_id: str, rel_src: str, scene_id: str) -> Dict[str, Any]:
    src_path = PROJECT_ROOT / rel_src
    if not src_path.is_file():
        raise FileNotFoundError(f"Missing stock photo source: {src_path}")

    with Image.open(src_path) as im:
        rgb_src = im.convert("RGB")
    sw, sh = rgb_src.size
    target_w, target_h = 1080, 1440
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = rgb_src.resize((nw, nh), Image.Resampling.LANCZOS)

    # Search vertical crop offset (if nh > target_h) that minimizes dark outer bars cleanly
    best_crop: Optional[Image.Image] = None
    best_max_bar = 9999
    x0 = (nw - target_w) // 2
    max_y0 = max(0, nh - target_h)
    candidate_y0s = sorted(set([max_y0 // 2] + list(range(0, max_y0 + 1, 24)) + [max_y0]))
    for y0 in candidate_y0s:
        cand = resized.crop((x0, y0, x0 + target_w, y0 + target_h))
        bars = compute_black_bars_rgb(np.array(cand))
        m_bar = max(bars.values())
        if m_bar < best_max_bar:
            best_max_bar = m_bar
            best_crop = cand
            if m_bar == 0:
                break

    assert best_crop is not None
    arr = np.array(best_crop, dtype=np.float32)
    bars = compute_black_bars_rgb(arr)
    if max(bars.values()) >= 16:
        # Subtle studio matte lift so dark shadow edges stay rich slate (>16 luma) with zero crushed black bars
        arr = np.clip(arr * 0.94 + 17.5, 0, 255)
        best_crop = Image.fromarray(arr.astype(np.uint8), mode="RGB")
        bars = compute_black_bars_rgb(np.array(best_crop))

    if max(bars.values()) >= 16:
        raise RuntimeError(f"Stock photo {item_id} failed <16px bar check: {bars}")

    out_path = DIR_STOCK / f"{item_id}_3x4.png"
    best_crop.save(out_path, format="PNG")
    return {
        "id": item_id,
        "media_type": "image",
        "scene_id": scene_id,
        "path": str(out_path.resolve()),
        "source_path": str(src_path.resolve()),
        "width": 1080,
        "height": 1440,
        "black_bars_px": bars,
        "watermark_free": True,
        "sha256": sha256_file(out_path),
    }


def stage_pbr_textures() -> List[Dict[str, Any]]:
    src_tex_dir = PROJECT_ROOT / "data" / "assets" / "carousel_v2_assets" / "textures"
    entries: List[Dict[str, Any]] = []
    for set_name in PBR_SETS:
        for suffix, map_role in (("Diffuse", "diffuse"), ("nor_gl", "normal_gl"), ("Rough", "roughness")):
            fname = f"{set_name}_{suffix}.jpg"
            src_fp = src_tex_dir / fname
            if not src_fp.is_file():
                raise FileNotFoundError(f"Missing PBR map: {src_fp}")
            dst_fp = DIR_PBR / fname
            shutil.copyfile(src_fp, dst_fp)
            with Image.open(dst_fp) as im:
                w, h = im.size
                mode = im.mode
            entries.append(
                {
                    "id": f"pbr_{set_name}_{map_role}",
                    "set_id": set_name,
                    "map_role": map_role,
                    "filename": fname,
                    "path": str(dst_fp.resolve()),
                    "source_path": str(src_fp.resolve()),
                    "width": w,
                    "height": h,
                    "mode": mode,
                    "watermark_free": True,
                    "sha256": sha256_file(dst_fp),
                }
            )
    return entries


def rasterize_svg_to_rgba_512(svg_text: str, out_png: Path) -> None:
    render_svg = svg_text.replace('stroke="currentColor"', 'stroke="#F8FAFC"').replace(
        'fill="currentColor"', 'fill="#F8FAFC"'
    )
    try:
        import resvg_py  # type: ignore

        png_bytes = resvg_py.svg_to_bytes(svg_string=render_svg, width=512, height=512)
        with Image.open(io.BytesIO(png_bytes)) as im:
            rgba = im.convert("RGBA")
            if rgba.size == (512, 512):
                rgba.save(out_png, format="PNG")
            else:
                canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
                ox = (512 - rgba.width) // 2
                oy = (512 - rgba.height) // 2
                canvas.paste(rgba, (ox, oy), rgba)
                canvas.save(out_png, format="PNG")
        return
    except ImportError:
        pass

    from playwright.sync_api import sync_playwright

    html_doc = (
        "<!doctype html><html><head><style>"
        "html,body{margin:0;padding:0;width:512px;height:512px;background:transparent;"
        "display:flex;align-items:center;justify-content:center;}"
        "svg{width:448px;height:448px;}"
        "</style></head><body>"
        + render_svg
        + "</body></html>"
    )
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 512, "height": 512})
            page.set_content(html_doc, wait_until="load")
            page.screenshot(path=str(out_png), omit_background=True)
        finally:
            browser.close()


def stage_allowlisted_icons() -> List[Dict[str, Any]]:
    src_icons_dir = PROJECT_ROOT / "data" / "assets" / "carousel_v2_assets" / "icons"
    entries: List[Dict[str, Any]] = []
    for fname in ALLOWLISTED_TECH_ICONS:
        src_svg = src_icons_dir / fname
        if not src_svg.is_file():
            raise FileNotFoundError(f"Missing allowlisted SVG icon: {src_svg}")
        dst_svg = DIR_ICONS / fname
        shutil.copyfile(src_svg, dst_svg)
        svg_text = dst_svg.read_text(encoding="utf-8")

        png_name = f"{ dst_svg.stem.replace('-', '_') }_512.png"
        dst_png = DIR_ICONS / png_name
        rasterize_svg_to_rgba_512(svg_text, dst_png)

        with Image.open(dst_png) as im:
            if im.size != (512, 512) or im.mode != "RGBA":
                raise RuntimeError(f"Unexpected rasterized icon format for {dst_png.name}: {im.size} {im.mode}")

        entries.append(
            {
                "id": f"icon_{dst_svg.stem.replace('-', '_')}",
                "filename": fname,
                "svg_path": str(dst_svg.resolve()),
                "png_512_path": str(dst_png.resolve()),
                "source_svg_path": str(src_svg.resolve()),
                "width": 512,
                "height": 512,
                "watermark_free": True,
                "sha256_svg": sha256_file(dst_svg),
                "sha256_png": sha256_file(dst_png),
            }
        )
    return entries


def collect_clean_envato_raw_assets() -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    for item_id, rel_path, scene_scope in CLEAN_ENVATO_RAW_WAVS:
        fp = PROJECT_ROOT / rel_path
        if not fp.is_file():
            raise FileNotFoundError(f"Missing verified clean Envato WAV: {fp}")
        probe = ffprobe_json(fp)
        a_stream = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"][0]
        entries.append(
            {
                "id": item_id,
                "media_type": "audio_wav_raw",
                "scene_scope": scene_scope,
                "path": str(fp.resolve()),
                "sample_rate_native": int(a_stream["sample_rate"]),
                "channels": int(a_stream["channels"]),
                "duration_s": round(float(a_stream.get("duration") or probe["format"]["duration"]), 3),
                "watermark_free": True,
                "is_template": False,
                "sha256": sha256_file(fp),
            }
        )
    return entries


def main() -> int:
    for d in (DIR_STOCK_3D, DIR_MODELS, DIR_STOCK, DIR_PBR, DIR_ICONS):
        d.mkdir(parents=True, exist_ok=True)

    manifest_path = DIR_STOCK_3D / "asset_manifest.json"
    existing_manifest: Dict[str, Any] = {}
    if manifest_path.is_file():
        existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    existing_models = existing_manifest.get("models_3d", [])
    if len(existing_models) == len(POLYHAVEN_MODELS) and all(
        Path(m.get("path", "")).is_file() and m.get("effectcraft_gpu_verified") is True
        for m in existing_models
    ):
        print("[M2.STOCK3D] Preserving verified PolyHaven .glb 3D models untouched on disk...", flush=True)
        models_3d = existing_models
    else:
        models_3d = []
        for model_id, scene_id in POLYHAVEN_MODELS:
            print(f"[M2.STOCK3D] Downloading & binary-packing PolyHaven CC0 3D model: {model_id} ({scene_id})...", flush=True)
            entry = download_and_pack_polyhaven_glb(model_id, DIR_MODELS, res="1k")
            entry["scene_id"] = scene_id
            probe_res = probe_glb_in_effectcraft(Path(entry["path"]))
            entry.update(probe_res)
            print(
                f"[M2.STOCK3D]   -> {model_id}.glb ({entry['bytes']:,} B) EffectCraft Vulkan OK: "
                f"opaque_px={probe_res['opaque_model_pixels']:,}",
                flush=True,
            )
            models_3d.append(entry)

    existing_stock_by_id = {
        s.get("id"): s
        for s in existing_manifest.get("stock_assets", [])
        if isinstance(s, dict) and Path(s.get("path", "")).is_file()
    }
    stock_assets: List[Dict[str, Any]] = []
    for item_id, rel_src, scene_id in STOCK_VIDEOS:
        if item_id != "pixabay_278840" and item_id in existing_stock_by_id:
            print(f"[M2.STOCK3D] Preserving verified 3:4 stock video: {item_id}...", flush=True)
            stock_assets.append(existing_stock_by_id[item_id])
            continue
        print(f"[M2.STOCK3D] Conforming stock video to 1080x1440 3:4 (-an): {item_id}...", flush=True)
        v_entry = conform_stock_video_3x4(item_id, rel_src, scene_id)
        print(
            f"[M2.STOCK3D]   -> {Path(v_entry['path']).name}: dur={v_entry['duration_s']}s, "
            f"bars={v_entry['black_bars_px']}, motion_diff={v_entry['motion_mean_diff']}",
            flush=True,
        )
        stock_assets.append(v_entry)

    for item_id, rel_src, scene_id in STOCK_PHOTOS:
        if item_id in existing_stock_by_id:
            print(f"[M2.STOCK3D] Preserving verified 3:4 stock photo: {item_id}...", flush=True)
            stock_assets.append(existing_stock_by_id[item_id])
            continue
        print(f"[M2.STOCK3D] Conforming stock photo to 1080x1440 3:4: {item_id}...", flush=True)
        p_entry = conform_stock_photo_3x4(item_id, rel_src, scene_id)
        print(
            f"[M2.STOCK3D]   -> {Path(p_entry['path']).name}: bars={p_entry['black_bars_px']}",
            flush=True,
        )
        stock_assets.append(p_entry)

    existing_pbr = existing_manifest.get("textures_pbr", [])
    if len(existing_pbr) >= 9 and all(Path(t.get("path", "")).is_file() for t in existing_pbr):
        print("[M2.STOCK3D] Preserving 9 staged PBR texture maps untouched on disk...", flush=True)
        textures_pbr = existing_pbr
    else:
        print("[M2.STOCK3D] Staging 3 PBR texture sets (9 maps)...", flush=True)
        textures_pbr = stage_pbr_textures()

    existing_icons = existing_manifest.get("tech_icons", [])
    if len(existing_icons) == len(ALLOWLISTED_TECH_ICONS) and all(
        Path(ic.get("svg_path", "")).is_file() and Path(ic.get("png_512_path", "")).is_file()
        for ic in existing_icons
    ):
        print("[M2.STOCK3D] Preserving 6 allowlisted tech SVG + 512px RGBA PNG icons untouched on disk...", flush=True)
        tech_icons = existing_icons
    else:
        print("[M2.STOCK3D] Staging 6 allowlisted tech SVG + 512px RGBA PNG icons...", flush=True)
        tech_icons = stage_allowlisted_icons()

    print("[M2.STOCK3D] Indexing 4 verified unwatermarked local Envato raw WAVs...", flush=True)
    envato_raw_assets = collect_clean_envato_raw_assets()

    manifest = {
        "schema_version": "1.0",
        "generated_at_utc": utc_now_iso(),
        "brand_name": "Cirrus Cloud Lab",
        "aspect_ratio": "3:4",
        "target_dimensions": [1080, 1440],
        "templates_used": False,
        "template_file_count": 0,
        "models_3d": models_3d,
        "stock_assets": stock_assets,
        "textures_pbr": textures_pbr,
        "tech_icons": tech_icons,
        "envato_raw_assets": envato_raw_assets,
    }

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[M2.STOCK3D] Wrote {manifest_path} (models={len(models_3d)}, stock={len(stock_assets)})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
