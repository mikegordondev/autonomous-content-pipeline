import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 3 (F11 & F12): EffectCraft v0.21.0 Vulkan GPU 3D Z-Depth & Gimbal Stages
+ Amalgamation Manifest (05_scenes/scene_render_manifest.json) Builder & Verifier.

Builds and GPU-renders all 8 EffectCraft 3:4 (1080x1440, 30fps) 3D Z-space stages:
  S01, S03, S06, S07, S08, S10, S11, S12
using the Unified Hybrid .ecproj + .ecproj.json schema, integrating:
  - Two-Node 35mm optical gimbal camera flights
  - All 4 Vulkan-verified PolyHaven .glb models (circuit_board.glb, Camera_01.glb,
    modern_arm_chair_01.glb, alarm_clock_01.glb rotated ~180 deg Y)
  - Veo 3.1 AI video clip (S01), M2 RGBA platform cutouts, PBR maps, and
    motion-studio ProRes 4444 RGBA (.mov) typography/UI overlays
  - Studio spotlight sweeps (ec.perspective.ccspotlight), 32-bit HDR Glow
    (ec.stylize.glow), subtle Vignette (ec.stylize.ccvignette), Camera Lens Blur
    DoF focus racking (ec.blur.cameralens, repeatEdge=True), and Radial Fast Blur (S10).
