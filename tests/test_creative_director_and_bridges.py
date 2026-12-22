"""
Verification Suite for Phase 3 V2 Upgrade:
- Chameleon 8-Paradigm Creative Director & Beat-Level 3-Tier Execution Router
- Headless After Effects (`aerender.exe`) & `.mogrt` Introspector + Dynamic Injector (`AETemplateBridge`)
- Two-Stage HITL Browser-Automated Envato Elements Downloader & Universal Fallback (`EnvatoPlaywrightDownloader`)
- 4 Headless Free REST API Suites + Universal Envato Fallback Waterfall (`MultiSourceAssetRouter`)
- Parametric Speed-Ramp & Luma/Alpha Mask Transition Engine (`speed_ramp_and_transitions`)
- Stage 2 Pre-Render Storyboard AE/MOGRT Slot Mapping HITL Gate
"""

import json
import zipfile
from pathlib import Path

from PIL import Image

from src.production.ae_template_bridge import AETemplateBridge
from src.production.creative_director import CHAMELEON_PARADIGMS, CreativeDirectorAgent
from src.production.engine import DeclarativeAssemblyEngine
from src.production.envato_playwright_downloader import CATEGORY_ROUTE_MAP, EnvatoPlaywrightDownloader
from src.production.motion_bridge import MotionBridge
from src.production.multi_source_asset_router import MultiSourceAssetRouter
from src.production.speed_ramp_and_transitions import (
    apply_bezier_speed_ramp,
    apply_mask_transition,
    build_speed_ramp_filter_expr,
)


def test_chameleon_paradigm_selection_and_anti_repetition():
    director = CreativeDirectorAgent()
    assert len(CHAMELEON_PARADIGMS) == 8

    # First script about solar battery hardware -> P7_ISOMETRIC_3D_SCHEMATIC
    sel1 = director.select_paradigm_for_script(
        topic="How a 10kW Solar Hybrid Inverter Battery System Works Step by Step",
        niche="Renewable Energy",
        angle="STEP_BY_STEP_TUTORIAL",
    )
    first_id = sel1["selected_paradigm_id"]
    assert first_id in CHAMELEON_PARADIGMS

    # Next script with identical topic must NOT repeat first_id when passed in previous_paradigm_ids
    sel2 = director.select_paradigm_for_script(
        topic="How a 10kW Solar Hybrid Inverter Battery System Works Step by Step",
        niche="Renewable Energy",
        angle="STEP_BY_STEP_TUTORIAL",
        previous_paradigm_ids=[first_id],
    )
    assert sel2["selected_paradigm_id"] != first_id
    assert first_id in sel2["anti_repetition_excluded"]


def test_beat_level_three_tier_routing():
    director = CreativeDirectorAgent()
    beats = [
        {"in_sec": 0.0, "out_sec": 3.5, "dialogue": "Stop paying 40% more on your island grid bill", "layout": "A_ROLL_PUNCH"},
        {"in_sec": 3.5, "out_sec": 7.0, "dialogue": "Host speaker lower third introduction", "layout": "A_ROLL_WIDE"},
        {"in_sec": 7.0, "out_sec": 12.0, "dialogue": "Chart showing 68% peak solar kW savings metric", "layout": "PIP_EXPLAINER"},
        {"in_sec": 12.0, "out_sec": 16.0, "dialogue": "Subscribe and hit the bell notification alert for part two", "layout": "A_ROLL_WIDE"},
    ]
    plan = director.plan_beat_execution(beats, paradigm_id="P7_ISOMETRIC_3D_SCHEMATIC", channel_name="@CirrusEnergy")
    assert plan["total_beats"] == 4
    assert plan["tier_breakdown"]["TIER_1_AE_TEMPLATE"] == 2
    assert plan["tier_breakdown"]["TIER_2_SPEED_RAMP_MASK"] == 1
    assert plan["tier_breakdown"]["TIER_3_HYPERFRAMES_CHAMELEON"] == 1
    assert len(plan["ae_slot_mappings"]) == 2
    assert plan["ae_slot_mappings"][0]["text_overrides"]["Title_Text"] is not None


