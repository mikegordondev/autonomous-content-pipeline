"""Tier 5 White-Box Adversarial Coverage Hardening Suite (Partition A + Partition B).

Validates all white-box hardening invariants (WB-A01..WB-A11 and GAP-B01..GAP-B10) in both
live mode and --self-test mode with 24 standalone test functions, 0 literal R5 tokens,
0 mutations to canonical OUT_ROOT deliverables, and 0 mutating calls to live Postiz.
"""

from __future__ import annotations

import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import inspect
import io
import json
from pathlib import Path
import socket
import struct
import threading
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import zipfile
import zlib

from PIL import Image
import pytest

from scripts.teaser_prelaunch.m1_prerender import validate_m1_deliverables as m1_val
from scripts.teaser_prelaunch.m2_assets_audio import validate_m2_deliverables as m2_val
from scripts.teaser_prelaunch.m3_hybrid_render import validate_m3_deliverables as m3_val
from scripts.teaser_prelaunch.m4_postiz_firewall import schedule_postiz_teaser as m4_sched
from scripts.teaser_prelaunch.m4_postiz_firewall import validate_m4_deliverables as m4_val

from .conftest import E2EEnvironment
from . import run_e2e_suite
from .helpers import (
    CANONICAL_OUT_ROOT,
    CUID_SAFE_RE,
    E2E_SUITE_ROOT,
    PostizReadOnlyClient,
    TEASER_SCRIPTS_ROOT,
    URL_RE,
    WORKSPACE_ROOT,
    _RedactedSecret,
    build_r5_prohibited_terms,
    check_scene_source_anti_slop,
    count_unmanifested_scene_text_slots,
    find_forbidden_shortcuts_in_manifest,
    run_scoped_r5_audit,
    scan_file_for_r5,
    validate_copy_guardrails,
    validate_motion_studio_scenes,
    validate_postiz_schedule_end_to_end,
)
from .self_test_factory import MockPostizServer

pytestmark = pytest.mark.tier5


# ---------------------------------------------------------------------------
# White-Box Binary/Container & Exception-Graph Inspection Helpers
# ---------------------------------------------------------------------------
def _make_png_chunk(chunk_type: bytes, data: bytes, crc_override: int | None = None) -> bytes:
    crc = (zlib.crc32(chunk_type + data) & 0xFFFFFFFF) if crc_override is None else (crc_override & 0xFFFFFFFF)
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _base_rgb_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), (22, 38, 68)).save(buf, format="PNG")
    return buf.getvalue()


def _insert_png_chunk_before_iend(png_bytes: bytes, extra_chunk: bytes) -> bytes:
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    while pos + 12 <= len(png_bytes):
        c_len = struct.unpack(">I", png_bytes[pos : pos + 4])[0]
        c_type = png_bytes[pos + 4 : pos + 8]
        if c_type == b"IEND":
            return png_bytes[:pos] + extra_chunk + png_bytes[pos:]
        pos += 12 + c_len
    raise AssertionError("PNG buffer missing IEND")


def _insert_png_chunk_after_ihdr(png_bytes: bytes, extra_chunk: bytes) -> bytes:
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    ihdr_len = struct.unpack(">I", png_bytes[8:12])[0]
    ihdr_end = 8 + 12 + ihdr_len
    return png_bytes[:ihdr_end] + extra_chunk + png_bytes[ihdr_end:]


def _unicode_escape_all(text: str, upper_hex: bool = False) -> str:
    fmt = "\\u{:04X}" if upper_hex else "\\u{:04x}"
    return "".join(fmt.format(ord(ch)) for ch in text)


def _build_minimal_glb(chunk0_json_text: str) -> bytes:
    raw_json = chunk0_json_text.encode("utf-8")
    pad = (4 - (len(raw_json) % 4)) % 4
    padded_json = raw_json + (b" " * pad)
    total_len = 12 + 8 + len(padded_json)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    chunk0_hdr = struct.pack("<II", len(padded_json), 0x4E4F534A)
    return header + chunk0_hdr + padded_json


def _snapshot_tree_state(root: Path) -> dict[str, tuple[int, str]]:
    snap: dict[str, tuple[int, str]] = {}
    for fp in sorted(root.rglob("*")):
        if fp.is_file():
            st = fp.stat()
            digest = hashlib.sha256(fp.read_bytes()).hexdigest()
            snap[str(fp.relative_to(root))] = (st.st_mtime_ns, digest)
    return snap


def _collect_exception_graph_dump(exc: BaseException) -> str:
    visited: set[int] = set()
    parts: list[str] = []

    def _walk(cur: BaseException | None) -> None:
        if cur is None or id(cur) in visited:
            return
        visited.add(id(cur))
        parts.append(str(cur))
        parts.append(repr(cur))
        for arg in getattr(cur, "args", ()):
            if isinstance(arg, (bytes, bytearray)):
                parts.append(bytes(arg).decode("latin-1", errors="ignore"))
            else:
                parts.append(repr(arg))
        for attr_name in ("doc", "msg", "url", "reason", "object", "hdrs"):
            val = getattr(cur, attr_name, None)
            if val is not None:
                if isinstance(val, (bytes, bytearray)):
                    parts.append(bytes(val).decode("latin-1", errors="ignore"))
                else:
                    parts.append(str(val))
                    parts.append(repr(val))
        if isinstance(cur, urllib.error.HTTPError) and cur.fp is not None:
            try:
                pos = cur.fp.tell() if hasattr(cur.fp, "tell") else None
                body_b = cur.fp.read()
                if pos is not None and hasattr(cur.fp, "seek"):
                    cur.fp.seek(pos)
                if isinstance(body_b, (bytes, bytearray)):
                    parts.append(bytes(body_b).decode("latin-1", errors="ignore"))
            except Exception:
                pass
        _walk(getattr(cur, "__cause__", None))
        _walk(getattr(cur, "__context__", None))

    _walk(exc)
    return "\n".join(parts)


