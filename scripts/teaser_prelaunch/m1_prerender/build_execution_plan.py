"""
Milestone 1 Component 3: Complete 25.0s (750 Frames @ 30fps) Vertical 3:4 (1080x1440)
Execution Plan, Scene Manifest, and Cook Reference Harness Builder.

Outputs exclusively to:
  data/campaigns/google_dev_debut_2026/outputs/prelaunch_teaser_2026_11_27/02_execution_plan/
    - TEASER_EXECUTION_PLAN.md
    - teaser_scene_manifest.json
    - cook/BRIEF.md
    - cook/SHOTS.md
    - cook/ROUNDS.md
    - cook/refs/R01.png .. R06.png (reference anchor PNG stills; zero .mp4 files)
"""

from __future__ import annotations

import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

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
ENVATO_DIR = OUT_ROOT / "00_envato_session_and_lookbook"
WORDMARK_DIR = OUT_ROOT / "01_brandkit_wordmarks"
PLAN_DIR = OUT_ROOT / "02_execution_plan"
COOK_DIR = PLAN_DIR / "cook"
COOK_REFS_DIR = COOK_DIR / "refs"


FEATURED_PLATFORMS: List[str] = [
    "CompetitorLens AI",
    "Meridian",
    "QuoteAudit Bilingual",
    "FlowDoc AI",
    "lenscapecompany.com",
    "thenook.shop",
]