def test_ae_template_bridge_mogrt_unpack_and_jsx_generation(tmp_path: Path):
    bridge = AETemplateBridge(aerender_path=None)

    # Create a synthetic .mogrt archive containing definition.json and project.aegraphic (which itself is a zip with .aep)
    inner_aep_zip = tmp_path / "project.aegraphic"
    with zipfile.ZipFile(inner_aep_zip, "w") as z_in:
        z_in.writestr("Bell_Notification_Pack.aep", b"FAKE_AFTER_EFFECTS_BINARY_PROJECT")

    mogrt_definition = {
        "capsuleName": "Bell_Notification_01",
        "clientControls": [
            {"id": "ctrl_1", "uiName": {"str": "Channel Name"}, "type": 6, "value": {"str": "@YourChannel"}},
            {"id": "ctrl_2", "uiName": {"str": "Bell Accent Color"}, "type": 4, "value": "#FF0000"},
        ],
    }
    mogrt_file = tmp_path / "Social_Bell_Pack.mogrt"
    with zipfile.ZipFile(mogrt_file, "w") as z_out:
        z_out.writestr("definition.json", json.dumps(mogrt_definition))
        z_out.write(inner_aep_zip, arcname="project.aegraphic")
    inner_aep_zip.unlink()

    schema = bridge.inspect_pack(tmp_path)
    assert (tmp_path / "template_schema.json").is_file()
    assert len(schema["mogrt_files"]) == 1
    assert len(schema["sub_compositions"]) >= 1
    assert schema["sub_compositions"][0]["name"] == "Bell_Notification_01"
    assert len(schema["sub_compositions"][0]["text_slots"]) == 1
    assert len(schema["sub_compositions"][0]["color_slots"]) == 1

    # Verify ExtendScript .jsx injection generator
    out_mov = tmp_path / "rendered_bell.mov"
    render_manifest = bridge.render_customized_template(
        aep_or_mogrt_path=tmp_path / "Social_Bell_Pack.mogrt",
        comp_name="Bell_Notification_01",
        text_replacements={"Channel Name": "@CirrusCloudLab"},
        image_replacements={"Logo_Placeholder": str(tmp_path / "logo.png")},
        output_path=out_mov,
        execute_render=False,
    )
    jsx_code = Path(render_manifest["generated_jsx"]).read_text(encoding="utf-8")
    assert "@CirrusCloudLab" in jsx_code
    assert "replace(" in jsx_code
    assert "proj.save(" in jsx_code


def test_envato_playwright_downloader_and_universal_router(tmp_path: Path):
    # Verify all 15 categories exist in CATEGORY_ROUTE_MAP
    assert len(CATEGORY_ROUTE_MAP) >= 15
    assert "notifications" in CATEGORY_ROUTE_MAP
    assert "stock_video" in CATEGORY_ROUTE_MAP
    assert "vectors_graphics" in CATEGORY_ROUTE_MAP

    downloader = EnvatoPlaywrightDownloader(
        profile_dir=tmp_path / "profile",
        lookbook_dir=tmp_path / "lookbook",
    )
    lookbook = downloader.scrape_candidates(
        query="youtube subscribe bell notification reminder",
        category="notifications",
        max_candidates=3,
        launch_browser=False,
    )
    assert lookbook["status"] == "LOOKBOOK_PENDING_APPROVAL"
    assert len(lookbook["candidates"]) == 3
    assert Path(lookbook["lookbook_html"]).is_file()

    # Test MultiSourceAssetRouter Suite 1 (Vector Logo -> Transparent PNG)
    router = MultiSourceAssetRouter(cache_root=tmp_path / "api_cache", envato_downloader=downloader)
    logo_res = router.fetch_vector_logo_or_icon("Cirrus Studio", size=256)
    png_path = Path(logo_res["png_path"])
    assert png_path.is_file()
    with Image.open(png_path) as im:
        assert im.mode == "RGBA"
        assert im.size == (256, 256)

    # Test Universal Fallback Waterfall when force_envato_fallback=True
    fallback_res = router.resolve_with_envato_fallback(
        query="cinematic drone island microgrid",
        asset_type="stock_video",
        force_envato_fallback=True,
    )
    assert fallback_res["route_taken"] == "ENVATO_UNIVERSAL_FALLBACK"
    assert fallback_res["envato_fallback_triggered"] is True
    assert "envato_lookbook" in fallback_res


