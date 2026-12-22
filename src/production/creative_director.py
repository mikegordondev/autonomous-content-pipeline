"""
Creative Director Agent — 8-Archetype Content OS Router, Anti-Slop Sanitizer,
Nano Banana Style Frame Bridge & Native Stage-First Execution Planner.

Enforces the Content OS Creative Moat (`docs/CREATIVE_MOAT_AND_ARCHETYPES.md`):
1. Selects one of the 8 concrete Content Archetypes (`A1`–`A8`) via `select_archetype_for_script`
   (while maintaining backward compatibility with `CHAMELEON_PARADIGMS` `P1`–`P8`).
2. Enforces Archetype-Specific Captioning:
   - Faceless Archetypes (`A1, A2, A5, A6, A7, A8`): `INTEGRATED_HEADLINE_ONLY` (`bottom_subtitle_bar_allowed = False`).
   - Talking-Head / Live-Action Archetypes (`A3, A4`): `BORDERLESS_SEAM_PUNCH` or `BORDERLESS_LOWER_THIRD`.
3. Enforces the Native Stage-First Rule:
   - `FULL_STAGE_CODE` / `SPLIT_60_40_STAGE` (Canvas2D / SVG / GSAP) is the primary engine for UI,
     diagram, annotation, vector, parallax, and whiteboard transformations (`State A -> Action -> State B`).
   - After Effects templates (`TIER_1_AE_TEMPLATE`) are restricted strictly to native `9:16` full-screen
     compositions or transparent RGBA alpha overlays (`allow_16_9_card_box = False`).
4. Hard-sanitizes all titles and text overrides via `sanitize_slop_text` so `//` telemetry headers,
   `ENVATO AE PACK`, `.AEP`, `SYS_`, `BUS-`, and `PARADIGM SHIFT` can never appear in any output.
"""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from src.production.envato_elements_manager import PROJECT_ROOT
from src.production.multi_source_asset_router import MultiSourceAssetRouter

GEN_VISUALS_SCRIPT = PROJECT_ROOT / ".agents" / "skills" / "motion-studio" / "scripts" / "visuals" / "gen_visuals.py"

BANNED_SLOP_PATTERNS = [
    r"\bENVATO\s+AE\s+PACK\b",
    r"\bPACK\s*0\d\b",
    r"\.AEP\b",
    r"\.MOGRT\b",
    r"\bPARADIGM\s+SHIFT\b",
    r"\bSYS_OK\b",
    r"\bSYS_[A-Z0-9_]+\b",
    r"\bBUS-0\d\b",
    r"\bHUD_[A-Z0-9_]+\b",
    r"\bTELEMETRY_[A-Z0-9_]+\b",
]


def sanitize_slop_text(text: str) -> str:
    """
    Hard-strips banned telemetry headers (`CATEGORY // SUBTITLE`), `.AEP` / `ENVATO AE PACK`
    debug labels, and fake HUD codes so they can never render on screen.
    """
    if not text:
        return ""
    cleaned = str(text)
    # If text contains 'PREFIX // ACTUAL TITLE', keep the human-readable right-hand or left-hand part
    if "//" in cleaned:
        parts = [p.strip() for p in cleaned.split("//") if p.strip()]
        # Filter out parts that look like internal pack/beat/telemetry codes
        human_parts = [
            p for p in parts
            if not re.search(r"(ENVATO|PACK\s*\d|BEAT\s*\d|PHASE\s*\d|SYS_|BUS-|\.AEP|\.MOGRT|METRIC|TELEMETRY)", p, re.I)
        ]
        cleaned = human_parts[-1] if human_parts else (parts[-1] if parts else "")

    for pat in BANNED_SLOP_PATTERNS:
        cleaned = re.sub(pat, "", cleaned, flags=re.IGNORECASE)

    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -_/:|")
    return cleaned