# ===========================================================================
# Partition A White-Box Adversarial Tests (12 Functions: WB-A01 .. WB-A12)
# ===========================================================================
def test_t5_wb_a01_url_re_case_insensitive_schemes_and_caller_parity(e2e_env: E2EEnvironment) -> None:
    assert URL_RE.groups == 0
    sample = "Check HTTPS://unauthorized.example/path and (Http://competitor.io/demo)."
    matched = URL_RE.findall(sample)
    assert isinstance(matched, list) and all(isinstance(u, str) for u in matched)
    assert matched == ["HTTPS://unauthorized.example/path", "Http://competitor.io/demo"]

    errs_bad = validate_copy_guardrails(sample, e2e_env.voice_profile)
    assert len([e for e in errs_bad if e.startswith("H-VC-7_disallowed_url:")]) == 2

    valid_copy = (
        "Explore https://competitorlens.ai.studio/?utm_source=x&utm_campaign=prelaunch_teaser "
        "ahead of November 30, 2026."
    )
    assert validate_copy_guardrails(valid_copy, e2e_env.voice_profile) == []


def test_t5_wb_a02_copy_url_path_traversal_userinfo_and_percent_encoded_r5_blocked(
    e2e_env: E2EEnvironment,
) -> None:
    terms = build_r5_prohibited_terms()
    t1 = terms[0]
    pct_t1 = "".join(f"%{ord(ch):02x}" for ch in t1)

    for bad_url in (
        "https://github.com/cirrus-cloudlab/../other-org/repo",
        "https://x.com/mike_cloud_dev/%2e%2e/other",
        "https://x.com/mike_cloud_dev/%252e%252e/other",
        "https://user@thenook.shop/",
    ):
        errs = validate_copy_guardrails(f"Inspect {bad_url} today.", e2e_env.voice_profile)
        assert any(e.startswith("H-VC-7_disallowed_url:") for e in errs), f"Missed {bad_url}: {errs}"

    pct_r5_errs = validate_copy_guardrails(
        f"Inspect https://thenook.shop/?ref={pct_t1} today.",
        e2e_env.voice_profile,
    )
    assert any("r5_violation:R5_TOKEN_1" in e for e in pct_r5_errs)
    joined_low = "\n".join(pct_r5_errs).lower()
    for term in terms:
        assert term.lower() not in joined_low


def test_t5_wb_a03_png_post_idat_ztxt_itxt_and_duplicate_key_shadow_detected(
    e2e_env: E2EEnvironment,
    tmp_path: Path,
) -> None:
    terms = build_r5_prohibited_terms()
    t1, t2, t3 = terms[0], terms[1], terms[2]
    base_png = _base_rgb_png_bytes()

    # (a) Post-IDAT compressed zTXt chunk
    ztxt_a = _make_png_chunk(b"zTXt", b"Author\x00\x00" + zlib.compress(f"Built by {t1}".encode("utf-8")))
    png_a = tmp_path / "post_idat_ztxt.png"
    png_a.write_bytes(_insert_png_chunk_before_iend(base_png, ztxt_a))

    # (b) Post-IDAT compressed iTXt (comp_flag=1, comp_method=0) chunk
    itxt_payload = b"Source\x00\x01\x00en\x00Source\x00" + zlib.compress(f"https://{t3}/ref".encode("utf-8"))
    png_b = tmp_path / "post_idat_itxt.png"
    png_b.write_bytes(_insert_png_chunk_before_iend(base_png, _make_png_chunk(b"iTXt", itxt_payload)))

    # (c) Pre-IDAT compressed zTXt shadowed by later clean tEXt with identical keyword "Comment"
    shadowed_ztxt = _make_png_chunk(b"zTXt", b"Comment\x00\x00" + zlib.compress(t2.encode("utf-8")))
    clean_text = _make_png_chunk(b"tEXt", b"Comment\x00Cirrus Cloud Lab clean")
    png_c = tmp_path / "dup_key_shadow.png"
    png_c.write_bytes(_insert_png_chunk_after_ihdr(base_png, shadowed_ztxt + clean_text))

    hits_a = scan_file_for_r5(png_a)
    hits_b = scan_file_for_r5(png_b)
    hits_c = scan_file_for_r5(png_c)
    assert any("R5_TOKEN_1" in h for h in hits_a)
    assert any("R5_TOKEN_3" in h for h in hits_b)
    assert any("R5_TOKEN_2" in h for h in hits_c)

    all_out = "\n".join(hits_a + hits_b + hits_c).lower()
    for term in terms:
        assert term.lower() not in all_out

    wm_pngs = sorted((e2e_env.output_root / "01_brandkit_wordmarks").glob("*.png"))
    assert wm_pngs
    assert scan_file_for_r5(wm_pngs[0]) == []


def test_t5_wb_a04_png_corrupt_ztxt_itxt_crc_and_bounded_zlib_bomb_flagged(tmp_path: Path) -> None:
    base_png = _base_rgb_png_bytes()

    # (a) Invalid zTXt deflate stream
    bad_deflate = _make_png_chunk(b"zTXt", b"Comment\x00\x00\xff\xfe\xfd\xfc")
    p_deflate = tmp_path / "bad_ztxt_deflate.png"
    p_deflate.write_bytes(_insert_png_chunk_before_iend(base_png, bad_deflate))

    # (b) Tampered CRC32 on tEXt chunk
    bad_crc = _make_png_chunk(b"tEXt", b"Author\x00Cirrus Cloud Lab", crc_override=0xDEADBEEF)
    p_crc = tmp_path / "bad_crc.png"
    p_crc.write_bytes(_insert_png_chunk_before_iend(base_png, bad_crc))

    # (c) Truncated chunk length past EOF
    p_trunc = tmp_path / "truncated_chunk.png"
    p_trunc.write_bytes(base_png[:-12] + struct.pack(">I", 999999) + b"tEXtABC")

    # (d) 6 MiB zero-filled zTXt bomb (> 4 MiB MAX_PNG_TEXT_DECOMP_BYTES cap)
    bomb_chunk = _make_png_chunk(b"zTXt", b"Bomb\x00\x00" + zlib.compress(b"\x00" * (6 * 1024 * 1024), level=9))
    p_bomb = tmp_path / "ztxt_6mib_bomb.png"
    p_bomb.write_bytes(_insert_png_chunk_before_iend(base_png, bomb_chunk))

    t0 = time.perf_counter()
    for target_p in (p_deflate, p_crc, p_trunc, p_bomb):
        res = scan_file_for_r5(target_p)
        assert any("png_corrupt_chunk" in item for item in res), f"Expected png_corrupt_chunk on {target_p.name}: {res}"
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 500.0


