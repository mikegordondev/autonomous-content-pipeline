"""
Unit tests for MotionBridge (Motion Studio Integration).
Validates HTML generation for anti-slop archetypes, transparent alpha rendering,
frosted wings filter compilation, and graceful offline degradation.
"""

import pytest
from pathlib import Path
from src.production.motion_bridge import MotionBridge


@pytest.fixture
def temp_motion_dir(tmp_path):
    out = tmp_path / "motion_assets"
    out.mkdir(parents=True, exist_ok=True)
    return out


def test_supported_archetypes():
    """Verify all 6 Motion Studio archetypes are recognized."""
    bridge = MotionBridge()
    assert len(bridge.SUPPORTED_ARCHETYPES) == 6
    assert "level_4_explainer_telemetry" in bridge.SUPPORTED_ARCHETYPES
    assert "level_5_event_vlog" in bridge.SUPPORTED_ARCHETYPES
    assert "level_6_product_hardware" in bridge.SUPPORTED_ARCHETYPES


def test_telemetry_rate_card_html_generation():
    """Verify HTML adheres to obsidian substrate, double bezel, and tabular figures."""
    bridge = MotionBridge()

    # Overlay mode (transparent)
    html_overlay = bridge.generate_telemetry_rate_card_html(
        title="SURCHARGE TRAP",
        value="$480/MO",
        subtitle="Utility rate increase threshold",
        accent_color="#FF3B30",
        is_overlay=True,
        ticks_total=10,
        ticks_active=8
    )
    assert "background: transparent;" in html_overlay
    assert "SURCHARGE TRAP" in html_overlay
    assert "$480/MO" in html_overlay
    assert "tabular-nums" in html_overlay
    assert "chassis-corner" in html_overlay
    assert 'class="tick active"' in html_overlay
    assert '<div class="bg-grid"></div>' not in html_overlay

    # Cutaway mode (full obsidian background with grid)
    html_cutaway = bridge.generate_telemetry_rate_card_html(
        title="BASE GRID RATE",
        value="$0.28/kWh",
        is_overlay=False
    )
    assert "background: #08090C;" in html_cutaway
    assert '<div class="bg-grid"></div>' in html_cutaway



def test_lower_third_hud_html_generation():
    """Verify lower-third speaker identifier formatting."""
    bridge = MotionBridge()
    html = bridge.generate_lower_third_hud_html(
        speaker_name="Nathaniel",
        role_title="Principal Systems Architect",
        location_stamp="Georgetown, Guyana",
        accent_color="#00E5FF"
    )
    assert "Nathaniel" in html
    assert "Principal Systems Architect" in html
    assert "LOC: GEORGETOWN, GUYANA" in html
    assert "#00E5FF" in html
    assert "hud-bracket" in html


def test_frosted_wings_filter_generation():
    """Verify FFmpeg complex filtergraph for 9:16 inside 16:9 canvas."""
    bridge = MotionBridge()
    filter_str = bridge.generate_frosted_wings_filter(
        canvas_width=1920,
        canvas_height=1080,
        source_crop_w=608,
        blur_sigma=30
    )
    assert "gblur=sigma=30" in filter_str
    assert "overlay=656:0" in filter_str
    assert "crop=608:1080" in filter_str


def test_build_explainer_overlay_end_to_end(temp_motion_dir):
    """Verify end-to-end explainer asset compilation."""
    bridge = MotionBridge(output_root=str(temp_motion_dir))

    res = bridge.build_explainer_overlay(
        project_name="Solar_Battery_Trap",
        title="BATTERY LIFE EXPECTANCY",
        value="2.4 YEARS",
        subtitle="Tropical heat acceleration penalty",
        accent_color="#FF3B30",
        duration_sec=3.5
    )

    assert res["archetype"] == "level_4_explainer_telemetry"
    html_path = Path(res["html_source"])
    assert html_path.is_file()
    assert "BATTERY LIFE EXPECTANCY" in html_path.read_text(encoding="utf-8")


def test_build_lower_third_overlay_end_to_end(temp_motion_dir):
    """Verify end-to-end lower third asset compilation."""
    bridge = MotionBridge(output_root=str(temp_motion_dir))

    res = bridge.build_lower_third_overlay(
        project_name="Apex_Vlog_Speaker",
        speaker_name="Dr. Marcus Bell",
        role_title="Chief Medical Officer",
        location_stamp="Port of Spain",
        duration_sec=4.0
    )

    assert res["archetype"] == "level_5_event_vlog"
    html_path = Path(res["html_source"])
    assert html_path.is_file()
    assert "Dr. Marcus Bell" in html_path.read_text(encoding="utf-8")