ENGINEERING_PILLARS: List[str] = [
    "Full-Stack TypeScript, React & Python on Google Cloud Run",
    "Gemini & Claude Structured Workflows",
    "3-Layer Cost Guardrails",
    "Automated Media & Analytics Pipelines",
]


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_scenes_list(selected_wordmark_svg: str, selected_wordmark_png: str) -> List[Dict[str, Any]]:
    return [
        {
            "id": "S01",
            "act": "ACT_I_IGNITION",
            "title": "Frame-0 Veo 3.1 Atmospheric Ignition & 3D Gimbal Pullback",
            "start_s": 0.0,
            "end_s": 2.0,
            "duration_s": 2.0,
            "start_frame": 0,
            "end_frame": 60,
            "duration_frames": 60,
            "primary_engine": "effectcraft",
            "engines_used": ["veo", "effectcraft", "motion-studio"],
            "archetype": "A7",
            "composition_code": "C1",
            "chameleon_paradigm": "P1",
            "camera_flight_axis": "FLY_THROUGH_Z",
            "focal": {"entry": [540, 720], "hero": [540, 720], "exit": [540, 680]},
            "envato_ref_anchor": "R01",
            "platforms_featured": [],
            "pillars_featured": [],
            "assets_planned": {
                "veo_clip_id": "veo_clip_01_cirrus_strata_glass",
                "veo_model": "veo-3.1-generate-001",
                "gcp_project": "the-nook-469917",
                "effectcraft_camera": {
                    "type": "twoNode",
                    "preset": "35mm",
                    "z_from": -920.0,
                    "z_to": -1050.0,
                    "dof_hex_blur_entry": 3.8,
                    "dof_hold": 0.0,
                },
                "effectcraft_vfx": [
                    "ec.perspective.ccspotlight",
                    "ec.stylize.glow",
                    "ec.stylize.ccvignette",
                    "ec.blur.cameralens",
                ],
            },
            "visuals": {
                "editorial_headline": "Production Cloud. *Engineered* Clean.",
                "data_callout": "Cirrus Cloud Lab",
            },
            "transformation": {
                "state_a": "Frame-0 85% illuminated storm-lit cirrus strata over obsidian glass (zero black frame)",
                "action": "Two-Node 35mm gimbal camera pulls back from Z=-920 to -1050 as Hexagon lens bokeh racks to 0.0px sharp",
                "state_b": "Mixed-font editorial title locks clean in C1 upper-center stack",
            },
            "audio_cues": {
                "bgm_section": "Intro_Sub_Pulse",
                "sfx_hits": [
                    {"time_s": 0.0, "source": "envato_clean:1 Difourks Ambience - Mystical C#.wav"},
                    {"time_s": 0.0, "source": "envato_clean:CLOCKTick_Clock Timer Ticking Windup Riser.wav"},
                    {"time_s": 0.0, "source": "sfx_lib:subdrop"},
                ],
            },
        },
        {
            "id": "S02",
            "act": "ACT_I_IGNITION",
            "title": "Percussive 6-Frame Fluted-Glass Shutter & Cloud Run Stack Lock",
            "start_s": 2.0,
            "end_s": 3.5,
            "duration_s": 1.5,
            "start_frame": 60,
            "end_frame": 105,
            "duration_frames": 45,
            "primary_engine": "motion-studio",
            "engines_used": ["motion-studio"],
            "archetype": "A1",
            "composition_code": "C2",
            "chameleon_paradigm": "P7",
            "camera_flight_axis": "PAN_LEFT",
            "focal": {"entry": [620, 660], "hero": [520, 680], "exit": [440, 700]},
            "envato_ref_anchor": "R02",
            "platforms_featured": [],
            "pillars_featured": ["Full-Stack TypeScript, React & Python on Google Cloud Run"],
            "assets_planned": {
                "pbr_textures": ["data/assets/carousel_v2_assets/textures/metal_plate_Diffuse.jpg"],
                "stock_video": "data/assets/free_api_cache/stock_media/pixabay_27920.mp4",
                "allowlisted_icons": ["google-cloud.svg", "typescript.svg", "docker.svg"],
                "allowlisted_icons_source": "data/assets/carousel_v2_assets/icons/ (canonical exact filenames; or explicit *_512.svg filename mapping from data/assets/free_api_cache/vectors_icons/, never wildcard-globbing)",
            },
            "visuals": {
                "editorial_headline": "Full-Stack *Cloud Run* Systems",
                "data_callout": "TypeScript · React · Python",
            },
            "transformation": {
                "state_a": "Three 6-frame (0.20s at 2.00s, 2.20s, 2.40s) split-boundary optical shutter flashes",
                "action": "Fluted-glass feDisplacementMap diopter sweeps across brushed anodized metal stage at 2.60s",
                "state_b": "Crisp 0.90s full-stack architecture lock in C2 left-inspector layout",
            },
            "audio_cues": {
                "bgm_section": "Intro_Riser_Build",
                "sfx_hits": [
                    {"time_s": 2.0, "source": "sfx_lib:snap"},
                    {"time_s": 2.2, "source": "sfx_lib:snap"},
                    {"time_s": 2.4, "source": "sfx_lib:snap"},
                    {"time_s": 2.6, "source": "envato_clean:clean_whoosh_01.wav"},
                ],
            },
        },
        {
            "id": "S03",
            "act": "ACT_II_AI_SUITE_PROOF",
            "title": "CompetitorLens AI Live Grounding, 3-Layer Cost Guardrail & jsPDF Brief",
            "start_s": 3.5,
            "end_s": 6.0,
            "duration_s": 2.5,
            "start_frame": 105,
            "end_frame": 180,
            "duration_frames": 75,
            "primary_engine": "effectcraft",
            "engines_used": ["effectcraft", "motion-studio"],
            "archetype": "A1",
            "composition_code": "C3",
            "chameleon_paradigm": "P6",
            "camera_flight_axis": "DIAGONAL_VECTOR",
            "focal": {"entry": [480, 520], "hero": [540, 560], "exit": [600, 620]},
            "envato_ref_anchor": "R03",
            "platforms_featured": ["CompetitorLens AI"],
            "pillars_featured": [
                "Gemini & Claude Structured Workflows",
                "3-Layer Cost Guardrails",
            ],
            "assets_planned": {
                "platform_plate": "CompetitorLens AI (competitorlens.ai.studio live home + 3-page jsPDF brief)",
                "allowlisted_icons": ["gemini.svg", "shield.svg"],
                "allowlisted_icons_source": "data/assets/carousel_v2_assets/icons/ (canonical exact filenames; or explicit *_512.svg filename mapping from data/assets/free_api_cache/vectors_icons/, never wildcard-globbing)",
                "effectcraft_camera": {
                    "type": "twoNode",
                    "preset": "35mm",
                    "z_planes": [260, 115, 0, -60],
                    "dof_hex_blur_entry": 3.2,
                    "dof_hold": 0.0,
                },
                "effectcraft_vfx": [
                    "ec.perspective.ccspotlight",
                    "ec.stylize.glow",
                    "ec.blur.cameralens",
                ],
            },
            "visuals": {
                "editorial_headline": "CompetitorLens AI *Live* Briefs",
                "data_callout": "3-Layer Cost Guardrail · 3-Page jsPDF",
            },
            "transformation": {
                "state_a": "2.1x macro on urlContext + googleSearch grounding JSON responseSchema",
                "action": "35mm gimbal dollies to 1.0x hold at 4.25s as 3-page jsPDF executive brief and 2-per-24h guardrail capsule fan open",
                "state_b": "Inverted C3 showcase hold followed by diagonal vector exit at 5.65s",
            },
            "audio_cues": {
                "bgm_section": "Verse_Beat_Grid_A",
                "sfx_hits": [
                    {"time_s": 3.5, "source": "sfx_lib:pop"},
                    {"time_s": 4.25, "source": "envato_clean:clean_card_flip.wav"},
                    {"time_s": 5.65, "source": "envato_clean:clean_whoosh_01.wav"},
                ],
            },
        },
        {
            "id": "S04",
            "act": "ACT_II_AI_SUITE_PROOF",
            "title": "QuoteAudit Bilingual EN/ES PDF Extraction & Deterministic Python Tax Proof",
            "start_s": 6.0,
            "end_s": 8.0,
            "duration_s": 2.0,
            "start_frame": 180,
            "end_frame": 240,
            "duration_frames": 60,
            "primary_engine": "motion-studio",
            "engines_used": ["motion-studio"],
            "archetype": "A1",
            "composition_code": "C4",
            "chameleon_paradigm": "P2",
            "camera_flight_axis": "DROP_DOWN",
            "focal": {"entry": [540, 420], "hero": [540, 700], "exit": [540, 960]},
            "envato_ref_anchor": "R04",
            "platforms_featured": ["QuoteAudit Bilingual"],
            "pillars_featured": ["Gemini & Claude Structured Workflows"],
            "assets_planned": {
                "platform_plate": "QuoteAudit Bilingual EN/ES vendor quote schema & Python math audit UI",
                "allowlisted_icons": ["terminal.svg", "shield.svg"],
                "allowlisted_icons_source": "data/assets/carousel_v2_assets/icons/ (canonical exact filenames; or explicit *_512.svg filename mapping from data/assets/free_api_cache/vectors_icons/, never wildcard-globbing)",
            },
            "visuals": {
                "editorial_headline": "QuoteAudit Bilingual *Python* Proof",
                "data_callout": "EN/ES PDF Schema · Deterministic Tax Check",
            },
            "transformation": {
                "state_a": "Bilingual English and Spanish vendor PDF streams into strict JSON line-item rows in upper stage",
                "action": "Liquid-glass squircle morphs open at 6.75s as sandboxed Python verifies subtotals and flags tax rounding",
                "state_b": "CSV and JSON deterministic audit badge locks across C4 mid-bridge layout",
            },
            "audio_cues": {
                "bgm_section": "Verse_Beat_Grid_A",
                "sfx_hits": [
                    {"time_s": 6.0, "source": "sfx_lib:slide"},
                    {"time_s": 6.75, "source": "sfx_lib:chime"},
                ],
            },
        },
        {
            "id": "S05",
            "act": "ACT_II_AI_SUITE_PROOF",
            "title": "FlowDoc AI Multimodal Video-to-SOP Timestamp Player & Markdown Export",
            "start_s": 8.0,
            "end_s": 10.0,
            "duration_s": 2.0,
            "start_frame": 240,
            "end_frame": 300,
            "duration_frames": 60,
            "primary_engine": "motion-studio",
            "engines_used": ["motion-studio"],
            "archetype": "A1",
            "composition_code": "C2",
            "chameleon_paradigm": "P6",
            "camera_flight_axis": "PAN_RIGHT",
            "focal": {"entry": [420, 680], "hero": [540, 680], "exit": [660, 680]},
            "envato_ref_anchor": "R03",
            "platforms_featured": ["FlowDoc AI"],
            "pillars_featured": ["Gemini & Claude Structured Workflows"],
            "assets_planned": {
                "platform_plate": "FlowDoc AI interactive timestamp-linked HTML5 workflow player & SOP panel",
                "allowlisted_icons": ["gemini.svg"],
                "allowlisted_icons_source": "data/assets/carousel_v2_assets/icons/ (canonical exact filenames; or explicit *_512.svg filename mapping from data/assets/free_api_cache/vectors_icons/, never wildcard-globbing)",
            },
            "visuals": {
                "editorial_headline": "FlowDoc AI *Video* to SOP",
                "data_callout": "Timestamp Player · Notion Markdown",
            },
            "transformation": {
                "state_a": "Recorded software workflow loads into FlowDoc AI multimodal analysis stage",
                "action": "Pointer clicks SOP timestamp 00:18 at 8.75s, seeking HTML5 video player and illuminating Signal Amber Edge-Case Warning",
                "state_b": "One-click Notion and Confluence Markdown export state locks clean",
            },
            "audio_cues": {
                "bgm_section": "Verse_Beat_Grid_B",
                "sfx_hits": [
                    {"time_s": 8.75, "source": "sfx_lib:key_click"},
                    {"time_s": 9.65, "source": "envato_clean:clean_whoosh_01.wav"},
                ],
            },
        },
        {
            "id": "S06",
            "act": "ACT_III_SAAS_AND_PRODUCTION_WEB",
            "title": "Meridian Caribbean Wholesale Trade OS & 3D PolyHaven Hardware Anchor",
            "start_s": 10.0,
            "end_s": 12.5,
            "duration_s": 2.5,
            "start_frame": 300,
            "end_frame": 375,
            "duration_frames": 75,
            "primary_engine": "effectcraft",
            "engines_used": ["effectcraft"],
            "archetype": "A2",
            "composition_code": "C1",
            "chameleon_paradigm": "P6",
            "camera_flight_axis": "RISE_UP",
            "focal": {"entry": [540, 820], "hero": [540, 680], "exit": [540, 560]},
            "envato_ref_anchor": "R03",
            "platforms_featured": ["Meridian"],
            "pillars_featured": ["Full-Stack TypeScript, React & Python on Google Cloud Run"],
            "assets_planned": {
                "polyhaven_3d_glb": "circuit_board.glb",
                "pbr_textures": ["data/assets/carousel_v2_assets/textures/brushed_concrete_Diffuse.jpg"],
                "platform_plate": "Meridian inventory, Google Drive OAuth photo intake & QuickBooks sync plate",
                "effectcraft_camera": {
                    "type": "twoNode",
                    "preset": "35mm",
                    "z_planes": [260, 115, 0, -55],
                    "dof_hex_blur_entry": 3.4,
                    "dof_hold": 0.0,
                },
                "effectcraft_vfx": [
                    "ec.perspective.ccspotlight",
                    "ec.stylize.glow",
                    "ec.blur.cameralens",
                ],
            },
            "visuals": {
                "editorial_headline": "Meridian *Caribbean* Trade OS",
                "data_callout": "Drive OAuth · QuickBooks Sync",
            },
            "transformation": {
                "state_a": "CC0 PolyHaven 3D .glb compute model and Google Drive product folder batch enter deep emerald-navy 3D stage",
                "action": "At 11.00s musical groove step-up, AI SKU catalog snaps into wholesale buyer order intake",
                "state_b": "QuickBooks bookkeeping sync confirmation locks on Z=0 hero plane",
            },
            "audio_cues": {
                "bgm_section": "Pre_Drop_Step_Up",
                "sfx_hits": [
                    {"time_s": 10.0, "source": "sfx_lib:sub_impact"},
                    {"time_s": 11.0, "source": "envato_clean:clean_card_flip.wav"},
                ],
            },
        },
        {
            "id": "S07",
            "act": "ACT_III_SAAS_AND_PRODUCTION_WEB",
            "title": "lenscapecompany.com Dual-Device Gimbal Showcase & Media/GA4 Pipeline",
            "start_s": 12.5,
            "end_s": 14.5,
            "duration_s": 2.0,
            "start_frame": 375,
            "end_frame": 435,
            "duration_frames": 60,
            "primary_engine": "effectcraft",
            "engines_used": ["effectcraft"],
            "archetype": "A7",
            "composition_code": "C5",
            "chameleon_paradigm": "P7",
            "camera_flight_axis": "PAN_LEFT",
            "focal": {"entry": [640, 660], "hero": [540, 660], "exit": [440, 660]},
            "envato_ref_anchor": "R04",
            "platforms_featured": ["lenscapecompany.com"],
            "pillars_featured": ["Automated Media & Analytics Pipelines"],
            "assets_planned": {
                "platform_plate": "W2-LI-03_lenscape_desktop.png (cropped tightly to y:0..605, cleanly above [SYSTEM] PROTOCOL at y=630 and SYS.OK at y=690) + W2-LI-03_lenscape_mobile.png (with bottom [SYSTEM] PROTOCOL footer line cropped/masked)",
                "polyhaven_3d_glb": "Camera_01.glb",
                "stock_plate": "data/assets/free_api_cache/stock_media/unsplash_h1QDGo4ORsk.jpg",
                "effectcraft_camera": {
                    "type": "twoNode",
                    "preset": "35mm",
                    "z_planes": [260, 70, -45],
                    "dof_hex_blur_entry": 2.8,
                    "dof_hold": 0.0,
                },
            },
            "visuals": {
                "editorial_headline": "lenscapecompany.com *Live* Stack",
                "data_callout": "WebP & HLS Media · GA4 Telemetry",
            },
            "transformation": {
                "state_a": "Banked 35mm gimbal arrival onto upper desktop hero plate at Z=+70",
                "action": "Responsive mobile viewport plane glides forward on Z=-45 at 13.25s with optical focus pull",
                "state_b": "Dual-device production web hold showcasing automated WebP/HLS delivery and GA4 telemetry",
            },
            "audio_cues": {
                "bgm_section": "Pre_Drop_Step_Up",
                "sfx_hits": [
                    {"time_s": 12.5, "source": "sfx_lib:shutter_click"},
                    {"time_s": 14.15, "source": "envato_clean:clean_whoosh_01.wav"},
                ],
            },
        },
        {
            "id": "S08",
            "act": "ACT_III_SAAS_AND_PRODUCTION_WEB",
            "title": "thenook.shop Custom E-Commerce Storefront & Cloud Media Delivery",
            "start_s": 14.5,
            "end_s": 16.5,
            "duration_s": 2.0,
            "start_frame": 435,
            "end_frame": 495,
            "duration_frames": 60,
            "primary_engine": "effectcraft",
            "engines_used": ["effectcraft"],
            "archetype": "A7",
            "composition_code": "C2",
            "chameleon_paradigm": "P1",
            "camera_flight_axis": "DIAGONAL_VECTOR",
            "focal": {"entry": [460, 640], "hero": [540, 680], "exit": [620, 740]},
            "envato_ref_anchor": "R04",
            "platforms_featured": ["thenook.shop"],
            "pillars_featured": [
                "Full-Stack TypeScript, React & Python on Google Cloud Run",
                "Automated Media & Analytics Pipelines",
            ],
            "assets_planned": {
                "platform_plate": "W2-LI-03_thenook_desktop.png + W2-LI-03_thenook_mobile.png",
                "polyhaven_3d_glb": "modern_arm_chair_01.glb",
                "stock_plate": "data/assets/free_api_cache/stock_media/unsplash_a8OuPQdyvIs.jpg",
                "effectcraft_camera": {
                    "type": "twoNode",
                    "preset": "35mm",
                    "z_planes": [260, 65, -40],
                    "dof_hex_blur_entry": 2.8,
                    "dof_hold": 0.0,
                },
            },
            "visuals": {
                "editorial_headline": "thenook.shop *Custom* Commerce",
                "data_callout": "Interactive Storefront · Cloud CDN",
            },
            "transformation": {
                "state_a": "Warm architectural storefront hero enters through raking amber spotlight cone at Z=+65",
                "action": "Custom mobile storefront (Order Now hero) racks into 0.0px crisp focus at 15.25s on Z=-40",
                "state_b": "Chiaroscuro storefront proof hold followed by diagonal Z-dive at 16.15s",
            },
            "audio_cues": {
                "bgm_section": "Pre_Drop_Accel",
                "sfx_hits": [
                    {"time_s": 14.5, "source": "sfx_lib:pop"},
                    {"time_s": 16.1, "source": "sfx_lib:soft_whoosh"},
                ],
            },
        },
        {
            "id": "S09",
            "act": "ACT_IV_CONVERGENCE_AND_CLIMAX",
            "title": "Veo 3.1 Optical Conduit & 4-Pillar Engineering Synthesis",
            "start_s": 16.5,
            "end_s": 18.0,
            "duration_s": 1.5,
            "start_frame": 495,
            "end_frame": 540,
            "duration_frames": 45,
            "primary_engine": "motion-studio",
            "engines_used": ["veo", "motion-studio"],
            "archetype": "A1",
            "composition_code": "C3",
            "chameleon_paradigm": "P2",
            "camera_flight_axis": "FLY_THROUGH_Z",
            "focal": {"entry": [540, 560], "hero": [540, 540], "exit": [540, 520]},
            "envato_ref_anchor": "R05",
            "platforms_featured": [],
            "pillars_featured": [
                "Full-Stack TypeScript, React & Python on Google Cloud Run",
                "Gemini & Claude Structured Workflows",
                "3-Layer Cost Guardrails",
                "Automated Media & Analytics Pipelines",
            ],
            "assets_planned": {
                "veo_clip_id": "veo_clip_02_optical_conduit_monolith",
                "veo_model": "veo-3.1-generate-001",
                "gcp_project": "the-nook-469917",
                "stock_video": "data/assets/free_api_cache/stock_media/pixabay_278840.mp4",
            },
            "visuals": {
                "editorial_headline": "Four Pillars. *Zero* Guesswork.",
                "data_callout": "Cloud Run · Schemas · Guardrails · Media",
            },
            "transformation": {
                "state_a": "Veo 3.1 refractive glass and optical fiber streams converge in deep navy and amber",
                "action": "Three 15-frame (0.50s at 16.5s, 17.0s, 17.5s) beat-locked highlights lock all 4 engineering pillars",
                "state_b": "Forward Z-portal acceleration into pre-drop recall",
            },
            "audio_cues": {
                "bgm_section": "Climax_Riser_Start",
                "sfx_hits": [
                    {"time_s": 16.5, "source": "sfx_lib:tick"},
                    {"time_s": 17.0, "source": "sfx_lib:tick"},
                    {"time_s": 17.5, "source": "sfx_lib:riser_sweep"},
                ],
            },
        },
        {
            "id": "S10",
            "act": "ACT_IV_CONVERGENCE_AND_CLIMAX",
            "title": "6-Platform Rapid Shutter Recall & 80% Pre-Drop Stutter Pocket",
            "start_s": 18.0,
            "end_s": 20.0,
            "duration_s": 2.0,
            "start_frame": 540,
            "end_frame": 600,
            "duration_frames": 60,
            "primary_engine": "motion-studio",
            "engines_used": ["motion-studio", "effectcraft"],
            "archetype": "A1",
            "composition_code": "C5",
            "chameleon_paradigm": "P7",
            "camera_flight_axis": "FLY_THROUGH_Z",
            "focal": {"entry": [540, 680], "hero": [540, 680], "exit": [540, 720]},
            "envato_ref_anchor": "R06",
            "platforms_featured": [
                "CompetitorLens AI",
                "Meridian",
                "QuoteAudit Bilingual",
                "FlowDoc AI",
                "lenscapecompany.com",
                "thenook.shop",
            ],
            "pillars_featured": [],
            "assets_planned": {
                "recall_grid": "All 6 verified portfolio platform plates in 7-frame shutter sequence (frames 540..582) -> 3-frame x4 stutter (582..594) -> 6-frame breath (594..600)",
                "effectcraft_vfx": ["ec.blur.ccradialfast", "ec.stylize.glow"],
            },
            "visuals": {
                "editorial_headline": "Six Builds. *One* Standard.",
                "data_callout": "10+ Years Web & Cloud Delivery",
            },
            "transformation": {
                "state_a": "Rapid 7-frame (0.233s) 3D architectural shutter recall across all 6 featured platforms",
                "action": "Signature 3-frame (0.10s x 4) optical zoom stutter from 19.40s to 19.80s",
                "state_b": "-24 dBFS pre-drop breath pocket at 19.80s-20.00s priming the 20.00s climax drop",
            },
            "audio_cues": {
                "bgm_section": "Climax_Riser_Peak_And_Breath",
                "sfx_hits": [
                    {"time_s": 18.0, "source": "envato_clean:CLOCKTick_Clock Timer Ticking Windup Riser.wav"},
                    {"time_s": 19.8, "source": "sfx_lib:tapestop_breath"},
                ],
            },
        },
        {
            "id": "S11",
            "act": "ACT_IV_CONVERGENCE_AND_CLIMAX",
            "title": "Monumental Cirrus Cloud Lab Wordmark Reveal & NOV 30, 2026 Launch Lockup",
            "start_s": 20.0,
            "end_s": 23.0,
            "duration_s": 3.0,
            "start_frame": 600,
            "end_frame": 690,
            "duration_frames": 90,
            "primary_engine": "effectcraft",
            "engines_used": ["effectcraft", "motion-studio"],
            "archetype": "A1",
            "composition_code": "C1",
            "chameleon_paradigm": "P1",
            "camera_flight_axis": "FLY_THROUGH_Z",
            "focal": {"entry": [540, 680], "hero": [540, 680], "exit": [540, 680]},
            "envato_ref_anchor": "R02",
            "platforms_featured": [],
            "pillars_featured": [],
            "assets_planned": {
                "wordmark_svg_path": selected_wordmark_svg,
                "wordmark_transparent_png_path": selected_wordmark_png,
                "effectcraft_camera": {
                    "type": "twoNode",
                    "preset": "35mm",
                    "z_from": -990.0,
                    "z_to": -1050.0,
                    "dof_hex_blur_entry": 2.4,
                    "dof_hold": 0.0,
                },
                "effectcraft_vfx": [
                    "ec.perspective.ccspotlight",
                    "ec.stylize.glow",
                    "ec.stylize.ccvignette",
                    "ec.blur.cameralens",
                ],
            },
            "visuals": {
                "editorial_headline": "Campaign Launch *NOV 30, 2026*",
                "data_callout": "Michael Gordon · @cirrus_cloud_lab · @mike_cloud_dev",
            },
            "transformation": {
                "state_a": "Fluted crystal caustic refraction parts on the 20.00s downbeat impact",
                "action": "Selected option_04 Cirrus Cloud Lab RGBA wordmark locks center-stage with Electric Sky and Signal Amber spotlight sweep",
                "state_b": "NOV 30, 2026 launch date and founder handles hold rock-steady as score swells toward 23.00s cutoff",
            },
            "audio_cues": {
                "bgm_section": "Monumental_Drop_Finale",
                "sfx_hits": [
                    {"time_s": 20.0, "source": "sfx_lib:subdrop_boom"},
                    {"time_s": 22.5, "source": "sfx_lib:reverb_swell"},
                ],
            },
        },
        {
            "id": "S12",
            "act": "ACT_V_REVERB_TAIL_OUTRO",
            "title": "Dying Optical Halo Decay & Pitch-Black Stereo Reverb Tail",
            "start_s": 23.0,
            "end_s": 25.0,
            "duration_s": 2.0,
            "start_frame": 690,
            "end_frame": 750,
            "duration_frames": 60,
            "primary_engine": "effectcraft",
            "engines_used": ["effectcraft", "motion-studio"],
            "archetype": "A7",
            "composition_code": "OUTRO",
            "chameleon_paradigm": "P1",
            "camera_flight_axis": "LOCKED_DECAY",
            "focal": {"entry": [540, 680], "hero": [540, 680], "exit": [540, 680]},
            "envato_ref_anchor": "R01",
            "platforms_featured": [],
            "pillars_featured": [],
            "assets_planned": {
                "optical_decay": "Hold Electric Sky and Deep Cyan specular wordmark/horizon ember (#1E4E79 / #38BDF8, BT.709 Y' > 0.18 over > 3% frame area) from 23.00s through 24.40s before fading to pure #000000 pitch black (24.40s-25.00s), ensuring both VisualSlopLinter.check_motion_delta >= 0.5 and ffmpeg blackdetect=d=0.5 (0 hits) pass"
            },
            "visuals": {
                "editorial_headline": "",
                "data_callout": "",
            },
            "transformation": {
                "state_a": "At 23.00s musical cutoff, typography and UI snap off leaving an Electric Sky / Deep Cyan (#1E4E79 / #38BDF8, BT.709 Y' > 0.18 over > 3% frame area) specular wordmark and horizon ember",
                "action": "Specular ember holds active luminance (BT.709 Y' > 0.18 over > 3% area) through 24.40s in sync with the -14 to -68 dBFS stereo reverb bloom before decaying smoothly",
                "state_b": "Smooth fade to pure #000000 pitch black across 24.40s-25.00s (check_motion_delta >= 0.5 and blackdetect=d=0.5 == 0 hits)",
            },
            "audio_cues": {
                "bgm_section": "Stereo_Reverb_Tail_Blackout",
                "sfx_hits": [
                    {"time_s": 23.0, "source": "sfx_lib:stereo_reverb_bloom_tail"},
                ],
            },
        },
    ]


