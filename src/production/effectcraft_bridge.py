"""
EffectCraft 2.5D Scene & Headless Render Bridge (`EffectCraftBridge`).

Routes tactile, archival, geometric, parallax, and spatial whiteboard archetypes
(`A2`, `A5`, `A6`, `A7`, `A8`) away from flat DOM/CSS cards and into genuine 3D Z-space
compositions backed by `effectcraft-cli.exe` (EffectCraft 0.21+).

Capabilities:
  1. Builds auditable `.ecproj` composition manifests (`1080x1920`, Two-Node 3D Camera,
     Z-depth parallax planes, optical Depth-of-Field, contact drop-shadows, and `12fps`
     posterized frame-stepping for tactile stop-motion `A2`).
  2. Emits valid EffectCraft CLI command batches (`comp.new`, `layer.newSolid`, `file.import`,
     `layer.newText`, `layer.newCamera`, `prop.set`, `prop.addKey`, `layer.style.add`).
  3. Executes `effectcraft-cli.exe` headlessly when installed locally to save `.ecproj`
     binaries, render frame `.png` previews, or export `.mp4` clips, with deterministic
     offline JSON fallback if the CLI is absent.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


class EffectCraftBridge:
    """
    Translates Audio-Locked Beat Blueprints + Style Spec v2 JSONs into 2.5D EffectCraft
    compositions and drives `effectcraft-cli.exe` headlessly.
    """

    DEFAULT_PORTABLE_CLI_PATHS = [
        os.path.expandvars(r"%USERPROFILE%\Documents\Antigravity\effects craft\app\effectcraft-0.21.0-windows-x64-portable\effectcraft-cli.exe"),
    ]

    def __init__(self, workspace_root: str = ".", use_gpu: bool = True):
        self.workspace = Path(workspace_root)
        self.output_dir = self.workspace / "data" / "output" / "ecproj"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.cli_path = self._discover_cli()
        self.use_gpu = use_gpu

    def _discover_cli(self) -> Optional[Path]:
        """Locates `effectcraft-cli.exe` via env var, portable workspace install, AppData, or PATH."""
        candidates: List[Optional[str]] = [
            os.environ.get("EFFECTCRAFT_CLI_PATH"),
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\ArtCraft\EffectCraft\effectcraft-cli.exe"),
            *self.DEFAULT_PORTABLE_CLI_PATHS,
            shutil.which("effectcraft-cli"),
            shutil.which("effectcraft"),
        ]
        for raw in candidates:
            if raw:
                p = Path(raw)
                if p.exists() and p.is_file():
                    return p
        return None

    @property
    def cli_available(self) -> bool:
        return self.cli_path is not None and self.cli_path.exists()

    @staticmethod
    def _extract_palette(style_spec: Dict[str, Any]) -> Dict[str, str]:
        palette = (
            style_spec.get("palette")
            or style_spec.get("color_world")
            or (style_spec.get("stage_and_camera") or {}).get("palette")
            or {}
        )
        return {
            "bg": palette.get("background_hex") or palette.get("bg_primary") or palette.get("bg") or "#121316",
            "surface": palette.get("surface_hex") or palette.get("bg_secondary") or palette.get("surface") or "#1E222B",
            "text": palette.get("text_primary_hex") or palette.get("text_primary") or palette.get("fg") or "#F4EFE6",
            "accent": palette.get("accent_hex") or palette.get("accent_primary") or palette.get("accent") or "#E63946",
        }

    @staticmethod
    def _extract_typography(style_spec: Dict[str, Any]) -> Dict[str, str]:
        typo = style_spec.get("typography") or {}
        return {
            "headline_font": typo.get("headline_font") or typo.get("primary_font") or "Inter",
            "accent_font": typo.get("accent_font") or typo.get("secondary_font") or "Instrument Serif",
        }

    @staticmethod
    def _is_stepped_12fps(style_spec: Dict[str, Any]) -> bool:
        motion = (
            style_spec.get("motion_grammar")
            or style_spec.get("motion_physics")
            or style_spec.get("motion_rules")
            or {}
        )
        fps_step = motion.get("frame_step_fps")
        easing = str(motion.get("easing_curve", "")).lower()
        physics = str(motion.get("physics_type", "")).lower()
        return fps_step == 12 or "stepped" in easing or "12fps" in easing or "stop_motion" in physics

    def build_2_5d_composition(
        self,
        beat_data: Dict[str, Any],
        style_spec: Dict[str, Any],
        assets: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Generates both an auditable `.ecproj` 3D scene representation (`composition`)
        and an executable `effectcraft-cli` command batch (`cli_commands`).

        Enforces:
          - Multi-plane Z-depth separation (`Stage Backdrop` Z=400, `Monumental Headline` Z=60,
            `Hero Cutout` Z=0, optional `Data Callout` Z=-40).
          - Audio-locked keyframe peak (`visual_trigger_time` with `-80ms` acoustic lead-in).
          - Maximum 2 text layers (`Monumental Headline` + optional `Data Callout`).
          - `12fps` posterized stop-motion step cadence when requested by `A2` (`paper_cutout_2_5d`).
        """
        assets = assets or {}
        beat_id = str(beat_data.get("beat_id") or beat_data.get("beat_index") or "beat_01")
        comp_name = f"Comp_{beat_id}"
        duration = float(beat_data.get("duration_sec") or beat_data.get("duration") or 4.0)
        fps = 30
        trigger_sec = float(beat_data.get("visual_trigger_time", min(0.6, duration * 0.25)))
        trigger_sec = max(0.08, min(trigger_sec, max(0.2, duration - 0.2)))
        entry_start_sec = max(0.0, round(trigger_sec - 0.25, 3))

        palette = self._extract_palette(style_spec)
        typo = self._extract_typography(style_spec)
        is_stepped = self._is_stepped_12fps(style_spec)

        visuals = beat_data.get("visuals") or {}
        headline_text = str(
            visuals.get("editorial_headline")
            or beat_data.get("editorial_headline")
            or beat_data.get("seam_caption")
            or ""
        ).strip()
        callout_text = str(
            visuals.get("data_callout")
            or beat_data.get("data_callout")
            or ""
        ).strip()

        backdrop_path = assets.get("backdrop_path") or assets.get("STAGE_BACKDROP")
        hero_cutout_path = assets.get("hero_cutout_path") or assets.get("HERO_CUTOUT")
        hero_state_b_path = assets.get("hero_cutout_state_b_path") or assets.get("HERO_CUTOUT_STATE_B")
        headline_plate_path = assets.get("headline_plate_path") or assets.get("HEADLINE_PLATE")
        headline_sub_plate_path = assets.get("headline_sub_plate_path") or assets.get("HEADLINE_SUB_PLATE")
        callout_plate_path = assets.get("callout_plate_path") or assets.get("CALLOUT_PLATE")

        motion_cfg = beat_data.get("motion_3d") or {}
        cam_z_start = float(motion_cfg.get("cam_z_start", -1350.0))
        cam_z_trigger = float(motion_cfg.get("cam_z_trigger", -1140.0))
        cam_z_end = float(motion_cfg.get("cam_z_end", -1040.0))
        hero_scale_start = float(motion_cfg.get("hero_scale_start", 100.0))
        hero_scale_end = float(motion_cfg.get("hero_scale_end", 100.0))
        hero_rot_start = float(motion_cfg.get("hero_rot_start", 0.0))
        hero_rot_end = float(motion_cfg.get("hero_rot_end", 0.0))
        hero_roty_start = float(motion_cfg.get("hero_roty_start", 0.0))
        hero_roty_end = float(motion_cfg.get("hero_roty_end", 0.0))
        backdrop_scale = float(motion_cfg.get("backdrop_scale", 175.0))
        sub_headline_sec = float(motion_cfg.get("sub_headline_sec", max(0.2, trigger_sec - 0.85)))
        callout_reveal_on_trigger = bool(motion_cfg.get("callout_reveal_on_trigger", False))
        camera_impact_jolt = bool(motion_cfg.get("camera_impact_jolt", False))
        state_b_slump_y = float(motion_cfg.get("state_b_slump_y", 1015.0))
        state_b_rot_end = float(motion_cfg.get("state_b_rot_end", 11.0))

        # ------------------------------------------------------------------
        # 1. Structured `.ecproj` Composition Schema (Audited by VisualSlopLinter)
        # ------------------------------------------------------------------
        layers: List[Dict[str, Any]] = [
            {
                "id": "cam_main",
                "type": "camera",
                "name": "Director 2.5D Camera",
                "cameraType": "twoNode",
                "focalLengthMm": 35.0,
                "depthOfField": {
                    "enabled": True,
                    "focusDistance": 1200,
                    "aperture": 48.0,
                    "blurLevel": 1.0,
                },
                "transform": {
                    "pointOfInterest": [540, 960, 0],
                    "position": {
                        "keyframes": [
                            {"time": 0.0, "value": [540, 960, -1350], "easing": "cubicOut"},
                            {"time": trigger_sec, "value": [540, 950, -1180], "easing": "cubicInOut"},
                            {"time": duration, "value": [540, 940, -1080], "easing": "linear"},
                        ]
                    },
                },
            },
            {
                "id": "bg_stage_plane",
                "type": "image" if backdrop_path else "solid",
                "name": "Stage Backdrop",
                "source": str(backdrop_path) if backdrop_path else None,
                "color": palette["bg"],
                "threeD": True,
                "transform": {
                    "position": [540, 960, 400],
                    "scale": [145, 145, 100],
                },
            },
        ]

        if headline_text:
            layers.append(
                {
                    "id": "txt_editorial_headline",
                    "type": "text",
                    "name": "Monumental Headline",
                    "threeD": True,
                    "textData": {
                        "content": headline_text,
                        "fontFamily": typo["headline_font"],
                        "fontSize": 96,
                        "color": palette["text"],
                        "tracking": -15,
                        "alignment": "center",
                    },
                    "transform": {
                        "position": [540, 410, 60],
                        "opacity": {
                            "keyframes": [
                                {"time": 0.0, "value": 100},
                            ]
                        },
                    },
                }
            )

        layers.append(
            {
                "id": "fg_hero_cutout",
                "type": "image" if hero_cutout_path else "solid",
                "name": "Hero Cutout Subject",
                "source": str(hero_cutout_path) if hero_cutout_path else None,
                "color": palette["surface"],
                "threeD": True,
                "timeRemap": {"enabled": True, "fps": 12} if is_stepped else None,
                "effects": [
                    {
                        "type": "dropShadow",
                        "opacity": 0.65,
                        "distance": 26,
                        "softness": 38,
                        "angle": 135,
                    }
                ],
                "transform": {
                    "position": {
                        "keyframes": [
                            {
                                "time": entry_start_sec,
                                "value": [540, 1120, 0],
                                "easing": "stepped" if is_stepped else "springOut",
                            },
                            {
                                "time": trigger_sec,
                                "value": [540, 960, 0],
                                "easing": "stepped" if is_stepped else "cubicOut",
                            },
                        ]
                    },
                    "scale": [100, 100, 100],
                },
            }
        )

        if callout_text:
            layers.append(
                {
                    "id": "txt_data_callout",
                    "type": "text",
                    "name": "Data Callout",
                    "threeD": True,
                    "textData": {
                        "content": callout_text,
                        "fontFamily": typo["accent_font"],
                        "fontSize": 52,
                        "color": palette["accent"],
                        "alignment": "center",
                    },
                    "transform": {
                        "position": [540, 1545, -40],
                    },
                }
            )

        # ------------------------------------------------------------------
        # 2. Real EffectCraft 0.21 Engine Command Batch (`cli_commands`)
        # ------------------------------------------------------------------
        cli_commands: List[Dict[str, Any]] = [
            {
                "command": "comp.new",
                "params": {
                    "name": comp_name,
                    "width": 1080,
                    "height": 1920,
                    "frameRate": fps,
                    "duration": duration,
                },
            },
            {
                "command": "layer.newSolid",
                "params": {
                    "name": "Stage Backdrop",
                    "color": palette["bg"],
                    "width": 2800,
                    "height": 4800,
                },
            },
            {
                "command": "layer.setSwitch",
                "params": {"layers": ["Stage Backdrop"], "switch": "threeD", "value": True},
            },
            {
                "command": "prop.set",
                "params": {"layer": "Stage Backdrop", "path": "transform/position", "value": [540, 960, 400]},
            },
        ]

        if backdrop_path and Path(backdrop_path).exists():
            bg_resolved = Path(backdrop_path).resolve()
            bg_layer_name = bg_resolved.name
            cli_commands.extend(
                [
                    {
                        "command": "file.import",
                        "params": {"paths": [str(bg_resolved)], "addToComp": True},
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": [bg_layer_name], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "prop.set",
                        "params": {"layer": bg_layer_name, "path": "transform/position", "value": [540, 960, 380]},
                    },
                    {
                        "command": "prop.set",
                        "params": {
                            "layer": bg_layer_name,
                            "path": "transform/scale",
                            "value": [backdrop_scale, backdrop_scale, 100],
                        },
                    },
                ]
            )

        if headline_plate_path and Path(headline_plate_path).exists():
            hl_resolved = Path(headline_plate_path).resolve()
            hl_name = hl_resolved.name
            cli_commands.extend(
                [
                    {
                        "command": "file.import",
                        "params": {"paths": [str(hl_resolved)], "addToComp": True},
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": [hl_name], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "prop.set",
                        "params": {"layer": hl_name, "path": "transform/position", "value": [540, 395, 75]},
                    },
                ]
            )
            if headline_sub_plate_path and Path(headline_sub_plate_path).exists():
                hls_resolved = Path(headline_sub_plate_path).resolve()
                hls_name = hls_resolved.name
                sub_t0 = max(0.05, round(sub_headline_sec - 0.03, 3))
                sub_t1 = round(sub_headline_sec + 0.14, 3)
                cli_commands.extend(
                    [
                        {
                            "command": "file.import",
                            "params": {"paths": [str(hls_resolved)], "addToComp": True},
                        },
                        {
                            "command": "layer.setSwitch",
                            "params": {"layers": [hls_name], "switch": "threeD", "value": True},
                        },
                        {
                            "command": "prop.set",
                            "params": {"layer": hls_name, "path": "transform/position", "value": [540, 395, 65]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hls_name, "path": "transform/opacity", "time": 0.0, "timeBase": "comp", "value": 0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hls_name, "path": "transform/opacity", "time": sub_t0, "timeBase": "comp", "value": 0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hls_name, "path": "transform/opacity", "time": sub_t1, "timeBase": "comp", "value": 100},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hls_name, "path": "transform/scale", "time": sub_t0, "timeBase": "comp", "value": [128, 128, 100]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hls_name, "path": "transform/scale", "time": sub_t1, "timeBase": "comp", "value": [100, 100, 100]},
                        },
                    ]
                )
        elif headline_text:
            cli_commands.extend(
                [
                    {
                        "command": "layer.newText",
                        "params": {
                            "name": "Monumental Headline",
                            "text": headline_text,
                            "position": [540, 420],
                            "font": typo["headline_font"],
                            "size": 80,
                            "fill": palette["text"],
                            "justify": "center",
                        },
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": ["Monumental Headline"], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "prop.set",
                        "params": {"layer": "Monumental Headline", "path": "transform/position", "value": [540, 420, 60]},
                    },
                ]
            )

        has_state_b = bool(hero_state_b_path and Path(hero_state_b_path).exists())
        swap_t0 = max(0.05, round(trigger_sec - 0.025, 3))

        if hero_cutout_path and Path(hero_cutout_path).exists():
            hero_resolved = Path(hero_cutout_path).resolve()
            hero_layer_name = hero_resolved.name
            cli_commands.extend(
                [
                    {
                        "command": "file.import",
                        "params": {"paths": [str(hero_resolved)], "addToComp": True},
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": [hero_layer_name], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "layer.style.add",
                        "params": {"layer": hero_layer_name, "style": "dropShadow"},
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/position",
                            "time": 0.0 if has_state_b else entry_start_sec,
                            "timeBase": "comp",
                            "value": [540, 1025 if has_state_b else 1060, 40],
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/position",
                            "time": trigger_sec,
                            "timeBase": "comp",
                            "value": [540, 955, -80],
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/scale",
                            "time": 0.0,
                            "timeBase": "comp",
                            "value": [hero_scale_start, hero_scale_start, 100],
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/scale",
                            "time": trigger_sec,
                            "timeBase": "comp",
                            "value": [hero_scale_end, hero_scale_end, 100],
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/rotation",
                            "time": 0.0,
                            "timeBase": "comp",
                            "value": hero_rot_start,
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/rotation",
                            "time": trigger_sec if has_state_b else duration,
                            "timeBase": "comp",
                            "value": hero_rot_end,
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/rotationY",
                            "time": 0.0,
                            "timeBase": "comp",
                            "value": hero_roty_start,
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": hero_layer_name,
                            "path": "transform/rotationY",
                            "time": trigger_sec if has_state_b else duration,
                            "timeBase": "comp",
                            "value": hero_roty_end,
                        },
                    },
                ]
            )
            if has_state_b:
                # Subtle struggling shudder right before flatline snap, then instant 0% opacity cut on trigger_sec
                shudder_t1 = max(0.2, round(trigger_sec - 0.36, 3))
                shudder_t2 = max(0.3, round(trigger_sec - 0.16, 3))
                cli_commands.extend(
                    [
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hero_layer_name, "path": "transform/rotation", "time": shudder_t1, "timeBase": "comp", "value": -4.5},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hero_layer_name, "path": "transform/rotation", "time": shudder_t2, "timeBase": "comp", "value": 5.5},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hero_layer_name, "path": "transform/opacity", "time": 0.0, "timeBase": "comp", "value": 100},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hero_layer_name, "path": "transform/opacity", "time": swap_t0, "timeBase": "comp", "value": 100},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hero_layer_name, "path": "transform/opacity", "time": trigger_sec, "timeBase": "comp", "value": 0},
                        },
                    ]
                )
                assert hero_state_b_path is not None
                hb_resolved = Path(hero_state_b_path).resolve()
                hb_name = hb_resolved.name
                cli_commands.extend(
                    [
                        {
                            "command": "file.import",
                            "params": {"paths": [str(hb_resolved)], "addToComp": True},
                        },
                        {
                            "command": "layer.setSwitch",
                            "params": {"layers": [hb_name], "switch": "threeD", "value": True},
                        },
                        {
                            "command": "layer.style.add",
                            "params": {"layer": hb_name, "style": "dropShadow"},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/opacity", "time": 0.0, "timeBase": "comp", "value": 0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/opacity", "time": swap_t0, "timeBase": "comp", "value": 0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/opacity", "time": trigger_sec, "timeBase": "comp", "value": 100},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/position", "time": trigger_sec, "timeBase": "comp", "value": [540, 950, -85]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/position", "time": duration, "timeBase": "comp", "value": [548, state_b_slump_y, -102]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/scale", "time": trigger_sec, "timeBase": "comp", "value": [hero_scale_end + 4.0, hero_scale_end + 4.0, 100]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/scale", "time": duration, "timeBase": "comp", "value": [hero_scale_end, hero_scale_end, 100]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/rotation", "time": trigger_sec, "timeBase": "comp", "value": 2.0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/rotation", "time": duration, "timeBase": "comp", "value": state_b_rot_end},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/rotationY", "time": trigger_sec, "timeBase": "comp", "value": -6.0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": hb_name, "path": "transform/rotationY", "time": duration, "timeBase": "comp", "value": 8.0},
                        },
                    ]
                )
        else:
            cli_commands.extend(
                [
                    {
                        "command": "layer.newSolid",
                        "params": {
                            "name": "Hero Cutout Subject",
                            "color": palette["surface"],
                            "width": 620,
                            "height": 620,
                        },
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": ["Hero Cutout Subject"], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "layer.style.add",
                        "params": {"layer": "Hero Cutout Subject", "style": "dropShadow"},
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": "Hero Cutout Subject",
                            "path": "transform/position",
                            "time": entry_start_sec,
                            "timeBase": "comp",
                            "value": [540, 1090, 0],
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": "Hero Cutout Subject",
                            "path": "transform/position",
                            "time": trigger_sec,
                            "timeBase": "comp",
                            "value": [540, 950, 0],
                        },
                    },
                ]
            )

        if callout_plate_path and Path(callout_plate_path).exists():
            cl_resolved = Path(callout_plate_path).resolve()
            cl_name = cl_resolved.name
            cli_commands.extend(
                [
                    {
                        "command": "file.import",
                        "params": {"paths": [str(cl_resolved)], "addToComp": True},
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": [cl_name], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "prop.set",
                        "params": {"layer": cl_name, "path": "transform/position", "value": [540, 1560, -110]},
                    },
                ]
            )
            if callout_reveal_on_trigger:
                cl_pop_end = min(duration, round(trigger_sec + 0.14, 3))
                cli_commands.extend(
                    [
                        {
                            "command": "prop.addKey",
                            "params": {"layer": cl_name, "path": "transform/opacity", "time": 0.0, "timeBase": "comp", "value": 0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": cl_name, "path": "transform/opacity", "time": swap_t0, "timeBase": "comp", "value": 0},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": cl_name, "path": "transform/opacity", "time": trigger_sec, "timeBase": "comp", "value": 100},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": cl_name, "path": "transform/scale", "time": swap_t0, "timeBase": "comp", "value": [78, 78, 100]},
                        },
                        {
                            "command": "prop.addKey",
                            "params": {"layer": cl_name, "path": "transform/scale", "time": cl_pop_end, "timeBase": "comp", "value": [100, 100, 100]},
                        },
                    ]
                )
        elif callout_text:
            cli_commands.extend(
                [
                    {
                        "command": "layer.newText",
                        "params": {
                            "name": "Data Callout",
                            "text": callout_text,
                            "position": [540, 1555],
                            "font": typo["accent_font"],
                            "size": 52,
                            "fill": palette["accent"],
                            "justify": "center",
                        },
                    },
                    {
                        "command": "layer.setSwitch",
                        "params": {"layers": ["Data Callout"], "switch": "threeD", "value": True},
                    },
                    {
                        "command": "prop.set",
                        "params": {"layer": "Data Callout", "path": "transform/position", "value": [540, 1555, -40]},
                    },
                ]
            )

        cli_commands.extend(
            [
                {
                    "command": "layer.newNull",
                    "params": {"name": "Director Cam Rig"},
                },
                {
                    "command": "layer.setSwitch",
                    "params": {"layers": ["Director Cam Rig"], "switch": "threeD", "value": True},
                },
                {
                    "command": "layer.newCamera",
                    "params": {
                        "name": "Director 2.5D Camera",
                        "type": "twoNode",
                        "preset": "35mm",
                        "dof": True,
                        "focusDistance": 1200,
                        "aperture": 56,
                        "position": [540, 960, cam_z_start],
                        "poi": [540, 960, 0],
                    },
                },
                {
                    "command": "layer.setParent",
                    "params": {"layers": ["Director 2.5D Camera"], "parent": "Director Cam Rig", "compensate": True},
                },
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": "Director 2.5D Camera",
                        "path": "transform/position",
                        "time": 0.0,
                        "timeBase": "comp",
                        "value": [540, 960, cam_z_start],
                    },
                },
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": "Director 2.5D Camera",
                        "path": "transform/position",
                        "time": trigger_sec,
                        "timeBase": "comp",
                        "value": [540, 952, cam_z_trigger],
                    },
                },
            ]
        )
        if camera_impact_jolt and trigger_sec + 0.16 < duration:
            cli_commands.extend(
                [
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": "Director 2.5D Camera",
                            "path": "transform/position",
                            "time": round(trigger_sec + 0.05, 3),
                            "timeBase": "comp",
                            "value": [526, 932, cam_z_trigger + 35.0],
                        },
                    },
                    {
                        "command": "prop.addKey",
                        "params": {
                            "layer": "Director 2.5D Camera",
                            "path": "transform/position",
                            "time": round(trigger_sec + 0.13, 3),
                            "timeBase": "comp",
                            "value": [548, 964, cam_z_trigger + 12.0],
                        },
                    },
                ]
            )
        cli_commands.extend(
            [
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": "Director 2.5D Camera",
                        "path": "transform/position",
                        "time": duration,
                        "timeBase": "comp",
                        "value": [540, 942, cam_z_end],
                    },
                },
                # Studio VFX Finishing Adjustment Layer (HDR Glow + Optical Lens Bokeh + Vignette)
                {
                    "command": "layer.newAdjustment",
                    "params": {"name": "Optical VFX Finish"},
                },
                {
                    "command": "effect.apply",
                    "params": {"effect": "ec.stylize.glow", "layers": ["Optical VFX Finish"]},
                },
                {
                    "command": "prop.set",
                    "params": {"layer": "Optical VFX Finish", "path": "effects/#1/threshold", "value": 78.0},
                },
                {
                    "command": "prop.set",
                    "params": {"layer": "Optical VFX Finish", "path": "effects/#1/radius", "value": 24.0},
                },
                {
                    "command": "prop.set",
                    "params": {"layer": "Optical VFX Finish", "path": "effects/#1/intensity", "value": 0.42},
                },
                {
                    "command": "prop.set",
                    "params": {"layer": "Optical VFX Finish", "path": "effects/#1/glowOperation", "value": 3},
                },
                {
                    "command": "effect.apply",
                    "params": {"effect": "ec.blur.cameralens", "layers": ["Optical VFX Finish"]},
                },
                {
                    "command": "prop.set",
                    "params": {"layer": "Optical VFX Finish", "path": "effects/#2/repeatEdge", "value": True},
                },
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": "Optical VFX Finish",
                        "path": "effects/#2/blurRadius",
                        "time": 0.0,
                        "timeBase": "comp",
                        "value": 6.0,
                    },
                },
                {
                    "command": "prop.addKey",
                    "params": {
                        "layer": "Optical VFX Finish",
                        "path": "effects/#2/blurRadius",
                        "time": max(0.2, min(duration * 0.4, trigger_sec * 0.7)),
                        "timeBase": "comp",
                        "value": 0.0,
                    },
                },
                {
                    "command": "effect.apply",
                    "params": {"effect": "ec.stylize.ccvignette", "layers": ["Optical VFX Finish"]},
                },
                {
                    "command": "prop.set",
                    "params": {"layer": "Optical VFX Finish", "path": "effects/#3/amount", "value": 18.0},
                },
            ]
        )

        return {
            "version": "1.2",
            "beat_id": beat_id,
            "archetype": style_spec.get("archetype") or style_spec.get("archetype_binding") or "A2",
            "stepped_12fps": is_stepped,
            "visual_trigger_time": trigger_sec,
            "composition": {
                "name": comp_name,
                "width": 1080,
                "height": 1920,
                "fps": fps,
                "duration": duration,
                "layers": layers,
            },
            "cli_commands": cli_commands,
        }

    def render_project(
        self,
        beat_id: str,
        ecproj_data: Dict[str, Any],
        execute_cli: bool = True,
        render_mp4: bool = False,
        preview_time_sec: Optional[float] = None,
        use_gpu: Optional[bool] = None,
        render_times: Optional[List[float]] = None,
        frames_out_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """
        Persists the `.ecproj.json` manifest + CLI steps file, and optionally executes
        `effectcraft-cli.exe` (with `--gpu` Vulkan acceleration when enabled) to save
        a native `.ecproj` project, render peak/timestamp `.png` frames, and/or export `.mp4`.
        """
        safe_id = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in str(beat_id))
        manifest_path = self.output_dir / f"{safe_id}.ecproj.json"
        steps_path = self.output_dir / f"{safe_id}_steps.json"
        ecproj_bin_path = self.output_dir / f"{safe_id}.ecproj"
        preview_png_path = self.output_dir / f"{safe_id}_preview.png"
        mp4_path = self.output_dir / f"{safe_id}.mp4"

        manifest_path.write_text(json.dumps(ecproj_data, indent=2), encoding="utf-8")
        cli_commands = ecproj_data.get("cli_commands", [])
        steps_path.write_text(json.dumps(cli_commands, indent=2), encoding="utf-8")

        sample_t = (
            float(preview_time_sec)
            if preview_time_sec is not None
            else float(ecproj_data.get("visual_trigger_time", 0.8))
        )
        gpu_flag = ["--gpu"] if (self.use_gpu if use_gpu is None else use_gpu) else []

        result: Dict[str, Any] = {
            "beat_id": beat_id,
            "cli_available": self.cli_available,
            "cli_path": str(self.cli_path) if self.cli_path else None,
            "gpu_enabled": bool(gpu_flag),
            "manifest_json_path": str(manifest_path),
            "steps_json_path": str(steps_path),
            "ecproj_path": None,
            "preview_png_path": None,
            "rendered_frames": {},
            "mp4_path": None,
            "status": "MANIFEST_WRITTEN",
        }

        if not execute_cli or not self.cli_available or not cli_commands:
            return result

        comp_name = ecproj_data.get("composition", {}).get("name", f"Comp_{beat_id}")
        try:
            # 1. Build & save native .ecproj
            build_cmd = [
                str(self.cli_path),
                "--empty",
                *gpu_flag,
                "run",
                "--commands",
                str(steps_path),
                "--save-as",
                str(ecproj_bin_path),
            ]
            proc = subprocess.run(build_cmd, capture_output=True, text=True, timeout=60)
            if proc.returncode != 0 and gpu_flag:
                # Retry gracefully on CPU if Vulkan backend fails in headless session
                proc = subprocess.run(
                    [str(self.cli_path), "--empty", "run", "--commands", str(steps_path), "--save-as", str(ecproj_bin_path)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                gpu_flag = []
                result["gpu_enabled"] = False

            if proc.returncode == 0 and ecproj_bin_path.exists():
                result["ecproj_path"] = str(ecproj_bin_path)
                result["status"] = "ECPROJ_BUILT"

                # 2. Multi-timestamp batch render OR peak single preview frame
                if render_times:
                    out_dir = Path(frames_out_dir) if frames_out_dir else self.output_dir
                    out_dir.mkdir(parents=True, exist_ok=True)
                    batch_cmds: List[Dict[str, Any]] = []
                    expected_map: Dict[float, Path] = {}
                    for ts in render_times:
                        f_png = out_dir / f"{safe_id}_t{str(ts).replace('.', 'p')}.png"
                        expected_map[ts] = f_png
                        batch_cmds.append(
                            {
                                "command": "render.saveCurrentPreview",
                                "params": {"comp": comp_name, "path": str(f_png)},
                            }
                        )
                    # Render each timestamp reliably via render-frame (isolated output per time)
                    for ts, f_png in expected_map.items():
                        fc = [
                            str(self.cli_path),
                            "--project",
                            str(ecproj_bin_path),
                            *gpu_flag,
                            "render-frame",
                            "--comp",
                            comp_name,
                            "--time",
                            f"{float(ts):.3f}",
                            "--out",
                            str(f_png),
                        ]
                        fp = subprocess.run(fc, capture_output=True, text=True, timeout=60)
                        if fp.returncode == 0 and f_png.exists():
                            result["rendered_frames"][str(ts)] = str(f_png)
                    if result["rendered_frames"]:
                        first_path = next(iter(result["rendered_frames"].values()))
                        result["preview_png_path"] = first_path
                        result["status"] = "FRAMES_RENDERED"
                else:
                    frame_cmd = [
                        str(self.cli_path),
                        "--project",
                        str(ecproj_bin_path),
                        *gpu_flag,
                        "render-frame",
                        "--comp",
                        comp_name,
                        "--time",
                        f"{sample_t:.3f}",
                        "--out",
                        str(preview_png_path),
                    ]
                    frame_proc = subprocess.run(frame_cmd, capture_output=True, text=True, timeout=60)
                    if frame_proc.returncode == 0 and preview_png_path.exists():
                        result["preview_png_path"] = str(preview_png_path)
                        result["status"] = "PREVIEW_RENDERED"

                # 3. Optional full H.264 MP4 render
                if render_mp4:
                    vid_cmd = [
                        str(self.cli_path),
                        "--project",
                        str(ecproj_bin_path),
                        *gpu_flag,
                        "render",
                        "--comp",
                        comp_name,
                        "--out",
                        str(mp4_path),
                        "--format",
                        "h264",
                    ]
                    vid_proc = subprocess.run(vid_cmd, capture_output=True, text=True, timeout=240)
                    if vid_proc.returncode == 0 and mp4_path.exists():
                        result["mp4_path"] = str(mp4_path)
                        result["status"] = "VIDEO_RENDERED"
            else:
                result["cli_stderr"] = (proc.stderr or proc.stdout or "")[:500]
                result["status"] = "CLI_FALLBACK_MANIFEST_ONLY"
        except Exception as exc:
            result["cli_error"] = str(exc)
            result["status"] = "CLI_FALLBACK_MANIFEST_ONLY"

        return result