CONTENT_ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "A1_UI_SYSTEM_ILLUSTRATOR": {
        "id": "A1_UI_SYSTEM_ILLUSTRATOR",
        "short_code": "A1",
        "name": "UI System Illustrator (Interactive Dark Canvas + Mixed Headline)",
        "reference_inspiration": "BreakingBreach (#7) — '31 Ways to Speed It Up'",
        "is_faceless": True,
        "caption_mode": "INTEGRATED_HEADLINE_ONLY",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "FULL_STAGE_CODE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#0B1021", "bg_secondary": "#141E38", "fg": "#F8FAFC", "accent": "#38BDF8", "accent_secondary": "#F59E0B", "surface": "#162240"},
        "typography": {
            "font_display": "'Plus Jakarta Sans', 'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Virtual camera push-in (1.00x -> 1.16x) onto active UI toggle/node transformation",
        "best_for": ["ai", "software", "saas", "workflow", "tech", "optimization", "system", "automation", "code"],
        "nano_banana_style_prompt": "Deep atmospheric navy studio canvas #0B1021 with subtle indigo radial illumination #141E38, clean minimal vector UI stage, zero HUD clutter.",
    },
    "A2_TACTILE_METAPHOR_CANVAS": {
        "id": "A2_TACTILE_METAPHOR_CANVAS",
        "short_code": "A2",
        "name": "Tactile Metaphor Canvas (Paper/Stone Stage + 3D Object Cutouts)",
        "reference_inspiration": "Vane Motion (#1) — Iniesta Spatial Awareness",
        "is_faceless": True,
        "caption_mode": "INTEGRATED_HEADLINE_ONLY",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "FULL_STAGE_CODE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#EAE4D7", "bg_secondary": "#DCD3C2", "fg": "#18181B", "accent": "#D9381E", "accent_secondary": "#2563EB", "surface": "#E0D8C6"},
        "typography": {
            "font_display": "'Cabinet Grotesk', 'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Continuous 2D/2.5D virtual camera pan, Z-axis dolly, and radial spotlight sweep",
        "best_for": ["psychology", "mindset", "strategy", "founder", "case_study", "sports", "tactile", "metaphor"],
        "nano_banana_style_prompt": "Tactile warm archival paper and fine stone surface #EAE4D7, overhead studio spotlight casting soft contact shadows, editorial collage stage.",
    },
    "A3_SPLIT_AUTHORITY_WALKTHROUGH": {
        "id": "A3_SPLIT_AUTHORITY_WALKTHROUGH",
        "short_code": "A3",
        "name": "Split Authority Walkthrough (60/40 Interactive Top Stage + Creator Bottom)",
        "reference_inspiration": "Plotwise (#4), Tech With Tim (#5), Jason Murray (#6), FUTC (#2)",
        "is_faceless": False,
        "caption_mode": "BORDERLESS_SEAM_PUNCH",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "SPLIT_60_40_STAGE",
        "max_focal_elements_per_beat": 2,
        "palette": {"bg": "#0F1420", "bg_secondary": "#1A2234", "fg": "#FFFFFF", "accent": "#FACC15", "accent_secondary": "#38BDF8", "surface": "#161F30"},
        "typography": {
            "font_display": "'Plus Jakarta Sans', 'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Top 60% pane follows live cursor/node/UI zoom; Bottom 40% alternates 1.0x wide and 1.18x speaker punch-in",
        "best_for": ["talking_head", "tutorial", "walkthrough", "demo", "commentary", "founder_update", "authority"],
        "nano_banana_style_prompt": "Clean studio split-screen stage, crisp interactive software canvas on top, warm key-lit creator camera framing on bottom.",
    },
    "A4_LIVE_ACTION_SHOWDOWN": {
        "id": "A4_LIVE_ACTION_SHOWDOWN",
        "short_code": "A4",
        "name": "Live Action Showdown (Fast Action Cuts + Top-Left Subject Badge)",
        "reference_inspiration": "Korean Pork Ribs vs. Black Pork Ribs (#3)",
        "is_faceless": False,
        "caption_mode": "BORDERLESS_LOWER_THIRD",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "LIVE_ACTION_STAGE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#111111", "bg_secondary": "#1F1F1F", "fg": "#FFFFFF", "accent": "#F59E0B", "accent_secondary": "#EF4444", "surface": "#1A1A1A"},
        "typography": {
            "font_display": "'Plus Jakarta Sans', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Fast 1.5s-2.5s kinetic action cuts with whip-pans and real acoustic foley",
        "best_for": ["comparison", "showdown", "versus", "vs", "field_test", "before_after", "live_action", "physical"],
        "nano_banana_style_prompt": "High-contrast cinematic live-action photography, shallow depth of field, natural specular highlights, clean documentary framing.",
    },
    "A5_VOX_ANNOTATION_JOURNALISM": {
        "id": "A5_VOX_ANNOTATION_JOURNALISM",
        "short_code": "A5",
        "name": "Vox Annotation Journalism (Newsprint Grid + Highlighter & Pull-Quote Zoom)",
        "reference_inspiration": "Vox / Johnny Harris / Cleo Abram",
        "is_faceless": True,
        "caption_mode": "INTEGRATED_HEADLINE_ONLY",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "FULL_STAGE_CODE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#F5F2EB", "bg_secondary": "#E8E3D8", "fg": "#141413", "accent": "#FACC15", "accent_secondary": "#E11D48", "surface": "#FFFFFF"},
        "typography": {
            "font_display": "'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "3D tilted document pan + yellow highlighter sweep + pull-quote lift-out (scale 1.0 -> 1.15)",
        "best_for": ["investigation", "finance", "pricing", "cost", "contract", "evidence", "journalism", "audit", "expose"],
        "nano_banana_style_prompt": "Tactile warm editorial newsprint drafting grid #F5F2EB, archival document texture, soft angled desk shadow, Vox investigative journalism aesthetic.",
    },
    "A6_VECTOR_ECOSYSTEM_EXPLAINER": {
        "id": "A6_VECTOR_ECOSYSTEM_EXPLAINER",
        "short_code": "A6",
        "name": "Vector Ecosystem Explainer (Flat-Shaded Living Machine & Flow World)",
        "reference_inspiration": "Kurzgesagt / PolyMatter (geometric flat-shaded world)",
        "is_faceless": True,
        "caption_mode": "INTEGRATED_HEADLINE_ONLY",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "FULL_STAGE_CODE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#0F172A", "bg_secondary": "#1E293B", "fg": "#F8FAFC", "accent": "#FF6B6B", "accent_secondary": "#10B981", "surface": "#1E293B"},
        "typography": {
            "font_display": "'Plus Jakarta Sans', 'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Smooth 2D/isometric camera pan tracking resource packets from Input -> Bottleneck -> Output",
        "best_for": ["solar", "energy", "grid", "funnel", "ecosystem", "economy", "pipeline", "explainer", "machine"],
        "nano_banana_style_prompt": "Vibrant flat-shaded geometric vector illustration world, deep cosmic indigo #0F172A with warm coral #FF6B6B and mint #10B981 living machinery.",
    },
    "A7_CINEMATIC_DOCU_PARALLAX": {
        "id": "A7_CINEMATIC_DOCU_PARALLAX",
        "short_code": "A7",
        "name": "Cinematic Docu Parallax (3-Plane 2.5D Depth + Z-Index Title Sandwich)",
        "reference_inspiration": "MagnatesMedia / ColdFusion / Lemmino",
        "is_faceless": True,
        "caption_mode": "INTEGRATED_HEADLINE_ONLY",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "FULL_STAGE_CODE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#090B10", "bg_secondary": "#121620", "fg": "#F1F5F9", "accent": "#F59E0B", "accent_secondary": "#EF4444", "surface": "#141824"},
        "typography": {
            "font_display": "'Cabinet Grotesk', 'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Slow 3-plane 2.5D Z-axis dolly (BG 0.96x, Subject 1.10x, FG 1.22x) with optical rack-focus blur",
        "best_for": ["documentary", "story", "history", "monopoly", "crisis", "empire", "cinematic", "essay"],
        "nano_banana_style_prompt": "Cinematic 35mm documentary atmosphere #090B10, volumetric tungsten light beam, subtle film grain, deep multi-plane parallax depth.",
    },
    "A8_MINIMAL_SPATIAL_WHITEBOARD": {
        "id": "A8_MINIMAL_SPATIAL_WHITEBOARD",
        "short_code": "A8",
        "name": "Minimal Spatial Whiteboard (Infinite Canvas + Real-Time Vector Node Pan)",
        "reference_inspiration": "Dan Koe / Ali Abdaal / Visual Thinker Essays",
        "is_faceless": True,
        "caption_mode": "INTEGRATED_HEADLINE_ONLY",
        "bottom_subtitle_bar_allowed": False,
        "stage_mode": "FULL_STAGE_CODE",
        "max_focal_elements_per_beat": 1,
        "palette": {"bg": "#0A0B0E", "bg_secondary": "#12141A", "fg": "#F8FAFC", "accent": "#E2E8F0", "accent_secondary": "#38BDF8", "surface": "#14171F"},
        "typography": {
            "font_display": "'Space Grotesk', sans-serif",
            "font_serif_accent": "'Instrument Serif', Georgia, serif",
            "font_mono": "'JetBrains Mono', monospace",
        },
        "camera_rig": "Real-time vector stroke drawing (strokeDashoffset) as virtual camera pans across an infinite mental map",
        "best_for": ["framework", "mental_model", "philosophy", "clarity", "whiteboard", "diagram", "contrarian", "manifesto"],
        "nano_banana_style_prompt": "Minimalist matte obsidian infinite canvas #0A0B0E with ultra-clean 2px architectural vector geometry and subtle chalk glow.",
    },
}

# Short-code lookup map (e.g. "A1" -> "A1_UI_SYSTEM_ILLUSTRATOR")
ARCHETYPE_SHORT_MAP: Dict[str, str] = {
    v["short_code"]: k for k, v in CONTENT_ARCHETYPES.items()
}

# Backward-compatible CHAMELEON_PARADIGMS dictionary mapped cleanly onto the 8 Content Archetypes
CHAMELEON_PARADIGMS: Dict[str, Dict[str, Any]] = {
    "P1_KINETIC_TYPOGRAPHY_BRUTALIST": {
        **CONTENT_ARCHETYPES["A8_MINIMAL_SPATIAL_WHITEBOARD"],
        "id": "P1_KINETIC_TYPOGRAPHY_BRUTALIST",
        "rule_6b_alias": "A8_MINIMAL_SPATIAL_WHITEBOARD",
        "archetype_id": "A8_MINIMAL_SPATIAL_WHITEBOARD",
        "palette": {"bg": "#F4F1EA", "fg": "#0B0C0E", "accent": "#FF3B00", "surface": "#EAE5DA"},
    },
    "P2_TACTILE_PAPER_COLLAGE": {
        **CONTENT_ARCHETYPES["A2_TACTILE_METAPHOR_CANVAS"],
        "id": "P2_TACTILE_PAPER_COLLAGE",
        "rule_6b_alias": "A2_TACTILE_METAPHOR_CANVAS",
        "archetype_id": "A2_TACTILE_METAPHOR_CANVAS",
        "palette": {"bg": "#EBE5D8", "fg": "#18181B", "accent": "#D9381E", "surface": "#E0D8C6"},
    },
    "P3_GLASS_OPTICAL_HUD": {
        **CONTENT_ARCHETYPES["A1_UI_SYSTEM_ILLUSTRATOR"],
        "id": "P3_GLASS_OPTICAL_HUD",
        "rule_6b_alias": "A1_UI_SYSTEM_ILLUSTRATOR",
        "archetype_id": "A1_UI_SYSTEM_ILLUSTRATOR",
        "palette": {"bg": "#0B1021", "fg": "#F8FAFC", "accent": "#38BDF8", "surface": "#162240"},
    },
    "P4_LIQUID_CHROMATIC_RAMP": {
        **CONTENT_ARCHETYPES["A4_LIVE_ACTION_SHOWDOWN"],
        "id": "P4_LIQUID_CHROMATIC_RAMP",
        "rule_6b_alias": "A4_LIVE_ACTION_SHOWDOWN",
        "archetype_id": "A4_LIVE_ACTION_SHOWDOWN",
        "palette": {"bg": "#090712", "fg": "#FFFFFF", "accent": "#FF3B30", "surface": "#120F20"},
    },
    "P5_EDITORIAL_LUXURY_ATELIER": {
        **CONTENT_ARCHETYPES["A5_VOX_ANNOTATION_JOURNALISM"],
        "id": "P5_EDITORIAL_LUXURY_ATELIER",
        "rule_6b_alias": "A5_VOX_ANNOTATION_JOURNALISM",
        "archetype_id": "A5_VOX_ANNOTATION_JOURNALISM",
        "palette": {"bg": "#FAF8F5", "fg": "#141413", "accent": "#C5A059", "surface": "#F0ECE3"},
    },
    "P6_RETRO_CRT_TELEMETRY": {
        **CONTENT_ARCHETYPES["A5_VOX_ANNOTATION_JOURNALISM"],
        "id": "P6_RETRO_CRT_TELEMETRY",
        "rule_6b_alias": "A5_VOX_ANNOTATION_JOURNALISM",
        "archetype_id": "A5_VOX_ANNOTATION_JOURNALISM",
        "palette": {"bg": "#F5F2EB", "fg": "#141413", "accent": "#E11D48", "surface": "#FFFFFF"},
    },
    "P7_ISOMETRIC_3D_SCHEMATIC": {
        **CONTENT_ARCHETYPES["A6_VECTOR_ECOSYSTEM_EXPLAINER"],
        "id": "P7_ISOMETRIC_3D_SCHEMATIC",
        "rule_6b_alias": "A6_VECTOR_ECOSYSTEM_EXPLAINER",
        "archetype_id": "A6_VECTOR_ECOSYSTEM_EXPLAINER",
        "palette": {"bg": "#0F172A", "fg": "#F1F5F9", "accent": "#F59E0B", "surface": "#1E293B"},
    },
    "P8_CINEMATIC_ANAMORPHIC_NOIR": {
        **CONTENT_ARCHETYPES["A7_CINEMATIC_DOCU_PARALLAX"],
        "id": "P8_CINEMATIC_ANAMORPHIC_NOIR",
        "rule_6b_alias": "A7_CINEMATIC_DOCU_PARALLAX",
        "archetype_id": "A7_CINEMATIC_DOCU_PARALLAX",
        "palette": {"bg": "#090B10", "fg": "#F0F3F6", "accent": "#F59E0B", "surface": "#141824"},
    },
}