def extract_cook_reference_stills(pacing_json_path: Path, refs_dir: Path) -> List[Dict[str, Any]]:
    refs_dir.mkdir(parents=True, exist_ok=True)
    pacing_data = json.loads(pacing_json_path.read_text(encoding="utf-8"))
    refs_by_idx = pacing_data["references"]

    anchor_specs = [
        (
            "R01.png",
            refs_by_idx[0]["preview_video_url"],
            1.10,
            "crop=iw:ih*0.74:0:ih*0.13,scale=1080:1440:force_original_aspect_ratio=increase,crop=1080:1440",
            "Ref V01 Crack Teaser (1.10s): Dark volumetric spotlight haze & atmospheric optical tension",
        ),
        (
            "R02.png",
            refs_by_idx[0]["preview_video_url"],
            12.60,
            "crop=iw:ih*0.74:0:ih*0.13,scale=1080:1440:force_original_aspect_ratio=increase,crop=1080:1440",
            "Ref V01 Crack Teaser (12.60s): High-contrast glowing display typography & refractive impact",
        ),
        (
            "R03.png",
            refs_by_idx[1]["preview_video_url"],
            4.75,
            "scale=1080:1440:force_original_aspect_ratio=increase,crop=1080:1440",
            "Ref V02 Event Promo Teaser (4.75s): Crisp geometric sans hierarchy & structured UI showcase hold",
        ),
        (
            "R04.png",
            refs_by_idx[1]["preview_video_url"],
            9.10,
            "scale=1080:1440:force_original_aspect_ratio=increase,crop=1080:1440",
            "Ref V02 Event Promo Teaser (9.10s): Capability & proof callout framing at steady showcase hold",
        ),
        (
            "R05.png",
            refs_by_idx[2]["preview_video_url"],
            0.35,
            "scale=1080:1440:force_original_aspect_ratio=increase,crop=1080:1440",
            "Ref V03 Action Trailer (0.35s): Immediate Frame-0 kinetic energy & rhythmic optical pulse",
        ),
        (
            "R06.png",
            refs_by_idx[2]["preview_video_url"],
            16.80,
            "crop=iw:ih*0.72:0:ih*0.14,scale=1080:1440:force_original_aspect_ratio=increase,crop=1080:1440",
            "Ref V03 Action Trailer (16.80s): Active pre-endcard kinetic climax & high-contrast centered reveal",
        ),
    ]

    extracted: List[Dict[str, Any]] = []
    for filename, url, ts, vf_expr, desc in anchor_specs:
        dest = refs_dir / filename
        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{ts:.2f}",
            "-i",
            url,
            "-frames:v",
            "1",
            "-vf",
            vf_expr,
            str(dest),
        ]
        subprocess.run(cmd, check=True, timeout=60)
        with Image.open(dest) as im:
            rgb_arr = np.array(im.convert("RGB"))
            clean = Image.fromarray(rgb_arr)
            clean.save(dest, format="PNG", optimize=True)
            luma = 0.2126 * rgb_arr[:, :, 0] + 0.7152 * rgb_arr[:, :, 1] + 0.0722 * rgb_arr[:, :, 2]
            rm, rs = luma.mean(axis=1), luma.std(axis=1)
            cm, cs = luma.mean(axis=0), luma.std(axis=0)
            top_bar = next((r for r in range(len(rm)) if not (rm[r] < 16.0 and rs[r] < 4.0)), len(rm))
            bot_bar = next(
                (len(rm) - 1 - r for r in range(len(rm) - 1, -1, -1) if not (rm[r] < 16.0 and rs[r] < 4.0)),
                len(rm),
            )
            left_bar = next((c for c in range(len(cm)) if not (cm[c] < 16.0 and cs[c] < 4.0)), len(cm))
            right_bar = next(
                (len(cm) - 1 - c for c in range(len(cm) - 1, -1, -1) if not (cm[c] < 16.0 and cs[c] < 4.0)),
                len(cm),
            )
            assert rgb_arr.shape == (1440, 1080, 3), f"{filename} unexpected shape {rgb_arr.shape}"
            assert top_bar == 0 and bot_bar == 0 and left_bar == 0 and right_bar == 0, (
                f"{filename} still has letterbox/pillarbox black bars: "
                f"top={top_bar}px, bottom={bot_bar}px, left={left_bar}px, right={right_bar}px"
            )
        extracted.append(
            {
                "ref_id": filename.replace(".png", ""),
                "file": f"cook/refs/{filename}",
                "timestamp_s": ts,
                "description": desc,
            }
        )
    return extracted