def test_speed_ramp_and_storyboard_ae_slot_gate(tmp_path: Path):
    filters = build_speed_ramp_filter_expr(ramp_start_sec=0.5, ramp_duration_sec=0.4, peak_velocity=6.0)
    assert "setpts=" in filters["vf"]
    assert "rgbashift=" in filters["vf"]
    assert "tmix=" in filters["vf"]

    ramp_res = apply_bezier_speed_ramp(
        clip_path=tmp_path / "nonexistent.mp4",
        output_path=tmp_path / "ramped.mp4",
    )
    assert Path(ramp_res["output_path"]).is_file()

    mask_res = apply_mask_transition(
        clip_a_path=tmp_path / "a.mp4",
        clip_b_path=tmp_path / "b.mp4",
        output_path=tmp_path / "masked.mp4",
    )
    assert Path(mask_res["output_path"]).is_file()

    # Verify Storyboard Generator includes Stage 2 HITL AE/MOGRT Slot Mapping table
    engine = DeclarativeAssemblyEngine(workspace_root=tmp_path)
    manifest = {
        "project_id": "test_v2_storyboard",
        "segments": [
            {"in_sec": 0.0, "out_sec": 4.0, "layout": "A_ROLL_PUNCH", "dialogue": "Hook with Bell Notification"}
        ],
        "ae_slot_mappings": [
            {
                "shot_index": 1,
                "timecode": "0.0s - 4.0s",
                "envato_category": "notifications",
                "target_comp": "Bell_Notification_01",
                "text_overrides": {"Title_Text": "@CirrusCloudLab"},
                "image_overrides": {"Logo_Placeholder": "cirrus_logo.png"},
                "color_overrides": {"Primary_Accent": "#F59E0B"},
            }
        ],
    }
    sb = engine.generate_storyboard(manifest)
    html_text = Path(sb["html_gallery"]).read_text(encoding="utf-8")
    assert "Stage 2 HITL: Headless After Effects (.aep / .mogrt) Slot Mapping Audit" in html_text
    assert "Bell_Notification_01" in html_text


def test_style_frame_generation_and_motion_bridge_paradigm_wiring(tmp_path: Path):
    director = CreativeDirectorAgent()
    sel = director.select_paradigm_for_script(
        topic="Luxury Architectural Glass & Solar Facade Engineering",
        niche="Design & Architecture",
        angle="VISUAL_ESSAY",
    )
    assert sel["selected_paradigm_id"] in CHAMELEON_PARADIGMS

    # Generate style_frame + optical maps via gen_visuals.py bridge (procedural fallback for fast deterministic test)
    vis_manifest = director.generate_style_frame_and_manifest(
        paradigm_id="P3_GLASS_OPTICAL_HUD",
        output_dir=tmp_path / "visual_plates",
        fallback_procedural=True,
    )
    assert vis_manifest["style_frame_path"] is not None
    assert Path(vis_manifest["style_frame_path"]).is_file()
    for map_key in ("displacement_fluted", "diamond_glass", "liquid_lens"):
        assert Path(vis_manifest["fx_maps"][map_key]).is_file()

    # Verify MotionBridge consumes paradigm_spec & visual_manifest and enforces Frame-0 opacity: 1 (Rule 6D.8)
    mb = MotionBridge(output_root=str(tmp_path / "motion_out"))
    html_code = mb.generate_telemetry_rate_card_html(
        title="FACADE THERMAL LOAD",
        value="68%",
        subtitle="Dr. Elena Vance — Facade Acoustic Lead",
        paradigm_spec=CHAMELEON_PARADIGMS["P3_GLASS_OPTICAL_HUD"],
        visual_manifest=vis_manifest["visual_manifest"],
    )
    assert "0% { opacity: 1;" in html_code
    assert "feDisplacementMap" in html_code
    assert CHAMELEON_PARADIGMS["P3_GLASS_OPTICAL_HUD"]["palette"]["accent"] in html_code


def test_ae_jsx_es3_serializer_and_color_replacements(tmp_path: Path):
    bridge = AETemplateBridge(aerender_path=None)
    inspect_code = bridge.generate_inspect_jsx(
        aep_path=tmp_path / "dummy.aep",
        output_json_path=tmp_path / "schema_out.json",
    )
    assert "function serializeJSON(" in inspect_code

    inject_code = bridge.generate_inject_and_render_jsx(
        source_aep_path=tmp_path / "dummy.aep",
        injected_aep_path=tmp_path / "dummy_mod.aep",
        comp_name="Main_Notification",
        text_replacements={"Channel_Title": "@CirrusCloudLab"},
        image_replacements={"Avatar_Icon": str(tmp_path / "avatar.png")},
        footage_replacements={"Shot_A": str(tmp_path / "clip_a.mp4")},
        color_replacements={"Brand_Accent": "#FF3B30"},
    )
    assert "ADBE Color Control" in inject_code
    assert "1.0, 0.2314, 0.1882" in inject_code
    assert "lyr.name.toLowerCase().indexOf(key.toLowerCase()) !== -1" in inject_code