def resolve_archetype(archetype_or_paradigm_id: Optional[str]) -> Dict[str, Any]:
    """Resolves an archetype ID (`A1`..`A8`, `A1_UI_SYSTEM_ILLUSTRATOR`) or legacy `P1`..`P8` ID."""
    if not archetype_or_paradigm_id:
        return CONTENT_ARCHETYPES["A1_UI_SYSTEM_ILLUSTRATOR"]
    key = archetype_or_paradigm_id.strip().upper()
    if key in CONTENT_ARCHETYPES:
        return CONTENT_ARCHETYPES[key]
    if key in ARCHETYPE_SHORT_MAP:
        return CONTENT_ARCHETYPES[ARCHETYPE_SHORT_MAP[key]]
    if key in CHAMELEON_PARADIGMS:
        mapped_arch = CHAMELEON_PARADIGMS[key].get("archetype_id", "A1_UI_SYSTEM_ILLUSTRATOR")
        return CONTENT_ARCHETYPES.get(mapped_arch, CONTENT_ARCHETYPES["A1_UI_SYSTEM_ILLUSTRATOR"])
    return CONTENT_ARCHETYPES["A1_UI_SYSTEM_ILLUSTRATOR"]


# Carousel Chameleon Paradigm Matrix (Anti-Monotony Rotation across weekly batches)
CAROUSEL_PARADIGM_MATRIX: Dict[str, Dict[str, Any]] = {
    "P1_CHIAROSCURO_ATELIER": {
        "id": "P1_CHIAROSCURO_ATELIER",
        "name": "Tactile Chiaroscuro & Fluted Glass Atelier",
        "engine": "world_camera_collage",
        "layout_signature": "split_vertical_glass_depth",
        "camera_rig": "Macro 2.2x push-in + sliding ribbed/fluted optical glass panes",
        "seam_bridge_type": "fluted_glass_lens_across_seam",
        "palette": {"bg": "#FAF6F0", "bg_alt": "#141311", "accent": "#FF4F1F", "ink": "#141311"},
        "typography_pair": ("BigShouldersDisplay", "InstrumentSerifItalic"),
    },
    "P2_LIQUID_GLASS_CAUSTICS": {
        "id": "P2_LIQUID_GLASS_CAUSTICS",
        "name": "Refractive Liquid Glass & Caustic Vault",
        "engine": "world3d",
        "layout_signature": "diagonal_prism_caustic_ribbon",
        "camera_rig": "3-slide-wide perspective dolly along sweeping refractive crystal bar",
        "seam_bridge_type": "diagonal_3d_prism_and_gl_caustic",
        "palette": {"bg": "#08291E", "bg_alt": "#F4EBD4", "accent": "#34D399", "ink": "#F8FAFC"},
        "typography_pair": ("InstrumentSerifItalic", "Anton"),
    },
    "P3_ISOMETRIC_WORKBENCH": {
        "id": "P3_ISOMETRIC_WORKBENCH",
        "name": "Isometric 3D Mechanical Blueprint & Exploded Workbench",
        "engine": "world3d",
        "layout_signature": "tilted_isometric_exploded_assembly",
        "camera_rig": "Tilted 3D isometric perspective pan + exploded CAD block convergence",
        "seam_bridge_type": "continuous_3d_brass_spline",
        "palette": {"bg": "#EFEAE0", "bg_alt": "#262320", "accent": "#D97706", "ink": "#1C1917"},
        "typography_pair": ("AnybodyVar", "JetBrainsMonoVar"),
    },
    "P5_SWISS_BOUNDARY_COLLAGE": {
        "id": "P5_SWISS_BOUNDARY_COLLAGE",
        "name": "Swiss Kinetic Split-Boundary Collage & Inverting Type",
        "engine": "world_camera_collage",
        "layout_signature": "asymmetric_straddle_inverting_blocks",
        "camera_rig": "Continuous horizontal editorial pan + boundary color inversion + torn masks",
        "seam_bridge_type": "straddling_color_inverting_typography",
        "palette": {"bg": "#FAF6F0", "bg_alt": "#D9481E", "accent": "#D9481E", "ink": "#141311"},
        "typography_pair": ("Anton", "InstrumentSerifItalic"),
    },
    "P6_MACRO_GLASS_PIPELINE": {
        "id": "P6_MACRO_GLASS_PIPELINE",
        "name": "3D Macro-to-Wide Glass & Titanium Pipeline Tunnel",
        "engine": "world3d",
        "layout_signature": "depth_sandwich_tilted_glass_nodes",
        "camera_rig": "Extreme 3D low-angle dolly + tilted perspective panes + volumetric streak",
        "seam_bridge_type": "continuous_3d_titanium_conduit_and_shader_streak",
        "palette": {"bg": "#07182E", "bg_alt": "#0D2B52", "accent": "#38BDF8", "ink": "#F8FAFC"},
        "typography_pair": ("PlusJakartaSans", "InstrumentSerifItalic"),
    },
}