def build_execution_plan_markdown(
    envato_status: Dict[str, Any],
    wordmark_manifest: Dict[str, Any],
    manifest: Dict[str, Any],
) -> str:
    session_verdict = (
        "ACTIVE (`session_active: true, relogin_required: false`)"
        if envato_status["session_active"]
        else "RE-LOGIN NEEDED FOR AUTHENTICATED DOWNLOADS (`session_active: false, relogin_required: true`; SQLite cookies unexpired on disk, server SSO requires interactive refresh via `Login_Envato_Chrome.bat`)"
    )

    rows = []
    for s in manifest["scenes"]:
        platforms_str = ", ".join(s["platforms_featured"]) if s["platforms_featured"] else "Brand / Architecture"
        pillars_str = "; ".join(s["pillars_featured"]) if s["pillars_featured"] else "Brand / Climax"
        h_txt = s["visuals"]["editorial_headline"] or "(none)"
        c_txt = s["visuals"]["data_callout"] or "(none)"
        rows.append(
            f"| **`{s['id']}`** | `{s['start_s']:.1f}-{s['end_s']:.1f}s` | `[{s['start_frame']}, {s['end_frame']})` (`{s['duration_frames']}f`) | "
            f"`{' + '.join(s['engines_used'])}` | `{s['composition_code']}` / `{s['chameleon_paradigm']}` / `{s['camera_flight_axis']}` | "
            f"{platforms_str} ({pillars_str}) | **H**: {h_txt}<br>**C**: {c_txt} | "
            f"**A**: {s['transformation']['state_a']} -> **Act**: {s['transformation']['action']} -> **B**: {s['transformation']['state_b']} |"
        )
    table_body = "\n".join(rows)

    return f"""# Cirrus Cloud Lab — Pre-Launch Hybrid Teaser (`3:4`) Execution Plan

- **Brand & Principal**: `Cirrus Cloud Lab` (`Michael Gordon`)
- **Campaign Launch Date**: `Monday, November 30, 2026` (`NOV 30, 2026`)
- **Scheduled Teaser Publish Date**: `Friday, November 27, 2026` (`2026-11-27`) across YouTube (`@cirrus_cloud_lab`), X (`@mike_cloud_dev`), and LinkedIn (`Michael Gordon`) via self-hosted Postiz (`http://localhost:4007`)
- **Format & Master Timing**: Vertical `3:4` (`1080x1440`, `width / height == 0.75`), `30 fps`, **`25.0s` (`750` frames)** locked to **`120.0 BPM`** (`1 beat = 0.500s = 15 frames`, `1 bar = 2.000s = 60 frames`)
- **Audio & Template Governance**: `voiceover_enabled: false` (music, sound design, and on-screen typography only), `envato_templates_used: false` (zero pre-made After Effects AEP or Motion Graphics MOGRT templates in the video cut), zero spoken preview watermarks

---

## 1. Pre-Render Gate Verification Summary (`M1`)

1. **Envato Elements Persistent Session Check (`00_envato_session_and_lookbook/envato_session_status.json`)**:
   - **Profile Checked**: `{envato_status['profile_dir']}` (non-destructive SQLite `?mode=ro` + reload-safe Playwright Chrome probe; `SingletonLock` verified `False` before and after).
   - **Session Status**: {session_verdict}.
   - **Stage A Candidate Lookbook**: `15` R5-clean raw asset candidates (PolyHaven CC0 3D `.glb` models, Pixabay 4K stock clips, Unsplash studio plates, local PBR maps, verified clean unpacked WAV SFX waveforms, and live Envato raw `stock-video` preview) surfaced in `lookbook_previews/` with `AssetEvaluator` `combined_score >= 0.921` (`>= 0.78` required) prior to any heavy archive download.
2. **`brandkit` Wordmark Suite (`01_brandkit_wordmarks/wordmark_manifest.json`)**:
   - **4 Distinct Options Generated**: `option_01` (*High-Altitude Cirrus Strata Monogram*), `option_02` (*Precision Cloud Scaffold & Isometric Node Lockup*), `option_03` (*Negative-Space Dual-C Aperture Lockup*), and `option_04` (*Editorial Technical Instrument Lockup*).
   - **Selected Primary Lockup**: **`{wordmark_manifest['selected_option_id']}`** (`option_04_editorial_instrument.svg` + 4-channel RGBA `option_04_editorial_instrument_transparent.png`), unifying `Plus Jakarta Sans` Bold (`700`), *`Instrument Serif` Italic* (`400` `#38BDF8`), and tracked `JetBrains Mono` (`LAB` `#F59E0B`) beneath a calibrated tropospheric horizon arc.
3. **Reference Pacing Synthesis (`Crack Teaser`, `Event Promo Teaser`, `Teaser - Action Trailer - Promo`)**:
   - Synthesizes `Crack Teaser`'s dark `-19 dBFS` tension riser, `0.20s` (`6`-frame) percussive flash cluster, and reverb blackout tail; `Event Promo Teaser`'s metronomic `0.50s` (`15`-frame) beat-locked transition grid and `t=10.0s` musical groove step-up; and `Action Trailer`'s Frame-0 kinetic hook plus the signature `80%` (`19.4s–20.0s`) `3`-frame optical stutter and breath pocket before the `20.0s` `Cirrus Cloud Lab` climax drop.

---

## 2. Multi-Engine Hybrid Architecture & `1080x1440` (`3:4`) Safe-Zone Geometry

### 2.1 Hybrid Rendering Stack
1. **`effectcraft-cli.exe --gpu` (`v0.21.0` Vulkan on RTX 3050)**:
   - Drives 3D multi-plane Z-depth compositions (`Z = +260` oversized atmospheric backdrop, `Z = +115` ghost display layer, `Z = 0` sharp hero UI or CC0 PolyHaven `.glb` `layer.newModel`, `Z = -45..-60` foreground cutout/mobile plane) using `z_scale(z) = 100.0 * (1050.0 + z) / 1050.0`.
   - `Two-Node 35mm` gimbal camera (`ec_zoom = 1050.0`) paired with `ec.perspective.ccspotlight` (`Light Only` Screen cone), `ec.stylize.glow`, `ec.stylize.ccvignette`, and velocity-coupled Hexagon `ec.blur.cameralens` DoF (`blurRadius = 2.6..3.8` during entry/exit flights, `0.0` locked during reading holds).
2. **Bespoke `motion-studio` (`1080x1440` `3:4` HTML/CSS/GSAP/SVG + ProRes 4444 RGBA Plates)**:
   - Renders kinetic fluted-glass `feDisplacementMap` shutters (`S02`), liquid-glass squircle verification (`S04`), interactive HTML5 timestamp SOP seek (`S05`), 4-pillar optical framing (`S09`), 6-platform rapid shutter recall (`S10`), and RGBA typographic overlays (`S01`, `S03`, `S11`) using self-hosted `.woff2` fonts (`PlusJakartaSans`, `InstrumentSerif-Italic`, `BigShouldersDisplay`, `JetBrainsMono-Var`) with `tabular-nums` and `>= 4.6x` typographic scale contrast.
3. **Vertex AI `Veo 3.1` (`veo-3.1-generate-001`, fallback `veo-3.1-fast-generate-001`)**:
   - Generates `2` bespoke AI video plates on R5-clean GCP project `the-nook-469917` (via clean `gcloud` user ADC with `GOOGLE_APPLICATION_CREDENTIALS` stripped), conformed to `1080x1440` (`3:4`) for `S01` (storm-lit stratosphere cirrus over obsidian architectural glass) and `S09` (refractive optical fiber conduits converging into a cloud monolith).
4. **Unified Anticipation Score & Tactile Sound Design (`04_audio/`)**:
   - Local CUDA `ACE-Step 1.5` (`instrumental=True`, `120 BPM`, `D minor`) structured across `[Intro 0.0-3.5s]` -> `[Verse Grid 3.5-10.0s]` -> `[Pre-Drop Step-Up 10.0-18.0s]` -> `[Riser & Breath 18.0-20.0s]` -> `[Monumental Drop 20.0-23.0s]` -> `[Stereo Reverb Tail 23.0-25.0s]`, layered with 48 kHz `sfx_lib.py` DSP transients and verified clean unpacked WAV foley (`CLOCKTick`, `Difourks Ambience`, `clean_whoosh_01.wav`, `clean_card_flip.wav`), mastered to `-14.0 LUFS ± 2.0 LU` (`True Peak <= -1.2 dBTP`, zero spoken voiceover).

### 2.2 `1080x1440` (`3:4`) Safe Box & `C1`–`C5` Spatial Composition Rotation
All visible text and focal UI frames stay strictly inside `X: [64, 1016], Y: [86, 1354]` (`>= 44px` horizontal pill padding, `<= 2` text slots per shot, zero bottom subtitle bars, zero adjacent composition duplicates):
- **`C1` (`CENTER_HERO_STACK` — `S01`, `S06`, `S11`)**: Top-center mixed headline `Y: [108, 296]`, frameless 3D/hero stage `Y: [336, 1140]`, bottom `data_callout` `Y: [1180, 1296]`.
- **`C2` (`ASYMMETRIC_LEFT_INSPECTOR` — `S02`, `S05`, `S08`)**: Left-aligned editorial headline `X: [72, 700], Y: [108, 320]`, asymmetric 3D/UI stage `Y: [360, 1150]`, right counterweight `data_callout` `X: [440, 1008], Y: [1188, 1296]`.
- **`C3` (`INVERTED_STAGE_TOP_HEADLINE_BOTTOM` — `S03`, `S09`)**: Upper-middle interactive visual/conduit `Y: [96, 920]`, lower-third kinetic editorial headline `Y: [968, 1192]`, `data_callout` `Y: [1220, 1316]`.
- **`C4` (`MID_BRIDGE_CALLOUT` — `S04`)**: Upper PDF input stage `Y: [96, 548]`, mid-canvas editorial headline bridge `Y: [592, 780]`, lower Python verification track `Y: [824, 1308]`.
- **`C5` (`FULL_BLEED_CONDUIT_TO_MONUMENTAL_COUNTER` — `S07`, `S10`)**: Right-aligned header `X: [300, 1008], Y: [104, 280]`, full-bleed 3D dual-device or 6-tile recall stage `Y: [320, 1040]`, monumental `tabular-nums` callout `Y: [1080, 1312]`.

---

## 3. Contiguous 12-Shot (`S01`–`S12`) Beat-by-Beat Execution Matrix (`0.0s`–`25.0s` / `750` Frames)

| Shot | Time (`s`) | Frames | Engines | Comp / Paradigm / Axis | Portfolio Platform & Pillar Coverage | On-Screen Copy (`<= 2` Slots) | Visual Transformation (`State A -> Action -> State B`) |
|---|---|---|---|---|---|---|---|
{table_body}

### Critical Asset Hygiene Rules Enforced Across `S01`–`S12`
- **`S07` Clean Desktop & Mobile Crop**: Crop `data/input/raw_captures/week_2/W2-LI-03_lenscape_desktop.png` tightly to `y: 0..605` (`1440x605` upper hero, cleanly above `[SYSTEM] PROTOCOL` at `y=630` and `SYS.OK` at `y=690`) and crop/mask that bottom `[SYSTEM] PROTOCOL` footer line on `W2-LI-03_lenscape_mobile.png` so decorative footer text never enters the rendered frame or keyframe OCR.
- **`S12` Motion-Delta & Zero-Dropout Blackout**: Hold an Electric Sky / Deep Cyan specular wordmark and horizon ember (`#1E4E79` / `#38BDF8`, BT.709 `Y' > 0.18` over `> 3%` frame area) from `23.00s` through `24.40s` before fading smoothly into pure `#000000` across `24.40s–25.00s`, satisfying `VisualSlopLinter.check_motion_delta >= 0.5`, `ffmpeg blackdetect=d=0.5` (`0` hits), and the pitch-black stereo reverb outro simultaneously.
- **Allowlisted Vector Icons Only**: Load canonical exact filenames (`google-cloud.svg`, `gemini.svg`, `typescript.svg`, `docker.svg`, `terminal.svg`, `shield.svg`) from `data/assets/carousel_v2_assets/icons/` (or explicit `*_512.svg` filename mapping from `data/assets/free_api_cache/vectors_icons/`, never wildcard-globbing `vectors_icons/`).

---

## 4. Downstream Milestone Execution & QA Gates (`M2` -> `M3` -> `M4`)

1. **`M2` (Multi-Modal Source Assets, Veo 3.1 Clips & `-14 LUFS` Audio Master)**:
   - Generate `veo_clip_01_cirrus_strata_glass` and `veo_clip_02_optical_conduit_monolith` (`1080x1440` `3:4`) on `the-nook-469917`; conform CC0 PolyHaven `.glb` models (`circuit_board`, `Camera_01`, `modern_arm_chair_01`), clean stock/PBR plates, and all 6 platform plates; synthesize `ACE-Step 1.5` score + `beat_timing.json` + clean/DSP SFX into `04_audio/teaser_master_audio.wav` (`48000 Hz`, stereo, `-14.0 LUFS ± 2.0 LU`, `< -1.0 dBTP`).
2. **`M3` (Hybrid `3:4` Render, `cook` Side-by-Side Loop & Multimodal Rubric)**:
   - Render `motion-studio` `1080x1440` scenes + `effectcraft-cli.exe --gpu` 3D stages; execute `cook/scripts/side-by-side.mjs --height 640 --aspect 3:4` against `cook/refs/R01.png..R06.png`; master `06_final_cut_and_qa/cirrus_cloud_lab_prelaunch_teaser_3x4.mp4`; generate unbadged `3:4` `StoryboardGenerator` packet (`hitl_storyboard_packet.md`); pass `VisualSlopLinter`, `ebur128`, multimodal judge (`>= 4/5` on all 4 dimensions), and keyframe OCR R5 Brand Firewall audit.
3. **`M4` (Postiz 3-Call Multi-Platform Scheduling for `2026-11-27` & Full Firewall Scan)**:
   - Upload `cirrus_cloud_lab_prelaunch_teaser_3x4.mp4` (`adjust='false'`) to `http://localhost:4007/api/public/v1/upload` and dispatch 3 separate `POST /api/public/v1/posts` calls for Friday `2026-11-27` across YouTube (`@cirrus_cloud_lab`), X (`@mike_cloud_dev`), and LinkedIn (`Michael Gordon`) with `voice_profile.json`-calibrated TSE copy, verified via `GET /api/public/v1/posts` and zero-match full-tree R5 Brand Firewall scan.
"""