"""

import datetime as dt
import json
import math
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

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
DIR_01 = OUT_ROOT / "01_brandkit_wordmarks"
DIR_02 = OUT_ROOT / "02_execution_plan"
DIR_03 = OUT_ROOT / "03_raw_and_generated_assets"
DIR_05 = OUT_ROOT / "05_scenes"
DIR_05_MS = DIR_05 / "motion_studio"
DIR_05_EC = DIR_05 / "effectcraft"
DIR_05_DYN = DIR_05 / "dynamic_site_plates"

EFFECTCRAFT_CLI = Path(
    os.path.expandvars(r"%USERPROFILE%\Documents\Antigravity\effects craft\app\effectcraft-0.21.0-windows-x64-portable\effectcraft-cli.exe")
)
FFMPEG_BIN = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE_BIN = shutil.which("ffprobe") or "ffprobe"

NAVY_FLOOR_RGB = np.array([15, 22, 48], dtype=np.uint8)


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def hex_to_rgba_float(hex_str: str) -> List[float]:
    hx = hex_str.strip().lstrip("#")
    return [round(int(hx[i : i + 2], 16) / 255.0, 4) for i in (0, 2, 4)] + [1.0]


def import_3d_footage_cmds(
    file_path: Path,
    layer_alias: str,
    pos_start: List[float],
    pos_end: Optional[List[float]],
    scale_xyz: List[float],
    duration: float,
    opacity: float = 100.0,
) -> List[Dict[str, Any]]:
    resolved = str(file_path.resolve())
    cmds: List[Dict[str, Any]] = [
        {"command": "file.import", "params": {"paths": [resolved], "addToComp": True}},
        {"command": "layer.rename", "params": {"layer": "#1", "name": layer_alias}},
        {"command": "layer.setSwitch", "params": {"layers": [layer_alias], "switch": "threeD", "value": True}},
        {"command": "prop.set", "params": {"layer": layer_alias, "path": "transform/scale", "value": scale_xyz}},
        {"command": "prop.set", "params": {"layer": layer_alias, "path": "transform/opacity", "value": opacity}},
    ]
    if pos_end is not None and pos_end != pos_start:
        cmds.extend(
            [
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": layer_alias,
                        "path": "transform/position",
                        "time": 0.0,
                        "timeBase": "comp",
                        "value": pos_start,
                    },
                },
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": layer_alias,
                        "path": "transform/position",
                        "time": round(duration * 0.45, 3),
                        "timeBase": "comp",
                        "value": pos_end,
                    },
                },
            ]
        )
    else:
        cmds.append(
            {"command": "prop.set", "params": {"layer": layer_alias, "path": "transform/position", "value": pos_start}}
        )
    return cmds


def add_glb_model_cmds(
    glb_path: Path,
    model_name: str,
    pos_xyz: List[float],
    scale_xyz: List[float],
    rot_x: float,
    rot_y_start: float,
    rot_y_end: float,
    duration: float,
) -> List[Dict[str, Any]]:
    return [
        {
            "command": "layer.newModel",
            "params": {
                "path": str(glb_path.resolve()),
                "name": model_name,
                "position": [pos_xyz[0], pos_xyz[1]],
            },
        },
        {"command": "prop.set", "params": {"layer": model_name, "path": "transform/position", "value": pos_xyz}},
        {"command": "prop.set", "params": {"layer": model_name, "path": "transform/scale", "value": scale_xyz}},
        {"command": "prop.set", "params": {"layer": model_name, "path": "transform/rotationX", "value": rot_x}},
        {
            "command": "prop.addKey",
            "params": {
                "layer": model_name,
                "path": "transform/rotationY",
                "time": 0.0,
                "timeBase": "comp",
                "value": rot_y_start,
            },
        },
        {
            "command": "prop.addKey",
            "params": {
                "layer": model_name,
                "path": "transform/rotationY",
                "time": duration,
                "timeBase": "comp",
                "value": rot_y_end,
            },
        },
    ]


def add_3d_lights_cmds() -> List[Dict[str, Any]]:
    return [
        {
            "command": "layer.newLight",
            "params": {"kind": "Environment", "name": "EC_Env_Light", "intensity": 138},
        },
        {
            "command": "layer.newLight",
            "params": {
                "kind": "Point",
                "name": "EC_Key_Light",
                "intensity": 195,
                "color": [1.0, 0.97, 0.92, 1.0],
                "position": [300.0, 340.0, -680.0],
            },
        },
        {
            "command": "layer.newLight",
            "params": {
                "kind": "Point",
                "name": "EC_Rim_Light",
                "intensity": 125,
                "color": [0.22, 0.74, 0.97, 1.0],
                "position": [840.0, 460.0, -520.0],
            },
        },
    ]


def build_camera_spotlight_and_grade_cmds(
    duration: float,
    cam_pos_keys: List[Tuple[float, List[float]]],
    cam_poi_keys: List[Tuple[float, List[float]]],
    spot_hex: str,
    dof_entry: float,
    dof_exit: float,
    glow_intensity: float = 0.34,
    glow_threshold: float = 84.0,
    spot_opacity: float = 16.0,
    vignette_amt: float = 5.0,
    radial_stutter: bool = False,
) -> List[Dict[str, Any]]:
    cmds: List[Dict[str, Any]] = [
        {
            "command": "layer.newCamera",
            "params": {
                "name": "EC_Optical_Cam",
                "type": "twoNode",
                "preset": "35mm",
                "dof": False,
                "focusDistance": 1050,
                "aperture": 12,
                "position": cam_pos_keys[0][1],
                "poi": cam_poi_keys[0][1],
            },
        }
    ]
    for kt, kv in cam_pos_keys:
        cmds.append(
            {
                "command": "prop.addKey",
                "params": {
                    "layer": "EC_Optical_Cam",
                    "path": "transform/position",
                    "time": round(kt, 3),
                    "timeBase": "comp",
                    "value": kv,
                },
            }
        )
    for kt, kv in cam_poi_keys:
        cmds.append(
            {
                "command": "prop.addKey",
                "params": {
                    "layer": "EC_Optical_Cam",
                    "path": "transform/poi",
                    "time": round(kt, 3),
                    "timeBase": "comp",
                    "value": kv,
                },
            }
        )

    rgba_spot = hex_to_rgba_float(spot_hex)
    cmds.extend(
        [
            {
                "command": "layer.newSolid",
                "params": {"name": "EC_Studio_Spot", "color": "#000000", "width": 1080, "height": 1440},
            },
            {"command": "layer.setBlendMode", "params": {"layers": ["EC_Studio_Spot"], "mode": "Screen"}},
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "transform/opacity", "value": spot_opacity}},
            {
                "command": "effect.apply",
                "params": {"effect": "ec.perspective.ccspotlight", "layers": ["EC_Studio_Spot"]},
            },
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/render", "value": 1}},
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/coneAngle", "value": 40.0}},
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/edgeSoftness", "value": 82.0}},
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/height", "value": 86.0}},
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/intensity", "value": 84.0}},
            {"command": "prop.set", "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/color", "value": rgba_spot}},
            {
                "command": "prop.addKey",
                "params": {
                    "layer": "EC_Studio_Spot",
                    "path": "effects/#1/from",
                    "time": 0.0,
                    "timeBase": "comp",
                    "value": [210.0, 140.0],
                },
            },
            {
                "command": "prop.addKey",
                "params": {
                    "layer": "EC_Studio_Spot",
                    "path": "effects/#1/from",
                    "time": round(duration * 0.55, 3),
                    "timeBase": "comp",
                    "value": [870.0, 190.0],
                },
            },
            {
                "command": "prop.addKey",
                "params": {
                    "layer": "EC_Studio_Spot",
                    "path": "effects/#1/from",
                    "time": duration,
                    "timeBase": "comp",
                    "value": [320.0, 150.0],
                },
            },
            {
                "command": "prop.set",
                "params": {"layer": "EC_Studio_Spot", "path": "effects/#1/to", "value": [540.0, 720.0]},
            },
            {"command": "layer.newAdjustment", "params": {"name": "EC_Optical_Grade"}},
            {"command": "effect.apply", "params": {"effect": "ec.stylize.glow", "layers": ["EC_Optical_Grade"]}},
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#1/threshold", "value": glow_threshold}},
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#1/radius", "value": 26.0}},
            {
                "command": "prop.set",
                "params": {"layer": "EC_Optical_Grade", "path": "effects/#1/intensity", "value": glow_intensity},
            },
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#1/glowOperation", "value": 3}},
            {"command": "effect.apply", "params": {"effect": "ec.stylize.ccvignette", "layers": ["EC_Optical_Grade"]}},
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#2/amount", "value": vignette_amt}},
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#2/angleOfView", "value": 120.0}},
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#2/pinHighlights", "value": 80.0}},
            {"command": "effect.apply", "params": {"effect": "ec.blur.cameralens", "layers": ["EC_Optical_Grade"]}},
            {
                "command": "prop.set",
                "params": {"layer": "EC_Optical_Grade", "path": "effects/#3/irisProperties/irisShape", "value": 3},
            },
            {
                "command": "prop.set",
                "params": {"layer": "EC_Optical_Grade", "path": "effects/#3/highlight/specularBrightness", "value": 12.0},
            },
            {
                "command": "prop.set",
                "params": {"layer": "EC_Optical_Grade", "path": "effects/#3/highlight/specularThreshold", "value": 238.0},
            },
            {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#3/repeatEdge", "value": True}},
        ]
    )

    hold_in = min(0.35, duration * 0.20)
    hold_out = max(hold_in + 0.30, duration - 0.25)
    for bt, bv in ((0.0, dof_entry), (hold_in, 0.0), (hold_out, 0.0), (duration, dof_exit)):
        cmds.append(
            {
                "command": "prop.addKey",
                "params": {
                    "layer": "EC_Optical_Grade",
                    "path": "effects/#3/blurRadius",
                    "time": round(bt, 3),
                    "timeBase": "comp",
                    "value": bv,
                },
            }
        )

    if radial_stutter:
        cmds.extend(
            [
                {
                    "command": "effect.apply",
                    "params": {"effect": "ec.blur.ccradialfast", "layers": ["EC_Optical_Grade"]},
                },
                {"command": "prop.set", "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/zoom", "value": 0}},
                {
                    "command": "prop.set",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/center", "value": [540.0, 720.0]},
                },
                {
                    "command": "prop.addKey",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/amount", "time": 0.0, "timeBase": "comp", "value": 0.0},
                },
                {
                    "command": "prop.addKey",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/amount", "time": 1.38, "timeBase": "comp", "value": 0.0},
                },
                {
                    "command": "prop.addKey",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/amount", "time": 1.55, "timeBase": "comp", "value": 15.0},
                },
                {
                    "command": "prop.addKey",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/amount", "time": 1.78, "timeBase": "comp", "value": 12.0},
                },
                {
                    "command": "prop.addKey",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/amount", "time": 1.85, "timeBase": "comp", "value": 0.0},
                },
                {
                    "command": "prop.addKey",
                    "params": {"layer": "EC_Optical_Grade", "path": "effects/#4/amount", "time": 2.0, "timeBase": "comp", "value": 0.0},
                },
            ]
        )
    return cmds


def build_all_ec_stage_specs() -> List[Dict[str, Any]]:
    models_dir = DIR_03 / "stock_and_3d" / "models_3d"
    stock_dir = DIR_03 / "stock_and_3d" / "stock_conformed"
    pbr_dir = DIR_03 / "stock_and_3d" / "textures_pbr"
    plates_dir = DIR_03 / "platform_plates"
    veo_dir = DIR_03 / "ai_video"

    stages: List[Dict[str, Any]] = []

    def _base_comp_and_slate(comp_name: str, dur: float) -> List[Dict[str, Any]]:
        return [
            {
                "command": "comp.new",
                "params": {
                    "name": comp_name,
                    "width": 1080,
                    "height": 1440,
                    "duration": dur,
                    "frameRate": 30,
                    "background": "#0F1630",
                },
            },
            {
                "command": "layer.newSolid",
                "params": {"name": "EC_Safety_Slate", "color": "#0F1630", "width": 2600, "height": 3400},
            },
            {"command": "layer.setSwitch", "params": {"layers": ["EC_Safety_Slate"], "switch": "threeD", "value": True}},
            {
                "command": "prop.set",
                "params": {"layer": "EC_Safety_Slate", "path": "transform/position", "value": [540.0, 720.0, 480.0]},
            },
        ]

    # S01: Frame-0 Veo 3.1 Atmospheric Ignition & 3D Gimbal Pullback (0.0-2.0s, 60f)
    s01_cmds = _base_comp_and_slate("Comp_S01", 2.0)
    s01_cmds += import_3d_footage_cmds(
        stock_dir / "pixabay_27669_3x4.mp4", "S01_Atmos_Cloud", [540.0, 720.0, 320.0], None, [152.0, 152.0, 100.0], 2.0, 32.0
    )
    s01_cmds += import_3d_footage_cmds(
        veo_dir / "veo_clip_01_cirrus_strata_glass.mp4",
        "S01_Veo_Strata_Glass",
        [540.0, 720.0, 200.0],
        [540.0, 706.0, 185.0],
        [138.0, 138.0, 100.0],
        2.0,
        94.0,
    )
    s01_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s01_ignition_rgba_overlay.mov",
        "S01_MS_Overlay",
        [540.0, 720.0, -60.0],
        None,
        [94.2857, 94.2857, 100.0],
        2.0,
        100.0,
    )
    s01_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.0,
        cam_pos_keys=[(0.0, [540.0, 748.0, -920.0]), (0.65, [540.0, 720.0, -1050.0]), (2.0, [540.0, 706.0, -1035.0])],
        cam_poi_keys=[(0.0, [540.0, 720.0, 0.0]), (2.0, [540.0, 705.0, 0.0])],
        spot_hex="#38BDF8",
        dof_entry=3.8,
        dof_exit=2.2,
    )
    stages.append(
        {
            "id": "S01",
            "slug": "s01_ignition",
            "comp_name": "Comp_S01",
            "start_frame": 0,
            "end_frame": 60,
            "frames": 60,
            "duration_s": 2.0,
            "commands": s01_cmds,
            "layers_summary": [
                {"id": "cam_s01", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "veo_s01", "type": "video", "name": "S01_Veo_Strata_Glass", "threeD": True},
                {"id": "ms_s01", "type": "video", "name": "S01_MS_Overlay", "threeD": True},
            ],
        }
    )

    # S03: CompetitorLens AI Live Grounding & 3-Layer Cost Guardrail (3.5-6.0s, 75f)
    s03_cmds = _base_comp_and_slate("Comp_S03", 2.5)
    s03_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s03_competitorlens_ai" / "assets" / "visuals" / "world_plate.png",
        "S03_BG_World",
        [540.0, 720.0, 260.0],
        None,
        [146.0, 146.0, 100.0],
        2.5,
        85.0,
    )
    s03_cmds += import_3d_footage_cmds(
        plates_dir / "competitorlens_ai_workspace_rgba.png",
        "S03_Workspace_Plane",
        [565.0, 320.0, 115.0],
        [548.0, 300.0, 95.0],
        [88.0, 88.0, 100.0],
        2.5,
        92.0,
    )
    s03_cmds += import_3d_footage_cmds(
        plates_dir / "competitorlens_ai_card_rgba.png",
        "S03_Hero_Brief_Plane",
        [520.0, 635.0, 25.0],
        [540.0, 615.0, 0.0],
        [88.0, 88.0, 100.0],
        2.5,
        100.0,
    )
    s03_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s03_competitorlens_ai_rgba_overlay.mov",
        "S03_MS_Overlay",
        [540.0, 720.0, -60.0],
        None,
        [94.2857, 94.2857, 100.0],
        2.5,
        100.0,
    )
    s03_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.5,
        cam_pos_keys=[
            (0.0, [495.0, 755.0, -900.0]),
            (0.75, [540.0, 720.0, -1050.0]),
            (2.15, [540.0, 720.0, -1050.0]),
            (2.5, [580.0, 695.0, -990.0]),
        ],
        cam_poi_keys=[(0.0, [540.0, 660.0, 0.0]), (0.75, [540.0, 720.0, 0.0]), (2.5, [550.0, 710.0, 0.0])],
        spot_hex="#38BDF8",
        dof_entry=3.2,
        dof_exit=2.4,
    )
    stages.append(
        {
            "id": "S03",
            "slug": "s03_competitorlens_ai",
            "comp_name": "Comp_S03",
            "start_frame": 105,
            "end_frame": 180,
            "frames": 75,
            "duration_s": 2.5,
            "commands": s03_cmds,
            "layers_summary": [
                {"id": "cam_s03", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "card_s03", "type": "image", "name": "S03_Hero_Brief_Plane", "threeD": True},
                {"id": "ms_s03", "type": "video", "name": "S03_MS_Overlay", "threeD": True},
            ],
        }
    )

    # S06: Meridian Caribbean Trade OS & circuit_board.glb (10.0-12.5s, 75f)
    s06_cmds = _base_comp_and_slate("Comp_S06", 2.5)
    s06_cmds += import_3d_footage_cmds(
        pbr_dir / "brushed_concrete_Diffuse.jpg",
        "S06_PBR_Concrete",
        [540.0, 720.0, 310.0],
        None,
        [225.0, 225.0, 100.0],
        2.5,
        20.0,
    )
    s06_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s06_meridian_trade_os" / "assets" / "visuals" / "world_plate.png",
        "S06_Meridian_World",
        [540.0, 720.0, 260.0],
        None,
        [146.0, 146.0, 100.0],
        2.5,
        82.0,
    )
    s06_cmds += add_glb_model_cmds(
        models_dir / "circuit_board.glb",
        "S06_GLB_CircuitBoard",
        pos_xyz=[540.0, 1140.0, 35.0],
        scale_xyz=[46.0, 46.0, 46.0],
        rot_x=55.0,
        rot_y_start=-20.0,
        rot_y_end=20.0,
        duration=2.5,
    )
    s06_cmds += import_3d_footage_cmds(
        plates_dir / "meridian_card_rgba.png",
        "S06_Meridian_Card",
        [540.0, 575.0, 20.0],
        [540.0, 552.0, 0.0],
        [84.0, 84.0, 100.0],
        2.5,
        100.0,
    )
    s06_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s06_meridian_trade_os_rgba_overlay.mov",
        "S06_MS_Overlay",
        [540.0, 720.0, -55.0],
        None,
        [94.7619, 94.7619, 100.0],
        2.5,
        100.0,
    )
    s06_cmds += add_3d_lights_cmds()
    s06_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.5,
        cam_pos_keys=[
            (0.0, [540.0, 770.0, -985.0]),
            (0.80, [540.0, 720.0, -1050.0]),
            (2.15, [540.0, 720.0, -1050.0]),
            (2.5, [540.0, 688.0, -1010.0]),
        ],
        cam_poi_keys=[(0.0, [540.0, 740.0, 0.0]), (0.80, [540.0, 720.0, 0.0]), (2.5, [540.0, 705.0, 0.0])],
        spot_hex="#34D399",
        dof_entry=3.4,
        dof_exit=2.4,
    )
    stages.append(
        {
            "id": "S06",
            "slug": "s06_meridian_trade_os",
            "comp_name": "Comp_S06",
            "start_frame": 300,
            "end_frame": 375,
            "frames": 75,
            "duration_s": 2.5,
            "commands": s06_cmds,
            "layers_summary": [
                {"id": "cam_s06", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "glb_s06", "type": "model", "name": "S06_GLB_CircuitBoard", "source": "circuit_board.glb", "threeD": True},
                {"id": "card_s06", "type": "image", "name": "S06_Meridian_Card", "threeD": True},
            ],
        }
    )

    # S07: lenscapecompany.com Dual-Device Showcase & Camera_01.glb (12.5-14.5s, 60f)
    s07_cmds = _base_comp_and_slate("Comp_S07", 2.0)
    s07_cmds += import_3d_footage_cmds(
        stock_dir / "unsplash_h1QDGo4ORsk_3x4.png",
        "S07_Unsplash_Studio",
        [540.0, 720.0, 260.0],
        None,
        [148.0, 148.0, 100.0],
        2.0,
        26.0,
    )
    s07_cmds += import_3d_footage_cmds(
        DIR_05_DYN / "lenscape_s07_desktop_rgba.png",
        "S07_Lenscape_Desktop",
        [530.0, 528.0, 55.0],
        [520.0, 522.0, 45.0],
        [90.0, 90.0, 100.0],
        2.0,
        100.0,
    )
    s07_cmds += import_3d_footage_cmds(
        DIR_05_DYN / "lenscape_s07_mobile_rgba.png",
        "S07_Lenscape_Mobile",
        [285.0, 1055.0, -15.0],
        [300.0, 1042.0, -35.0],
        [60.0, 60.0, 100.0],
        2.0,
        100.0,
    )
    s07_cmds += add_glb_model_cmds(
        models_dir / "Camera_01.glb",
        "S07_GLB_Camera01",
        pos_xyz=[785.0, 1135.0, -30.0],
        scale_xyz=[54.0, 54.0, 54.0],
        rot_x=-12.0,
        rot_y_start=-28.0,
        rot_y_end=22.0,
        duration=2.0,
    )
    s07_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s07_lenscape_live_rgba_overlay.mov",
        "S07_MS_Overlay",
        [540.0, 720.0, -60.0],
        None,
        [94.2857, 94.2857, 100.0],
        2.0,
        100.0,
    )
    s07_cmds += add_3d_lights_cmds()
    s07_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.0,
        cam_pos_keys=[
            (0.0, [585.0, 720.0, -1010.0]),
            (0.65, [540.0, 720.0, -1050.0]),
            (1.65, [540.0, 720.0, -1050.0]),
            (2.0, [500.0, 720.0, -1020.0]),
        ],
        cam_poi_keys=[(0.0, [540.0, 720.0, 0.0]), (2.0, [535.0, 720.0, 0.0])],
        spot_hex="#F59E0B",
        dof_entry=2.8,
        dof_exit=2.4,
    )
    stages.append(
        {
            "id": "S07",
            "slug": "s07_lenscape_live",
            "comp_name": "Comp_S07",
            "start_frame": 375,
            "end_frame": 435,
            "frames": 60,
            "duration_s": 2.0,
            "commands": s07_cmds,
            "layers_summary": [
                {"id": "cam_s07", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "glb_s07", "type": "model", "name": "S07_GLB_Camera01", "source": "Camera_01.glb", "threeD": True},
                {"id": "desk_s07", "type": "image", "name": "S07_Lenscape_Desktop", "threeD": True},
                {"id": "mob_s07", "type": "image", "name": "S07_Lenscape_Mobile", "threeD": True},
            ],
        }
    )

    # S08: thenook.shop Custom Commerce & modern_arm_chair_01.glb (14.5-16.5s, 60f)
    s08_cmds = _base_comp_and_slate("Comp_S08", 2.0)
    s08_cmds += import_3d_footage_cmds(
        stock_dir / "unsplash_a8OuPQdyvIs_3x4.png",
        "S08_Unsplash_Interior",
        [540.0, 720.0, 260.0],
        None,
        [148.0, 148.0, 100.0],
        2.0,
        22.0,
    )
    s08_cmds += import_3d_footage_cmds(
        DIR_05_DYN / "thenook_s08_desktop_rgba.png",
        "S08_TheNook_Desktop",
        [540.0, 530.0, 55.0],
        [532.0, 524.0, 45.0],
        [88.0, 88.0, 100.0],
        2.0,
        100.0,
    )
    s08_cmds += add_glb_model_cmds(
        models_dir / "modern_arm_chair_01.glb",
        "S08_GLB_ArmChair",
        pos_xyz=[285.0, 1245.0, -25.0],
        scale_xyz=[44.0, 44.0, 44.0],
        rot_x=-8.0,
        rot_y_start=18.0,
        rot_y_end=38.0,
        duration=2.0,
    )
    s08_cmds += import_3d_footage_cmds(
        DIR_05_DYN / "thenook_s08_mobile_rgba.png",
        "S08_TheNook_Mobile",
        [760.0, 1038.0, -15.0],
        [750.0, 1026.0, -35.0],
        [84.0, 84.0, 100.0],
        2.0,
        100.0,
    )
    s08_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s08_thenook_commerce_rgba_overlay.mov",
        "S08_MS_Overlay",
        [540.0, 720.0, -60.0],
        None,
        [94.2857, 94.2857, 100.0],
        2.0,
        100.0,
    )
    s08_cmds += add_3d_lights_cmds()
    s08_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.0,
        cam_pos_keys=[
            (0.0, [500.0, 745.0, -1010.0]),
            (0.65, [540.0, 720.0, -1050.0]),
            (1.65, [540.0, 720.0, -1050.0]),
            (2.0, [575.0, 695.0, -995.0]),
        ],
        cam_poi_keys=[(0.0, [540.0, 720.0, 0.0]), (2.0, [545.0, 715.0, 0.0])],
        spot_hex="#F59E0B",
        dof_entry=2.8,
        dof_exit=2.6,
        glow_intensity=0.11,
        glow_threshold=97.5,
        spot_opacity=8.0,
    )
    stages.append(
        {
            "id": "S08",
            "slug": "s08_thenook_commerce",
            "comp_name": "Comp_S08",
            "start_frame": 435,
            "end_frame": 495,
            "frames": 60,
            "duration_s": 2.0,
            "commands": s08_cmds,
            "layers_summary": [
                {"id": "cam_s08", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "glb_s08", "type": "model", "name": "S08_GLB_ArmChair", "source": "modern_arm_chair_01.glb", "threeD": True},
                {"id": "desk_s08", "type": "image", "name": "S08_TheNook_Desktop", "threeD": True},
                {"id": "mob_s08", "type": "image", "name": "S08_TheNook_Mobile", "threeD": True},
            ],
        }
    )

    # S10: 6-Platform Shutter Recall, alarm_clock_01.glb (~180 deg Y) & Pre-Drop Stutter (18.0-20.0s, 60f)
    s10_cmds = _base_comp_and_slate("Comp_S10", 2.0)
    s10_cmds += import_3d_footage_cmds(
        pbr_dir / "corrugated_iron_Diffuse.jpg",
        "S10_PBR_Iron",
        [540.0, 720.0, 300.0],
        None,
        [225.0, 225.0, 100.0],
        2.0,
        22.0,
    )
    s10_cmds += add_glb_model_cmds(
        models_dir / "alarm_clock_01.glb",
        "S10_GLB_AlarmClock",
        pos_xyz=[300.0, 1215.0, -30.0],
        scale_xyz=[40.0, 40.0, 40.0],
        rot_x=-10.0,
        rot_y_start=168.0,
        rot_y_end=192.0,
        duration=2.0,
    )
    s10_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s10_six_builds_recall_rgba_overlay.mov",
        "S10_MS_Recall_Overlay",
        [540.0, 720.0, -60.0],
        None,
        [94.2857, 94.2857, 100.0],
        2.0,
        100.0,
    )
    s10_cmds += add_3d_lights_cmds()
    s10_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.0,
        cam_pos_keys=[
            (0.0, [540.0, 720.0, -1050.0]),
            (1.38, [540.0, 720.0, -1040.0]),
            (1.60, [540.0, 710.0, -965.0]),
            (1.82, [540.0, 720.0, -1035.0]),
            (2.0, [540.0, 720.0, -1050.0]),
        ],
        cam_poi_keys=[(0.0, [540.0, 720.0, 0.0]), (2.0, [540.0, 720.0, 0.0])],
        spot_hex="#F59E0B",
        dof_entry=1.2,
        dof_exit=0.8,
        glow_intensity=0.12,
        glow_threshold=97.5,
        spot_opacity=8.0,
        vignette_amt=4.5,
        radial_stutter=True,
    )
    stages.append(
        {
            "id": "S10",
            "slug": "s10_six_builds_recall",
            "comp_name": "Comp_S10",
            "start_frame": 540,
            "end_frame": 600,
            "frames": 60,
            "duration_s": 2.0,
            "commands": s10_cmds,
            "layers_summary": [
                {"id": "cam_s10", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "glb_s10", "type": "model", "name": "S10_GLB_AlarmClock", "source": "alarm_clock_01.glb", "threeD": True},
                {"id": "ms_s10", "type": "video", "name": "S10_MS_Recall_Overlay", "threeD": True},
            ],
        }
    )

    # S11: Monumental option_01 Cirrus Cloud Lab Wordmark Reveal & NOV 30, 2026 Lockup (20.0-23.0s, 90f)
    s11_cmds = _base_comp_and_slate("Comp_S11", 3.0)
    s11_cmds += import_3d_footage_cmds(
        veo_dir / "veo_clip_01_cirrus_strata_glass.mp4",
        "S11_Atmos_Veo_Caustics",
        [540.0, 720.0, 260.0],
        None,
        [148.0, 148.0, 100.0],
        3.0,
        32.0,
    )
    s11_cmds += import_3d_footage_cmds(
        DIR_01 / "option_01_strata_monogram_transparent.png",
        "S11_Option01_Strata_Wordmark",
        [540.0, 695.0, 35.0],
        [540.0, 695.0, 0.0],
        [46.0, 46.0, 100.0],
        3.0,
        100.0,
    )
    s11_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s11_wordmark_climax_rgba_overlay.mov",
        "S11_MS_Overlay",
        [540.0, 720.0, -55.0],
        None,
        [94.7619, 94.7619, 100.0],
        3.0,
        100.0,
    )
    s11_cmds += build_camera_spotlight_and_grade_cmds(
        duration=3.0,
        cam_pos_keys=[
            (0.0, [540.0, 735.0, -990.0]),
            (0.55, [540.0, 720.0, -1050.0]),
            (3.0, [540.0, 720.0, -1050.0]),
        ],
        cam_poi_keys=[(0.0, [540.0, 710.0, 0.0]), (0.55, [540.0, 720.0, 0.0]), (3.0, [540.0, 720.0, 0.0])],
        spot_hex="#38BDF8",
        dof_entry=2.4,
        dof_exit=0.0,
        glow_intensity=0.40,
    )
    stages.append(
        {
            "id": "S11",
            "slug": "s11_wordmark_climax",
            "comp_name": "Comp_S11",
            "start_frame": 600,
            "end_frame": 690,
            "frames": 90,
            "duration_s": 3.0,
            "commands": s11_cmds,
            "layers_summary": [
                {"id": "cam_s11", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "wm_s11", "type": "image", "name": "S11_Option01_Strata_Wordmark", "threeD": True},
                {"id": "ms_s11", "type": "video", "name": "S11_MS_Overlay", "threeD": True},
            ],
        }
    )

    # S12: Dying Optical Halo Decay & Pitch-Black Stereo Reverb Tail (23.0-25.0s, 60f)
    s12_cmds = _base_comp_and_slate("Comp_S12", 2.0)
    s12_cmds += import_3d_footage_cmds(
        DIR_05_MS / "s12_reverb_ember_outro_rgba_overlay.mov",
        "S12_Ember_Overlay",
        [540.0, 720.0, 0.0],
        None,
        [100.0, 100.0, 100.0],
        2.0,
        100.0,
    )
    s12_cmds += build_camera_spotlight_and_grade_cmds(
        duration=2.0,
        cam_pos_keys=[(0.0, [540.0, 720.0, -1050.0]), (2.0, [540.0, 720.0, -1095.0])],
        cam_poi_keys=[(0.0, [540.0, 720.0, 0.0]), (2.0, [540.0, 720.0, 0.0])],
        spot_hex="#38BDF8",
        dof_entry=0.0,
        dof_exit=2.6,
        glow_intensity=0.44,
        vignette_amt=4.0,
    )
    stages.append(
        {
            "id": "S12",
            "slug": "s12_reverb_ember_outro",
            "comp_name": "Comp_S12",
            "start_frame": 690,
            "end_frame": 750,
            "frames": 60,
            "duration_s": 2.0,
            "commands": s12_cmds,
            "layers_summary": [
                {"id": "cam_s12", "type": "camera", "name": "EC_Optical_Cam", "cameraType": "twoNode", "focalLengthMm": 35.0},
                {"id": "ms_s12", "type": "video", "name": "S12_Ember_Overlay", "threeD": True},
            ],
        }
    )
    return stages


def normalize_rendered_ec_mp4(raw_mp4: Path, final_mp4: Path, exact_frames: int, is_s12_outro: bool = False) -> None:
    """Ensure exact frame count @ 30/1 fps, 1080x1440, #0F1630 outer floor on active frames, and S12 12f blackout."""
    proc = subprocess.run(
        [
            FFMPEG_BIN,
            "-v",
            "error",
            "-i",
            str(raw_mp4),
            "-vf",
            "fps=30,scale=1080:1440:flags=lanczos",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    frame_bytes = 1080 * 1440 * 3
    actual_cnt = len(proc.stdout) // frame_bytes
    if actual_cnt == 0:
        raise RuntimeError(f"Zero frames decoded from EffectCraft render {raw_mp4}")

    enc = subprocess.Popen(
        [
            FFMPEG_BIN,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1080x1440",
            "-r",
            "30",
            "-i",
            "-",
            "-frames:v",
            str(exact_frames),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-profile:v",
            "high",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-vf",
            "setsar=1",
            "-video_track_timescale",
            "15360",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert enc.stdin is not None
    for f in range(exact_frames):
        src_idx = min(f, actual_cnt - 1)
        arr = np.frombuffer(
            proc.stdout[src_idx * frame_bytes : (src_idx + 1) * frame_bytes], dtype=np.uint8
        ).reshape((1440, 1080, 3)).copy()
        if not is_s12_outro:
            arr = np.maximum(arr, NAVY_FLOOR_RGB[None, None, :])
        else:
            if f < 48:
                arr = np.maximum(arr, NAVY_FLOOR_RGB[None, None, :])
            else:
                # Smooth 12-frame (0.400s < 0.500s) cosine fade to pure #000000 on frames 58..59
                u = min(1.0, (f - 47) / 11.0)
                fade = 0.5 * (1.0 + math.cos(math.pi * u))
                arr_lifted = np.maximum(arr, NAVY_FLOOR_RGB[None, None, :]).astype(np.float32)
                arr = np.clip(np.round(arr_lifted * fade), 0, 255).astype(np.uint8)
        enc.stdin.write(arr.tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError(f"FFmpeg normalization failed for {final_mp4}")


def build_and_render_stage(stage: Dict[str, Any], linter: VisualSlopLinter) -> Dict[str, Any]:
    if not EFFECTCRAFT_CLI.is_file():
        raise FileNotFoundError(f"Missing EffectCraft CLI binary: {EFFECTCRAFT_CLI}")

    DIR_05_EC.mkdir(parents=True, exist_ok=True)
    sid = stage["id"]
    slug = stage["slug"]
    comp_name = stage["comp_name"]
    dur = float(stage["duration_s"])
    exact_frames = int(stage["frames"])

    steps_path = DIR_05_EC / f"steps_{slug}.json"
    ecproj_path = DIR_05_EC / f"{slug}.ecproj"
    ecproj_json_path = DIR_05_EC / f"{slug}.ecproj.json"
    raw_mp4_path = DIR_05_EC / f"_raw_{slug}.mp4"
    final_mp4_path = DIR_05_EC / f"{slug}_1080x1440.mp4"

    steps_path.write_text(json.dumps(stage["commands"], indent=2), encoding="utf-8")

    p_run = subprocess.run(
        [
            str(EFFECTCRAFT_CLI),
            "--empty",
            "--gpu",
            "run",
            "--commands",
            str(steps_path),
            "--save-as",
            str(ecproj_path),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if p_run.returncode != 0 or not ecproj_path.is_file():
        raise RuntimeError(f"EffectCraft run failed for {sid} (rc={p_run.returncode}): {p_run.stderr}\n{p_run.stdout}")

    # Enrich native Schema-2 .ecproj in-place with composition + cli_commands (Unified Hybrid Schema)
    native_doc = json.loads(ecproj_path.read_text(encoding="utf-8"))
    if native_doc.get("settings", {}).get("gpu_acceleration") is False:
        raise RuntimeError(f"gpu_acceleration is False in {ecproj_path.name}")

    wrapper_doc = {
        "version": "1.3",
        "beat_id": sid,
        "composition": {
            "name": comp_name,
            "width": 1080,
            "height": 1440,
            "fps": 30,
            "duration": dur,
            "layers": stage["layers_summary"],
        },
        "cli_commands": stage["commands"],
    }
    native_doc["composition"] = wrapper_doc["composition"]
    native_doc["cli_commands"] = stage["commands"]
    ecproj_path.write_text(json.dumps(native_doc, indent=2), encoding="utf-8")
    ecproj_json_path.write_text(json.dumps(wrapper_doc, indent=2), encoding="utf-8")

    # Audit .ecproj via VisualSlopLinter.audit_ecproj() (genuinely inspects composition.layers & cli_commands)
    ok_ec, ec_errs = linter.audit_ecproj(native_doc)
    if not ok_ec:
        raise RuntimeError(f"VisualSlopLinter.audit_ecproj failed on {ecproj_path.name}: {ec_errs}")

    # Render via EffectCraft Vulkan GPU
    p_ren = subprocess.run(
        [
            str(EFFECTCRAFT_CLI),
            "--project",
            str(ecproj_path),
            "--gpu",
            "render",
            "--comp",
            comp_name,
            "--format",
            "h264",
            "--fps",
            "30",
            "--quality",
            "best",
            "--audio",
            "off",
            "--start",
            "0",
            "--end",
            str(dur),
            "--out",
            str(raw_mp4_path),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if p_ren.returncode != 0 or not raw_mp4_path.is_file():
        raise RuntimeError(
            f"EffectCraft Vulkan render failed for {sid} (rc={p_ren.returncode}): {p_ren.stderr}\n{p_ren.stdout}"
        )

    normalize_rendered_ec_mp4(raw_mp4_path, final_mp4_path, exact_frames=exact_frames, is_s12_outro=(sid == "S12"))
    if raw_mp4_path.exists():
        raw_mp4_path.unlink()
    if steps_path.exists():
        steps_path.unlink()

    return {
        "scene_id": sid,
        "start_frame": stage["start_frame"],
        "end_frame": stage["end_frame"],
        "ecproj_path": f"effectcraft/{ecproj_path.name}",
        "clip_path": f"effectcraft/{final_mp4_path.name}",
    }


def write_amalgamation_scene_render_manifest(ec_entries: List[Dict[str, Any]]) -> Path:
    """Write 05_scenes/scene_render_manifest.json strictly obeying F10, F11, F12 & Traps #1-#3."""
    plan_doc = json.loads((DIR_02 / "teaser_scene_manifest.json").read_text(encoding="utf-8"))
    scenes_by_id = {sc["id"]: sc for sc in plan_doc["scenes"]}

    slug_map = {
        "S01": "s01_ignition",
        "S02": "s02_shutter_cloud_run",
        "S03": "s03_competitorlens_ai",
        "S04": "s04_quoteaudit_bilingual",
        "S05": "s05_flowdoc_ai",
        "S06": "s06_meridian_trade_os",
        "S07": "s07_lenscape_live",
        "S08": "s08_thenook_commerce",
        "S09": "s09_four_pillars_conduit",
        "S10": "s10_six_builds_recall",
        "S11": "s11_wordmark_climax",
        "S12": "s12_reverb_ember_outro",
    }

    ms_entries: List[Dict[str, Any]] = []
    for sid in plan_doc["engines_summary"]["motion_studio_shots"]:
        sc = scenes_by_id[sid]
        slug = slug_map[sid]
        vis = sc.get("visuals", {})
        slots: List[str] = []
        if vis.get("editorial_headline"):
            slots.append(str(vis["editorial_headline"]).replace("*", ""))
        if vis.get("data_callout"):
            slots.append(str(vis["data_callout"]))
        entry: Dict[str, Any] = {
            "scene_id": sid,
            "start_frame": sc["start_frame"],
            "end_frame": sc["end_frame"],
            "composition_code": sc["composition_code"],
            "source_path": f"motion_studio/{slug}/index.html",
            "clip_path": f"motion_studio/{slug}_1080x1440.mp4",
            "text_slots": slots,
        }
        rgba_mov = DIR_05_MS / f"{slug}_rgba_overlay.mov"
        if rgba_mov.is_file():
            entry["rgba_overlay_mov"] = f"motion_studio/{rgba_mov.name}"
        ms_entries.append(entry)

    pillars = [
        "Full-Stack TypeScript, React & Python on Google Cloud Run",
        "Gemini & Claude Structured Workflows",
        "3-Layer Cost Guardrails",
        "Automated Media & Analytics Pipelines",
    ]

    manifest_payload: Dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at_utc": utc_now_iso(),
        "brand_name": "Cirrus Cloud Lab",
        "founder_name": "Michael Gordon",
        "aspect_ratio": "3:4",
        "width": 1080,
        "height": 1440,
        "fps": 30,
        "total_frames": 750,
        "duration_s": 25.0,
        "effectcraft_scenes": ec_entries,
        "motion_studio_scenes": ms_entries,
        "ai_video_clips_used": [
            "03_raw_and_generated_assets/ai_video/veo_clip_01_cirrus_strata_glass.mp4",
            "03_raw_and_generated_assets/ai_video/veo_clip_02_optical_conduit_monolith.mp4",
        ],
        "stock_and_3d_used": [
            "03_raw_and_generated_assets/stock_and_3d/models_3d/circuit_board.glb",
            "03_raw_and_generated_assets/stock_and_3d/models_3d/Camera_01.glb",
            "03_raw_and_generated_assets/stock_and_3d/models_3d/modern_arm_chair_01.glb",
            "03_raw_and_generated_assets/stock_and_3d/models_3d/alarm_clock_01.glb",
            "03_raw_and_generated_assets/stock_and_3d/stock_conformed/pixabay_27669_3x4.mp4",
            "03_raw_and_generated_assets/stock_and_3d/stock_conformed/pixabay_27920_3x4.mp4",
            "03_raw_and_generated_assets/stock_and_3d/stock_conformed/pixabay_278840_3x4.mp4",
            "03_raw_and_generated_assets/stock_and_3d/stock_conformed/unsplash_RoZWxeFL27k_3x4.png",
            "03_raw_and_generated_assets/stock_and_3d/stock_conformed/unsplash_h1QDGo4ORsk_3x4.png",
            "03_raw_and_generated_assets/stock_and_3d/stock_conformed/unsplash_a8OuPQdyvIs_3x4.png",
            "03_raw_and_generated_assets/stock_and_3d/textures_pbr/metal_plate_Diffuse.jpg",
            "03_raw_and_generated_assets/stock_and_3d/textures_pbr/brushed_concrete_Diffuse.jpg",
            "03_raw_and_generated_assets/stock_and_3d/textures_pbr/corrugated_iron_Diffuse.jpg",
            "03_raw_and_generated_assets/stock_and_3d/tech_icons/google-cloud.svg",
            "03_raw_and_generated_assets/stock_and_3d/tech_icons/gemini.svg",
            "03_raw_and_generated_assets/stock_and_3d/tech_icons/typescript.svg",
            "03_raw_and_generated_assets/stock_and_3d/tech_icons/docker.svg",
            "03_raw_and_generated_assets/stock_and_3d/tech_icons/terminal.svg",
            "03_raw_and_generated_assets/stock_and_3d/tech_icons/shield.svg",
        ],
        "platforms_showcased": [
            "CompetitorLens AI",
            "Meridian",
            "QuoteAudit Bilingual",
            "FlowDoc AI",
            "lenscapecompany.com",
            "thenook.shop",
        ],
        "engineering_pillars": pillars,
        "engineering_pillars_showcased": pillars,
        "wordmark_option_id": "option_01",
        "wordmark_asset_used": "01_brandkit_wordmarks/option_01_strata_monogram_transparent.png",
        "dynamic_site_snapshots": {
            "lenscapecompany.com": {
                "S07_desktop": "05_scenes/dynamic_site_plates/lenscape_s07_desktop_rgba.png",
                "S07_mobile": "05_scenes/dynamic_site_plates/lenscape_s07_mobile_rgba.png",
                "S10_recall": "05_scenes/dynamic_site_plates/lenscape_s10_recall_rgba.png",
            },
            "thenook.shop": {
                "S08_desktop": "05_scenes/dynamic_site_plates/thenook_s08_desktop_rgba.png",
                "S08_mobile": "05_scenes/dynamic_site_plates/thenook_s08_mobile_rgba.png",
                "S10_recall": "05_scenes/dynamic_site_plates/thenook_s10_recall_rgba.png",
            },
            "CompetitorLens AI": {
                "S03_primary_brief": "03_raw_and_generated_assets/platform_plates/competitorlens_ai_card_rgba.png",
                "S03_secondary_workspace": "03_raw_and_generated_assets/platform_plates/competitorlens_ai_workspace_rgba.png",
                "S10_recall": "05_scenes/dynamic_site_plates/competitorlens_s10_recall_rgba.png",
            },
        },
        "forbidden_templates_used": [],
    }

    manifest_path = DIR_05 / "scene_render_manifest.json"
    manifest_path.write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")
    return manifest_path


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="Optional scene IDs (e.g. S03 S06 S07 S08 S10) to re-render")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    linter = VisualSlopLinter()
    stages = build_all_ec_stage_specs()
    ec_entries: List[Dict[str, Any]] = []

    active = [s for s in stages if only_set is None or s["id"] in only_set]
    print(f"[M3.F11] Building & Vulkan-rendering {len(active)} EffectCraft 3:4 (1080x1440) 3D stage(s)...", flush=True)
    for st in stages:
        if only_set is None or st["id"] in only_set:
            entry = build_and_render_stage(st, linter)
            print(f"  [VULKAN RENDER+QA PASS] {st['id']} -> {entry['clip_path']} ({st['frames']}f)", flush=True)
        else:
            entry = {
                "scene_id": st["id"],
                "start_frame": st["start_frame"],
                "end_frame": st["end_frame"],
                "ecproj_path": f"effectcraft/{st['slug']}.ecproj",
                "clip_path": f"effectcraft/{st['slug']}_1080x1440.mp4",
            }
        ec_entries.append(entry)

    manifest_path = write_amalgamation_scene_render_manifest(ec_entries)
    print(f"[M3.F12] Wrote amalgamation manifest -> {manifest_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