def test_t5_wb_a05_json_unicode_escapes_surrogates_and_nested_json_r5_detected(
    clone_baseline: Callable[[list[str] | None], Path],
    tmp_path: Path,
) -> None:
    terms = build_r5_prohibited_terms()
    t1, t2, t3 = terms[0], terms[1], terms[2]

    esc_t1_low = _unicode_escape_all(t1, upper_hex=False)
    esc_t2_up = _unicode_escape_all(t2, upper_hex=True)
    mixed_t3 = t3[:2] + _unicode_escape_all(t3[2:6], upper_hex=False) + t3[6:]

    raw_json_str = (
        '{"emoji": "\\ud83d\\ude80", "lone": "\\ud800", '
        f'"vendor": "{esc_t1_low}", '
        f'"{esc_t2_up}": "key_leak", '
        f'"nested": "{{\\"domain\\": \\"{mixed_t3}\\"}}"}}'
    )
    sandbox = clone_baseline(["06_final_cut_and_qa"])
    ec_file = sandbox / "escaped_stage.ecproj"
    ec_file.write_text(raw_json_str, encoding="utf-8")

    direct_hits = scan_file_for_r5(ec_file)
    scoped_hits = run_scoped_r5_audit(out_root=sandbox, postiz_client=None, scripts_root=None, e2e_root=None)
    for expected_tok in ("R5_TOKEN_1", "R5_TOKEN_2", "R5_TOKEN_3"):
        assert any(expected_tok in h for h in direct_hits)
        assert any(expected_tok in h for h in scoped_hits)

    combined = "\n".join(direct_hits + scoped_hits)
    combined.encode("utf-8")  # Must never contain lone UTF-16 surrogates
    for term in terms:
        assert term.lower() not in combined.lower()


def test_t5_wb_a06_glb_chunk0_unicode_escape_and_svg_html_numeric_entity_r5_detected(
    tmp_path: Path,
) -> None:
    terms = build_r5_prohibited_terms()
    t1, t2, t3 = terms[0], terms[1], terms[2]

    glb_path = tmp_path / "model_escaped.glb"
    glb_json = f'{{"asset":{{"version":"2.0","generator":"{_unicode_escape_all(t1)}"}}}}'
    glb_path.write_bytes(_build_minimal_glb(glb_json))

    hex_t2 = "".join(f"&#x{ord(c):x};" for c in t2)
    svg_path = tmp_path / "wordmark_entity.svg"
    svg_path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg"><desc>{hex_t2}</desc></svg>', encoding="utf-8")

    dec_t3 = "".join(f"&#{ord(c)};" for c in t3)
    html_path = tmp_path / "scene_entity.html"
    html_path.write_text(f"<html><body><span data-ref='{dec_t3}'>Cirrus</span></body></html>", encoding="utf-8")

    assert any("R5_TOKEN_1" in h for h in scan_file_for_r5(glb_path))
    assert any("R5_TOKEN_2" in h for h in scan_file_for_r5(svg_path))
    assert any("R5_TOKEN_3" in h for h in scan_file_for_r5(html_path))