def build_cook_brief_md() -> str:
    return """# Brief: Cirrus Cloud Lab Pre-Launch Hybrid Teaser (3:4)

Target: Assemble a 25.0-second (750 frames at 30fps) vertical 3:4 (1080x1440, aspect 0.75) hybrid pre-launch channel and campaign teaser video for Cirrus Cloud Lab and Michael Gordon ahead of the November 30, 2026 campaign launch, scheduled for Friday, November 27, 2026 across YouTube (@cirrus_cloud_lab), X (@mike_cloud_dev), and LinkedIn (Michael Gordon).
Stack: effectcraft-cli.exe --gpu (v0.21.0 Vulkan 3D Z-depth stages, Two-Node 35mm gimbal camera, PolyHaven .glb 3D models, ccspotlight, glow, cameralens Hexagon DoF) + motion-studio (HyperFrames v0.9.85 / Playwright 1080x1440 deterministic web scenes + ProRes 4444 RGBA plates) + Vertex AI veo-3.1-generate-001 (GCP project the-nook-469917) + local ACE-Step 1.5 CUDA instrumental score + 48 kHz DSP and clean unpacked WAV foley SFX + ffmpeg.
References: cook/refs/R01.png through cook/refs/R06.png extracted from the 3 user-supplied teaser pacing benchmarks (Ref V01 073bc732-efbe-410d-a67a-da30d96a8b89, Ref V02 d2c0d129-bb23-44da-8c6d-1e1626c939e4, Ref V03 09b6a1df-fe11-4517-a1de-d9febf6ceb70), matching rising tension, beat-locked cut cadence, optical light contrast, and climax impact in Cirrus Cloud Lab's own editorial visual language without copying any reference 1:1.
Bar:
- Cook 6-Dimension Video Bar (1-10 scale; reference baseline 8.5/10): composition >= 9.0, light >= 9.0, color >= 9.0, materials_and_typography >= 9.0, detail_density >= 9.0, motion >= 9.0.
- Mandatory 4-Dimension Multimodal Acceptance Rubric (1-5 scale; >= 4/5 required on EVERY dimension):
  1. anticipation_and_pacing >= 4/5 (rising tension, 0.20s flash cluster, 0.50s capability cadence, 80% pre-drop stutter, monumental finale)
  2. audio_visual_sync >= 4/5 (<= 34ms / <= 1 frame alignment between cuts, camera moves, ACE-Step 1.5 beats, and SFX transients)
  3. typographic_and_platform_clarity_3x4 >= 4/5 (1080x1440 legibility, >= 4.0x type scale ratio, <= 2 text slots per shot, authentic clarity across all 4 engineering pillars and all 6 featured platforms)
  4. cohesive_emotional_tone >= 4/5 (unified authoritative CTO craftsmanship across visuals, -14 LUFS +/- 2 LU unwatermarked mix, < 0.0 dBTP, zero voiceover, and Cirrus Cloud Lab NOV 30, 2026 wordmark lockup)
Calibration offset: 0.0 initial (verify per-region HSV saturation and brightness deltas on a 3:4 192x256 grid against anchor plates; run zero-context critic scoring on cook/compare/rNN/ strips).
Rules: Launch-video asset rule active (use real Cirrus Cloud Lab SVG and RGBA PNG wordmark, real high-DPI platform captures, CC0 PolyHaven .glb models, Veo 3.1 clips, and clean unwatermarked audio). Zero pre-made After Effects (AEP) or Motion Graphics (MOGRT) templates in the cut. Zero spoken voiceover. Zero watermarked audio previews. Zero R5 prohibited brand strings anywhere. Max 2 text slots per shot, zero bottom subtitle bars, zero corner counters, zero em-dashes in on-screen text, local .woff2 fonts only.
Time: Milestone-gated iterative execution (M1 pre-render gate -> M2 assets and audio -> M3 multi-round cook visual refinement -> M4 Postiz schedule). Started: 2026-11-23T15:54:00Z.
Hardware: NVIDIA GeForce RTX 3050 Laptop GPU (Vulkan + CUDA). Frame-number-driven deterministic offline rendering at 1080x1440 30fps.
Deliverable: 06_final_cut_and_qa/cirrus_cloud_lab_prelaunch_teaser_3x4.mp4 (25.0s, 1080x1440, H.264 yuv420p +faststart, stereo 48 kHz AAC, -14 LUFS +/- 2 LU, < 0.0 dBTP) + 3:4 unbadged storyboard packet + 3 scheduled Postiz posts for 2026-11-27.
Permissions: download yes (CC0 PolyHaven, clean stock, session-verified raw assets), push no (local repo only), publish schedule_only (local self-hosted Postiz http://localhost:4007 for 2026-11-27).
"""