class CreativeDirectorAgent:
    """
    Assigns one of the 8 Content Archetypes (`A1`–`A8`), enforces Archetype-Specific Captioning
    and the Native Stage-First Rule, loads creator Style Spec v2 JSONs (`docs/styles/`),
    and routes Phase 3 beats across EffectCraft 2.5D (Tier 3A), Stage-First Code (Tier 3B),
    Speed-Ramp Live Action (Tier 2), and Native 9:16 / RGBA Alpha AE Overlays (Tier 1).
    """

    ARCHETYPE_DEFAULT_STYLE_MAP: Dict[str, str] = {
        "A1": "breaking_breach_ui",
        "A2": "paper_cutout_2_5d",
        "A3": "split_authority_walkthrough",
        "A4": "live_action_showdown",
        "A5": "vox_investigative",
        "A6": "kurzgesagt_ecosystem",
        "A7": "magnates_docu_parallax",
        "A8": "dan_koe_whiteboard",
    }

    TIER_3A_EFFECTCRAFT_ARCHETYPES = {"A2", "A5", "A6", "A7", "A8"}
    TIER_3B_CODE_STAGE_ARCHETYPES = {"A1", "A3"}

    def __init__(
        self,
        asset_router: Optional[MultiSourceAssetRouter] = None,
        workspace_root: Optional[Union[str, Path]] = None,
    ):
        self._asset_router = asset_router
        self.workspace = Path(workspace_root) if workspace_root else PROJECT_ROOT
        self.styles_dir = self.workspace / "docs" / "styles"
        self._slop_linter = None
        self._ec_bridge = None
        self._audio_bridge = None
        self._whisper_processor = None

    @property
    def asset_router(self) -> MultiSourceAssetRouter:
        if self._asset_router is None:
            self._asset_router = MultiSourceAssetRouter()
        return self._asset_router

    @property
    def slop_linter(self):
        if self._slop_linter is None:
            from src.audit.visual_slop_linter import VisualSlopLinter
            self._slop_linter = VisualSlopLinter()
        return self._slop_linter

    @property
    def ec_bridge(self):
        if self._ec_bridge is None:
            from src.production.effectcraft_bridge import EffectCraftBridge
            self._ec_bridge = EffectCraftBridge(workspace_root=str(self.workspace))
        return self._ec_bridge

    @property
    def audio_bridge(self):
        if self._audio_bridge is None:
            from src.production.audio_generation_bridge import AudioGenerationBridge
            self._audio_bridge = AudioGenerationBridge(workspace_root=str(self.workspace))
        return self._audio_bridge

    @property
    def whisper_processor(self):
        if self._whisper_processor is None:
            from src.production.dialect_whisper_processor import DialectWhisperProcessor
            self._whisper_processor = DialectWhisperProcessor()
        return self._whisper_processor

    def list_available_styles(self) -> List[str]:
        """Lists all creator Style Spec v2 JSON slugs inside `docs/styles/`."""
        if not self.styles_dir.exists():
            return []
        return sorted(p.stem for p in self.styles_dir.glob("*.json"))

    def load_style_spec(
        self,
        style_name: Optional[str] = None,
        archetype_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Loads a machine-readable Style Spec v2 JSON from `docs/styles/{style_name}.json`
        (or resolves the canonical default Style Spec for `archetype_id`) and normalizes
        v1/v2 keys so downstream bridges can read `palette`/`color_world` and
        `motion_grammar`/`motion_rules` seamlessly.
        """
        explicit_request = bool(style_name)
        resolved_slug = style_name
        if not resolved_slug:
            arch = resolve_archetype(archetype_id)
            resolved_slug = self.ARCHETYPE_DEFAULT_STYLE_MAP.get(arch["short_code"], "breaking_breach_ui")

        resolved_slug = resolved_slug.removesuffix(".json")
        spec_path = self.styles_dir / f"{resolved_slug}.json"
        if not spec_path.exists():
            if explicit_request:
                raise FileNotFoundError(
                    f"Style Spec '{resolved_slug}' not found at {spec_path}. "
                    f"Run the `style-deconstructor` skill first or choose from: {self.list_available_styles()}"
                )
            arch = resolve_archetype(archetype_id)
            return {
                "style_id": resolved_slug,
                "archetype": arch["short_code"],
                "archetype_binding": arch["id"],
                "palette": {
                    "background_hex": arch["palette"]["bg"],
                    "surface_hex": arch["palette"]["surface"],
                    "text_primary_hex": arch["palette"]["primary"],
                    "accent_hex": arch["palette"]["accent"],
                },
                "typography": arch["typography"],
                "motion_grammar": {"camera_rig": arch["camera_rig"], "easing_curve": "cubic-bezier(0.22, 1, 0.36, 1)"},
                "audio_grammar": {},
                "banned_elements": [],
            }

        raw_spec: Dict[str, Any] = json.loads(spec_path.read_text(encoding="utf-8"))

        # Normalize v1 / v2 / stage_and_camera schema aliases non-destructively
        palette = raw_spec.get("palette") or {}
        color_world = raw_spec.get("color_world") or {}
        stage_palette = (raw_spec.get("stage_and_camera") or {}).get("palette") or {}
        if not palette and stage_palette:
            raw_spec["palette"] = {
                "background_hex": stage_palette.get("bg", "#0D1117"),
                "surface_hex": stage_palette.get("surface") or stage_palette.get("bg_secondary") or "#161B22",
                "text_primary_hex": stage_palette.get("fg", "#F4EFE6"),
                "accent_hex": stage_palette.get("accent", "#3B82F6"),
            }
        elif not palette and color_world:
            raw_spec["palette"] = {
                "background_hex": color_world.get("bg_primary", "#0D1117"),
                "surface_hex": color_world.get("bg_secondary", "#161B22"),
                "text_primary_hex": color_world.get("text_primary", "#F4EFE6"),
                "accent_hex": color_world.get("accent_primary", "#3B82F6"),
            }
        if raw_spec.get("palette") and not color_world:
            p_norm = raw_spec["palette"]
            raw_spec["color_world"] = {
                "bg_primary": p_norm.get("background_hex", "#0D1117"),
                "bg_secondary": p_norm.get("surface_hex", "#161B22"),
                "text_primary": p_norm.get("text_primary_hex", "#F4EFE6"),
                "accent_primary": p_norm.get("accent_hex", "#3B82F6"),
            }

        if "motion_grammar" not in raw_spec:
            if "motion_physics" in raw_spec:
                raw_spec["motion_grammar"] = dict(raw_spec["motion_physics"])
            elif "motion_rules" in raw_spec:
                raw_spec["motion_grammar"] = dict(raw_spec["motion_rules"])

        if "spatial_rules" not in raw_spec and "stage_and_camera" in raw_spec:
            raw_spec["spatial_rules"] = dict(raw_spec["stage_and_camera"])

        if "banned_elements" not in raw_spec:
            raw_spec["banned_elements"] = list((raw_spec.get("asset_policy") or {}).get("banned_primitives") or [])

        if "archetype" not in raw_spec:
            arch_ref = raw_spec.get("base_archetype") or raw_spec.get("archetype_binding") or "A1"
            raw_spec["archetype"] = str(arch_ref)[:2].upper()

        return raw_spec

    def build_system_prompt_with_style(
        self,
        archetype: str,
        style_spec: Dict[str, Any],
    ) -> str:
        """
        Builds a deterministic, style-locked system prompt that overrides generic LLM
        dark-mode dashboard habits with the creator's exact palette, typography, depth,
        motion physics, sonic grammar, and banned anti-slop list.
        """
        arch = resolve_archetype(archetype or style_spec.get("archetype"))
        palette = style_spec.get("palette") or {}
        typo = style_spec.get("typography") or {}
        spatial = style_spec.get("spatial_rules") or style_spec.get("depth_and_texture") or {}
        motion = style_spec.get("motion_grammar") or style_spec.get("motion_rules") or {}
        audio = style_spec.get("audio_grammar") or {}
        banned = style_spec.get("banned_elements") or []

        return (
            f"You are executing Phase 3 Media Assembly for Archetype {arch['id']} "
            f"bound to Style Spec '{style_spec.get('style_id', style_spec.get('creator_name', 'custom'))}'.\n"
            f"1. EXACT COLOR PALETTE (DO NOT INVENT HEX CODES): "
            f"bg={palette.get('background_hex')}, surface={palette.get('surface_hex')}, "
            f"text={palette.get('text_primary_hex')}, accent={palette.get('accent_hex')}.\n"
            f"2. TYPOGRAPHY & MAX 2 TEXT SLOTS: "
            f"headline_font={typo.get('headline_font', typo.get('primary_font'))}, "
            f"accent_font={typo.get('accent_font')}. Maximum 2 visible text elements per beat "
            f"(editorial_headline + optional data_callout). Faceless karaoke subtitle bars: STRICTLY BANNED.\n"
            f"3. SPATIAL & MATERIALITY RULES: {json.dumps(spatial)}\n"
            f"4. MOTION GRAMMAR: {json.dumps(motion)}\n"
            f"5. AUDIO GRAMMAR: {json.dumps(audio)}\n"
            f"6. HARD BANNED SLOP ELEMENTS: {', '.join(str(b) for b in banned)}"
        )

    def select_archetype_for_script(
        self,
        topic: str,
        niche: str = "",
        angle: str = "VISUAL_ESSAY",
        is_faceless: Optional[bool] = None,
        previous_archetype_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Deterministically selects the best-fit Content Archetype (`A1`–`A8`) based on
        topic, niche, angle, faceless vs. talking-head format, and anti-repetition history.
        """
        recent = set(previous_archetype_ids[-2:]) if previous_archetype_ids else set()
        haystack = f"{topic} {niche} {angle}".lower()

        if is_faceless is None:
            if any(k in haystack for k in ["talking_head", "talking head", "walkthrough", "on_camera", "split_screen", "showdown", "versus"]):
                is_faceless = False
            else:
                is_faceless = True

        keyword_boosts = {
            "A1_UI_SYSTEM_ILLUSTRATOR": ["ai", "software", "saas", "ui", "code", "speed", "app", "system", "workflow", "tool", "automation"],
            "A2_TACTILE_METAPHOR_CANVAS": ["brain", "mindset", "psychology", "focus", "metaphor", "tactile", "player", "habit", "collage"],
            "A3_SPLIT_AUTHORITY_WALKTHROUGH": ["tutorial", "walkthrough", "demo", "talking_head", "talking head", "how to", "step by step", "screen"],
            "A4_LIVE_ACTION_SHOWDOWN": ["vs", "versus", "showdown", "comparison", "battle", "test", "live"],
            "A5_VOX_ANNOTATION_JOURNALISM": ["cost", "price", "bill", "contract", "tariff", "report", "audit", "investigation", "evidence", "tax", "fee"],
            "A6_VECTOR_ECOSYSTEM_EXPLAINER": ["solar", "grid", "battery", "inverter", "kilowatt", "funnel", "pipeline", "ecosystem", "flow", "machine"],
            "A7_CINEMATIC_DOCU_PARALLAX": ["history", "story", "monopoly", "crisis", "collapse", "empire", "documentary", "secret"],
            "A8_MINIMAL_SPATIAL_WHITEBOARD": ["framework", "mental model", "whiteboard", "philosophy", "principle", "map", "contrarian", "manifesto"],
        }

        scored: List[tuple] = []
        for aid, adata in CONTENT_ARCHETYPES.items():
            score = sum(3 for kw in keyword_boosts.get(aid, []) if kw in haystack)
            score += sum(2 for tag in adata["best_for"] if tag in haystack)
            if adata["is_faceless"] == is_faceless:
                score += 4
            else:
                score -= 15
            if aid in recent or adata["short_code"] in recent:
                score -= 100
            scored.append((score, aid, adata))

        scored.sort(key=lambda x: x[0], reverse=True)
        chosen = scored[0][2]
        return {
            "selected_archetype_id": chosen["id"],
            "short_code": chosen["short_code"],
            "archetype_name": chosen["name"],
            "reference_inspiration": chosen["reference_inspiration"],
            "is_faceless": chosen["is_faceless"],
            "caption_mode": chosen["caption_mode"],
            "bottom_subtitle_bar_allowed": chosen["bottom_subtitle_bar_allowed"],
            "stage_mode": chosen["stage_mode"],
            "palette": chosen["palette"],
            "typography": chosen["typography"],
            "camera_rig": chosen["camera_rig"],
            "nano_banana_style_prompt": chosen["nano_banana_style_prompt"],
            "anti_repetition_excluded": list(recent),
        }

    def select_paradigm_for_script(
        self,
        topic: str,
        niche: str = "",
        angle: str = "VISUAL_ESSAY",
        previous_paradigm_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Deterministically selects the best-fit paradigm (`P1`–`P8`) mapped to the 8 Content Archetypes
        while enforcing anti-repetition.
        """
        recent = set(previous_paradigm_ids[-2:]) if previous_paradigm_ids else set()
        haystack = f"{topic} {niche} {angle}".lower()

        keyword_boosts = {
            "P1_KINETIC_TYPOGRAPHY_BRUTALIST": ["truth", "lie", "stop", "brutalist", "manifesto", "fast", "bold"],
            "P2_TACTILE_PAPER_COLLAGE": ["history", "island", "caribbean", "story", "culture", "paper", "collage"],
            "P3_GLASS_OPTICAL_HUD": ["ai", "software", "saas", "glass", "future", "smart", "hud"],
            "P4_LIQUID_CHROMATIC_RAMP": ["showreel", "viral", "energy", "speed", "music", "pulse"],
            "P5_EDITORIAL_LUXURY_ATELIER": ["luxury", "atelier", "brand", "design", "minimal", "architecture"],
            "P6_RETRO_CRT_TELEMETRY": ["grid", "outage", "blackout", "audit", "forensic", "hack", "telemetry"],
            "P7_ISOMETRIC_3D_SCHEMATIC": ["solar", "battery", "inverter", "kilowatt", "tutorial", "system", "step"],
            "P8_CINEMATIC_ANAMORPHIC_NOIR": ["essay", "crisis", "monopoly", "secret", "documentary", "cost"],
        }

        scored: List[tuple] = []
        for pid, pdata in CHAMELEON_PARADIGMS.items():
            score = sum(3 for kw in keyword_boosts.get(pid, []) if kw in haystack)
            score += sum(2 for tag in pdata["best_for"] if tag in haystack)
            if pid in recent:
                score -= 100
            scored.append((score, pid, pdata))

        scored.sort(key=lambda x: x[0], reverse=True)
        chosen = scored[0][2]
        arch = resolve_archetype(chosen.get("archetype_id"))
        return {
            "selected_paradigm_id": chosen["id"],
            "paradigm_name": chosen["name"],
            "archetype_id": arch["id"],
            "archetype_short_code": arch["short_code"],
            "caption_mode": arch["caption_mode"],
            "stage_mode": arch["stage_mode"],
            "bottom_subtitle_bar_allowed": False,
            "palette": chosen["palette"],
            "typography": chosen["typography"],
            "camera_rig": chosen["camera_rig"],
            "nano_banana_style_prompt": chosen["nano_banana_style_prompt"],
            "anti_repetition_excluded": list(recent),
        }

    def generate_style_frame_and_manifest(
        self,
        paradigm_id: str = "P3_GLASS_OPTICAL_HUD",
        output_dir: Optional[Union[str, Path]] = None,
        custom_prompt: Optional[str] = None,
        aspect_ratio: str = "9:16",
        fallback_procedural: bool = True,
    ) -> Dict[str, Any]:
        """
        Invokes `.agents/skills/motion-studio/scripts/visuals/gen_visuals.py` to generate
        the Nano Banana `style_frame` world plate + optical FX texture maps.
        """
        paradigm = CHAMELEON_PARADIGMS.get(paradigm_id) or resolve_archetype(paradigm_id)
        slug = paradigm_id.lower()
        target_dir = Path(output_dir) if output_dir else (PROJECT_ROOT / "data" / "output" / "style_frames" / slug)
        target_dir.mkdir(parents=True, exist_ok=True)

        prompt = custom_prompt or paradigm["nano_banana_style_prompt"]
        manifest_spec = {
            "project": f"style_frame_{slug}",
            "aspect_ratio": aspect_ratio,
            "paradigm_id": paradigm_id,
            "palette": paradigm["palette"],
            "typography": paradigm["typography"],
            "assets": [
                {
                    "id": f"style_frame_{slug}",
                    "role": "style_frame",
                    "prompt": prompt,
                    "aspect_ratio": aspect_ratio,
                    "resolution": "2K",
                    "parallax_depth": 0.15,
                    "z_index": 0,
                }
            ],
        }
        spec_file = target_dir / "style_frame_spec.json"
        spec_file.write_text(json.dumps(manifest_spec, indent=2), encoding="utf-8")

        if GEN_VISUALS_SCRIPT.is_file():
            cmd = [
                sys.executable,
                str(GEN_VISUALS_SCRIPT),
                str(target_dir),
                "--spec", str(spec_file),
                "--generate-fx-maps",
            ]
            if fallback_procedural:
                cmd.append("--fallback-procedural")
            try:
                subprocess.run(cmd, capture_output=True, text=True, timeout=45)
            except Exception:
                pass

        visual_manifest_path = target_dir / "assets" / "visual-manifest.json"
        if not visual_manifest_path.is_file():
            visual_manifest_path = target_dir / "visual_manifest.json"
        visual_manifest: Dict[str, Any] = {}
        if visual_manifest_path.is_file():
            try:
                visual_manifest = json.loads(visual_manifest_path.read_text(encoding="utf-8"))
            except Exception:
                visual_manifest = {}

        style_frame_path = None
        assets_obj = visual_manifest.get("assets")
        if isinstance(assets_obj, dict) and assets_obj:
            first_asset = next(iter(assets_obj.values()))
            rel_p = first_asset.get("path")
            if rel_p:
                resolved_p = (target_dir / rel_p).resolve()
                if resolved_p.is_file():
                    style_frame_path = str(resolved_p)
                    first_asset["resolved_path"] = style_frame_path
        elif isinstance(assets_obj, list) and assets_obj:
            rel_p = assets_obj[0].get("path")
            if rel_p:
                resolved_p = (target_dir / rel_p).resolve() if not Path(rel_p).is_absolute() else Path(rel_p)
                if resolved_p.is_file():
                    style_frame_path = str(resolved_p)

        if not style_frame_path:
            for cand in (
                target_dir / "assets" / "visuals" / f"style_frame_{slug}.png",
                target_dir / f"style_frame_{slug}.png",
            ):
                if cand.is_file():
                    style_frame_path = str(cand.resolve())
                    break

        raw_fx = visual_manifest.get("fx_maps", {})
        resolved_fx: Dict[str, Any] = dict(raw_fx)
        for fx_key, rel_key in (
            ("displacement_fluted", "fluted_glass_path"),
            ("diamond_glass", "diamond_glass_path"),
            ("liquid_lens", "liquid_lens_path"),
        ):
            rel_val = raw_fx.get(rel_key)
            if rel_val:
                abs_fx = (target_dir / rel_val).resolve()
                if abs_fx.is_file():
                    resolved_fx[fx_key] = str(abs_fx)

        # Self-contained procedural fallback when optional .agents gen_visuals.py is absent
        if fallback_procedural and (
            not style_frame_path
            or any(k not in resolved_fx for k in ("displacement_fluted", "diamond_glass", "liquid_lens"))
        ):
            import numpy as np
            from PIL import Image

            def _hex_rgb(h: str, default: tuple[int, int, int]) -> tuple[int, int, int]:
                s = (h or "").lstrip("#")
                if len(s) == 6:
                    try:
                        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
                    except ValueError:
                        return default
                return default

            assets_dir = target_dir / "assets"
            vis_dir = assets_dir / "visuals"
            fx_dir = assets_dir / "fx_maps"
            vis_dir.mkdir(parents=True, exist_ok=True)
            fx_dir.mkdir(parents=True, exist_ok=True)

            if not style_frame_path:
                w, h = (270, 480) if aspect_ratio == "9:16" else (480, 270)
                c0 = np.array(_hex_rgb(paradigm.get("palette", {}).get("bg", "#0B0F19"), (11, 15, 25)), dtype=np.float32)
                c1 = np.array(_hex_rgb(paradigm.get("palette", {}).get("accent", "#38BDF8"), (56, 189, 248)), dtype=np.float32)
                yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
                grad = np.clip((yy / max(h - 1, 1)) * 0.65 + (xx / max(w - 1, 1)) * 0.35, 0.0, 1.0)[..., None]
                img_arr = np.clip(c0 * (1.0 - 0.35 * grad) + c1 * (0.35 * grad), 0, 255).astype(np.uint8)
                sf_path = vis_dir / f"style_frame_{slug}.png"
                Image.fromarray(img_arr, mode="RGB").save(sf_path)
                style_frame_path = str(sf_path.resolve())

            sz = 128
            yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) / float(sz)
            map_defs = (
                ("displacement_fluted", "fluted_glass_path", "fluted_glass.png", 0.5 + 0.5 * np.sin(xx * 24.0 * np.pi)),
                ("diamond_glass", "diamond_glass_path", "diamond_glass.png", 0.5 + 0.5 * np.sin((xx + yy) * 16.0 * np.pi) * np.sin((xx - yy) * 16.0 * np.pi)),
                ("liquid_lens", "liquid_lens_path", "liquid_lens.png", np.clip(1.0 - np.hypot(xx - 0.5, yy - 0.5) * 1.8, 0.0, 1.0)),
            )
            for fx_key, rel_key, fname, field in map_defs:
                if fx_key not in resolved_fx:
                    fx_path = fx_dir / fname
                    arr_u8 = np.clip(field * 255.0, 0, 255).astype(np.uint8)
                    rgb = np.stack([arr_u8, arr_u8, np.full_like(arr_u8, 128)], axis=-1)
                    Image.fromarray(rgb, mode="RGB").save(fx_path)
                    resolved_fx[rel_key] = f"assets/fx_maps/{fname}"
                    resolved_fx[fx_key] = str(fx_path.resolve())

            visual_manifest.setdefault("project", f"style_frame_{slug}")
            visual_manifest.setdefault("paradigm_id", paradigm_id)
            visual_manifest.setdefault(
                "assets",
                {
                    f"style_frame_{slug}": {
                        "path": f"assets/visuals/style_frame_{slug}.png",
                        "resolved_path": style_frame_path,
                        "source": "procedural_fallback",
                    }
                },
            )
            visual_manifest["fx_maps"] = resolved_fx
            visual_manifest_path = assets_dir / "visual-manifest.json"
            visual_manifest_path.write_text(json.dumps(visual_manifest, indent=2), encoding="utf-8")
        else:
            visual_manifest["fx_maps"] = resolved_fx

        return {
            "paradigm_id": paradigm_id,
            "paradigm_name": paradigm["name"],
            "palette": paradigm["palette"],
            "typography": paradigm["typography"],
            "style_frame_path": style_frame_path,
            "fx_maps": resolved_fx,
            "visual_manifest_path": str(visual_manifest_path) if visual_manifest_path.is_file() else None,
            "visual_manifest": visual_manifest,
        }

    def _resolve_logo_override(self, channel_name: str, resolve_logos: bool = True) -> str:
        """Resolves a channel/brand handle via SVGL/Iconify + resvg_py into a real RGBA `.png` path."""
        clean_brand = channel_name.lstrip("@").strip() or "Senmizu"
        if not resolve_logos:
            return f"svgl_iconify:{clean_brand}"
        try:
            res = self.asset_router.fetch_vector_logo_or_icon(query=clean_brand, size=512)
            png_path = res.get("png_path")
            if png_path and Path(png_path).is_file():
                return str(png_path)
        except Exception:
            pass
        return f"svgl_iconify:{clean_brand}"

    def plan_beat_execution(
        self,
        beats: List[Dict[str, Any]],
        paradigm_id: str = "P3_GLASS_OPTICAL_HUD",
        archetype_id: Optional[str] = None,
        channel_name: str = "@Senmizu",
        resolve_logos: bool = True,
        generate_style_frame: bool = False,
    ) -> Dict[str, Any]:
        """
        Inspects a list of script beats/segments and routes each beat according to the
        8-Archetype Matrix & Native Stage-First Rule:
        - Enforces `bottom_subtitle_bar_allowed = False` and `allow_16_9_card_box = False`.
        - Sanitizes all titles and text overrides via `sanitize_slop_text`.
        - Populates `visual_transformation` (`state_a`, `action`, `state_b`) and `camera_move` on every beat.
        """
        paradigm = CHAMELEON_PARADIGMS.get(paradigm_id) or resolve_archetype(archetype_id or paradigm_id)
        archetype = resolve_archetype(archetype_id or paradigm.get("archetype_id") or paradigm_id)
        routed_beats: List[Dict[str, Any]] = []
        ae_slot_mappings: List[Dict[str, Any]] = []
        resolved_logo_png = self._resolve_logo_override(channel_name, resolve_logos=resolve_logos)

        style_frame_info: Optional[Dict[str, Any]] = None
        if generate_style_frame:
            style_frame_info = self.generate_style_frame_and_manifest(paradigm_id=paradigm_id)

        for idx, beat in enumerate(beats):
            raw_dialogue = str(beat.get("dialogue") or beat.get("text") or beat.get("label") or "")
            dialogue = sanitize_slop_text(raw_dialogue)
            visual_cue = sanitize_slop_text(str(beat.get("visual_cue") or beat.get("layout") or ""))
            editorial_headline = sanitize_slop_text(
                str(beat.get("editorial_headline") or beat.get("headline") or dialogue[:48])
            )
            combined_text = f"{dialogue} {visual_cue}".lower()
            in_sec = float(beat.get("in_sec", idx * 4.0))
            out_sec = float(beat.get("out_sec", in_sec + 4.0))

            # Structured Visual Transformation (State A -> Action -> State B)
            vis_trans = beat.get("visual_transformation")
            if not isinstance(vis_trans, dict):
                vis_trans = {
                    "state_a": str(beat.get("state_a") or f"Initial stage state for '{editorial_headline[:32]}'"),
                    "action": str(beat.get("action") or "Camera pushes in 1.15x as primary focal element transforms"),
                    "state_b": str(beat.get("state_b") or "Resolved high-contrast outcome state"),
                }
            camera_move = str(beat.get("camera_move") or archetype["camera_rig"])

            # Classify execution tier while strictly enforcing Native Stage-First Rule
            if any(k in combined_text for k in ["subscribe", "bell", "notification", "alert", "reminder", "follow"]):
                tier = "TIER_1_AE_TEMPLATE"
                envato_category = "notifications"
                comp_name = "Bell_Notification_01"
                slot_map = {
                    "shot_index": idx + 1,
                    "timecode": f"{in_sec:.1f}s - {out_sec:.1f}s",
                    "envato_category": envato_category,
                    "target_comp": comp_name,
                    "ae_aspect_policy": "NATIVE_9_16_OR_RGBA_ALPHA_ONLY",
                    "allow_16_9_card_box": False,
                    "text_overrides": {
                        "Title_Text": sanitize_slop_text(channel_name),
                        "Subtitle_Text": "Turn on Notifications",
                    },
                    "image_overrides": {
                        "Logo_Placeholder": resolved_logo_png,
                    },
                    "logo_source_tag": f"svgl_iconify:{channel_name.lstrip('@')}",
                    "color_overrides": {
                        "Primary_Accent": archetype["palette"]["accent"],
                    },
                }
                ae_slot_mappings.append(slot_map)
            elif any(k in combined_text for k in ["lower third", "speaker", "host", "title card", "callout", "name tag"]):
                tier = "TIER_1_AE_TEMPLATE"
                envato_category = "lower_thirds"
                comp_name = "Editorial_Lower_Third_01"
                slot_map = {
                    "shot_index": idx + 1,
                    "timecode": f"{in_sec:.1f}s - {out_sec:.1f}s",
                    "envato_category": envato_category,
                    "target_comp": comp_name,
                    "ae_aspect_policy": "NATIVE_9_16_OR_RGBA_ALPHA_ONLY",
                    "allow_16_9_card_box": False,
                    "text_overrides": {
                        "Title_Text": sanitize_slop_text(dialogue[:36] or channel_name),
                        "Subtitle_Text": sanitize_slop_text(archetype["name"].split("(")[0].strip()[:32]),
                    },
                    "image_overrides": {},
                    "color_overrides": {
                        "Primary_Accent": archetype["palette"]["accent"],
                    },
                }
                ae_slot_mappings.append(slot_map)
            elif any(k in combined_text for k in ["logo sting", "outro", "brand reveal", "opener"]):
                tier = "TIER_1_AE_TEMPLATE"
                envato_category = "logo_stings"
                comp_name = "Logo_Sting_Reveal_01"
                slot_map = {
                    "shot_index": idx + 1,
                    "timecode": f"{in_sec:.1f}s - {out_sec:.1f}s",
                    "envato_category": envato_category,
                    "target_comp": comp_name,
                    "ae_aspect_policy": "NATIVE_9_16_OR_RGBA_ALPHA_ONLY",
                    "allow_16_9_card_box": False,
                    "text_overrides": {"Brand_Tagline": sanitize_slop_text(dialogue[:40] or "Pulse Media")},
                    "image_overrides": {"Logo_Placeholder": resolved_logo_png},
                    "logo_source_tag": f"svgl_iconify:{channel_name.lstrip('@')}",
                    "color_overrides": {"Primary_Accent": archetype["palette"]["accent"]},
                }
                ae_slot_mappings.append(slot_map)
            elif (
                any(k in combined_text for k in ["chart", "metric", "diagram", "kinetic", "infographic", "telemetry", "graph", "ui", "whiteboard", "highlight"])
                or (any(k in combined_text for k in ["percent", "%", "kw", "$", "stat"]) and "a_roll_punch" not in visual_cue.lower())
                or (archetype_id is not None and archetype["is_faceless"] and "a_roll" not in visual_cue.lower())
            ):
                tier = "TIER_3_HYPERFRAMES_CHAMELEON"
                envato_category = "full_stage_code"
                comp_name = f"StageFirst_{archetype['short_code']}"
                slot_map = None
            else:
                tier = "TIER_2_SPEED_RAMP_MASK"
                envato_category = "speed_ramps" if idx % 2 == 0 else "mask_transitions"
                comp_name = "Bezier_Speed_Ramp_5.5x" if idx % 2 == 0 else "Luma_Matte_Wipe"
                slot_map = None

            routed_beats.append({
                "shot_index": idx + 1,
                "in_sec": in_sec,
                "out_sec": out_sec,
                "dialogue": dialogue,
                "editorial_headline": editorial_headline,
                "visual_transformation": vis_trans,
                "camera_move": camera_move,
                "execution_tier": tier,
                "paradigm_id": paradigm_id,
                "archetype_id": archetype["id"],
                "archetype_short_code": archetype["short_code"],
                "caption_mode": archetype["caption_mode"],
                "stage_mode": archetype["stage_mode"],
                "bottom_subtitle_bar_allowed": False,
                "allow_16_9_card_box": False,
                "palette": archetype["palette"],
                "envato_category": envato_category,
                "assigned_comp_or_effect": comp_name,
                "ae_slot_mapping": slot_map,
            })

        result: Dict[str, Any] = {
            "paradigm": paradigm,
            "archetype": archetype,
            "total_beats": len(routed_beats),
            "tier_breakdown": {
                "TIER_1_AE_TEMPLATE": sum(1 for b in routed_beats if b["execution_tier"] == "TIER_1_AE_TEMPLATE"),
                "TIER_2_SPEED_RAMP_MASK": sum(1 for b in routed_beats if b["execution_tier"] == "TIER_2_SPEED_RAMP_MASK"),
                "TIER_3_HYPERFRAMES_CHAMELEON": sum(1 for b in routed_beats if b["execution_tier"] == "TIER_3_HYPERFRAMES_CHAMELEON"),
            },
            "routed_beats": routed_beats,
            "ae_slot_mappings": ae_slot_mappings,
        }
        if style_frame_info:
            result["style_frame_manifest"] = style_frame_info
        return result

    def route_and_generate_beat(
        self,
        beat_data: Dict[str, Any],
        style_spec: Optional[Dict[str, Any]] = None,
        word_timestamps: Optional[List[Dict[str, Any]]] = None,
        execute_renders: bool = False,
    ) -> Dict[str, Any]:
        """
        Executes Style-Locked, Audio-Locked Phase 3 routing for a single beat:
          1. Resolves acoustic `visual_trigger_time` (`-80ms` before `vocal_stress_word`).
          2. Runs Stage 1 Materiality Asset Fetching (`CutoutPreprocessor` die-cut rim / archival window).
          3. Composes style-bound SFX & BGM prompts (and synthesizes `.wav` cues if `execute_renders=True`).
          4. Dispatches to:
             - `TIER_3A_EFFECTCRAFT_2_5D` (`A2, A5, A6, A7, A8`) + `VisualSlopLinter.audit_ecproj()`
             - `TIER_3B_CODE_STAGE` (`A1, A3`) + `VisualSlopLinter.audit_generated_code()`
             - `TIER_2_LIVE_ACTION_CUT` (`A4`)
        """
        raw_arch = str(
            beat_data.get("archetype")
            or (style_spec or {}).get("archetype")
            or (style_spec or {}).get("archetype_binding")
            or "A1"
        )
        arch = resolve_archetype(raw_arch)
        arch_code = arch["short_code"]
        active_style = style_spec or self.load_style_spec(archetype_id=arch["id"])

        beat_copy = dict(beat_data)
        beat_id = str(beat_copy.get("beat_id") or f"beat_{beat_copy.get('beat_index', 1):02d}")
        beat_copy["beat_id"] = beat_id
        beat_copy["archetype"] = arch_code

        # 1. Audio-Locked Trigger Timestamp (-80ms lead-in on vocal_stress_word)
        stress_word = str(beat_copy.get("vocal_stress_word") or "").strip()
        if word_timestamps and stress_word:
            trigger_sec = self.whisper_processor.get_visual_trigger_timestamp(
                word_timestamps=word_timestamps,
                stress_word=stress_word,
                visual_lead_ms=80,
            )
            beat_copy["visual_trigger_time"] = trigger_sec
        elif "visual_trigger_time" not in beat_copy:
            in_sec = float(beat_copy.get("in_sec") or beat_copy.get("start_sec") or 0.0)
            dur = float(beat_copy.get("duration_sec") or 4.0)
            beat_copy["visual_trigger_time"] = round(min(max(0.12, dur * 0.25), dur - 0.15), 3) if in_sec == 0.0 else round(dur * 0.25, 3)

        # 2. Materiality-Aware Asset Fetch & Cutout Preprocessing
        resolved_assets = self.asset_router.fetch_for_beat(
            beat_data=beat_copy,
            style_spec=active_style,
            network_enabled=execute_renders,
        )

        # 3. Style-Bound Audio Prompts & Optional WAV Foley Generation
        audio_prompts = self.audio_bridge.compose_audio_prompt(beat_copy, active_style)
        sfx_wav_path: Optional[str] = None
        if execute_renders:
            motion_trans = (
                (beat_copy.get("motion_grammar") or {}).get("transformation")
                or beat_copy.get("visual_transformation")
                or "transition"
            )
            sfx_wav_path = str(
                self.audio_bridge.generate_sfx(
                    action_tag=str(motion_trans),
                    style_spec=active_style,
                    beat_duration=min(1.5, float(beat_copy.get("duration_sec") or 4.0)),
                    archetype=arch_code,
                )
            )

        # 4. Tier Dispatch + Mandatory Anti-Slop Gates
        if arch_code in self.TIER_3A_EFFECTCRAFT_ARCHETYPES:
            ecproj_data = self.ec_bridge.build_2_5d_composition(
                beat_data=beat_copy,
                style_spec=active_style,
                assets=resolved_assets,
            )
            self.slop_linter.audit_ecproj(ecproj_data, raise_on_error=True)
            render_res = self.ec_bridge.render_project(
                beat_id=beat_id,
                ecproj_data=ecproj_data,
                execute_cli=execute_renders,
            )
            return {
                "beat_id": beat_id,
                "archetype": arch_code,
                "tier": "TIER_3A_EFFECTCRAFT_2_5D",
                "engine": "effectcraft_2_5d",
                "visual_trigger_time": beat_copy["visual_trigger_time"],
                "assets": resolved_assets,
                "audio": {**audio_prompts, "sfx_wav_path": sfx_wav_path},
                "ecproj_data": ecproj_data,
                "render_result": render_res,
            }

        if arch_code in self.TIER_3B_CODE_STAGE_ARCHETYPES:
            from src.production.motion_bridge import MotionBridge

            visuals = beat_copy.get("visuals") or {}
            headline = sanitize_slop_text(
                str(visuals.get("editorial_headline") or beat_copy.get("editorial_headline") or "System Flow")
            )
            callout = sanitize_slop_text(
                str(visuals.get("data_callout") or beat_copy.get("data_callout") or "")
            )
            mb = MotionBridge()
            html_code = mb.generate_archetype_scene_html(
                headline=headline,
                state_a_label="Baseline Input",
                action_label=sanitize_slop_text(str(beat_copy.get("vocal_stress_word") or "Transform")),
                state_b_label=callout or "Verified Output",
                metric_value=callout,
                archetype_id=arch["id"],
                show_counter=False,
            )
            self.slop_linter.audit_generated_ast(html_code, archetype=arch_code, raise_on_error=True)
            html_out_dir = self.workspace / "data" / "output" / "stage_scenes"
            html_out_dir.mkdir(parents=True, exist_ok=True)
            html_path = html_out_dir / f"{beat_id}_{arch_code.lower()}.html"
            html_path.write_text(html_code, encoding="utf-8")
            return {
                "beat_id": beat_id,
                "archetype": arch_code,
                "tier": "TIER_3B_CODE_STAGE",
                "engine": "motion_bridge_stage_code",
                "visual_trigger_time": beat_copy["visual_trigger_time"],
                "assets": resolved_assets,
                "audio": {**audio_prompts, "sfx_wav_path": sfx_wav_path},
                "scene_html_path": str(html_path),
                "system_prompt": self.build_system_prompt_with_style(arch["id"], active_style),
            }

        return {
            "beat_id": beat_id,
            "archetype": arch_code,
            "tier": "TIER_2_LIVE_ACTION_CUT",
            "engine": "ffmpeg_speed_ramp",
            "visual_trigger_time": beat_copy["visual_trigger_time"],
            "caption_mode": arch["caption_mode"],
            "bottom_subtitle_bar_allowed": False,
            "assets": resolved_assets,
            "audio": {**audio_prompts, "sfx_wav_path": sfx_wav_path},
        }

    def execute_phase3_routing(
        self,
        script_or_beats_path: Union[str, Path],
        style_name: Optional[str] = None,
        word_timestamps: Optional[List[Dict[str, Any]]] = None,
        execute_renders: bool = False,
    ) -> Dict[str, Any]:
        """
        End-to-end Phase 3 orchestrator with Gate 0 Script Slop Audit, Style Spec v2 binding,
        Audio-Locked trigger synchronization, and Tier 3A / 3B / 2 beat routing.
        """
        path = Path(script_or_beats_path)
        raw_content = path.read_text(encoding="utf-8")
        self.slop_linter.audit_script_text(raw_content, raise_on_error=True)

        payload = json.loads(raw_content)
        beats = payload if isinstance(payload, list) else payload.get("beats", [])
        inferred_arch = (
            payload.get("archetype")
            if isinstance(payload, dict)
            else (beats[0].get("archetype") if beats else "A1")
        )
        style_spec = self.load_style_spec(style_name=style_name, archetype_id=inferred_arch)

        routed = [
            self.route_and_generate_beat(
                beat_data=b,
                style_spec=style_spec,
                word_timestamps=word_timestamps,
                execute_renders=execute_renders,
            )
            for b in beats
        ]
        return {
            "status": "PHASE3_ROUTED",
            "style_id": style_spec.get("style_id", style_name),
            "archetype": style_spec.get("archetype", inferred_arch),
            "beat_count": len(routed),
            "routed_beats": routed,
        }

    def assign_weekly_carousel_directions(
        self,
        carousel_ids: List[str],
        brand_mark: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Enforces structural, chromatic, and kinetic diversity across a batch of carousels
        using the Chameleon Paradigm Matrix. Guarantees that no two carousels in a week
        share the same paradigm, engine layout signature, or template house watermark.
        """
        paradigm_keys = [
            "P6_MACRO_GLASS_PIPELINE",
            "P5_SWISS_BOUNDARY_COLLAGE",
            "P3_ISOMETRIC_WORKBENCH",
            "P2_LIQUID_GLASS_CAUSTICS",
            "P1_CHIAROSCURO_ATELIER",
        ]
        assignments: List[Dict[str, Any]] = []
        for idx, cid in enumerate(carousel_ids):
            pkey = paradigm_keys[idx % len(paradigm_keys)]
            spec = dict(CAROUSEL_PARADIGM_MATRIX[pkey])
            assignments.append(
                {
                    "carousel_id": cid,
                    "paradigm_id": pkey,
                    "paradigm_name": spec["name"],
                    "engine": spec["engine"],
                    "layout_signature": spec["layout_signature"],
                    "camera_rig": spec["camera_rig"],
                    "seam_bridge_type": spec["seam_bridge_type"],
                    "palette": dict(spec["palette"]),
                    "typography_pair": spec["typography_pair"],
                    "brand_mark": brand_mark,
                    "show_watermark": bool(brand_mark),
                }
            )
        return assignments


# Clean alias used by Phase 3 scripts and tests
CreativeDirector = CreativeDirectorAgent