def test_t5_wb_a07_zip_recursive_depth_1_to_3_detected_and_depth_gt_3_fail_closed(
    tmp_path: Path,
) -> None:
    terms = build_r5_prohibited_terms()
    t1, t2, t3 = terms[0], terms[1], terms[2]

    # (a) depth=1 deflated .zip with R5 .txt
    z_d1 = tmp_path / "depth1.zip"
    with zipfile.ZipFile(z_d1, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("notes.txt", f"Confidential {t1} archive")

    # (b) depth=2 .zip containing post-IDAT zTXt PNG
    png_t2 = _insert_png_chunk_before_iend(
        _base_rgb_png_bytes(),
        _make_png_chunk(b"zTXt", b"Tag\x00\x00" + zlib.compress(t2.encode("utf-8"))),
    )
    inner_b = io.BytesIO()
    with zipfile.ZipFile(inner_b, "w", compression=zipfile.ZIP_DEFLATED) as zf_in:
        zf_in.writestr("plate.png", png_t2)
    z_d2 = tmp_path / "depth2.zip"
    with zipfile.ZipFile(z_d2, "w", compression=zipfile.ZIP_DEFLATED) as zf_out:
        zf_out.writestr("inner.zip", inner_b.getvalue())

    # (c) depth=3 .zip (z1 -> z2 -> z3 -> leak.json with \uXXXX R5)
    b3 = io.BytesIO()
    with zipfile.ZipFile(b3, "w", compression=zipfile.ZIP_DEFLATED) as z3:
        z3.writestr("leak.json", f'{{"host": "{_unicode_escape_all(t3)}"}}')
    b2 = io.BytesIO()
    with zipfile.ZipFile(b2, "w", compression=zipfile.ZIP_DEFLATED) as z2:
        z2.writestr("z3.zip", b3.getvalue())
    z_d3 = tmp_path / "depth3_leak.zip"
    with zipfile.ZipFile(z_d3, "w", compression=zipfile.ZIP_DEFLATED) as z1:
        z1.writestr("z2.zip", b2.getvalue())

    # (d) clean depth=3 .zip -> []
    c3 = io.BytesIO()
    with zipfile.ZipFile(c3, "w", compression=zipfile.ZIP_DEFLATED) as z3c:
        z3c.writestr("ok.txt", "Cirrus Cloud Lab clean asset")
    c2 = io.BytesIO()
    with zipfile.ZipFile(c2, "w", compression=zipfile.ZIP_DEFLATED) as z2c:
        z2c.writestr("c3.zip", c3.getvalue())
    z_d3_clean = tmp_path / "depth3_clean.zip"
    with zipfile.ZipFile(z_d3_clean, "w", compression=zipfile.ZIP_DEFLATED) as z1c:
        z1c.writestr("c2.zip", c2.getvalue())

    # (e) depth=4 clean .zip -> fail-closed zip_max_depth_exceeded
    z_d4 = tmp_path / "depth4_clean.zip"
    with zipfile.ZipFile(z_d4, "w", compression=zipfile.ZIP_DEFLATED) as z0:
        z0.writestr("depth3_clean.zip", z_d3_clean.read_bytes())

    assert any("R5_TOKEN_1" in h for h in scan_file_for_r5(z_d1))
    assert any("R5_TOKEN_2" in h for h in scan_file_for_r5(z_d2))
    assert any("R5_TOKEN_3" in h for h in scan_file_for_r5(z_d3))
    assert scan_file_for_r5(z_d3_clean) == []
    assert any("zip_max_depth_exceeded" in h for h in scan_file_for_r5(z_d4))


def test_t5_wb_a08_zip_corrupt_archive_and_oversized_entry_byte_cap_flagged(tmp_path: Path) -> None:
    corrupt_zip = tmp_path / "corrupt_header.zip"
    corrupt_zip.write_bytes(b"PK\x03\x04corrupt_truncated_archive_payload")

    oversized_zip = tmp_path / "oversized_20mib.zip"
    with zipfile.ZipFile(oversized_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("zero_stream.bin", b"\x00" * (20 * 1024 * 1024))

    t0 = time.perf_counter()
    corrupt_hits = scan_file_for_r5(corrupt_zip)
    oversized_hits = scan_file_for_r5(oversized_zip)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert any("zip_corrupt_or_encrypted" in h for h in corrupt_hits)
    assert any("zip_limit_exceeded" in h for h in oversized_hits)
    assert elapsed_ms < 600.0


def test_t5_wb_a09_dom_text_slot_parser_and_stacked_cards_jsx_classname_support(
    clone_baseline: Callable[[list[str] | None], Path],
) -> None:
    jsx_3slots = (
        '<div className={"scene-01"}>'
        '<div className="headline">Cirrus Cloud Lab</div>'
        '<div className="callout">Structured Gemini Workflows</div>'
        '<div className="badge">Extra Third Slot</div>'
        "</div>"
    )
    jsx_2slots = (
        '<div className={"scene-01"}>'
        '<div className="headline">Cirrus Cloud Lab</div>'
        '<div className="callout">3-Layer Cost Guardrails</div>'
        "</div>"
    )
    jsx_4cards = (
        '<main><div className="card">A</div><div className="card">B</div>'
        '<div className={"card"}>C</div><div className="card">D</div></main>'
    )
    assert count_unmanifested_scene_text_slots(jsx_3slots) == 3
    assert count_unmanifested_scene_text_slots(jsx_2slots) == 2
    assert "stacked_dom_cards:4" in check_scene_source_anti_slop(jsx_4cards)

    sandbox = clone_baseline(["05_scenes"])
    manifest_p = sandbox / "05_scenes" / "scene_render_manifest.json"
    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    tsx_path = sandbox / "05_scenes" / "unmanifested_scene.tsx"
    tsx_path.write_text(jsx_2slots, encoding="utf-8")
    manifest["motion_studio_scenes"][0].pop("text_slots", None)
    manifest["motion_studio_scenes"][0]["source_path"] = "unmanifested_scene.tsx"
    manifest_p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Clean 2-slot .tsx passes
    validate_motion_studio_scenes(sandbox)

    # 3-slot .tsx fails <=2 text slots cap
    tsx_path.write_text(jsx_3slots, encoding="utf-8")
    with pytest.raises(AssertionError, match="exceeds <=2 text slots cap"):
        validate_motion_studio_scenes(sandbox)


def test_t5_wb_a10_forbidden_template_regex_linear_time_base64_and_encoded_paths() -> None:
    b64_payload = "data:image/png;base64," + "/".join(["A" * 64] * 1200) + "=" + ("B" * 20000)
    clean_doc = {
        "inline_data": b64_payload,
        "note": "Verified bespoke scene render with zero .aep or .mogrt templates used.",
    }
    t0 = time.perf_counter()
    clean_issues = find_forbidden_shortcuts_in_manifest(clean_doc, "clean_b64")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert clean_issues == []
    assert elapsed_ms < 50.0

    for bad_tpl in (
        "https://cdn.example.com/Crack%20Teaser.aep",
        "packs/teaser+v2.mogrt",
        "packs/intro@2x.aep",
        "packs/opener\\u002eaep",
    ):
        hits = find_forbidden_shortcuts_in_manifest({"template_ref": bad_tpl}, "adv_manifest")
        assert any("forbidden_template" in h for h in hits), f"Missed {bad_tpl}: {hits}"


def test_t5_wb_a11_scene_anti_slop_catches_file_and_https_uri_template_refs(
    e2e_env: E2EEnvironment,
) -> None:
    s_file = '<script>const tpl = "file:///C:/packs/envato_opener.aep";</script>'
    s_https = '<script>const overlay = "https://cdn.example.com/lower_third.mogrt?v=1";</script>'
    assert any("slop_token" in h for h in check_scene_source_anti_slop(s_file))
    assert any("slop_token" in h for h in check_scene_source_anti_slop(s_https))

    scenes_dir = e2e_env.output_root / "05_scenes"
    checked = 0
    for fp in sorted(scenes_dir.rglob("*")):
        if fp.is_file() and fp.suffix.lower() in {".html", ".htm", ".js", ".mjs", ".tsx", ".ecproj"}:
            checked += 1
            assert check_scene_source_anti_slop(fp.read_text(encoding="utf-8", errors="ignore")) == []
    assert checked >= 2


def test_t5_wb_a12_m1_m2_m3_validators_readonly_execution_and_bytecode_env_hygiene(
    e2e_env: E2EEnvironment,
    clone_baseline: Callable[[list[str] | None], Path],
) -> None:
    py_files = sorted(TEASER_SCRIPTS_ROOT.rglob("*.py"))
    assert len(py_files) >= 19
    for p in py_files:
        src = p.read_text(encoding="utf-8")
        assert "sys.dont_write_bytecode = True" in src, f"Missing sys.dont_write_bytecode in {p}"
        assert 'os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)' in src, (
            f"Missing GOOGLE_APPLICATION_CREDENTIALS scrub in {p}"
        )

    for mod_main in (m1_val.main, m2_val.main, m3_val.main):
        sig = inspect.signature(mod_main)
        assert "write_report" in sig.parameters
        assert sig.parameters["write_report"].default is False

    if not e2e_env.is_self_test and CANONICAL_OUT_ROOT.exists():
        locked_targets = [
            CANONICAL_OUT_ROOT / "02_execution_plan" / "m1_validation_report.json",
            CANONICAL_OUT_ROOT / "04_audio" / "m2_validation_report.json",
            CANONICAL_OUT_ROOT / "06_final_cut_and_qa" / "qa_reports" / "m3_validation_report.json",
            CANONICAL_OUT_ROOT / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4",
        ]
        before = {
            str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in locked_targets
        }
        rc_m1 = m1_val.main([])
        assert rc_m1 == 0
        after = {
            str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in locked_targets
        }
        assert before == after

    # WB-A11: Corrupt JSON manifest inside out_root is explicitly flagged by run_scoped_r5_audit
    sandbox = clone_baseline(["00_envato_session_and_lookbook", "06_final_cut_and_qa"])
    broken_json = sandbox / "00_envato_session_and_lookbook" / "corrupt_manifest.json"
    broken_json.write_text("{corrupt_unterminated_json", encoding="utf-8")
    audit_hits = run_scoped_r5_audit(out_root=sandbox, postiz_client=None, scripts_root=None, e2e_root=None)
    assert any("corrupt_json_manifest:JSONDecodeError" in h for h in audit_hits)


# ===========================================================================
# Partition B White-Box Adversarial Tests (12 Functions: WB-B01 .. WB-B12)
# ===========================================================================
def test_wb_b01_readonly_client_scrubs_secret_and_r5_on_http200_malformed_json_and_bad_utf8(
    tmp_path: Path,
) -> None:
    secret_plain = "postiz_secret_alpha+beta/9988776655_key"
    secret_urlenc = urllib.parse.quote(secret_plain, safe="")
    r5_t1 = build_r5_prohibited_terms()[0]

    class _FaultHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            auth = self.headers.get("Authorization", "")
            if self.path.startswith("/bad-json"):
                body = f'{{"broken": "{auth}", "url": "{secret_urlenc}", "brand": "{r5_t1}"'.encode("utf-8")
            else:
                body = b"\xff\xfe\xfd" + auth.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _FaultHandler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        host, port = httpd.server_address
        ro = PostizReadOnlyClient(
            f"http://{host}:{port}",
            _RedactedSecret(secret_plain),
            temp_download_dir=tmp_path,
        )
        with pytest.raises(json.JSONDecodeError) as exc_json:
            ro.get_json("/bad-json")
        assert exc_json.value.__context__ is None
        dump_json = _collect_exception_graph_dump(exc_json.value)
        assert secret_plain not in dump_json
        assert secret_urlenc not in dump_json
        assert r5_t1.lower() not in dump_json.lower()

        with pytest.raises(ValueError) as exc_utf8:
            ro.get_json("/bad-utf8")
        assert exc_utf8.value.__context__ is None
        dump_utf8 = _collect_exception_graph_dump(exc_utf8.value)
        assert secret_plain not in dump_utf8
        assert secret_urlenc not in dump_utf8
    finally:
        httpd.shutdown()
        httpd.server_close()
        t.join(timeout=5)


def test_wb_b02_readonly_client_scrubs_secret_on_httperror_and_badstatusline_preserving_tier2_code(
    tmp_path: Path,
) -> None:
    secret_plain = "postiz_secret_http_err_44556677_xyz"
    secret_urlenc = urllib.parse.quote(secret_plain + "/key", safe="")

    class _ErrHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            auth = self.headers.get("Authorization", "")
            code = 400 if "code=400" in self.path else 401
            payload = json.dumps({"error": f"denied:{auth}", "enc": secret_urlenc}).encode("utf-8")
            self.send_response(code, f"Unauthorized {auth}")
            self.send_header("X-Echo-Secret", auth)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _ErrHandler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        host, port = httpd.server_address
        ro = PostizReadOnlyClient(
            f"http://{host}:{port}",
            _RedactedSecret(secret_plain + "/key"),
            temp_download_dir=tmp_path,
        )
        for expected_code in (400, 401):
            with pytest.raises((urllib.error.HTTPError, ValueError)) as exc_http:
                ro.get_json(f"/api/test?code={expected_code}&k={secret_urlenc}")
            assert isinstance(exc_http.value, urllib.error.HTTPError)
            assert exc_http.value.code == expected_code
            assert exc_http.value.__context__ is None
            dump_h = _collect_exception_graph_dump(exc_http.value)
            assert secret_plain not in dump_h
            assert secret_urlenc not in dump_h
    finally:
        httpd.shutdown()
        httpd.server_close()
        t.join(timeout=5)

    # Raw TCP BadStatusLine socket probe
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    s_host, s_port = sock.getsockname()

    def _raw_responder() -> None:
        try:
            conn, _ = sock.accept()
            with conn:
                conn.recv(1024)
                conn.sendall(f"GARBAGE_STATUS_AUTH={secret_plain}\r\n\r\n".encode("utf-8"))
        except Exception:
            pass

    st = threading.Thread(target=_raw_responder, daemon=True)
    st.start()
    try:
        ro_bad = PostizReadOnlyClient(f"http://{s_host}:{s_port}", _RedactedSecret(secret_plain))
        with pytest.raises(urllib.error.URLError) as exc_bad:
            ro_bad.get_json("/api/public/v1/is-connected")
        assert exc_bad.value.__context__ is None
        assert secret_plain not in _collect_exception_graph_dump(exc_bad.value)
    finally:
        sock.close()
        st.join(timeout=5)


def test_wb_b03_scheduler_client_scrubs_secret_on_http200_malformed_json_wrong_shape_and_mutating_errors() -> None:
    secret_plain = "sched_secret_token_88776655+abc"
    secret_urlenc = urllib.parse.quote(secret_plain, safe="")
    r5_t2 = build_r5_prohibited_terms()[1]

    class _SchedFaultHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_POST(self) -> None:  # noqa: N802
            clen = int(self.headers.get("Content-Length") or 0)
            if clen > 0:
                self.rfile.read(clen)
            auth = self.headers.get("Authorization", "")
            if self.path == "/api/public/v1/upload":
                raw = f'{{"truncated": "{auth}", "r5": "{r5_t2}"'.encode("utf-8")
                self.send_response(200)
            elif "mode=401" in self.path:
                raw = json.dumps({"message": f"invalid key {auth} / {secret_urlenc}"}).encode("utf-8")
                self.send_response(401)
            else:
                raw = json.dumps({"error": "denied", "token": auth, "brand": r5_t2}).encode("utf-8")
                self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _SchedFaultHandler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        host, port = httpd.server_address
        sched = m4_sched.PostizSchedulerClient(f"http://{host}:{port}", _RedactedSecret(secret_plain))

        with pytest.raises(RuntimeError) as e_up:
            sched.upload_mp4_lossless("probe.mp4", b"\x00\x00\x00\x18ftypmp42")
        assert "<REDACTED_POSTIZ_API_KEY>" in str(e_up.value)
        assert e_up.value.__context__ is None

        dummy_spec = dict(m4_sched.CHANNEL_SPECS[0])
        with pytest.raises(RuntimeError) as e_shape:
            sched.schedule_channel_post(dummy_spec, "m1", "http://127.0.0.1/uploads/a.mp4")
        assert "<REDACTED_POSTIZ_API_KEY>" in str(e_shape.value)
        assert e_shape.value.__context__ is None

        with pytest.raises(RuntimeError) as e_401:
            sched._request_mutating("POST", "/api/public/v1/posts?mode=401", body_bytes=b"{}")
        assert "<REDACTED_POSTIZ_API_KEY>" in str(e_401.value)
        assert e_401.value.__context__ is None

        for raised in (e_up.value, e_shape.value, e_401.value):
            dump = _collect_exception_graph_dump(raised)
            assert secret_plain not in dump
            assert secret_urlenc not in dump
            assert r5_t2.lower() not in dump.lower()
    finally:
        httpd.shutdown()
        httpd.server_close()
        t.join(timeout=5)


def test_wb_b04_validate_m4_suite_g4_write_report_false_is_100pct_non_mutating_dual_mode(
    clone_baseline: Callable[[list[str] | None], Path],
    fault_baseline_root: Path,
    e2e_env: E2EEnvironment,
    tmp_path: Path,
) -> None:
    snap_before = _snapshot_tree_state(e2e_env.output_root)
    res = m4_val.suite_g4_f17_universal_r5_firewall_and_54_keyframe_ocr(
        e2e_env.postiz,
        write_report=False,
        out_root=e2e_env.output_root,
    )
    snap_after = _snapshot_tree_state(e2e_env.output_root)

    assert res["passed"] is True
    assert res["errors"] == []
    assert res["skipped_files"] == 0
    assert res["winrt_ocr_frames_audited"] == 54
    assert res["m3_vertex_ocr_frames_verified"] == 18
    assert snap_before == snap_after

    # Verify write_report=True on an isolated sandbox writes ONLY inside sandbox/07_postiz_schedule/
    sandbox = clone_baseline(None)
    mp4_file = fault_baseline_root / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
    srv = MockPostizServer(mp4_file)
    srv.start()
    try:
        m4_manifest_p = sandbox / "07_postiz_schedule" / "postiz_schedule_manifest.json"
        m4_doc = json.loads(m4_manifest_p.read_text(encoding="utf-8"))
        m4_doc["uploaded_media"]["path"] = (
            f"{srv.base_url}/uploads/2026/11/27/cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
        )
        m4_manifest_p.write_text(json.dumps(m4_doc, indent=2), encoding="utf-8")

        upstream_before = {
            sd: _snapshot_tree_state(sandbox / sd)
            for sd in (
                "00_envato_session_and_lookbook",
                "01_brandkit_wordmarks",
                "02_execution_plan",
                "03_raw_and_generated_assets",
                "04_audio",
                "05_scenes",
                "06_final_cut_and_qa",
            )
        }
        client = srv.make_client(temp_download_dir=tmp_path)
        res_write = m4_val.suite_g4_f17_universal_r5_firewall_and_54_keyframe_ocr(
            client,
            write_report=True,
            out_root=sandbox,
        )
        assert res_write["passed"] is True
        assert (sandbox / "07_postiz_schedule" / "r5_full_pipeline_firewall_report.json").is_file()
        upstream_after = {sd: _snapshot_tree_state(sandbox / sd) for sd in upstream_before}
        assert upstream_before == upstream_after
    finally:
        srv.stop()


def test_wb_b05_validate_m4_cli_no_write_report_and_m1_m3_locks_immutability(
    e2e_env: E2EEnvironment,
) -> None:
    parser = m4_val.build_arg_parser()
    parsed_ro = parser.parse_args(["--no-write-report"])
    assert parsed_ro.no_write_report is True

    if not e2e_env.is_self_test and CANONICAL_OUT_ROOT.exists():
        lock_errors = m4_val.verify_all_33_sha256_locks("tier5_immutability_check")
        assert lock_errors == []

    dummy_key = "dummy_m4_secret_key+slash/9911"
    enc_key = urllib.parse.quote(dummy_key, safe="")
    t1, t2, t3 = build_r5_prohibited_terms()
    raw_msg = f"err key={dummy_key} enc={enc_key} brands={t1},{t2},{t3}"
    scrubbed = m4_val.scrub_secret_and_r5(raw_msg, _RedactedSecret(dummy_key))
    assert dummy_key not in scrubbed
    assert enc_key not in scrubbed
    assert "<REDACTED_POSTIZ_API_KEY>" in scrubbed
    for term in (t1, t2, t3):
        assert term.lower() not in scrubbed.lower()


def test_wb_b06_runner_tier5_and_all_wiring_and_zero_bytecode_or_pytest_cache_hygiene() -> None:
    parser = run_e2e_suite.build_arg_parser()
    args_5 = parser.parse_args(["--tier", "5"])
    args_all = parser.parse_args(["--tier", "all"])
    assert args_5.tier == "5"
    assert args_all.tier == "all"

    assert sys.dont_write_bytecode is True
    assert os.environ.get("PYTHONDONTWRITEBYTECODE") == "1"
    assert "GOOGLE_APPLICATION_CREDENTIALS" not in os.environ

    for root in (E2E_SUITE_ROOT, TEASER_SCRIPTS_ROOT):
        pycaches = [d for d in root.rglob("__pycache__") if d.is_dir()]
        pycs = [f for f in root.rglob("*.pyc") if f.is_file()]
        assert pycaches == [], f"Found __pycache__ under {root}: {pycaches}"
        assert pycs == [], f"Found .pyc files under {root}: {pycs}"

    assert (WORKSPACE_ROOT / ".pytest_cache").exists() is False


def test_wb_b07_postiz_media_pagination_multi_page_discovery_r5_scan_and_runaway_cap(
    clone_baseline: Callable[[list[str] | None], Path],
    fault_baseline_root: Path,
    tmp_path: Path,
) -> None:
    r5_t2 = build_r5_prohibited_terms()[1]
    mp4 = fault_baseline_root / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
    sandbox = clone_baseline(["06_final_cut_and_qa"])
    srv = MockPostizServer(mp4)
    srv.start()
    try:
        srv.store.extra_media_pages[2] = [
            {
                "id": "page-2-tainted-media",
                "name": f"legacy_{r5_t2}.mp4",
                "path": f"{srv.base_url}/uploads/2026/11/20/page2.mp4",
            }
        ]
        client = srv.make_client(temp_download_dir=tmp_path)
        pages = client.iter_all_media_pages()
        assert len(pages) == 2

        violations = run_scoped_r5_audit(
            out_root=sandbox,
            postiz_client=client,
            scripts_root=None,
            e2e_root=None,
        )
        assert any("postiz:media_page_2" in v and "R5_TOKEN_2" in v for v in violations)
        assert r5_t2.lower() not in "\n".join(violations).lower()

        # Runaway page cap guard
        srv.store.override_total_media_pages = 5000
        with pytest.raises(ValueError, match="exceeding safety cap"):
            client.iter_all_media_pages(max_pages=100)

        # Reject boolean and negative page values immediately
        with pytest.raises(ValueError):
            client.get_media(False)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            client.get_media(-1)
    finally:
        srv.stop()


def test_wb_b08_scheduler_reconcile_partial_channel_duplicate_cleanup_and_published_delete_guard(
    fault_baseline_root: Path,
    e2e_env: E2EEnvironment,
    tmp_path: Path,
) -> None:
    mp4 = fault_baseline_root / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
    srv = MockPostizServer(mp4)
    srv.start()
    try:
        media_url = f"{srv.base_url}/uploads/2026/11/27/cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
        uploaded_media = {"id": srv.store.media_id, "path": media_url}
        specs_by_ch = {s["channel"]: s for s in m4_sched.CHANNEL_SPECS}

        valid_x_id = "cmvalidxpost0000000000001"
        stale_x_id = "cmstalexdraft000000000002"
        valid_li_id = "cmvalidlipost000000000003"
        protected_nov30_id = "cmnov30protected000000009"

        srv.store.db_posts = [
            {
                "id": valid_x_id,
                "parentPostId": None,
                "deletedAt": None,
                "content": specs_by_ch["x"]["content"],
                "publishDate": specs_by_ch["x"]["publish_date"],
                "releaseURL": None,
                "releaseId": None,
                "state": "QUEUE",
                "error": None,
                "intervalInDays": None,
                "group": "g-x-valid",
                "creationMethod": "API",
                "settings": json.dumps(specs_by_ch["x"]["settings"]),
                "tags": [],
                "integration": {
                    "id": specs_by_ch["x"]["integration_id"],
                    "providerIdentifier": "x",
                    "name": "Michael Gordon",
                    "picture": None,
                },
            },
            {
                "id": stale_x_id,
                "parentPostId": None,
                "deletedAt": None,
                "content": "Outdated draft copy",
                "publishDate": "2026-11-27T14:00:00.000Z",
                "releaseURL": None,
                "releaseId": None,
                "state": "DRAFT",
                "error": None,
                "intervalInDays": None,
                "group": "g-x-stale",
                "creationMethod": "API",
                "settings": json.dumps(specs_by_ch["x"]["settings"]),
                "tags": [],
                "integration": {
                    "id": specs_by_ch["x"]["integration_id"],
                    "providerIdentifier": "x",
                    "name": "Michael Gordon",
                    "picture": None,
                },
            },
            {
                "id": valid_li_id,
                "parentPostId": None,
                "deletedAt": None,
                "content": specs_by_ch["linkedin"]["content"],
                "publishDate": specs_by_ch["linkedin"]["publish_date"],
                "releaseURL": None,
                "releaseId": None,
                "state": "QUEUE",
                "error": None,
                "intervalInDays": None,
                "group": "g-li-valid",
                "creationMethod": "API",
                "settings": json.dumps(specs_by_ch["linkedin"]["settings"]),
                "tags": [],
                "integration": {
                    "id": specs_by_ch["linkedin"]["integration_id"],
                    "providerIdentifier": "linkedin",
                    "name": "Michael Gordon",
                    "picture": None,
                },
            },
        ]
        srv.store.attachments_by_post_id = {
            valid_x_id: [{"id": srv.store.media_id, "path": media_url}],
            stale_x_id: [],
            valid_li_id: [{"id": srv.store.media_id, "path": media_url}],
        }

        sched = m4_sched.PostizSchedulerClient(srv.base_url, _RedactedSecret(srv.store.api_key))
        sched.ro = srv.make_client(temp_download_dir=tmp_path)

        stats = m4_sched.reconcile_nov27_schedule(
            sched=sched,
            uploaded_media=uploaded_media,
            protected_nov30_ids={protected_nov30_id},
            voice_profile=e2e_env.voice_profile,
        )
        assert stats == {"posts_reused": 2, "posts_created": 1, "stale_posts_deleted": 1}
        assert srv.store.deleted_post_ids == [stale_x_id]
        assert valid_x_id not in srv.store.deleted_post_ids
        assert len(srv.store.created_post_payloads) == 1

        # Hard delete guards: PUBLISHED, Nov 30+ date, protected ID, and trailing newline ID
        with pytest.raises(PermissionError, match="PUBLISHED"):
            sched.delete_nov27_stale_post(
                {"id": "cmpublishedpost000000001", "publishDate": "2026-11-27T13:30:00.000Z", "state": "PUBLISHED"},
                {protected_nov30_id},
            )
        with pytest.raises(PermissionError, match="2026-11-27"):
            sched.delete_nov27_stale_post(
                {"id": "cmnov30datepost000000001", "publishDate": "2026-11-30T13:30:00.000Z", "state": "DRAFT"},
                {protected_nov30_id},
            )
        with pytest.raises(PermissionError, match="protected"):
            sched.delete_nov27_stale_post(
                {"id": protected_nov30_id, "publishDate": "2026-11-27T13:30:00.000Z", "state": "DRAFT"},
                {protected_nov30_id},
            )
        with pytest.raises(ValueError, match="invalid post ID"):
            sched.delete_nov27_stale_post(
                {"id": "cmvalid12345678\n", "publishDate": "2026-11-27T13:30:00.000Z", "state": "DRAFT"},
                {protected_nov30_id},
            )
    finally:
        srv.stop()


def test_wb_b09_postiz_utc_timestamp_offset_drift_duplicate_instant_and_stray_draft_rejected(
    clone_baseline: Callable[[list[str] | None], Path],
    fault_baseline_root: Path,
    e2e_env: E2EEnvironment,
    tmp_path: Path,
) -> None:
    root = clone_baseline(["07_postiz_schedule"])
    mp4 = fault_baseline_root / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
    srv = MockPostizServer(mp4)
    srv.start()
    try:
        mp = root / "07_postiz_schedule" / "postiz_schedule_manifest.json"
        base_manifest = json.loads(mp.read_text(encoding="utf-8"))
        base_manifest["uploaded_media"]["path"] = (
            f"{srv.base_url}/uploads/2026/11/27/cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
        )
        mp.write_text(json.dumps(base_manifest, indent=2), encoding="utf-8")
        client = srv.make_client(temp_download_dir=tmp_path)

        # Baseline passes
        validate_postiz_schedule_end_to_end(root, client, e2e_env.voice_profile)

        # (1) Stray 4th DRAFT post on 2026-11-27 rejected
        draft_post = dict(srv.store.db_posts[0], id="cmstraydraft2026112700099", state="DRAFT")
        srv.store.db_posts.insert(3, draft_post)
        with pytest.raises(AssertionError, match="DRAFT"):
            validate_postiz_schedule_end_to_end(root, client, e2e_env.voice_profile)
        srv.store.db_posts.pop(3)

        # (2) 4-hour timezone offset drift (+04:00 vs .000Z sharing identical [:16] prefix) rejected
        m_drift = json.loads(json.dumps(base_manifest))
        m_drift["posts"][0]["publish_date"] = "2026-11-27T13:00:00+04:00"
        mp.write_text(json.dumps(m_drift, indent=2), encoding="utf-8")
        with pytest.raises(AssertionError, match="UTC drift"):
            validate_postiz_schedule_end_to_end(root, client, e2e_env.voice_profile)

        # (3) Identical UTC instant formatted as +00:00 vs .000Z across two channels rejected
        m_dup_utc = json.loads(json.dumps(base_manifest))
        m_dup_utc["posts"][0]["publish_date"] = "2026-11-27T16:00:00+00:00"
        mp.write_text(json.dumps(m_dup_utc, indent=2), encoding="utf-8")
        with pytest.raises(AssertionError, match="distinct platform-tailored timestamps"):
            validate_postiz_schedule_end_to_end(root, client, e2e_env.voice_profile)

        # (4) Late-night local offset rolling into Saturday 2026-11-28 UTC rejected
        m_sat = json.loads(json.dumps(base_manifest))
        m_sat["posts"][2]["publish_date"] = "2026-11-27T23:30:00-04:00"
        mp.write_text(json.dumps(m_sat, indent=2), encoding="utf-8")
        with pytest.raises(AssertionError, match="2026-11-27"):
            validate_postiz_schedule_end_to_end(root, client, e2e_env.voice_profile)
    finally:
        srv.stop()


def test_wb_b10_cuid_trailing_newline_and_sql_single_quote_iso_separator_blocked(
    fault_baseline_root: Path,
    tmp_path: Path,
) -> None:
    assert CUID_SAFE_RE.match("cmwrf5q8m0001mn960xel4ueo\n") is None

    mp4 = fault_baseline_root / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
    srv = MockPostizServer(mp4)
    srv.start()
    try:
        client_with_hooks = srv.make_client(temp_download_dir=tmp_path)
        client_no_hooks = PostizReadOnlyClient(srv.base_url, _RedactedSecret(srv.store.api_key))

        for target_client in (client_with_hooks, client_no_hooks):
            with pytest.raises(ValueError, match="Unsafe post ID"):
                target_client.get_post_attachments(["cmwrf5q8m0001mn960xel4ueo\n"])
            with pytest.raises(ValueError, match="Invalid ISO-8601"):
                target_client.get_campaign_queue_counts(
                    "2026-11-30'00:00:00Z",
                    "2026-12-31T23:59:59.999Z",
                )
            with pytest.raises(ValueError, match="Invalid ISO-8601"):
                target_client.get_campaign_queue_counts(
                    "2026-11-30T00:00:00.000Z\n",
                    "2026-12-31T23:59:59.999Z",
                )
    finally:
        srv.stop()


def test_wb_b11_uppercase_https_url_guardrail_jsx_classname_slots_and_template_fastpath(
    e2e_env: E2EEnvironment,
) -> None:
    bad_upper = validate_copy_guardrails(
        "Inspect HTTPS://evil-untrusted-phishing.example/leak today.",
        e2e_env.voice_profile,
    )
    assert bad_upper == ["H-VC-7_disallowed_url:evil-untrusted-phishing.example/leak"]

    good_upper = validate_copy_guardrails(
        "Inspect HTTPS://competitorlens.ai.studio/?utm_source=x today.",
        e2e_env.voice_profile,
    )
    assert good_upper == []

    jsx_markup = (
        '<section className="scene">'
        '<div className="headline">A</div>'
        '<div className="callout">B</div>'
        '<div className="badge">C</div>'
        "</section>"
    )
    assert count_unmanifested_scene_text_slots(jsx_markup) == 3

    t0 = time.perf_counter()
    shortcuts = find_forbidden_shortcuts_in_manifest({"blob": "A" * 250_000, "bad": "pack/intro.MOGRT"})
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.05
    assert any("forbidden_template" in s for s in shortcuts)


def test_wb_b12_post_idat_compressed_png_ztxt_itxt_and_zip_container_r5_detection(
    tmp_path: Path,
) -> None:
    terms = build_r5_prohibited_terms()
    t1, t2, t3 = terms[0], terms[1], terms[2]
    base_png = _base_rgb_png_bytes()

    png_z = tmp_path / "after_idat_ztxt.png"
    png_z.write_bytes(
        _insert_png_chunk_before_iend(
            base_png,
            _make_png_chunk(b"zTXt", b"Vendor\x00\x00" + zlib.compress(t1.encode("utf-8"))),
        )
    )

    png_i = tmp_path / "after_idat_itxt.png"
    png_i.write_bytes(
        _insert_png_chunk_before_iend(
            base_png,
            _make_png_chunk(b"iTXt", b"Vendor\x00\x01\x00\x00\x00" + zlib.compress(t2.encode("utf-8"))),
        )
    )

    pt_archive = tmp_path / "model_weights.pt"
    with zipfile.ZipFile(pt_archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("archive/metadata.json", json.dumps({"origin": f"https://{t3}"}))

    h_z = scan_file_for_r5(png_z)
    h_i = scan_file_for_r5(png_i)
    h_pt = scan_file_for_r5(pt_archive)

    assert any("R5_TOKEN_1" in h for h in h_z)
    assert any("R5_TOKEN_2" in h for h in h_i)
    assert any("R5_TOKEN_3" in h for h in h_pt)

    combined = "\n".join(h_z + h_i + h_pt).lower()
    for term in terms:
        assert term.lower() not in combined