def build_cook_shots_md() -> str:
    return """# Cook Shot List & 3:4 Reference Harness (`S01`–`S12`)

Every shot renders at exact vertical `3:4` (`1080x1440`, `30fps`) and pairs against `cook/refs/R01.png`..`R06.png` using `side-by-side.mjs` at `--height 640 --aspect 3:4` (`480x640` exact `0.75` cells).

| Shot | Ref | Shows | Camera | Take from it | Watch for |
|---|---|---|---|---|---|
| `S01` (`1.20s` hold) | `cook/refs/R01.png` | Storm-lit cirrus stratosphere over obsidian glass + `"Production Cloud. *Engineered* Clean."` (`C1`) | `EffectCraft` Two-Node `35mm` pullback `Z=-920 -> -1050`, Hexagon DoF `3.8 -> 0.0` | Volumetric cyan/navy spotlight contrast and immediate Frame-0 presence (`85%` lit) | Desaturated grey blacks, soft text during reading hold, or black Frame 0 |
| `S02` (`3.00s` hold) | `cook/refs/R02.png` | Three `6`-frame optical shutter flashes sweeping into `Cloud Run` stack (`TypeScript · React · Python`, `C2`) | `motion-studio` `PAN_LEFT` + fluted-glass `feDisplacementMap` diopter | Crisp `0.20s` percussive flash rhythm and specular glass edge definition | Text clipping outside `X:[64,1016]` or sluggish shutter easing |
| `S03` (`4.80s` hold) | `cook/refs/R03.png` | `CompetitorLens AI` live `urlContext` schema fanning into 3-page `jsPDF` brief & `3-Layer Cost Guardrail` (`C3`) | `EffectCraft` `35mm` diagonal dolly `2.1x -> 1.0x` across `Z=+260/+115/0/-60` | Clean product showcase hierarchy and high-contrast focal separation | Blurred UI plate during `4.25-5.50s` hold or pill padding `< 44px` |
| `S04` (`7.10s` hold) | `cook/refs/R04.png` | `QuoteAudit Bilingual` EN/ES PDF schema rows + sandboxed Python tax verification (`C4`) | `motion-studio` `WorldCamera` `DROP_DOWN` + liquid-glass squircle morph | Structured data verification clarity and crisp `tabular-nums` alignment | AABB overlap across mid-bridge headline (`Y:[592,780]`) |
| `S05` (`9.10s` hold) | `cook/refs/R03.png` | `FlowDoc AI` interactive HTML5 player seeking to `00:18` SOP step + amber `Edge-Case Warning` (`C2`) | `motion-studio` `PAN_RIGHT` `1.0x -> 1.14x` focus push | Snappy downbeat UI state transition and readable warning highlight | Tiny unreadable micro-labels (`< 18px`) or >2 text slots |
| `S06` (`11.50s` hold) | `cook/refs/R03.png` | `Meridian` Caribbean wholesale trade OS + CC0 PolyHaven `circuit_board.glb` + Drive OAuth & QuickBooks sync (`C1`) | `EffectCraft` `35mm` `RISE_UP` with `#EAB308` `ccspotlight` cone | Tactile 3D depth separation and `t=10.0s` musical groove step-up energy | Flat lighting on `.glb` mesh or clipped bottom callout |
| `S07` (`13.60s` hold) | `cook/refs/R04.png` | `lenscapecompany.com` cropped upper desktop hero (`y:0..605`) at `Z=+70` + cropped mobile viewport at `Z=-45` (`C5`) | `EffectCraft` `35mm` banked `PAN_LEFT` + optical rack focus | Dual-device parallax depth and clean WebP/HLS + GA4 proof framing | Uncropped desktop or mobile `[SYSTEM] PROTOCOL` / `SYS.OK` footer entering frame (`y > 605` strictly excluded) |
| `S08` (`15.50s` hold) | `cook/refs/R04.png` | `thenook.shop` custom e-commerce storefront (`Z=+65`) + custom mobile storefront (`Order Now` hero at `Z=-40`) (`C2`) | `EffectCraft` `35mm` `DIAGONAL_VECTOR` through warm `#F59E0B` raking light | Chiaroscuro warmth contrasting alabaster product surfaces against deep slate | Washed-out highlights on `#FAF6EE` storefront cards |
| `S09` (`17.25s` hold) | `cook/refs/R05.png` | `Veo 3.1` optical fiber convergence into cloud monolith + 4 engineering pillars (`C3`) | `Veo 3.1` + `motion-studio` `FLY_THROUGH_Z` on `0.50s` (`15f`) 3-beat grid | Kinetic forward momentum and crystal refraction highlights on every beat | Muddy midtones obscuring `"Four Pillars. *Zero* Guesswork."` |
| `S10` (`19.10s` hold) | `cook/refs/R06.png` | Rapid `7`-frame shutter recall across all 6 platforms -> `3`-frame x4 stutter -> `-24 dBFS` breath (`C5`) | `motion-studio` + `EffectCraft` `ccradialfast` `FLY_THROUGH_Z` | Signature `80%` pre-drop stutter tension releasing into brief silence | Stutter landing off-grid from `19.40s-19.80s` beat markers |
| `S11` (`21.40s` hold) | `cook/refs/R02.png` | Selected `option_04` `Cirrus Cloud Lab` RGBA wordmark + `"Campaign Launch *NOV 30, 2026*"` + handles (`C1`) | `EffectCraft` `35mm` hero lock (`blurRadius=0.0`) + caustic crystal wipe | Monumental centered brand reveal, crisp mixed typography, and peak impact | Wordmark narrower than `880px` or low contrast on social handle line |
| `S12` (`23.15s` decay) | `cook/refs/R01.png` | Electric Sky / Deep Cyan (`#1E4E79` / `#38BDF8`, `Y' > 0.18` over `> 3%` area) specular wordmark/horizon ember holding through `24.40s` then fading to `#000000` (`OUTRO`) | Locked `1080x1440` optical decay (`23.00s-24.40s` active ember, `24.40s-25.00s` fade to `#000000`) | Clean musical cutoff into atmospheric reverb bloom over pitch black | Static zero-delta frames (`motion_delta` must stay `>= 0.5`) or `blackdetect=d=0.5` hits (`0` allowed) |

## Side-by-Side Comparison Harness Command (`M3` — Workspace Root CWD)

```powershell
New-Item -ItemType Directory -Force "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\compare\\r01" | Out-Null
node "tools/cook/side-by-side.mjs" `
  --out "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\compare\\r01\\all_3x4.jpg" `
  --height 640 --aspect 3:4 `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R01.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S01.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R02.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S02.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R03.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S03.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R04.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S04.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R03.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S05.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R03.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S06.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R04.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S07.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R04.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S08.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R05.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S09.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R06.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S10.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R02.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S11.png" `
  "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\refs\\R01.png" "data\\campaigns\\google_dev_debut_2026\\outputs\\prelaunch_teaser_2026_11_27\\02_execution_plan\\cook\\stills\\r01\\S12.png"
```
"""


def build_cook_rounds_md() -> str:
    return """# Cook ledger: Cirrus Cloud Lab Pre-Launch Hybrid Teaser (3:4)

Started: 2026-11-23 15:54 UTC
Time: floor milestone-gated (M1 -> M2 -> M3 -> M4) | cap per-milestone deterministic gate
Bar: composition 9.0/10 | light 9.0/10 | color 9.0/10 | materials_and_typography 9.0/10 | detail_density 9.0/10 | motion 9.0/10 | multimodal_rubric >= 4/5 all 4 dimensions
Calibration offset: 0.0 initial (pending M3 r01 zero-context critic evaluation)
Usage: 5h window, paced across M1..M5, never 100%
Gate: stills approved [pending M3] | final render [not started - gated by M1]
Best so far: round 00 (M1 pre-render architecture, wordmarks & reference anchors), `cook/refs/`

## Decisions

- 2026-11-23T16:04Z Locked master tempo to 120.0 BPM at 30fps (750 frames = 25.0s) so 0.50s beats (15f), 0.20s percussive flashes (6f), and 0.10s pre-drop stutters (3f) align on exact integer frame boundaries.
- 2026-11-23T16:13Z Selected `option_04` (`Editorial Technical Instrument Lockup`) for Shot S11 climax because its 3.71:1 lockup ratio yields ~121px primary cap height at 920px safe width on a 1080x1440 (3:4) frame.
- 2026-11-23T16:15Z Extracted 6 full-resolution 1080x1440 (3:4) reference anchor PNG stills (`R01.png`..`R06.png`) directly from the 3 Envato benchmark preview streams without storing any `.mp4` files during M1.

## User feedback inbox

- 2026-11-23T14:26Z "Before rendering any video, check Envato Elements login status, generate Cirrus Cloud Lab logo wordmark options, and structure the execution plan before assembling the final multi-engine teaser cut." | round 00 | done, proof: `00_envato_session_and_lookbook/`, `01_brandkit_wordmarks/`, `02_execution_plan/`

---

## Round 00 (Pre-Render Intake & Anchor Calibration)

Time: 2026-11-23T15:54Z to 2026-11-23T16:20Z | total elapsed 0.43h
Usage: within M1 pre-render budget
Focus: Pre-render session telemetry, wordmark lockup system, 12-shot 3:4 frame-exact choreography, and R01..R06 reference extraction.

Changes:
- Verified Envato persistent browser profile state and Stage A raw candidate lookbook (`15` approved raw candidates, zero templates).
- Built 4 SVG/RGBA/plate Cirrus Cloud Lab wordmark options and brandkit identity board; selected `option_04`.
- Authored contiguous 750-frame `teaser_scene_manifest.json`, `TEASER_EXECUTION_PLAN.md`, `cook/BRIEF.md`, `cook/SHOTS.md`, and `cook/refs/R01.png`..`R06.png`.

Stills: `cook/refs/` | Side by side: scheduled for M3 `cook/compare/r01/`

Measured (command and result):
- Reference V01 (`Crack Teaser`): 20.0s single-play, 15 scene cuts, I = -8.0 LUFS.
- Reference V02 (`Event Promo Teaser`): 45.0s single-play, 50 scene cuts, median cut 0.55s, I = -9.4 LUFS.
- Reference V03 (`Teaser - Action Trailer - Promo`): 21.0s single-play, 30 scene cuts, I = -10.1 LUFS.
- Render stills: not measured in M1 (video rendering strictly gated until M2/M3).

Not checked this round:
- Rendered scene stills and side-by-side critic scores (deferred by design to M3 after M1 gate and M2 asset/audio synthesis).

Stop check: bar [no] | floor [M1 gate complete] | stills approved [pending M3] | final checked [not started] -> proceed to M2/M3 after M1 validation
Next focus: M2 Veo 3.1 3:4 video generation, 6-platform high-DPI plate conforming, and ACE-Step 1.5 -14 LUFS anticipation score.
"""


def main() -> int:
    PLAN_DIR.mkdir(parents=True, exist_ok=True)
    COOK_DIR.mkdir(parents=True, exist_ok=True)
    COOK_REFS_DIR.mkdir(parents=True, exist_ok=True)

    envato_status = json.loads((ENVATO_DIR / "envato_session_status.json").read_text(encoding="utf-8"))
    wordmark_manifest = json.loads((WORDMARK_DIR / "wordmark_manifest.json").read_text(encoding="utf-8"))
    pacing_json_path = ENVATO_DIR / "envato_reference_pacing_analysis.json"

    print("[M1.C3] Extracting 6 3:4 reference anchor PNG stills (R01.png..R06.png) for cook harness...")
    extracted_refs = extract_cook_reference_stills(pacing_json_path, COOK_REFS_DIR)

    scenes = build_scenes_list(
        selected_wordmark_svg=wordmark_manifest["selected_svg_path"],
        selected_wordmark_png=wordmark_manifest["selected_transparent_png_path"],
    )

    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at_utc": utc_now_iso(),
        "project_title": "Cirrus Cloud Lab Pre-Launch Hybrid Teaser",
        "brand_name": "Cirrus Cloud Lab",
        "founder_name": "Michael Gordon",
        "campaign_launch_date": "2026-11-30",
        "scheduled_post_date": "2026-11-27",
        "aspect_ratio": "3:4",
        "width": 1080,
        "height": 1440,
        "fps": 30,
        "bpm": 120.0,
        "target_duration_s": 25.0,
        "total_frames": 750,
        "voiceover_enabled": False,
        "envato_templates_used": False,
        "subtitle_bars_enabled": False,
        "wordmark_binding": {
            "manifest_path": str((WORDMARK_DIR / "wordmark_manifest.json").resolve()),
            "selected_option_id": wordmark_manifest["selected_option_id"],
            "selected_svg_path": wordmark_manifest["selected_svg_path"],
            "selected_transparent_png_path": wordmark_manifest["selected_transparent_png_path"],
        },
        "social_channels": {
            "youtube": "@cirrus_cloud_lab",
            "x": "@mike_cloud_dev",
            "linkedin": "Michael Gordon",
            "github": "@cirrus-cloudlab",
            "upwork_url": "https://www.upwork.com/freelancers/cirruscloudlab",
        },
        "featured_platforms": FEATURED_PLATFORMS,
        "engineering_pillars": ENGINEERING_PILLARS,
        "engines_summary": {
            "effectcraft_gpu_shots": ["S01", "S03", "S06", "S07", "S08", "S10", "S11", "S12"],
            "motion_studio_shots": ["S01", "S02", "S03", "S04", "S05", "S09", "S10", "S11", "S12"],
            "veo_ai_video_shots": ["S01", "S09"],
            "stock_and_3d_glb_shots": ["S02", "S06", "S07", "S08", "S09"],
        },
        "cook_reference_anchors": extracted_refs,
        "scenes": scenes,
    }

    manifest_json = json.dumps(manifest, indent=2)
    plan_md = build_execution_plan_markdown(envato_status, wordmark_manifest, manifest)
    brief_md = build_cook_brief_md()
    shots_md = build_cook_shots_md()
    rounds_md = build_cook_rounds_md()

    # Pre-write VisualSlopLinter verification across all generated prose and JSON
    linter = VisualSlopLinter()
    for label, content in (
        ("TEASER_EXECUTION_PLAN.md", plan_md),
        ("teaser_scene_manifest.json", manifest_json),
        ("teaser_scene_manifest_beats", json.dumps({"beats": scenes})),
        ("cook/BRIEF.md", brief_md),
        ("cook/SHOTS.md", shots_md),
        ("cook/ROUNDS.md", rounds_md),
    ):
        ok, errs = linter.audit_script(content)
        assert ok, f"VisualSlopLinter audit_script failed on {label}: {errs}"
        rep = linter.lint(content, is_faceless=True)
        assert rep["passed"], f"VisualSlopLinter lint failed on {label}: {rep['violations']}"

    (PLAN_DIR / "teaser_scene_manifest.json").write_text(manifest_json, encoding="utf-8")
    (PLAN_DIR / "TEASER_EXECUTION_PLAN.md").write_text(plan_md, encoding="utf-8")
    (COOK_DIR / "BRIEF.md").write_text(brief_md, encoding="utf-8")
    (COOK_DIR / "SHOTS.md").write_text(shots_md, encoding="utf-8")
    (COOK_DIR / "ROUNDS.md").write_text(rounds_md, encoding="utf-8")

    print(
        f"[M1.C3] Complete: wrote TEASER_EXECUTION_PLAN.md, teaser_scene_manifest.json "
        f"({len(scenes)} shots, 0..750 frames), cook/BRIEF.md, cook/SHOTS.md, cook/ROUNDS.md, "
        f"and {len(extracted_refs)} reference PNGs."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
