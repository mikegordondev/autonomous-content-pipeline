"""Opaque-box validators, R5 codepoint firewall scanner, media probes, and read-only Postiz client.

Zero-Literal R5 Hygiene:
This module contains 0 literal occurrences of the 3 R5 prohibited strings from ORIGINAL_REQUEST.md § R5.
All prohibited terms are constructed exclusively at runtime from integer ASCII codepoints.
"""

from __future__ import annotations

import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

from dataclasses import dataclass
from datetime import datetime, timezone
import email.message
from functools import lru_cache
import hashlib
import html
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import posixpath
import re
import shutil
import struct
import subprocess
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
import zlib

import cv2
import numpy as np
from PIL import Image

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
CANONICAL_OUT_ROOT = (
    WORKSPACE_ROOT
    / "data"
    / "campaigns"
    / "google_dev_debut_2026"
    / "outputs"
    / "prelaunch_teaser_2026_11_27"
)
VOICE_PROFILE_PATH = WORKSPACE_ROOT / "docs" / "cirrus_cloud_lab_context" / "voice_profile.json"
TEASER_SCRIPTS_ROOT = WORKSPACE_ROOT / "scripts" / "teaser_prelaunch"
E2E_SUITE_ROOT = Path(__file__).resolve().parent

FFMPEG_BIN = shutil.which("ffmpeg") or os.path.expandvars(r"%USERPROFILE%\.local\bin\ffmpeg.EXE")
FFPROBE_BIN = shutil.which("ffprobe") or os.path.expandvars(r"%USERPROFILE%\.local\bin\ffprobe.EXE")

# ---------------------------------------------------------------------------
# R5 Zero-Tolerance Brand Identity Firewall (Runtime Codepoint Construction)
# ---------------------------------------------------------------------------
# Verified against ORIGINAL_REQUEST.md § R5 line 33 (0 literal R5 strings in source):
R5_PROHIBITED_CODEPOINTS: tuple[tuple[int, ...], ...] = (
    (83, 101, 110, 109, 105, 122, 117),
    (83, 97, 110, 109, 105, 122, 117),
    (115, 101, 110, 109, 105, 122, 117, 46, 99, 111, 109),
)


_SURROGATE_PAIR_RE = re.compile(
    r"\\u([dD][89aAbB][0-9a-fA-F]{2})\\u([dD][c-fC-F][0-9a-fA-F]{2})"
)
_UNICODE_ESC_RE = re.compile(r"\\u([0-9a-fA-F]{4})")

MAX_PNG_TEXT_DECOMP_BYTES = 4 * 1024 * 1024
MAX_ZIP_RECURSION_DEPTH = 3
MAX_ZIP_ENTRIES = 512
MAX_ZIP_ENTRY_BYTES = 16 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 64 * 1024 * 1024


def _decode_surrogate_pair(match: re.Match[str]) -> str:
    hi = int(match.group(1), 16)
    lo = int(match.group(2), 16)
    cp = 0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00)
    return chr(cp)


def _decode_bmp_escape(match: re.Match[str]) -> str:
    val = int(match.group(1), 16)
    if 0xD800 <= val <= 0xDFFF:
        return match.group(0)
    return chr(val)


def _unescape_text_for_r5(text: str) -> str:
    """Decode UTF-16 surrogate-pair/BMP \\uXXXX escapes and HTML/XML character entities safely."""
    if not text or ("\\" not in text and "&" not in text):
        return text
    cur = text
    for _ in range(2):
        prev = cur
        if "\\u" in cur or "\\U" in cur:
            cur = _SURROGATE_PAIR_RE.sub(_decode_surrogate_pair, cur)
            cur = _UNICODE_ESC_RE.sub(_decode_bmp_escape, cur)
        if "&" in cur:
            cur = html.unescape(cur)
        if cur == prev:
            break
    return cur


def _unquote_iterative(text: str, max_passes: int = 3) -> str:
    """Unquote percent-encoded sequences iteratively up to max_passes."""
    if not text or "%" not in text:
        return text
    cur = text
    for _ in range(max_passes):
        nxt = urllib.parse.unquote(cur)
        if nxt == cur:
            break
        cur = nxt
    return cur


@lru_cache(maxsize=1)
def build_r5_prohibited_terms() -> tuple[str, ...]:
    """Construct the 3 R5 prohibited strings strictly at runtime from ASCII codepoints."""
    return tuple("".join(map(chr, cps)) for cps in R5_PROHIBITED_CODEPOINTS)


def scan_text_for_r5(text: str) -> list[str]:
    """Scan text (plus decoded \\uXXXX and HTML entities) case-insensitively and return redacted labels."""
    if not text:
        return []
    candidates = [text]
    if "\\" in text or "&" in text:
        unesc = _unescape_text_for_r5(text)
        if unesc != text:
            candidates.append(unesc)
    combined_low = "\n".join(candidates).lower()
    hits: list[str] = []
    for idx, term in enumerate(build_r5_prohibited_terms(), start=1):
        if term.lower() in combined_low:
            hits.append(f"R5_TOKEN_{idx}(len={len(term)})")
    return hits


def redact_r5_text(s: str) -> str:
    """Replace any case-insensitive occurrence of prohibited R5 terms with <REDACTED_R5_TOKEN_{idx}>."""
    if not s:
        return s
    out = str(s)
    indexed_terms = sorted(
        enumerate(build_r5_prohibited_terms(), start=1),
        key=lambda pair: -len(pair[1]),
    )
    for idx, term in indexed_terms:
        out = re.sub(re.escape(term), f"<REDACTED_R5_TOKEN_{idx}>", out, flags=re.IGNORECASE)
    return out


IGNORED_WALK_DIRS: set[str] = {"node_modules", ".git", "__pycache__", ".pytest_cache", "dist", "build"}


def has_ignored_walk_part(path: Path, root: Path | None = None) -> bool:
    """Return True if path relative to root traverses an ignored vendor/build/cache directory."""
    parts = path.parts
    if root is not None:
        try:
            parts = path.relative_to(root).parts
        except ValueError:
            parts = path.parts
    return any(part in IGNORED_WALK_DIRS for part in parts)


TEXT_SCAN_SUFFIXES = {
    ".json",
    ".md",
    ".txt",
    ".html",
    ".htm",
    ".css",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".py",
    ".svg",
    ".ecproj",
    ".xml",
    ".yaml",
    ".yml",
    ".ini",
    ".cfg",
    ".toml",
    ".csv",
    ".ps1",
    ".sh",
}
RASTER_META_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
BINARY_MEDIA_SUFFIXES = {".mp4", ".mov", ".wav", ".mp3", ".m4a", ".ogg", ".flac", ".glb", ".gltf"}
ZIP_CONTAINER_SUFFIXES = {".zip", ".jar", ".whl", ".npz", ".docx", ".xlsx", ".pptx", ".odt"}
PRINTABLE_ASCII_RE = re.compile(rb"[ -~]{6,}")


def _scan_raw_bytes_for_r5(raw: bytes, include_utf8_text: bool) -> list[str]:
    """Scan raw file bytes across UTF-16 BOM, UTF-8/ASCII runs, and null-stripped UTF-16LE/BE text."""
    collected: list[str] = []
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        collected.extend(scan_text_for_r5(raw.decode("utf-16", errors="ignore")))
    if include_utf8_text:
        collected.extend(scan_text_for_r5(raw.decode("utf-8", errors="ignore")))
    else:
        ascii_blob = "\n".join(m.decode("latin-1", errors="ignore") for m in PRINTABLE_ASCII_RE.findall(raw))
        collected.extend(scan_text_for_r5(ascii_blob))
    null_stripped = raw.replace(b"\x00", b"").decode("latin-1", errors="ignore")
    collected.extend(scan_text_for_r5(null_stripped))
    return list(dict.fromkeys(collected))


def _decompress_png_text_bounded(comp_bytes: bytes, label: str, findings: list[str]) -> bytes | None:
    """Decompress a PNG zTXt/iTXt deflate stream with a strict 4 MiB output ceiling."""
    try:
        dobj = zlib.decompressobj()
        out = dobj.decompress(comp_bytes, MAX_PNG_TEXT_DECOMP_BYTES)
        if dobj.unconsumed_tail:
            findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:max_length_exceeded"))
            return out
        rem_cap = max(1, MAX_PNG_TEXT_DECOMP_BYTES - len(out) + 1)
        tail = dobj.flush(rem_cap)
        if len(out) + len(tail) > MAX_PNG_TEXT_DECOMP_BYTES:
            findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:max_length_exceeded"))
            return out
        return out + tail
    except zlib.error:
        findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:zlib_error"))
        return None


def _scan_png_chunks_for_r5(raw: bytes, label: str) -> list[str]:
    """Spec-compliant PNG chunk walker inspecting all tEXt/zTXt/iTXt chunks (pre- & post-IDAT) with CRC & bomb guards."""
    findings: list[str] = []
    if len(raw) < 8 or raw[:8] != b"\x89PNG\r\n\x1a\n":
        return findings

    pos = 8
    saw_iend = False
    while pos < len(raw):
        if pos + 12 > len(raw):
            findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:truncated_header"))
            break
        c_len = struct.unpack(">I", raw[pos : pos + 4])[0]
        c_type = raw[pos + 4 : pos + 8]
        if pos + 12 + c_len > len(raw):
            findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:truncated_data"))
            break
        c_data = raw[pos + 8 : pos + 8 + c_len]
        expected_crc = struct.unpack(">I", raw[pos + 8 + c_len : pos + 12 + c_len])[0]
        actual_crc = zlib.crc32(raw[pos + 4 : pos + 8 + c_len]) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            c_name = c_type.decode("ascii", errors="replace")
            findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:bad_crc:{c_name}"))

        if c_type == b"tEXt":
            txt_blob = c_data.decode("utf-8", errors="ignore") + "\n" + c_data.decode("latin-1", errors="ignore")
            for h in scan_text_for_r5(txt_blob):
                findings.append(redact_r5_text(f"{label}:png_text:{h}"))
        elif c_type == b"zTXt":
            sep = c_data.find(b"\x00")
            if sep < 0 or sep + 2 > len(c_data) or c_data[sep + 1] != 0:
                findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:malformed_ztxt"))
            else:
                kw = c_data[:sep].decode("latin-1", errors="ignore")
                for h in scan_text_for_r5(kw):
                    findings.append(redact_r5_text(f"{label}:png_ztxt_kw:{h}"))
                decomp = _decompress_png_text_bounded(c_data[sep + 2 :], label, findings)
                if decomp is not None:
                    z_txt = decomp.decode("utf-8", errors="ignore") + "\n" + decomp.decode("latin-1", errors="ignore")
                    for h in scan_text_for_r5(z_txt):
                        findings.append(redact_r5_text(f"{label}:png_ztxt:{h}"))
        elif c_type == b"iTXt":
            nul1 = c_data.find(b"\x00")
            if nul1 < 0 or nul1 + 3 > len(c_data):
                findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:malformed_itxt"))
            else:
                kw = c_data[:nul1].decode("utf-8", errors="ignore")
                for h in scan_text_for_r5(kw):
                    findings.append(redact_r5_text(f"{label}:png_itxt_kw:{h}"))
                comp_flag = c_data[nul1 + 1]
                comp_method = c_data[nul1 + 2]
                nul2 = c_data.find(b"\x00", nul1 + 3)
                nul3 = c_data.find(b"\x00", nul2 + 1) if nul2 >= 0 else -1
                if comp_flag not in (0, 1) or (comp_flag == 1 and comp_method != 0) or nul2 < 0 or nul3 < 0:
                    findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:malformed_itxt"))
                else:
                    hdr_meta = c_data[nul1 + 3 : nul3].decode("utf-8", errors="ignore")
                    for h in scan_text_for_r5(hdr_meta):
                        findings.append(redact_r5_text(f"{label}:png_itxt_hdr:{h}"))
                    payload = c_data[nul3 + 1 :]
                    if comp_flag == 1:
                        decomp = _decompress_png_text_bounded(payload, label, findings)
                        if decomp is not None:
                            i_txt = (
                                decomp.decode("utf-8", errors="ignore")
                                + "\n"
                                + decomp.decode("latin-1", errors="ignore")
                            )
                            for h in scan_text_for_r5(i_txt):
                                findings.append(redact_r5_text(f"{label}:png_itxt:{h}"))
                    else:
                        i_txt = payload.decode("utf-8", errors="ignore") + "\n" + payload.decode("latin-1", errors="ignore")
                        for h in scan_text_for_r5(i_txt):
                            findings.append(redact_r5_text(f"{label}:png_itxt:{h}"))
        elif c_type == b"IEND":
            saw_iend = True
            pos += 12 + c_len
            if pos < len(raw):
                for h in _scan_raw_bytes_for_r5(raw[pos:], include_utf8_text=True):
                    findings.append(redact_r5_text(f"{label}:png_trailing:{h}"))
            break

        pos += 12 + c_len

    if not saw_iend and not any("png_corrupt_chunk" in f for f in findings):
        findings.append(redact_r5_text(f"{label}:png_corrupt_chunk:missing_iend"))

    return list(dict.fromkeys(findings))


def _scan_json_value_for_r5(node: Any, nest_level: int = 0) -> list[str]:
    """Recursively scan parsed JSON keys/values and up to 2 levels of stringified nested JSON for R5."""
    hits: list[str] = []
    if isinstance(node, str):
        hits.extend(scan_text_for_r5(node))
        if nest_level < 2:
            s_trim = node.strip()
            if (s_trim.startswith("{") and s_trim.endswith("}")) or (
                s_trim.startswith("[") and s_trim.endswith("]")
            ):
                try:
                    inner = json.loads(s_trim)
                    hits.extend(_scan_json_value_for_r5(inner, nest_level + 1))
                except Exception:
                    pass
    elif isinstance(node, dict):
        for k, v in node.items():
            if isinstance(k, str):
                hits.extend(scan_text_for_r5(k))
            hits.extend(_scan_json_value_for_r5(v, nest_level))
    elif isinstance(node, list):
        for item in node:
            hits.extend(_scan_json_value_for_r5(item, nest_level))
    return list(dict.fromkeys(hits))


def _scan_glb_bytes_for_r5(raw: bytes, label: str) -> list[str]:
    """Inspect glTF 2.0 binary (.glb) Chunk-0 JSON payload (including \\uXXXX escapes) for R5 tokens."""
    findings: list[str] = []
    if len(raw) >= 20:
        magic, _, _ = struct.unpack("<III", raw[:12])
        c0_len, c0_type = struct.unpack("<II", raw[12:20])
        if magic == 0x46546C67 and c0_type == 0x4E4F534A and 20 + c0_len <= len(raw):
            c0_text = raw[20 : 20 + c0_len].decode("utf-8", errors="ignore")
            for h in scan_text_for_r5(c0_text):
                findings.append(redact_r5_text(f"{label}:glb_chunk0:{h}"))
            try:
                parsed_c0 = json.loads(c0_text)
                for h in _scan_json_value_for_r5(parsed_c0):
                    findings.append(redact_r5_text(f"{label}:glb_chunk0_json:{h}"))
            except Exception:
                pass
    return list(dict.fromkeys(findings))


def _has_pk_zip_magic(raw: bytes) -> bool:
    return len(raw) >= 4 and raw[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


def _scan_buffer_for_r5(
    raw: bytes,
    label: str,
    suffix: str,
    depth: int = 0,
    budget: dict[str, int] | None = None,
) -> list[str]:
    """Scan an in-memory byte buffer across PNG chunks, GLB Chunk-0, recursive ZIP, JSON, and raw encodings."""
    findings: list[str] = []
    low_suffix = suffix.lower()

    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        try:
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                info_dump = json.dumps({str(k): str(v) for k, v in (im.info or {}).items()}, ensure_ascii=False)
            for h in scan_text_for_r5(info_dump):
                findings.append(redact_r5_text(f"{label}:image_info:{h}"))
        except Exception:
            pass
        findings.extend(_scan_png_chunks_for_r5(raw, label))
        for h in _scan_raw_bytes_for_r5(raw, include_utf8_text=False):
            findings.append(redact_r5_text(f"{label}:binary_ascii:{h}"))
        return list(dict.fromkeys(findings))

    if _has_pk_zip_magic(raw) or low_suffix in ZIP_CONTAINER_SUFFIXES or zipfile.is_zipfile(io.BytesIO(raw)):
        active_budget = budget if budget is not None else {"entries": 0, "bytes": 0}
        findings.extend(_scan_zip_bytes_for_r5(raw, label, depth=depth + 1, budget=active_budget))
        return list(dict.fromkeys(findings))

    if low_suffix == ".glb" or (len(raw) >= 12 and raw[:4] == b"glTF"):
        findings.extend(_scan_glb_bytes_for_r5(raw, label))
        for h in _scan_raw_bytes_for_r5(raw, include_utf8_text=False):
            findings.append(redact_r5_text(f"{label}:binary_ascii:{h}"))
        return list(dict.fromkeys(findings))

    if low_suffix in TEXT_SCAN_SUFFIXES or label.lower().endswith(".ecproj.json"):
        for h in _scan_raw_bytes_for_r5(raw, include_utf8_text=True):
            findings.append(redact_r5_text(f"{label}:text:{h}"))
        if low_suffix in {".json", ".ecproj", ".gltf"} or label.lower().endswith(".ecproj.json"):
            try:
                parsed_json = json.loads(raw.decode("utf-8-sig"))
                for h in _scan_json_value_for_r5(parsed_json):
                    findings.append(redact_r5_text(f"{label}:json:{h}"))
            except Exception:
                pass
        return list(dict.fromkeys(findings))

    if low_suffix in RASTER_META_SUFFIXES:
        try:
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                info_dump = json.dumps({str(k): str(v) for k, v in (im.info or {}).items()}, ensure_ascii=False)
            for h in scan_text_for_r5(info_dump):
                findings.append(redact_r5_text(f"{label}:image_info:{h}"))
        except Exception:
            pass
        for h in _scan_raw_bytes_for_r5(raw, include_utf8_text=False):
            findings.append(redact_r5_text(f"{label}:binary_ascii:{h}"))
        return list(dict.fromkeys(findings))

    for h in _scan_raw_bytes_for_r5(raw, include_utf8_text=False):
        findings.append(redact_r5_text(f"{label}:raw_ascii:{h}"))
    return list(dict.fromkeys(findings))


def _scan_zip_bytes_for_r5(
    raw: bytes,
    label: str,
    depth: int,
    budget: dict[str, int],
) -> list[str]:
    """Bounded recursive (depth <= 3) ZIP container R5 scanner failing closed on depth/size/corruption."""
    if depth > MAX_ZIP_RECURSION_DEPTH:
        return [redact_r5_text(f"{label}:zip_max_depth_exceeded:depth={depth}")]

    findings: list[str] = []
    try:
        with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
            infos = zf.infolist()
            for info in infos:
                for h in scan_text_for_r5(info.filename):
                    findings.append(redact_r5_text(f"{label}!{info.filename}:zip_member_name:{h}"))
                if info.is_dir():
                    continue
                if info.flag_bits & 0x1:
                    findings.append(redact_r5_text(f"{label}!{info.filename}:zip_corrupt_or_encrypted:encrypted"))
                    continue
                budget["entries"] += 1
                if budget["entries"] > MAX_ZIP_ENTRIES:
                    findings.append(redact_r5_text(f"{label}:zip_limit_exceeded:max_entries={MAX_ZIP_ENTRIES}"))
                    return list(dict.fromkeys(findings))
                with zf.open(info, "r") as zfp:
                    member_bytes = zfp.read(MAX_ZIP_ENTRY_BYTES + 1)
                if len(member_bytes) > MAX_ZIP_ENTRY_BYTES:
                    findings.append(
                        redact_r5_text(f"{label}!{info.filename}:zip_limit_exceeded:entry_bytes>{MAX_ZIP_ENTRY_BYTES}")
                    )
                    return list(dict.fromkeys(findings))
                budget["bytes"] += len(member_bytes)
                if budget["bytes"] > MAX_ZIP_TOTAL_BYTES:
                    findings.append(
                        redact_r5_text(f"{label}!{info.filename}:zip_limit_exceeded:total_bytes>{MAX_ZIP_TOTAL_BYTES}")
                    )
                    return list(dict.fromkeys(findings))

                member_label = f"{label}!{info.filename}"
                member_suffix = Path(info.filename).suffix.lower()
                findings.extend(
                    _scan_buffer_for_r5(
                        member_bytes,
                        member_label,
                        suffix=member_suffix,
                        depth=depth,
                        budget=budget,
                    )
                )
    except (zipfile.BadZipFile, zlib.error, RuntimeError, EOFError, OSError) as exc:
        findings.append(redact_r5_text(f"{label}:zip_corrupt_or_encrypted:{type(exc).__name__}"))

    return list(dict.fromkeys(findings))


def scan_file_for_r5(path: Path) -> list[str]:
    """Inspect filename, UTF-8/UTF-16/escaped text, PNG chunks, ZIP archives, GLB Chunk-0, or media tags for R5."""
    findings: list[str] = []
    name_hits = scan_text_for_r5(path.name)
    for h in name_hits:
        findings.append(redact_r5_text(f"{path.name}:filename:{h}"))

    if not path.exists() or not path.is_file():
        return findings

    suffix = path.suffix.lower()
    raw = path.read_bytes()

    if suffix in BINARY_MEDIA_SUFFIXES and suffix not in {".glb", ".gltf"}:
        if not (_has_pk_zip_magic(raw) or raw[:8] == b"\x89PNG\r\n\x1a\n"):
            try:
                probe = probe_media_json(path)
                tags_dump = json.dumps(
                    {
                        "format_tags": probe.get("format", {}).get("tags", {}),
                        "stream_tags": [s.get("tags", {}) for s in probe.get("streams", [])],
                    },
                    ensure_ascii=False,
                )
                for h in scan_text_for_r5(tags_dump):
                    findings.append(redact_r5_text(f"{path}:ffprobe_tags:{h}"))
            except Exception:
                pass
            for h in _scan_raw_bytes_for_r5(raw, include_utf8_text=False):
                findings.append(redact_r5_text(f"{path}:binary_ascii:{h}"))
            return list(dict.fromkeys(findings))

    findings.extend(_scan_buffer_for_r5(raw, str(path), suffix=suffix, depth=0, budget={"entries": 0, "bytes": 0}))
    return list(dict.fromkeys(findings))


def _collect_manifest_referenced_paths(
    out_root: Path,
    workspace_root: Path = WORKSPACE_ROOT,
    corrupt_manifests_out: list[str] | None = None,
) -> set[Path]:
    """Collect external/internal file paths referenced inside JSON manifests under out_root."""
    referenced: set[Path] = set()
    if not out_root.exists():
        return referenced

    path_like_ext = (
        TEXT_SCAN_SUFFIXES
        | RASTER_META_SUFFIXES
        | BINARY_MEDIA_SUFFIXES
        | ZIP_CONTAINER_SUFFIXES
        | {".aep", ".mogrt"}
    )

    def _try_add_candidate(raw_str: str, manifest_file: Path, key_hint: str = "") -> None:
        if "\n" in raw_str or "\r" in raw_str or len(raw_str) >= 512:
            return
        if raw_str.lower().startswith(("http://", "https://")):
            return
        try:
            ext = Path(raw_str).suffix.lower()
            is_path_key = key_hint.endswith("_path") or key_hint in {
                "path",
                "file",
                "local_path",
                "preview_path",
                "master_wav_path",
                "wordmark_asset_used",
            }
            if not (is_path_key or ext in path_like_ext):
                return
            resolved = resolve_manifest_path(raw_str, manifest_file, out_root, workspace_root)
            if resolved.exists() and resolved.is_file():
                referenced.add(resolved)
                receipt = resolved.parent / "license_receipt.json"
                if receipt.exists() and receipt.is_file():
                    referenced.add(receipt)
        except (OSError, ValueError):
            return

    def _walk_json(obj: Any, manifest_file: Path) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, str):
                    _try_add_candidate(v, manifest_file, key_hint=str(k))
                else:
                    _walk_json(v, manifest_file)
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, str):
                    _try_add_candidate(item, manifest_file)
                else:
                    _walk_json(item, manifest_file)

    for jf in sorted(out_root.rglob("*.json")):
        if has_ignored_walk_part(jf, out_root):
            continue
        try:
            data = json.loads(jf.read_text(encoding="utf-8-sig"))
            _walk_json(data, jf)
        except Exception as exc:
            if corrupt_manifests_out is not None:
                corrupt_manifests_out.append(redact_r5_text(f"{jf}:corrupt_json_manifest:{type(exc).__name__}"))
            continue
    return referenced


def run_scoped_r5_audit(
    out_root: Path,
    postiz_client: PostizReadOnlyClient | None = None,
    scripts_root: Path | None = TEASER_SCRIPTS_ROOT,
    e2e_root: Path | None = E2E_SUITE_ROOT,
    workspace_root: Path = WORKSPACE_ROOT,
) -> list[str]:
    """Execute full scoped R5 Brand Identity Firewall scan without blind-globbing legacy files."""
    violations: list[str] = []
    scanned_files: set[Path] = set()

    def _scan_tree(root: Path, skip_ignored: bool = True) -> None:
        if not root or not root.exists():
            return
        for p in sorted(root.rglob("*")):
            if skip_ignored and has_ignored_walk_part(p, root):
                continue
            for h in scan_text_for_r5(p.name):
                violations.append(redact_r5_text(f"{p}:path_component:{h}"))
            if p.is_file():
                rp = p.resolve()
                if rp not in scanned_files:
                    scanned_files.add(rp)
                    violations.extend(scan_file_for_r5(rp))

    _scan_tree(out_root)
    if scripts_root is not None and scripts_root.exists():
        _scan_tree(scripts_root)
    if e2e_root is not None and e2e_root.exists():
        _scan_tree(e2e_root)

    corrupt_manifests: list[str] = []
    ext_refs = _collect_manifest_referenced_paths(
        out_root,
        workspace_root,
        corrupt_manifests_out=corrupt_manifests,
    )
    violations.extend(corrupt_manifests)

    for ext_file in sorted(ext_refs):
        rp = ext_file.resolve()
        if rp not in scanned_files:
            scanned_files.add(rp)
            violations.extend(scan_file_for_r5(rp))

    if postiz_client is not None:
        integrations = postiz_client.get_integrations()
        for h in scan_text_for_r5(json.dumps(integrations, ensure_ascii=False)):
            violations.append(redact_r5_text(f"postiz:integrations:{h}"))
        posts_nov27 = postiz_client.get_posts("2026-11-27T00:00:00.000Z", "2026-11-27T23:59:59.999Z")
        for h in scan_text_for_r5(json.dumps(posts_nov27, ensure_ascii=False)):
            violations.append(redact_r5_text(f"postiz:posts_2026_11_27:{h}"))
        posts_campaign = postiz_client.get_posts("2026-11-30T00:00:00.000Z", "2026-12-31T23:59:59.999Z")
        for h in scan_text_for_r5(json.dumps(posts_campaign, ensure_ascii=False)):
            violations.append(redact_r5_text(f"postiz:posts_campaign_nov30:{h}"))
        media_pages = postiz_client.iter_all_media_pages()
        for page_idx, page_payload in enumerate(media_pages, start=1):
            for h in scan_text_for_r5(json.dumps(page_payload, ensure_ascii=False)):
                violations.append(redact_r5_text(f"postiz:media_page_{page_idx}:{h}"))

    audit_report_path = out_root / "06_final_cut_and_qa" / "qa_reports" / "r5_brand_firewall_audit.json"
    if not audit_report_path.exists():
        violations.append(redact_r5_text(f"missing_r5_audit_report:{audit_report_path}"))
    else:
        try:
            report = load_json_file(audit_report_path)
            if report.get("passed") is not True:
                violations.append("r5_brand_firewall_audit.json:passed!=True")
            if report.get("total_violations") != 0:
                violations.append(
                    redact_r5_text(f"r5_brand_firewall_audit.json:total_violations={report.get('total_violations')}")
                )
        except Exception as exc:
            violations.append(redact_r5_text(f"r5_brand_firewall_audit.json:invalid:{type(exc).__name__}"))

    return [redact_r5_text(v) for v in violations]


# ---------------------------------------------------------------------------
# Path Resolution & Canonical Equivalence Normalizers
# ---------------------------------------------------------------------------
ENVATO_REFERENCE_UUIDS: tuple[str, ...] = (
    "073bc732-efbe-410d-a67a-da30d96a8b89",
    "d2c0d129-bb23-44da-8c6d-1e1626c939e4",
    "09b6a1df-fe11-4517-a1de-d9febf6ceb70",
)

CANONICAL_PLATFORMS_MAP: dict[str, set[str]] = {
    "CompetitorLens AI": {
        "competitorlens ai",
        "competitorlens",
        "competitorlens.ai.studio",
        "https://competitorlens.ai.studio/",
        "https://competitorlens.ai.studio",
    },
    "Meridian": {"meridian"},
    "QuoteAudit Bilingual": {
        "quoteaudit bilingual",
        "quoteaudit bilingual (en/es)",
        "quoteaudit",
        "quoteaudit en/es",
    },
    "FlowDoc AI": {"flowdoc ai", "flowdoc"},
    "lenscapecompany.com": {
        "lenscapecompany.com",
        "https://lenscapecompany.com/",
        "https://lenscapecompany.com",
        "the lenscape company ltd.",
        "the lenscape company ltd",
        "the lenscape company",
        "lenscape",
    },
    "thenook.shop": {
        "thenook.shop",
        "https://thenook.shop/",
        "https://thenook.shop",
        "the nook",
    },
}

REQUIRED_CANONICAL_PLATFORMS: set[str] = set(CANONICAL_PLATFORMS_MAP.keys())

CANONICAL_POSTIZ_CHANNELS: dict[str, str] = {
    "youtube": "cmwret4gr0001ld8xlupz478p",
    "x": "cmwrf5q8m0001mn960xel4ueo",
    "linkedin": "cmwryoups0001mn8mllx6w1ah",
}


def load_json_file(path: Path) -> Any:
    assert path.exists() and path.is_file(), redact_r5_text(f"Expected JSON file missing: {path}")
    raw = path.read_text(encoding="utf-8-sig")
    assert raw.strip(), redact_r5_text(f"JSON file is empty: {path}")
    return json.loads(raw)


def resolve_manifest_path(
    raw_path: str | Path,
    manifest_file: Path,
    out_root: Path,
    workspace_root: Path = WORKSPACE_ROOT,
) -> Path:
    """Resolve a path from a JSON manifest against manifest_dir -> out_root -> workspace_root."""
    p = Path(str(raw_path))
    if p.is_absolute():
        return p
    candidates = [
        manifest_file.parent / p,
        out_root / p,
        workspace_root / p,
    ]
    for cand in candidates:
        if cand.exists():
            return cand.resolve()
    return (manifest_file.parent / p).resolve()


def extract_asset_path_str(entry: Any) -> str:
    """Extract a file path string from either a str or a metadata dict."""
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        for key in (
            "path",
            "file",
            "file_path",
            "local_path",
            "preview_path",
            "local_preview_path",
            "thumbnail_path",
            "plate_path",
            "image_path",
            "clip_path",
            "render_path",
            "rendered_clip_path",
            "video_path",
            "output_path",
        ):
            val = entry.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        for k, val in entry.items():
            if isinstance(k, str) and k.endswith("_path") and isinstance(val, str) and val.strip():
                return val.strip()
    raise AssertionError(redact_r5_text(f"Cannot extract file path string from manifest entry: {entry!r}"))


def extract_lookbook_preview_path_str(entry: Any) -> str:
    """Extract preview path from a candidate lookbook entry preferring preview-specific keys first."""
    if isinstance(entry, dict):
        for key in ("preview_path", "local_preview_path", "thumbnail_path", "preview_filename"):
            val = entry.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return extract_asset_path_str(entry)


FORBIDDEN_TEMPLATE_REF_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])[A-Za-z0-9_](?:[A-Za-z0-9_()%+@.-]{0,160}[A-Za-z0-9_)\]])?\.(?:aep|mogrt)\b"
)
FORBIDDEN_VOICEOVER_PATH_RE = re.compile(r"(?i)(?:^|[\s\"'=:/\\])voiceovers[/\\]|\bvo_video_13\b|vo_video_13")
FORBIDDEN_AUDIO_WATERMARK_RE = re.compile(
    r"(?i)(?:_quarantine_audiojungle|audio-previews|https?://[^\s\"']*api\.envato\.com[^\s\"']*)"
)
FORBIDDEN_AUDIOJUNGLE_TOKEN_RE = re.compile(r"(?i)audiojungle")
SAFE_AUDIOJUNGLE_PROSE_NEGATION_RE = re.compile(
    r"(?i)\b(?:zero|no|none|without|0)\b[^.;\n]{0,40}\baudiojungle\b"
)


def find_forbidden_shortcuts_in_manifest(data: Any, label: str = "manifest") -> list[str]:
    """Recursively inspect JSON string keys/values for .aep/.mogrt, voiceover, and watermarked audio shortcuts."""
    issues: list[str] = []

    def _inspect_str(val: str, json_path: str, is_scalar_flag_key: bool = False) -> None:
        check_val = _unquote_iterative(_unescape_text_for_r5(val))
        low_val = check_val.lower()
        if ".aep" in low_val or ".mogrt" in low_val:
            m_tpl = FORBIDDEN_TEMPLATE_REF_RE.search(check_val)
            if m_tpl:
                issues.append(redact_r5_text(f"{label}:{json_path}:forbidden_template:{m_tpl.group(0).strip()}"))
        m_vo = FORBIDDEN_VOICEOVER_PATH_RE.search(check_val)
        if m_vo:
            issues.append(redact_r5_text(f"{label}:{json_path}:forbidden_voiceover:{m_vo.group(0).strip()}"))
        m_wm = FORBIDDEN_AUDIO_WATERMARK_RE.search(check_val)
        if m_wm:
            issues.append(redact_r5_text(f"{label}:{json_path}:forbidden_audio_preview:{m_wm.group(0).strip()}"))
        elif not is_scalar_flag_key and FORBIDDEN_AUDIOJUNGLE_TOKEN_RE.search(check_val):
            has_audio_ext = bool(re.search(r"(?i)\.(?:mp3|wav|m4a|ogg|flac|aac)\b", check_val))
            if has_audio_ext or not SAFE_AUDIOJUNGLE_PROSE_NEGATION_RE.search(check_val):
                issues.append(redact_r5_text(f"{label}:{json_path}:forbidden_audio_preview:AudioJungle"))

    def _walk(node: Any, cur_path: str) -> None:
        if isinstance(node, str):
            _inspect_str(node, cur_path)
        elif isinstance(node, dict):
            for k, v in node.items():
                k_str = str(k)
                if isinstance(k, str):
                    _inspect_str(
                        k,
                        f"{cur_path}.{k_str}[key]",
                        is_scalar_flag_key=isinstance(v, (bool, int, float)),
                    )
                _walk(v, f"{cur_path}.{k_str}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, f"{cur_path}[{idx}]")

    _walk(data, "$")
    return issues


def normalize_platform_name(raw_name: str) -> str | None:
    cleaned = raw_name.strip().lower()
    for canonical, aliases in CANONICAL_PLATFORMS_MAP.items():
        if cleaned in aliases:
            return canonical
    # Substring fallback for descriptive strings such as "CompetitorLens AI — Market Intelligence"
    for canonical, aliases in CANONICAL_PLATFORMS_MAP.items():
        if any(alias in cleaned for alias in aliases if len(alias) >= 6):
            return canonical
    return None


def match_canonical_pillars(pillars: list[str]) -> set[str]:
    """Map free-text engineering pillar descriptions to the 4 canonical Cirrus Cloud Lab pillars."""
    matched: set[str] = set()
    for item in pillars:
        s = str(item).lower()
        if any(k in s for k in ("typescript", "react", "python", "full-stack", "full stack")) and any(
            k in s for k in ("cloud run", "google cloud", "gcp")
        ):
            matched.add("pillar_1_fullstack_cloud_run")
        if "gemini" in s and any(k in s for k in ("claude", "schema", "workflow", "structured")):
            matched.add("pillar_2_gemini_claude_workflows")
        if any(
            k in s for k in ("3-layer", "three-layer", "guardrail", "rate limit", "spend cap", "spend guardrail")
        ) or ("cost" in s and any(g in s for g in ("guardrail", "cap", "limit", "budget", "control", "layer"))):
            matched.add("pillar_3_cost_guardrails")
        if "media" in s and any(k in s for k in ("analytics", "pipeline", "telemetry")):
            matched.add("pillar_4_media_analytics_pipelines")
    return matched


# ---------------------------------------------------------------------------
# Voice, Brand & Multi-Platform Copy Validators (F15, H-VC-1 .. H-VC-8)
# ---------------------------------------------------------------------------
BANNED_AI_CLICHE_RE = re.compile(
    r"(?i)\b(?:"
    r"delv(?:e|es|ed|ing)|tapestr(?:y|ies)|revolutioniz(?:e|es|ed|ing)|"
    r"game[\s-]+changers?|unleash(?:es|ed|ing)?|"
    r"supercharg(?:e|es|ed|ing)|cutting[\s-]+edge|"
    r"paradigm\s+shifts?|in\s+today['\u2019]?s\s+fast-paced\s+world|"
    r"fast-paced\s+world|(?:let['\u2019]?s\s+)?div(?:e|es|ed|ing)\s+in"
    r")\b"
)

BANNED_PRICING_RE = re.compile(
    r"(?i)(?:\$\s*\d+(?:[.,]\d+)?|\b\d+\s*(?:USD|TTD|GYD)\b|"
    r"\b\d+\s*/\s*(?:hr|hour)\b|(?:^|[\s(])/\s*(?:hr|hour)\b|"
    r"\bper\s+hour\b|\bhourly\s+rate(?:s)?\b)"
)

BANNED_ROI_PCT_RE = re.compile(
    r"(?i)\b(?:save[ds]?|cut|reduc(?:ed|es)|boost(?:ed|s)|increas(?:ed|es))[^.\n]{0,35}\b\d+(?:\.\d+)?\s*%"
)
BANNED_UNVERIFIED_PCT_RE = re.compile(r"\b(?!(?:80|20|75|25|100)\b)\d+(?:\.\d+)?\s*%")

BANNED_POSITIONING_RE = re.compile(
    r"(?i)(?:fragile\s+chat\s+wrapper(?:s)?|chat\s+wrapper(?:s)?|"
    r"most\s+ai\s+demos(?:\s+on\s+the\s+internet)?|"
    r"(?:other|competing)\s+freelancers|wordpress\s+maintenance|"
    r"plugin\s+troubleshooting|self-manage\s+content|"
    r"native\s+spanish|legal\s+spanish)"
)

BANNED_WATERMARK_BRANDS_RE = re.compile(
    r"(?i)\b(?:PULSE\s+MEDIA|EMBER\s*&\s*BUN|THE\s+INFERNO|OFFSHORE\s+SURF|ENCORE\s+STUDIO)\b"
)

URL_RE = re.compile(r"(?i)\bhttps?://[^\s)\]>\"']+")
# Exclude npm scoped packages (@scope/pkg) while preventing quantifier backtracking on @scope
HANDLE_RE = re.compile(r"(?<![A-Za-z0-9._%+/-])@[A-Za-z0-9_-]+(?![A-Za-z0-9_-]|/[A-Za-z0-9._-])")

ALLOWED_HANDLES: set[str] = {"@cirrus-cloudlab", "@cirrus_cloud_lab", "@mike_cloud_dev"}
ALLOWED_URL_PREFIXES: tuple[str, ...] = (
    "competitorlens.ai.studio",
    "lenscapecompany.com",
    "www.lenscapecompany.com",
    "thenook.shop",
    "www.thenook.shop",
    "github.com/cirrus-cloudlab",
    "www.github.com/cirrus-cloudlab",
    "upwork.com/freelancers/cirruscloudlab",
    "www.upwork.com/freelancers/cirruscloudlab",
    "linkedin.com/in/michael-gordon-3aa883450",
    "www.linkedin.com/in/michael-gordon-3aa883450",
    "x.com/mike_cloud_dev",
    "www.x.com/mike_cloud_dev",
    "youtube.com/@cirrus_cloud_lab",
    "www.youtube.com/@cirrus_cloud_lab",
)


@lru_cache(maxsize=4)
def load_voice_profile(path: Path = VOICE_PROFILE_PATH) -> dict[str, Any]:
    return load_json_file(path)


def parse_postiz_settings(raw_settings: Any) -> dict[str, Any]:
    if raw_settings is None:
        return {}
    if isinstance(raw_settings, str):
        s = raw_settings.strip()
        return json.loads(s) if s else {}
    if isinstance(raw_settings, dict):
        return raw_settings
    raise AssertionError(f"Unexpected Postiz settings type: {type(raw_settings).__name__}")


def compute_youtube_tags_length(tags: list[dict[str, Any]]) -> int:
    total = 0
    for item in tags:
        label = str(item.get("label", ""))
        total += len(label) + (2 if re.search(r"\s", label) else 0)
    return total


def validate_copy_guardrails(text: str, voice_profile: dict[str, Any] | None = None) -> list[str]:
    """Validate deterministic Cirrus Cloud Lab copy invariants (H-VC-1..H-VC-7 + R5)."""
    vp = voice_profile or load_voice_profile()
    errors: list[str] = []

    if not isinstance(text, str) or not text.strip():
        return ["empty_copy"]

    unquoted_text = _unquote_iterative(text)
    r5_hits_union = list(dict.fromkeys(scan_text_for_r5(text) + scan_text_for_r5(unquoted_text)))
    for r5_hit in r5_hits_union:
        errors.append(f"r5_violation:{r5_hit}")

    stripped_urls = URL_RE.sub(" ", text)

    m_cliche = BANNED_AI_CLICHE_RE.search(stripped_urls)
    if m_cliche:
        errors.append(f"H-VC-1_banned_ai_cliche:{m_cliche.group(0)}")

    stiff_phrases = vp.get("cadence_profile", {}).get("avoid_stiff_phrases", [])
    lowered = stripped_urls.lower()
    for phrase in stiff_phrases:
        if phrase.lower() in lowered:
            errors.append(f"H-VC-2_stiff_phrase:{phrase}")

    m_price = BANNED_PRICING_RE.search(stripped_urls)
    if m_price:
        errors.append(f"H-VC-3_banned_pricing:{m_price.group(0)}")

    if BANNED_ROI_PCT_RE.search(stripped_urls) or BANNED_UNVERIFIED_PCT_RE.search(stripped_urls):
        errors.append("H-VC-4_unverified_percentage_or_roi")

    m_pos = BANNED_POSITIONING_RE.search(stripped_urls)
    if m_pos:
        errors.append(f"H-VC-5_6_banned_positioning:{m_pos.group(0)}")

    m_wm = BANNED_WATERMARK_BRANDS_RE.search(stripped_urls)
    if m_wm:
        errors.append(f"H-VC-7_unauthorized_watermark_brand:{m_wm.group(0)}")

    for raw_url in URL_RE.findall(text):
        clean_url = raw_url.rstrip(".,;:!?")
        parsed = urllib.parse.urlparse(clean_url)
        safe_loc = redact_r5_text(_unquote_iterative(f"{parsed.netloc}{parsed.path}"))
        pre_query = clean_url.split("?", 1)[0].split("#", 1)[0]
        unquoted_path = _unquote_iterative(parsed.path or "")
        raw_segments = [seg for seg in unquoted_path.replace("\\", "/").split("/") if seg]
        try:
            port_val = parsed.port
        except ValueError:
            errors.append(f"H-VC-7_disallowed_url:{safe_loc}")
            continue

        if (
            parsed.username
            or parsed.password
            or port_val is not None
            or "\\" in pre_query
            or ".." in raw_segments
            or "." in raw_segments
            or not parsed.hostname
        ):
            errors.append(f"H-VC-7_disallowed_url:{safe_loc}")
            continue

        norm_path = ""
        if raw_segments:
            norm_path = posixpath.normpath("/" + "/".join(raw_segments))
            if norm_path == "/":
                norm_path = ""

        host_only = parsed.hostname.lower()
        host_and_path = f"{host_only}{norm_path}".rstrip("/")
        ok = any(
            host_and_path == pref
            or host_and_path.startswith(pref + "/")
            or host_only == pref
            for pref in ALLOWED_URL_PREFIXES
        )
        if not ok:
            errors.append(f"H-VC-7_disallowed_url:{safe_loc}")

    for handle in HANDLE_RE.findall(stripped_urls):
        if handle.lower() not in ALLOWED_HANDLES:
            errors.append(f"H-VC-7_disallowed_handle:{handle}")

    return [redact_r5_text(e) for e in errors]


def validate_platform_post_dto(
    channel: str,
    content: str,
    raw_settings: Any,
    voice_profile: dict[str, Any] | None = None,
) -> list[str]:
    """Validate both voice/brand guardrails and platform-specific Postiz DTO constraints (H-VC-8)."""
    errors = validate_copy_guardrails(content, voice_profile=voice_profile)
    settings = parse_postiz_settings(raw_settings)
    ch = channel.lower().strip()
    stripped_len = len(content.strip()) if isinstance(content, str) else 0
    raw_len = len(content) if isinstance(content, str) else 0

    if ch == "x":
        if stripped_len < 1 or raw_len > 280:
            errors.append(f"H-VC-8_x_length_out_of_bounds:{raw_len}")
        if settings.get("__type") not in {None, "x"}:
            errors.append(f"H-VC-8_x_wrong_settings_type:{settings.get('__type')}")
        if settings.get("post_type") not in {None, "post"}:
            errors.append(f"H-VC-8_x_invalid_post_type:{settings.get('post_type')}")
        reply_opt = settings.get("who_can_reply_post")
        if reply_opt is not None and reply_opt not in {
            "everyone",
            "following",
            "mentionedUsers",
            "subscribers",
            "verified",
        }:
            errors.append(f"H-VC-8_x_invalid_reply_setting:{reply_opt}")

    elif ch == "linkedin":
        if stripped_len < 1 or raw_len > 3000:
            errors.append(f"H-VC-8_linkedin_length_out_of_bounds:{raw_len}")
        if settings.get("__type") not in {None, "linkedin"}:
            errors.append(f"H-VC-8_linkedin_wrong_settings_type:{settings.get('__type')}")
        if settings.get("post_as_images_carousel") is not False:
            errors.append(
                f"H-VC-8_linkedin_carousel_must_be_false:{settings.get('post_as_images_carousel')}"
            )

    elif ch == "youtube":
        if stripped_len < 1 or raw_len > 5000:
            errors.append(f"H-VC-8_youtube_desc_length_out_of_bounds:{raw_len}")
        if "<" in content or ">" in content:
            errors.append("H-VC-8_youtube_angle_brackets_in_description")
        if settings.get("__type") != "youtube":
            errors.append(f"H-VC-8_youtube_wrong_settings_type:{settings.get('__type')}")
        title = settings.get("title")
        if not isinstance(title, str) or len(title.strip()) < 1 or len(title) > 100:
            errors.append(f"H-VC-8_youtube_invalid_title_length:{title!r}")
        else:
            if "<" in title or ">" in title:
                errors.append("H-VC-8_youtube_angle_brackets_in_title")
            errors.extend(f"title_{e}" for e in validate_copy_guardrails(title, voice_profile=voice_profile))
        vis = settings.get("type")
        if vis not in {"public", "unlisted", "private"}:
            errors.append(f"H-VC-8_youtube_invalid_visibility:{vis!r}")
        kids = settings.get("selfDeclaredMadeForKids")
        if kids is not None and kids not in {"no", "yes"}:
            errors.append(f"H-VC-8_youtube_invalid_kids_flag:{kids!r}")
        tags = settings.get("tags")
        if tags is not None:
            if not isinstance(tags, list):
                errors.append("H-VC-8_youtube_tags_not_list")
            else:
                for t in tags:
                    if not isinstance(t, dict) or not isinstance(t.get("label"), str) or not isinstance(
                        t.get("value"), str
                    ):
                        errors.append("H-VC-8_youtube_tag_invalid_entry")
                        continue
                    if "<" in t["label"] or ">" in t["label"] or "<" in t["value"] or ">" in t["value"]:
                        errors.append("H-VC-8_youtube_angle_brackets_in_tags")
                    tag_text = t["label"] + " " + t["value"]
                    for r5_hit in list(
                        dict.fromkeys(scan_text_for_r5(tag_text) + scan_text_for_r5(_unquote_iterative(tag_text)))
                    ):
                        errors.append(f"H-VC-8_youtube_tag_r5:{r5_hit}")
                tag_len = compute_youtube_tags_length([t for t in tags if isinstance(t, dict)])
                if tag_len > 500:
                    errors.append(f"H-VC-8_youtube_tags_exceed_500:{tag_len}")
    else:
        errors.append(f"unknown_channel:{channel}")

    return [redact_r5_text(e) for e in errors]


# ---------------------------------------------------------------------------
# Media, SVG, Wordmark, ECProj & Anti-Slop Probes (@lru_cache)
# ---------------------------------------------------------------------------
RE_INTEGRATED_LUFS = re.compile(
    r"Integrated loudness:\s+I:\s*([+-]?\d+(?:\.\d+)?)\s*LUFS", re.MULTILINE
)
RE_TRUE_PEAK_DBTP = re.compile(
    r"True peak:\s+Peak:\s*([+-]?\d+(?:\.\d+)?)\s*dBFS", re.MULTILINE
)
RE_CROPDETECT = re.compile(r"crop=(-?\d+):(-?\d+):(-?\d+):(-?\d+)")


def _file_cache_key(path: Path) -> tuple[str, int, int]:
    st = path.stat()
    return (str(path.resolve()), st.st_mtime_ns, st.st_size)


@lru_cache(maxsize=128)
def _cached_ffprobe(resolved: str, mtime_ns: int, size: int) -> dict[str, Any]:
    r = subprocess.run(
        [FFPROBE_BIN, "-v", "error", "-show_format", "-show_streams", "-of", "json", resolved],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return json.loads(r.stdout)


def probe_media_json(path: Path) -> dict[str, Any]:
    assert path.exists() and path.is_file(), f"Media file does not exist: {path}"
    return _cached_ffprobe(*_file_cache_key(path))


@lru_cache(maxsize=64)
def _cached_ebur128(resolved: str, mtime_ns: int, size: int) -> dict[str, float]:
    r = subprocess.run(
        [
            FFMPEG_BIN,
            "-hide_banner",
            "-nostats",
            "-i",
            resolved,
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    m_i = RE_INTEGRATED_LUFS.search(r.stderr)
    m_p = RE_TRUE_PEAK_DBTP.search(r.stderr)
    if not m_i or not m_p:
        raise ValueError(f"Failed to parse ebur128 summary from stderr tail:\n{r.stderr[-600:]}")
    return {
        "integrated_lufs": float(m_i.group(1)),
        "true_peak_dbtp": float(m_p.group(1)),
    }


def measure_ebur128(path: Path) -> dict[str, float]:
    assert path.exists() and path.is_file(), f"Audio/video file does not exist: {path}"
    return _cached_ebur128(*_file_cache_key(path))


@lru_cache(maxsize=64)
def _cached_decode_check(resolved: str, mtime_ns: int, size: int) -> tuple[int, str]:
    r = subprocess.run(
        [FFMPEG_BIN, "-v", "error", "-i", resolved, "-f", "null", "-"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    return r.returncode, r.stderr.strip()


def verify_clean_decode(path: Path) -> tuple[int, str]:
    assert path.exists() and path.is_file(), f"Media file does not exist: {path}"
    return _cached_decode_check(*_file_cache_key(path))


@lru_cache(maxsize=64)
def _cached_cropdetect(resolved: str, mtime_ns: int, size: int) -> dict[str, Any]:
    probe = _cached_ffprobe(resolved, mtime_ns, size)
    v_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
    frame_w = int(v_streams[0].get("width", 1080)) if v_streams else 1080
    frame_h = int(v_streams[0].get("height", 1440)) if v_streams else 1440
    dur = float(
        (v_streams[0].get("duration") if v_streams else None)
        or probe.get("format", {}).get("duration", 0.0)
        or 0.0
    )

    cmd = [FFMPEG_BIN, "-hide_banner", "-nostats"]
    if dur >= 8.0:
        end_ts = max(2.5, dur - 4.0)
        span_s = max(1.0, end_ts - 1.5)
        cmd += ["-ss", "1.5", "-t", f"{span_s:.3f}"]
    # CRITICAL: format=rgb24 precedes cropdetect=limit=8:round=2:reset=1 so per-frame yuv420p Y=16 black bars are caught.
    cmd += [
        "-i",
        resolved,
        "-vf",
        "fps=4,format=rgb24,cropdetect=limit=8:round=2:reset=1",
        "-frames:v",
        "120",
        "-f",
        "null",
        "-",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
    raw_matches = [tuple(map(int, m)) for m in RE_CROPDETECT.findall(r.stderr)]
    if not raw_matches:
        raise ValueError(f"No cropdetect output emitted:\n{r.stderr[-400:]}")

    valid_crops = [(w, h, x, y) for (w, h, x, y) in raw_matches if w > 0 and h > 0]
    if not valid_crops:
        return {
            "union_crop": (0, 0, 0, 0),
            "sampled_frames": len(raw_matches),
            "pillarbox_frames": 0,
            "letterbox_frames": 0,
            "boxed_frames": 0,
            "sample_boxed_crop": None,
        }

    ux1 = min(x for (_, _, x, _) in valid_crops)
    uy1 = min(y for (_, _, _, y) in valid_crops)
    ux2 = max(x + w for (w, _, x, _) in valid_crops)
    uy2 = max(y + h for (_, h, _, y) in valid_crops)
    union_crop = (ux2 - ux1, uy2 - uy1, ux1, uy1)

    pillarbox_frames = 0
    letterbox_frames = 0
    sample_boxed: tuple[int, int, int, int] | None = None
    for w, h, x, y in valid_crops:
        is_pbox = w <= frame_w - 32 and x >= 16 and (frame_w - (x + w)) >= 16 and h >= frame_h - 64
        is_lbox = h <= frame_h - 32 and y >= 16 and (frame_h - (y + h)) >= 16 and w >= frame_w - 64
        if is_pbox:
            pillarbox_frames += 1
            if sample_boxed is None:
                sample_boxed = (w, h, x, y)
        if is_lbox:
            letterbox_frames += 1
            if sample_boxed is None:
                sample_boxed = (w, h, x, y)

    return {
        "union_crop": union_crop,
        "sampled_frames": len(raw_matches),
        "pillarbox_frames": pillarbox_frames,
        "letterbox_frames": letterbox_frames,
        "boxed_frames": pillarbox_frames + letterbox_frames,
        "sample_boxed_crop": sample_boxed,
    }


def detect_active_window(path: Path) -> tuple[int, int, int, int]:
    assert path.exists() and path.is_file(), f"Video file does not exist: {path}"
    return _cached_cropdetect(*_file_cache_key(path))["union_crop"]


def inspect_cropdetect_summary(path: Path) -> dict[str, Any]:
    assert path.exists() and path.is_file(), f"Video file does not exist: {path}"
    return _cached_cropdetect(*_file_cache_key(path))


@lru_cache(maxsize=64)
def _cached_motion_delta(resolved: str, mtime_ns: int, size: int, num_samples: int = 10) -> float:
    # Sequential read avoids H.264 GOP seek quantization jitter (exact 0.0 on frozen static frames).
    cap = cv2.VideoCapture(resolved)
    total = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    step = max(1, (total - 1) // num_samples)
    frames: list[np.ndarray] = []
    idx = 0
    while len(frames) < num_samples:
        ok, frm = cap.read()
        if not ok:
            break
        if idx % step == 0:
            frames.append(frm.astype(np.float32))
        idx += 1
    cap.release()
    if len(frames) < 2:
        return 0.0
    diffs = [float(np.mean(np.abs(frames[i + 1] - frames[i]))) for i in range(len(frames) - 1)]
    return float(np.mean(diffs))


def measure_motion_delta(path: Path, num_samples: int = 10) -> float:
    assert path.exists() and path.is_file(), f"Video file does not exist: {path}"
    return _cached_motion_delta(*_file_cache_key(path), num_samples=num_samples)


def parse_fps_fraction(rate_str: str) -> float:
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", 1)
        den = float(den_s)
        return float(num_s) / den if den != 0 else 0.0
    return float(rate_str or 0.0)


def validate_wordmark_suite(out_root: Path) -> dict[str, Any]:
    """Validate F3 brandkit Cirrus Cloud Lab wordmark manifest, SVGs, RGBA PNGs, and identity board."""
    wm_dir = out_root / "01_brandkit_wordmarks"
    manifest_path = wm_dir / "wordmark_manifest.json"
    rationale_path = wm_dir / "wordmark_selection_rationale.md"
    assert manifest_path.exists(), f"Missing wordmark_manifest.json: {manifest_path}"
    assert rationale_path.exists() and rationale_path.stat().st_size > 40, (
        f"Missing or empty wordmark_selection_rationale.md: {rationale_path}"
    )

    manifest = load_json_file(manifest_path)
    assert manifest.get("brand_name") == "Cirrus Cloud Lab", (
        f"Unexpected brand_name: {manifest.get('brand_name')!r}"
    )
    options = manifest.get("options")
    assert isinstance(options, list) and len(options) >= 4, (
        f"Expected >= 4 wordmark options, got {len(options) if isinstance(options, list) else type(options)}"
    )

    board_raw = manifest.get("identity_board_path", "brandkit_identity_board.png")
    board_path = resolve_manifest_path(board_raw, manifest_path, out_root)
    if not board_path.exists():
        board_path = wm_dir / "brandkit_identity_board.png"
    assert board_path.exists() and board_path.stat().st_size > 0, (
        f"Missing brandkit_identity_board.png: {board_path}"
    )
    with Image.open(board_path) as b_im:
        bw, bh = b_im.size
        assert max(bw, bh) >= 1000 and min(bw, bh) >= 768, (
            f"Identity board resolution too small: {bw}x{bh}"
        )

    seen_ids: set[str] = set()
    seen_svg_hashes: set[str] = set()
    seen_png_hashes: set[str] = set()
    seen_tpng_hashes: set[str] = set()
    normalized_arrays: list[np.ndarray] = []
    normalized_plate_arrays: list[np.ndarray] = []
    options_by_id: dict[str, dict[str, Any]] = {}

    for opt in options:
        assert isinstance(opt, dict), f"Wordmark option is not a dict: {opt!r}"
        for req_k in ("id", "name", "concept_method", "svg_path", "png_path", "transparent_png_path"):
            assert isinstance(opt.get(req_k), str) and opt[req_k].strip(), (
                f"Option missing required key {req_k}: {opt!r}"
            )
        opt_id = opt["id"].strip()
        assert opt_id not in seen_ids, f"Duplicate wordmark option id: {opt_id}"
        seen_ids.add(opt_id)
        options_by_id[opt_id] = opt

        svg_file = resolve_manifest_path(opt["svg_path"], manifest_path, out_root)
        png_file = resolve_manifest_path(opt["png_path"], manifest_path, out_root)
        tpng_file = resolve_manifest_path(opt["transparent_png_path"], manifest_path, out_root)

        assert svg_file.exists() and svg_file.suffix.lower() == ".svg", f"Invalid SVG path: {svg_file}"
        svg_text = svg_file.read_text(encoding="utf-8")
        assert not scan_text_for_r5(svg_text), redact_r5_text(f"R5 violation in SVG wordmark: {svg_file.name}")
        root_el = ET.fromstring(svg_text)
        assert root_el.tag.lower().endswith("svg"), f"Root XML element is not <svg>: {root_el.tag}"
        svg_hash = hashlib.sha256(svg_text.encode("utf-8")).hexdigest()
        assert svg_hash not in seen_svg_hashes, f"Duplicate identical SVG content in {svg_file.name}"
        seen_svg_hashes.add(svg_hash)

        assert png_file.exists() and png_file.suffix.lower() == ".png", f"Invalid PNG path: {png_file}"
        png_hash = hashlib.sha256(png_file.read_bytes()).hexdigest()
        assert png_hash not in seen_png_hashes, f"Duplicate identical wordmark PNG file in {png_file.name}"
        seen_png_hashes.add(png_hash)
        with Image.open(png_file) as pim:
            assert pim.width >= 1080 and pim.height >= 120, (
                f"Wordmark PNG {png_file.name} below minimum dimensions: {pim.size}"
            )
            plate_rgb = np.asarray(pim.convert("RGB"), dtype=np.float32)
            plate_std = float(np.max(np.std(plate_rgb, axis=(0, 1))))
            assert plate_std >= 1.0, f"Wordmark PNG {png_file.name} is blank/solid color (std={plate_std:.4f})"
            normalized_plate_arrays.append(
                np.asarray(pim.convert("RGBA").resize((1200, 320)), dtype=np.float32)
            )

        assert tpng_file.exists() and tpng_file.suffix.lower() == ".png", (
            f"Invalid transparent PNG path: {tpng_file}"
        )
        tpng_hash = hashlib.sha256(tpng_file.read_bytes()).hexdigest()
        assert tpng_hash not in seen_tpng_hashes, (
            f"Duplicate identical transparent wordmark PNG in {tpng_file.name}"
        )
        seen_tpng_hashes.add(tpng_hash)
        with Image.open(tpng_file) as tpim:
            assert tpim.width >= 1080 and tpim.height >= 120, (
                f"Transparent PNG {tpng_file.name} below minimum width 1080: {tpim.size}"
            )
            assert tpim.mode == "RGBA", f"Transparent PNG {tpng_file.name} must be RGBA, got {tpim.mode}"
            arr = np.asarray(tpim)
            alpha = arr[:, :, 3]
            assert int(alpha.min()) == 0, f"Transparent PNG {tpng_file.name} lacks alpha=0 background"
            assert int(alpha.max()) >= 200, f"Transparent PNG {tpng_file.name} has no opaque foreground"
            fg_ratio = float((alpha > 0).mean())
            assert 0.005 <= fg_ratio <= 0.90, (
                f"Transparent PNG {tpng_file.name} foreground ratio out of bounds: {fg_ratio:.4f}"
            )
            norm_im = tpim.resize((1200, 320))
            normalized_arrays.append(np.asarray(norm_im, dtype=np.float32))

    for i in range(len(normalized_arrays)):
        for j in range(i + 1, len(normalized_arrays)):
            mad = float(np.mean(np.abs(normalized_arrays[i] - normalized_arrays[j])))
            assert mad >= 0.5, f"Wordmark options {i} and {j} are visually indistinguishable (mad={mad:.4f})"
            plate_mad = float(np.mean(np.abs(normalized_plate_arrays[i] - normalized_plate_arrays[j])))
            assert plate_mad >= 0.5, (
                f"Wordmark plate PNG options {i} and {j} are visually indistinguishable (mad={plate_mad:.4f})"
            )

    sel_id = str(manifest.get("selected_option_id", "")).strip()
    assert sel_id in seen_ids, f"selected_option_id {sel_id!r} not in options {sorted(seen_ids)}"
    sel_svg = resolve_manifest_path(manifest.get("selected_svg_path", ""), manifest_path, out_root)
    sel_tpng = resolve_manifest_path(manifest.get("selected_transparent_png_path", ""), manifest_path, out_root)
    assert sel_svg.exists() and sel_svg.suffix.lower() == ".svg", f"Selected SVG missing: {sel_svg}"
    assert sel_tpng.exists() and sel_tpng.suffix.lower() == ".png", f"Selected transparent PNG missing: {sel_tpng}"

    sel_opt = options_by_id[sel_id]
    expected_svg = resolve_manifest_path(sel_opt["svg_path"], manifest_path, out_root)
    expected_tpng = resolve_manifest_path(sel_opt["transparent_png_path"], manifest_path, out_root)
    assert sel_svg.resolve() == expected_svg.resolve(), (
        f"selected_svg_path ({sel_svg.name}) does not match {sel_id} svg_path ({expected_svg.name})"
    )
    assert sel_tpng.resolve() == expected_tpng.resolve(), (
        f"selected_transparent_png_path ({sel_tpng.name}) does not match {sel_id} transparent_png_path ({expected_tpng.name})"
    )
    return manifest


def extract_scene_span(scene: dict[str, Any]) -> tuple[float, float]:
    """Extract (start_s, end_s) from a scene entry supporting common field aliases."""
    start_val = None
    for k in ("start_s", "start_time_s", "start", "t_start"):
        if k in scene and scene[k] is not None:
            start_val = float(scene[k])
            break
    end_val = None
    for k in ("end_s", "end_time_s", "end", "t_end"):
        if k in scene and scene[k] is not None:
            end_val = float(scene[k])
            break
    if start_val is not None and end_val is None and scene.get("duration_s") is not None:
        end_val = start_val + float(scene["duration_s"])
    assert start_val is not None and end_val is not None, f"Scene missing start/end timestamps: {scene!r}"
    return start_val, end_val


def validate_execution_plan(out_root: Path) -> dict[str, Any]:
    """Validate F4 TEASER_EXECUTION_PLAN.md and teaser_scene_manifest.json."""
    plan_dir = out_root / "02_execution_plan"
    plan_md = plan_dir / "TEASER_EXECUTION_PLAN.md"
    manifest_path = plan_dir / "teaser_scene_manifest.json"
    assert plan_md.exists() and plan_md.stat().st_size > 150, f"Missing/empty plan markdown: {plan_md}"
    md_text = plan_md.read_text(encoding="utf-8")
    assert "Cirrus Cloud Lab" in md_text, "Execution plan markdown must reference Cirrus Cloud Lab"
    assert not scan_text_for_r5(md_text), "R5 violation in TEASER_EXECUTION_PLAN.md"

    manifest = load_json_file(manifest_path)
    shortcut_hits = find_forbidden_shortcuts_in_manifest(manifest, "teaser_scene_manifest.json")
    assert not shortcut_hits, f"Forbidden shortcut in teaser_scene_manifest.json: {shortcut_hits}"

    assert manifest.get("aspect_ratio") == "3:4", f"Expected aspect_ratio '3:4', got {manifest.get('aspect_ratio')!r}"
    assert int(manifest.get("width", 0)) == 1080, f"Expected width 1080, got {manifest.get('width')!r}"
    assert int(manifest.get("height", 0)) == 1440, f"Expected height 1440, got {manifest.get('height')!r}"
    assert int(manifest.get("fps", 0)) == 30, f"Expected fps 30, got {manifest.get('fps')!r}"
    target_dur = float(manifest.get("target_duration_s", 0.0))
    assert 20.0 <= target_dur <= 30.0, f"target_duration_s out of [20.0, 30.0]: {target_dur}"
    assert manifest.get("voiceover_enabled") is False, "voiceover_enabled must be strictly False"
    assert manifest.get("envato_templates_used") is False, "envato_templates_used must be strictly False"

    raw_platforms = manifest.get("featured_platforms", [])
    assert isinstance(raw_platforms, list), "featured_platforms must be a list"
    norm_platforms = {normalize_platform_name(str(p)) for p in raw_platforms} - {None}
    missing_plat = REQUIRED_CANONICAL_PLATFORMS - norm_platforms
    assert not missing_plat, f"Missing featured platforms in scene manifest: {sorted(missing_plat)}"

    raw_pillars = manifest.get("engineering_pillars", [])
    assert isinstance(raw_pillars, list) and len(raw_pillars) >= 4, "Expected >= 4 engineering_pillars"
    matched_pillars = match_canonical_pillars([str(x) for x in raw_pillars])
    assert len(matched_pillars) == 4, f"Expected all 4 engineering pillars, matched only: {sorted(matched_pillars)}"

    scenes = manifest.get("scenes")
    assert isinstance(scenes, list) and len(scenes) >= 4, "Expected >= 4 scenes in teaser_scene_manifest.json"
    spans = [extract_scene_span(s) for s in scenes]
    assert abs(spans[0][0] - 0.0) <= 0.05, f"Timeline must start at 0.0s, got {spans[0][0]}"
    for idx, (st, en) in enumerate(spans):
        assert en > st, f"Scene {idx} has non-positive duration ({st} -> {en})"
        if idx > 0:
            prev_end = spans[idx - 1][1]
            assert abs(st - prev_end) <= 0.05, (
                f"Timeline gap/overlap between scene {idx - 1} ({prev_end}) and scene {idx} ({st})"
            )
    assert abs(spans[-1][1] - target_dur) <= 0.05, (
        f"Timeline end {spans[-1][1]} does not match target_duration_s {target_dur}"
    )

    for idx, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            continue
        candidate_texts: list[tuple[str, str]] = []
        for field_k in ("headline", "title", "editorial_headline", "data_callout"):
            val = scene.get(field_k)
            if isinstance(val, str) and val.strip():
                candidate_texts.append((field_k, val))
        visuals = scene.get("visuals")
        if isinstance(visuals, dict):
            active_vis_slots = [
                vk
                for vk in ("editorial_headline", "data_callout", "tertiary_label", "sub_badge", "footer_note")
                if isinstance(visuals.get(vk), str) and visuals[vk].strip()
            ]
            assert len(active_vis_slots) <= 2, (
                f"Scene {idx} visuals exceeds <=2 text slots cap: {active_vis_slots}"
            )
            for vk in ("headline", "editorial_headline", "data_callout", "tertiary_label", "sub_badge", "footer_note"):
                v_val = visuals.get(vk)
                if isinstance(v_val, str) and v_val.strip():
                    candidate_texts.append((f"visuals.{vk}", v_val))
        sc_slots = scene.get("text_slots") if "text_slots" in scene else scene.get("visible_text_slots")
        if isinstance(sc_slots, list):
            assert len(sc_slots) <= 2, f"Scene {idx} text_slots exceeds <=2 cap: {len(sc_slots)}"
            for s_idx, s_val in enumerate(sc_slots):
                if isinstance(s_val, str) and s_val.strip():
                    candidate_texts.append((f"text_slots[{s_idx}]", s_val))

        for label_k, text_val in candidate_texts:
            guard_errs = validate_copy_guardrails(text_val)
            assert not guard_errs, redact_r5_text(
                f"Scene {idx} {label_k} failed copy/watermark guardrails: {guard_errs}"
            )
            slop_errs = check_scene_source_anti_slop(json.dumps(text_val))
            assert not slop_errs, redact_r5_text(
                f"Scene {idx} {label_k} failed anti-slop check: {slop_errs}"
            )

    scenes_dump = json.dumps(scenes).lower()
    assert "effectcraft" in scenes_dump, "Scenes must include EffectCraft stage(s)"
    assert "motion" in scenes_dump, "Scenes must include bespoke motion-studio scene(s)"
    assert any(
        tok in scenes_dump
        for tok in ("veo", "ai_video", "ai-video", "ai clip", "imagen", "sora", "runway", "kling", "luma")
    ), "Scenes must integrate AI video clip(s)"
    return manifest


SLOP_CODE_BAN_RE = re.compile(
    r"(?i)(?:drawSubtitleBar|drawSubtitles|SUBTITLE_CHUNKS|SubtitleTrack|karaoke-bar|"
    r"drawAERenderCard|ENVATO\s+AE\s+PACK|\.aep\b|\.mogrt\b|PARADIGM\s+SHIFTS?|"
    r"\bSYS_OK\b|\bSYS\.OK\b|\bSYS\.REF\b|\bBUS-0\d\b|\bHUD_[A-Z0-9_]*|\b0x00F[0-9A-F]*\b|"
    r"FORENSIC_TELEMETRY|DOUBLE_BEZEL)"
)
SCENE_COUNTER_RE = re.compile(
    r"(?:(?i:0\$\{sceneIdx\}\s*/\s*0\$\{totalScenes\})"
    r"|(?i:\bSCENE\s*0?[1-9]\s*/\s*0?[1-9]\b)"
    r"|\bSCENE\s+0[1-9]\b"
    r"|(?<![\d/])\b0[1-9]\s*/\s*0[1-9]\b(?![\d/]))"
)
QUOTED_DOUBLE_SLASH_RE = re.compile(
    r"""["'`][^"'`\n]{0,60}\b[A-Z0-9_]{2,}(?:\s+[A-Z0-9_]+)*\s+//\s+[A-Za-z0-9_][^"'`\n]{0,60}["'`]"""
)
HTML_DOM_DOUBLE_SLASH_RE = re.compile(
    r">[^<]*\b[A-Z0-9_]{2,}(?:\s+[A-Z0-9_]+)*\s+//\s+[A-Za-z0-9_][^<]*<"
)
ANY_URI_SCHEME_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]{0,23}://[^\s\"'<>)\]]+")
JS_STRING_OR_COMMENT_RE = re.compile(
    r"""(['"`])(?:\\.|(?!\1)[\s\S])*?\1|>[^<"'`\n]*<|/\*[\s\S]*?\*/|//[^\n]*"""
)
_EC_METADATA_KEYS = {"name", "id", "beat_id", "scene_id", "layer", "comp"}


def _scrub_uri_preserving_template_ext(match: re.Match[str]) -> str:
    """Scrub URI schemes so '//' does not trigger double-slash header bans while preserving .aep/.mogrt extensions."""
    raw_uri = _unquote_iterative(_unescape_text_for_r5(match.group(0)))
    base_part = raw_uri.split("?", 1)[0].split("#", 1)[0].lower()
    if base_part.endswith(".aep") or ".aep/" in base_part:
        return "https://allowed.local/forbidden.aep"
    if base_part.endswith(".mogrt") or ".mogrt/" in base_part:
        return "https://allowed.local/forbidden.mogrt"
    return "https://allowed.local"


def _strip_comments_for_anti_slop(source_text: str) -> str:
    """Strip HTML/head/title, block, and unquoted JS line comments while preserving quoted strings and DOM inner text."""
    scrubbed_urls = ANY_URI_SCHEME_RE.sub(_scrub_uri_preserving_template_ext, source_text)
    no_html_comments = re.sub(r"<!--[\s\S]*?-->", "", scrubbed_urls)
    no_head = re.sub(r"<head\b[^>]*>[\s\S]*?</head>", "", no_html_comments, flags=re.IGNORECASE)
    no_title = re.sub(r"<title\b[^>]*>[\s\S]*?</title>", "", no_head, flags=re.IGNORECASE)
    no_block_comments = re.sub(r"/\*[\s\S]*?\*/", "", no_title)

    def _clean_js_block(js_code: str) -> str:
        return JS_STRING_OR_COMMENT_RE.sub(
            lambda m: "" if m.group(0).startswith("/") else m.group(0),
            js_code,
        )

    stripped_trim = no_block_comments.lstrip()
    if stripped_trim.startswith(("{", "[")):
        return re.sub(r"(?m)^\s*//.*$", "", no_block_comments)

    if stripped_trim.startswith("<") or re.search(r"<!doctype\s+html|<html\b|<body\b", no_block_comments, re.I):
        with_clean_scripts = re.sub(
            r"(<script\b[^>]*>)([\s\S]*?)(</script>)",
            lambda m: m.group(1) + _clean_js_block(m.group(2)) + m.group(3),
            no_block_comments,
            flags=re.IGNORECASE,
        )
        return re.sub(r"(?m)^\s*//.*$", "", with_clean_scripts)

    return _clean_js_block(no_block_comments)


def _scrub_json_metadata_for_counter_check(cleaned_text: str) -> str:
    """Mask internal EffectCraft/scene JSON metadata names while preserving all visible text layer payloads."""
    if not cleaned_text.lstrip().startswith("{"):
        return cleaned_text
    try:
        parsed = json.loads(cleaned_text)
    except Exception:
        return cleaned_text
    if not isinstance(parsed, dict) or not (
        "items" in parsed or "composition" in parsed or "cli_commands" in parsed
    ):
        return cleaned_text

    def _mask(node: Any) -> Any:
        if isinstance(node, dict):
            out: dict[str, Any] = {}
            for k, v in node.items():
                if k in _EC_METADATA_KEYS and isinstance(v, str):
                    out[k] = ""
                elif k == "layers" and isinstance(v, list) and all(isinstance(x, str) for x in v):
                    out[k] = ["" for _ in v]
                else:
                    out[k] = _mask(v)
            return out
        if isinstance(node, list):
            return [_mask(x) for x in node]
        return node

    return json.dumps(_mask(parsed))


class _DomTextSlotParser(HTMLParser):
    """Count top-level visible editorial DOM text slots without overcounting void tags or A1 UI mockup chrome."""

    _VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img",
        "input", "link", "meta", "param", "source", "track", "wbr",
    }
    _IGNORED_TAGS = {"head", "script", "style", "svg", "defs", "template", "noscript", "title"}
    _UI_MOCKUP_TAGS = {"pre", "code", "table"}
    _SEMANTIC_SLOT_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "blockquote"}
    _SLOT_CLASS_RE = re.compile(
        r"\b(?:headline|title|subhead|subtitle|eyebrow|callout|badge|kicker|caption|text-slot|slot)\b",
        re.IGNORECASE,
    )
    _SCENE_CONTAINER_TOKEN_RE = re.compile(r"^(?:scene|slide|shot)(?:[-_]?\d+)?$", re.IGNORECASE)

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._outside_scene_slots = 0
        self._scene_counts: list[int] = []
        self._ignored_stack: list[str] = []
        self._stack: list[dict[str, Any]] = []

    @property
    def slot_count(self) -> int:
        if self._scene_counts:
            return max(max(self._scene_counts), self._outside_scene_slots)
        return self._outside_scene_slots

    def _finalize_frame(self, frame: dict[str, Any]) -> None:
        if frame["is_semantic"] and "".join(frame["text_chunks"]).strip():
            scene_anc = next((f for f in reversed(self._stack) if f["is_scene"]), None)
            if scene_anc is not None:
                scene_anc["scene_slots"] += 1
            else:
                self._outside_scene_slots += 1
        if frame["is_scene"]:
            self._scene_counts.append(frame["scene_slots"])

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in self._VOID_TAGS:
            return
        if self._ignored_stack:
            self._ignored_stack.append(t)
            return

        attr_map = {k.lower(): (v or "") for k, v in attrs}
        style_low = attr_map.get("style", "").lower()
        is_hidden = (
            t in self._IGNORED_TAGS
            or "hidden" in attr_map
            or attr_map.get("aria-hidden", "").lower() == "true"
            or "data-layout-ignore" in attr_map
            or bool(re.search(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0\b", style_low))
        )
        if is_hidden:
            self._ignored_stack.append(t)
            return

        if t in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "div", "blockquote", "section"} and any(
            f["tag"] == "p" for f in self._stack
        ):
            self.handle_endtag("p")

        inside_semantic = any(frame["is_semantic"] for frame in self._stack)
        inside_ui_mockup = any(frame["tag"] in self._UI_MOCKUP_TAGS for frame in self._stack)
        cls_str = f"{attr_map.get('class', '')} {attr_map.get('classname', '')}".strip()
        is_semantic = (
            (not inside_semantic)
            and (not inside_ui_mockup)
            and (t in self._SEMANTIC_SLOT_TAGS or bool(self._SLOT_CLASS_RE.search(cls_str)))
        )
        inside_scene = any(frame["is_scene"] for frame in self._stack)
        cls_tokens = [tok.strip("{}\"'") for tok in cls_str.split() if tok.strip("{}\"'")]
        is_scene = (
            (not is_semantic)
            and (not inside_scene)
            and (
                t == "section"
                or "data-scene" in attr_map
                or any(self._SCENE_CONTAINER_TOKEN_RE.match(tok) for tok in cls_tokens)
            )
        )
        self._stack.append(
            {
                "tag": t,
                "is_semantic": is_semantic,
                "is_scene": is_scene,
                "scene_slots": 0,
                "text_chunks": [],
            }
        )

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self._VOID_TAGS:
            return
        if self._ignored_stack:
            if t in self._ignored_stack:
                idx = len(self._ignored_stack) - 1 - self._ignored_stack[::-1].index(t)
                del self._ignored_stack[idx:]
            return
        matching = [i for i, f in enumerate(self._stack) if f["tag"] == t]
        if not matching:
            return
        target_idx = matching[-1]
        while len(self._stack) > target_idx:
            self._finalize_frame(self._stack.pop())

    def handle_data(self, data: str) -> None:
        if self._ignored_stack or not self._stack:
            return
        for frame in self._stack:
            if frame["is_semantic"]:
                frame["text_chunks"].append(data)

    def close(self) -> None:
        super().close()
        while self._stack:
            self._finalize_frame(self._stack.pop())


def count_unmanifested_scene_text_slots(source_text: str) -> int:
    """Count visible top-level DOM text blocks and beat JSON/JS text_slots when manifest text_slots is omitted."""
    cleaned = _strip_comments_for_anti_slop(source_text)
    max_slots = 0

    for m_arr in re.finditer(r'(?:"text_slots"|"visible_text_slots"|\btextSlots)\s*[:=]\s*\[([^\]]*)\]', cleaned):
        arr_items = re.findall(r"""(['"`])((?:\\.|(?!\1).)+?)\1""", m_arr.group(1))
        non_empty = [val for _, val in arr_items if val.strip()]
        max_slots = max(max_slots, len(non_empty))

    for m_vis in re.finditer(r'"visuals"\s*:\s*\{([^{}]*)\}', cleaned):
        vis_body = m_vis.group(1)
        vis_hits = re.findall(
            r'"(?:editorial_headline|data_callout|tertiary_label|sub_badge|footer_note)"\s*:\s*"([^"]+)"',
            vis_body,
        )
        non_empty_vis = [v for v in vis_hits if v.strip()]
        max_slots = max(max_slots, len(non_empty_vis))

    if "<" in source_text and ">" in source_text:
        raw_no_comments = re.sub(r"<!--[\s\S]*?-->", "", source_text)
        html_only = re.sub(r"<(?:script|style)\b[\s\S]*?</(?:script|style)>", "", raw_no_comments, flags=re.IGNORECASE)
        parser = _DomTextSlotParser()
        try:
            parser.feed(html_only)
            parser.close()
            max_slots = max(max_slots, parser.slot_count)
        except Exception:
            pass

    return max_slots


def check_scene_source_anti_slop(text: str) -> list[str]:
    """Scan bespoke scene HTML/JS/JSON source text for R5 and banned anti-slop patterns."""
    issues: list[str] = []
    for r5_hit in scan_text_for_r5(text):
        issues.append(f"r5_violation:{r5_hit}")

    cleaned = _strip_comments_for_anti_slop(text)

    m = SLOP_CODE_BAN_RE.search(cleaned)
    if m:
        issues.append(f"slop_token:{m.group(0)}")

    counter_target = _scrub_json_metadata_for_counter_check(cleaned)
    m_cnt = SCENE_COUNTER_RE.search(counter_target)
    if m_cnt:
        issues.append(f"scene_counter_marker:{m_cnt.group(0)}")

    m_ds = QUOTED_DOUBLE_SLASH_RE.search(cleaned)
    if m_ds:
        issues.append(f"telemetry_double_slash_header:{m_ds.group(0)}")

    html_markup = re.sub(r"<(?:script|style)\b[\s\S]*?</(?:script|style)>", "", cleaned, flags=re.IGNORECASE)
    m_dom_ds = HTML_DOM_DOUBLE_SLASH_RE.search(html_markup)
    if m_dom_ds:
        issues.append(f"telemetry_double_slash_header:{m_dom_ds.group(0)}")

    m_cliche = BANNED_AI_CLICHE_RE.search(cleaned)
    if m_cliche:
        issues.append(f"banned_ai_cliche:{m_cliche.group(0)}")

    m_wm = BANNED_WATERMARK_BRANDS_RE.search(cleaned)
    if m_wm:
        issues.append(f"unauthorized_watermark_brand:{m_wm.group(0)}")

    dom_cards = re.findall(
        r"<[a-zA-Z0-9]+\b[^>]*\bclass(?:Name)?\s*=\s*(?:\{\s*)?['\"][^'\"]*\bcard\b[^'\"]*['\"]",
        html_markup,
        flags=re.IGNORECASE,
    )
    if len(dom_cards) >= 3:
        issues.append(f"stacked_dom_cards:{len(dom_cards)}")

    wide_rrects = re.findall(
        r"\b(?:rrect|roundRect)\s*\(\s*(?:ctx\s*,\s*)?(\d+)\s*,\s*([^,]+)\s*,\s*(\d+)\s*,\s*(\d+)",
        cleaned,
    )
    wide_cards = [r for r in wide_rrects if int(r[2]) >= 700 and int(r[3]) >= 140]
    if len(wide_cards) >= 3:
        issues.append(f"stacked_canvas_cards:{len(wide_cards)}")

    return [redact_r5_text(i) for i in issues]


def _extract_ec_layer_type(lyr: dict[str, Any]) -> str:
    for direct_k in ("type",):
        val = lyr.get(direct_k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    src = lyr.get("source")
    if isinstance(src, dict) and isinstance(src.get("type"), str) and src["type"].strip():
        return src["type"].strip()
    kind = lyr.get("kind")
    if isinstance(kind, dict) and isinstance(kind.get("type"), str) and kind["type"].strip():
        return kind["type"].strip()
    return ""


def parse_ecproj_summary(path: Path) -> dict[str, Any]:
    """Parse either native effectcraft-cli .ecproj (schema 2) or wrapper .ecproj.json."""
    data = load_json_file(path)
    raw_dump = json.dumps(data)
    slop_hits = check_scene_source_anti_slop(raw_dump)
    if slop_hits:
        raise AssertionError(redact_r5_text(f"Slop/R5 violation inside {path.name}: {slop_hits}"))

    # Native effectcraft-cli.exe JSON schema
    if "items" in data and isinstance(data["items"], dict):
        comp_node = None
        active_id = data.get("activeComp")
        if active_id is not None:
            active_item = data["items"].get(str(active_id))
            if isinstance(active_item, dict):
                active_kind = active_item.get("kind", {})
                if isinstance(active_kind, dict) and active_kind.get("type") == "Comp":
                    comp_node = active_kind
        if comp_node is None:
            for item in data["items"].values():
                kind = item.get("kind", {}) if isinstance(item, dict) else {}
                if kind.get("type") == "Comp":
                    comp_node = kind
                    break
        assert comp_node is not None, f"No Comp item found in native .ecproj: {path}"
        width = int(comp_node.get("width", 0))
        height = int(comp_node.get("height", 0))
        layers = comp_node.get("layers", [])
        text_layer_count = sum(
            1
            for lyr in layers
            if isinstance(lyr, dict) and _extract_ec_layer_type(lyr).lower() == "text"
        )
        comp_dump_lower = json.dumps(comp_node).lower()
        has_layer_3d = any(
            isinstance(lyr, dict)
            and (
                (isinstance(lyr.get("switches"), dict) and lyr["switches"].get("three_d") is True)
                or _extract_ec_layer_type(lyr).lower() in {"camera", "model", "light"}
            )
            for lyr in layers
        )
        has_token_3d = any(
            tok in comp_dump_lower
            for tok in (
                "twonode",
                "two-node",
                "layer.newmodel",
                ".glb",
                ".gltf",
                "ccspotlight",
                "cameralens",
            )
        )
        return {
            "schema_kind": "native_ecproj",
            "width": width,
            "height": height,
            "gpu_acceleration": data.get("settings", {}).get("gpu_acceleration", True),
            "layer_count": len(layers),
            "text_layer_count": text_layer_count,
            "has_3d_or_camera": bool(has_layer_3d or has_token_3d),
        }

    # Wrapper .ecproj.json schema
    if "composition" in data and isinstance(data["composition"], dict):
        comp = data["composition"]
        width = int(comp.get("width", 0))
        height = int(comp.get("height", 0))
        layers = data.get("layers", comp.get("layers", []))
        cli_cmds = data.get("cli_commands", [])
        layer_text_count = sum(
            1 for lyr in layers if isinstance(lyr, dict) and _extract_ec_layer_type(lyr).lower() == "text"
        )
        cli_text_count = 0
        has_cli_3d = False
        for step in cli_cmds:
            if isinstance(step, dict):
                cmd_name = str(step.get("command") or step.get("id") or "").strip().lower()
                params = step.get("params") if isinstance(step.get("params"), dict) else {}
                if cmd_name == "layer.newtext":
                    cli_text_count += 1
                if cmd_name in {"layer.newcamera", "comp.newcamera", "layer.newmodel", "layer.newlight"}:
                    has_cli_3d = True
                if cmd_name == "layer.setswitch":
                    sw_name = str(params.get("switch", "")).strip().lower()
                    if sw_name in {"threed", "three_d"} and params.get("value") is True:
                        has_cli_3d = True
                if cmd_name in {"prop.set", "prop.addkey"} and "position" in str(params.get("path", "")).lower():
                    pos_val = params.get("value")
                    if isinstance(pos_val, list) and len(pos_val) >= 3:
                        try:
                            if abs(float(pos_val[2])) > 1e-6:
                                has_cli_3d = True
                        except (TypeError, ValueError):
                            pass
            elif isinstance(step, str):
                s_low = step.lower()
                if "layer.newtext" in s_low:
                    cli_text_count += 1
                if any(t in s_low for t in ("newmodel", "newcamera", "threed", ".glb", "cameralens", "ccspotlight")):
                    has_cli_3d = True

        has_layer_3d = any(
            isinstance(lyr, dict)
            and (
                _extract_ec_layer_type(lyr).lower() in {"camera", "model", "light"}
                or lyr.get("threeD") is True
                or lyr.get("three_d") is True
            )
            for lyr in layers
        )
        lower_dump = raw_dump.lower()
        has_token_3d = any(
            tok in lower_dump
            for tok in (
                "two-node",
                "twonode",
                "layer.newmodel",
                "newmodel",
                "newcamera",
                "comp.newcamera",
                ".glb",
                ".gltf",
                "ccspotlight",
                "cameralens",
                "z_depth",
            )
        )
        return {
            "schema_kind": "wrapper_ecproj_json",
            "width": width,
            "height": height,
            "gpu_acceleration": True,
            "layer_count": max(len(layers), len(cli_cmds)),
            "text_layer_count": max(layer_text_count, cli_text_count),
            "has_3d_or_camera": bool(has_cli_3d or has_layer_3d or has_token_3d),
        }

    raise AssertionError(f"Unrecognized .ecproj schema in {path}")


def validate_master_video_file(mp4_path: Path) -> dict[str, Any]:
    """Validate F13 cirrus_cloud_lab_prelaunch_teaser_3x4.mp4 stream, decode, border, motion, and loudness."""
    assert mp4_path.exists() and mp4_path.is_file(), f"Master teaser MP4 missing: {mp4_path}"
    assert mp4_path.stat().st_size > 10_000, f"Master teaser MP4 suspiciously small: {mp4_path.stat().st_size}B"

    rc, err = verify_clean_decode(mp4_path)
    assert rc == 0 and not err, f"FFmpeg decode error on {mp4_path.name} (rc={rc}): {err}"

    probe = probe_media_json(mp4_path)
    streams = probe.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    assert v_streams, f"No video stream in {mp4_path.name}"
    assert a_streams, f"No audio stream in {mp4_path.name}"

    vs = v_streams[0]
    as_ = a_streams[0]
    fmt = probe.get("format", {})

    width = int(vs.get("width", 0))
    height = int(vs.get("height", 0))
    assert width == 1080 and height == 1440, f"Expected 1080x1440 (3:4), got {width}x{height}"
    assert abs((width / height) - 0.75) < 1e-6, f"Aspect ratio != 0.75: {width / height}"

    v_codec = str(vs.get("codec_name", "")).lower()
    assert v_codec in {"h264", "hevc"}, f"Unexpected video codec: {v_codec}"

    a_codec = str(as_.get("codec_name", "")).lower()
    assert a_codec in {"aac", "pcm_s16le", "pcm_s24le"}, f"Unexpected audio codec: {a_codec}"
    assert int(as_.get("channels", 0)) == 2, f"Expected stereo (2 ch) audio, got {as_.get('channels')}"
    assert int(as_.get("sample_rate", 0)) == 48000, f"Expected 48000 Hz audio, got {as_.get('sample_rate')}"

    duration = float(vs.get("duration") or fmt.get("duration") or 0.0)
    # Allow +-0.05s tolerance for AAC 1024-sample encoder priming at exact 20.0s/30.0s boundaries
    assert 19.95 <= duration <= 30.05, f"Master MP4 duration {duration:.3f}s outside [20.0, 30.0]s"

    fps = parse_fps_fraction(str(vs.get("avg_frame_rate") or vs.get("r_frame_rate") or "0/1"))
    assert fps >= 24.0, f"Frame rate too low: {fps}"

    crop_summary = inspect_cropdetect_summary(mp4_path)
    crop_w, crop_h, crop_x, crop_y = crop_summary["union_crop"]
    assert crop_w >= width - 4 and crop_h >= height - 4, (
        f"Unintended black pillarbox/letterbox border detected: crop={crop_w}x{crop_h}+{crop_x}+{crop_y}"
    )
    assert crop_summary["boxed_frames"] < 6, (
        "Unintended multi-scene black pillarbox/letterbox border detected across "
        f"{crop_summary['boxed_frames']} sampled frames (pillarbox={crop_summary['pillarbox_frames']}, "
        f"letterbox={crop_summary['letterbox_frames']}, sample_crop={crop_summary['sample_boxed_crop']})"
    )

    motion_delta = measure_motion_delta(mp4_path)
    assert motion_delta >= 0.5, f"Static frozen video frame sequence detected (motion_delta={motion_delta:.4f})"

    loudness = measure_ebur128(mp4_path)
    lufs = loudness["integrated_lufs"]
    tp = loudness["true_peak_dbtp"]
    assert -16.0 <= lufs <= -12.0, f"Integrated loudness {lufs:.2f} LUFS outside [-16.0, -12.0] LUFS"
    assert tp < 0.0, f"Audio clipping detected: True Peak {tp:.2f} dBTP >= 0.0 dBTP"

    return {
        "width": width,
        "height": height,
        "duration_s": duration,
        "fps": fps,
        "video_codec": v_codec,
        "audio_codec": a_codec,
        "crop": (crop_w, crop_h, crop_x, crop_y),
        "boxed_frames": crop_summary["boxed_frames"],
        "motion_delta": motion_delta,
        "integrated_lufs": lufs,
        "true_peak_dbtp": tp,
    }


def validate_master_wav_file(wav_path: Path) -> dict[str, Any]:
    """Validate F9 teaser_master_audio.wav format, duration, and EBU R128 loudness."""
    assert wav_path.exists() and wav_path.is_file(), f"Master WAV missing: {wav_path}"
    rc, err = verify_clean_decode(wav_path)
    assert rc == 0 and not err, f"WAV decode error (rc={rc}): {err}"

    probe = probe_media_json(wav_path)
    a_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    assert a_streams, f"No audio stream in {wav_path.name}"
    as_ = a_streams[0]
    assert str(as_.get("codec_name", "")).startswith("pcm_"), f"Expected PCM WAV codec, got {as_.get('codec_name')}"
    assert int(as_.get("sample_rate", 0)) == 48000, f"Expected 48000 Hz WAV, got {as_.get('sample_rate')}"
    assert int(as_.get("channels", 0)) == 2, f"Expected 2-channel stereo WAV, got {as_.get('channels')}"
    dur = float(probe.get("format", {}).get("duration") or as_.get("duration") or 0.0)
    assert 20.0 <= dur <= 30.0, f"Master WAV duration {dur:.3f}s outside [20.0, 30.0]s"

    loud = measure_ebur128(wav_path)
    assert -16.0 <= loud["integrated_lufs"] <= -12.0, (
        f"Master WAV loudness {loud['integrated_lufs']:.2f} LUFS outside [-16.0, -12.0]"
    )
    assert loud["true_peak_dbtp"] < 0.0, (
        f"Master WAV True Peak {loud['true_peak_dbtp']:.2f} dBTP >= 0.0"
    )
    return {
        "duration_s": dur,
        "sample_rate": int(as_["sample_rate"]),
        "channels": int(as_["channels"]),
        "integrated_lufs": loud["integrated_lufs"],
        "true_peak_dbtp": loud["true_peak_dbtp"],
    }


def extract_rubric_score(entry: Any) -> float:
    if isinstance(entry, (int, float)) and not isinstance(entry, bool):
        return float(entry)
    if isinstance(entry, dict) and "score" in entry:
        return float(entry["score"])
    raise AssertionError(f"Cannot extract numeric rubric score from {entry!r}")


# ---------------------------------------------------------------------------
# Secret-Safe Read-Only Postiz Client (Live & --self-test Mock Compatible)
# ---------------------------------------------------------------------------
class _RedactedSecret:
    """Wraps a credential string so repr/str/tracebacks never leak raw API keys."""

    __slots__ = ("_val",)

    def __init__(self, val: str) -> None:
        self._val = val

    def reveal(self) -> str:
        return self._val

    def __repr__(self) -> str:
        return "<REDACTED_POSTIZ_API_KEY>"

    __str__ = __repr__


def scrub_secret_text(text: str, api_key: _RedactedSecret | None) -> str:
    """Replace raw and URL-encoded Postiz apiKey plus prohibited R5 terms before raising/logging."""
    if not text:
        return text
    out = str(text)
    raw_secret = api_key.reveal() if api_key is not None else ""
    if raw_secret:
        out = out.replace(raw_secret, "<REDACTED_POSTIZ_API_KEY>")
        url_enc = urllib.parse.quote(raw_secret, safe="")
        if url_enc and url_enc != raw_secret:
            out = out.replace(url_enc, "<REDACTED_POSTIZ_API_KEY>")
    return redact_r5_text(out)


def resolve_live_postiz_api_key() -> _RedactedSecret:
    """Load POSTIZ_API_KEY from env or read-only local postiz-postgres Organization table."""
    env_key = os.environ.get("POSTIZ_API_KEY", "").strip()
    if env_key:
        return _RedactedSecret(env_key)
    failed = False
    out = ""
    try:
        out = subprocess.check_output(
            [
                "docker",
                "exec",
                "-i",
                "postiz-postgres",
                "psql",
                "-U",
                "postiz-user",
                "-d",
                "postiz-db-local",
                "-t",
                "-A",
                "-c",
                'SELECT "apiKey" FROM "Organization" LIMIT 1;',
            ],
            text=True,
            timeout=10,
        ).strip()
    except Exception:
        failed = True
    if failed:
        raise RuntimeError("Failed to query Postiz Organization apiKey via postiz-postgres")
    if not out:
        raise RuntimeError("Could not resolve Postiz Organization apiKey via env or postiz-postgres")
    return _RedactedSecret(out.splitlines()[0].strip())


CUID_SAFE_RE = re.compile(r"\A[A-Za-z0-9_-]{4,64}\Z")
ISO_SQL_SAFE_RE = re.compile(
    r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})\Z"
)


def parse_postiz_utc_datetime(iso_str: str) -> datetime:
    """Strictly validate ISO-8601 timestamp syntax (blocking Python 3.11+ separator quirks) and normalize to UTC."""
    if not isinstance(iso_str, str) or not ISO_SQL_SAFE_RE.match(iso_str):
        raise ValueError(f"Invalid ISO-8601 UTC/offset timestamp format: {iso_str!r}")
    dt_parsed = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    if dt_parsed.tzinfo is None:
        raise ValueError(f"Timezone-naive timestamp not permitted: {iso_str!r}")
    return dt_parsed.astimezone(timezone.utc)


@dataclass
class PostizUploadProbe:
    status_code: int
    content_type: str
    content_length: int
    width: int
    height: int
    duration_s: float


class PostizReadOnlyClient:
    """Strictly read-only HTTP GET/HEAD + read-only DB attachment/count inspector for Postiz."""

    def __init__(
        self,
        base_url: str,
        api_key: _RedactedSecret,
        attachments_hook: Callable[[list[str]], dict[str, list[dict[str, Any]]]] | None = None,
        queue_counts_hook: Callable[[str, str], dict[str, int]] | None = None,
        temp_download_dir: Path | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._attachments_hook = attachments_hook
        self._queue_counts_hook = queue_counts_hook
        self._temp_download_dir = temp_download_dir
        self._upload_probe_cache: dict[str, PostizUploadProbe] = {}

    def _scrub_secret(self, msg: str) -> str:
        return scrub_secret_text(msg, self._api_key)

    def request_raw(self, method: str, path_or_url: str, include_auth: bool = True) -> tuple[int, dict[str, str], bytes]:
        upper_m = method.upper().strip()
        if upper_m not in {"GET", "HEAD"}:
            raise PermissionError(f"PostizReadOnlyClient forbids mutating HTTP method: {upper_m}")

        if path_or_url.lower().startswith(("http://", "https://")):
            parsed = urllib.parse.urlparse(path_or_url)
            base_parsed = urllib.parse.urlparse(self.base_url)
            if parsed.hostname in {"localhost", "127.0.0.1"} and parsed.netloc != base_parsed.netloc:
                url = urllib.parse.urlunparse(
                    (base_parsed.scheme, base_parsed.netloc, parsed.path, parsed.params, parsed.query, parsed.fragment)
                )
            else:
                url = path_or_url
        else:
            url = f"{self.base_url}/{path_or_url.lstrip('/')}"

        headers: dict[str, str] = {}
        if include_auth:
            # Postiz PublicAuthMiddleware expects raw apiKey in Authorization (NO 'Bearer ' prefix).
            headers["Authorization"] = self._api_key.reveal()

        req = urllib.request.Request(url, method=upper_m, headers=headers)
        clean_err: Exception | None = None
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                status = int(resp.status)
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body = resp.read() if upper_m == "GET" else b""
                return status, resp_headers, body
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read(1024).decode("utf-8", errors="ignore")[:600]
            except Exception:
                err_body = ""
            try:
                exc.close()
            except Exception:
                pass
            s_url = self._scrub_secret(str(exc.url or url))
            s_msg = self._scrub_secret(str(exc.msg or f"HTTP {exc.code}"))
            s_body = self._scrub_secret(err_body)
            clean_err = urllib.error.HTTPError(
                url=s_url,
                code=int(exc.code),
                msg=s_msg,
                hdrs=email.message.Message(),
                fp=io.BytesIO(s_body.encode("utf-8")),
            )
        except Exception as exc:
            clean_err = urllib.error.URLError(self._scrub_secret(f"{type(exc).__name__}: {exc}"))

        if clean_err is not None:
            clean_err.__cause__ = None
            clean_err.__context__ = None
            raise clean_err
        raise AssertionError("Unreachable")

    def get_json(self, api_path: str) -> Any:
        s_path = self._scrub_secret(api_path)
        status, _, body = self.request_raw("GET", api_path, include_auth=True)
        assert status == 200, f"Expected HTTP 200 on GET {s_path}, got {status}"

        utf8_err: ValueError | None = None
        decoded = ""
        try:
            decoded = body.decode("utf-8")
        except UnicodeDecodeError:
            utf8_err = ValueError(f"Invalid UTF-8 response on GET {s_path}")
        if utf8_err is not None:
            utf8_err.__cause__ = None
            utf8_err.__context__ = None
            raise utf8_err

        json_err: json.JSONDecodeError | None = None
        parsed: Any = None
        try:
            parsed = json.loads(decoded)
        except json.JSONDecodeError as exc:
            s_msg = self._scrub_secret(exc.msg)
            s_doc = self._scrub_secret(exc.doc[:600])
            json_err = json.JSONDecodeError(s_msg, s_doc, min(exc.pos, len(s_doc)))
        if json_err is not None:
            json_err.__cause__ = None
            json_err.__context__ = None
            raise json_err
        return parsed

    def is_connected(self) -> dict[str, Any]:
        return self.get_json("/api/public/v1/is-connected")

    def get_integrations(self) -> list[dict[str, Any]]:
        data = self.get_json("/api/public/v1/integrations")
        assert isinstance(data, list), f"Expected list from GET /integrations, got {type(data).__name__}"
        return data

    def get_posts(self, start_iso: str, end_iso: str) -> dict[str, Any]:
        qs = urllib.parse.urlencode({"startDate": start_iso, "endDate": end_iso})
        data = self.get_json(f"/api/public/v1/posts?{qs}")
        assert isinstance(data, dict) and isinstance(data.get("posts"), list), (
            f"Unexpected GET /posts payload shape: {type(data).__name__}"
        )
        return data

    def get_media(self, page: int = 1) -> dict[str, Any]:
        if isinstance(page, bool) or not isinstance(page, int) or page < 1:
            raise ValueError(f"Invalid Postiz media page (must be int >= 1): {page!r}")
        qs = urllib.parse.urlencode({"page": page})
        data = self.get_json(f"/api/public/v1/media?{qs}")
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError(
                self._scrub_secret(f"Unexpected GET /media?page={page} payload shape: {type(data).__name__}")
            )
        return data

    def iter_all_media_pages(self, max_pages: int = 100) -> list[dict[str, Any]]:
        """Fetch all Postiz media pages with a strict upper bound (max_pages) and empty-page early exit."""
        if isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < 1:
            raise ValueError(f"Invalid max_pages: {max_pages!r}")
        first = self.get_media(1)
        raw_pages = first.get("pages", 1)
        if isinstance(raw_pages, bool) or not isinstance(raw_pages, int):
            try:
                total_pages = int(raw_pages or 1)
            except (TypeError, ValueError) as exc:
                raise ValueError(self._scrub_secret(f"Invalid media pages count: {raw_pages!r}")) from None
        else:
            total_pages = raw_pages
        if total_pages < 1:
            total_pages = 1
        if total_pages > max_pages:
            raise ValueError(
                f"Postiz GET /media reported {total_pages} pages, exceeding safety cap max_pages={max_pages}"
            )
        pages_list: list[dict[str, Any]] = [first]
        for page_idx in range(2, total_pages + 1):
            extra = self.get_media(page_idx)
            pages_list.append(extra)
            if not extra.get("results"):
                break
        return pages_list

    def get_media_status(self, media_id: str) -> dict[str, Any]:
        safe_id = urllib.parse.quote(media_id, safe="")
        data = self.get_json(f"/api/public/v1/media/{safe_id}/status")
        if not isinstance(data, dict):
            raise ValueError(self._scrub_secret(f"Unexpected media status shape: {type(data).__name__}"))
        return data

    def probe_upload_url(self, upload_url: str) -> PostizUploadProbe:
        if upload_url in self._upload_probe_cache:
            return self._upload_probe_cache[upload_url]

        s_upload_url = self._scrub_secret(upload_url)
        h_status, h_headers, _ = self.request_raw("HEAD", upload_url, include_auth=False)
        assert h_status == 200, f"HEAD {s_upload_url} returned {h_status}"

        g_status, g_headers, body = self.request_raw("GET", upload_url, include_auth=False)
        assert g_status == 200 and len(body) > 0, f"GET {s_upload_url} returned {g_status} ({len(body)} bytes)"

        import tempfile

        if self._temp_download_dir is not None:
            self._temp_download_dir.mkdir(parents=True, exist_ok=True)
            dl_path = self._temp_download_dir / f"postiz_probe_{hashlib.sha256(upload_url.encode()).hexdigest()[:12]}.mp4"
            dl_path.write_bytes(body)
            probe = probe_media_json(dl_path)
        else:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
                tf.write(body)
                tmp_p = Path(tf.name)
            try:
                probe = probe_media_json(tmp_p)
            finally:
                tmp_p.unlink(missing_ok=True)

        v_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
        assert v_streams, f"Uploaded Postiz media lacks video stream: {s_upload_url}"
        vs = v_streams[0]
        dur = float(probe.get("format", {}).get("duration") or vs.get("duration") or 0.0)
        res = PostizUploadProbe(
            status_code=h_status,
            content_type=h_headers.get("content-type", g_headers.get("content-type", "")),
            content_length=int(h_headers.get("content-length") or len(body)),
            width=int(vs.get("width", 0)),
            height=int(vs.get("height", 0)),
            duration_s=dur,
        )
        self._upload_probe_cache[upload_url] = res
        return res

    def get_post_attachments(self, post_ids: list[str]) -> dict[str, list[dict[str, Any]]]:
        """Inspect per-post media attachments (since GET /posts omits Post.image)."""
        if not post_ids:
            return {}
        for pid in post_ids:
            if not isinstance(pid, str) or not CUID_SAFE_RE.match(pid):
                raise ValueError(f"Unsafe post ID format: {pid!r}")

        if self._attachments_hook is not None:
            return self._attachments_hook(post_ids)

        quoted_ids = ",".join(f"'{pid}'" for pid in post_ids)
        sql = (
            f'SELECT id, COALESCE(image, \'[]\') FROM "Post" '
            f'WHERE "deletedAt" IS NULL AND id IN ({quoted_ids});'
        )
        out = subprocess.check_output(
            [
                "docker",
                "exec",
                "-i",
                "postiz-postgres",
                "psql",
                "-U",
                "postiz-user",
                "-d",
                "postiz-db-local",
                "-t",
                "-A",
                "-F",
                "\t",
                "-c",
                sql,
            ],
            text=True,
            timeout=10,
        )
        mapping: dict[str, list[dict[str, Any]]] = {}
        for line in out.splitlines():
            if not line.strip() or "\t" not in line:
                continue
            pid, raw_img = line.split("\t", 1)
            parsed = json.loads(raw_img) if raw_img.strip() else []
            mapping[pid.strip()] = parsed if isinstance(parsed, list) else []
        return mapping

    def get_campaign_queue_counts(self, start_iso: str, end_iso: str) -> dict[str, int]:
        """Return both HTTP root post count and PostgreSQL root + child QUEUE row counts."""
        # Validate ISO timestamp syntax strictly BEFORE hooks or HTTP/SQL calls (blocking Python 3.11+ ' separator)
        start_utc = parse_postiz_utc_datetime(start_iso)
        end_utc = parse_postiz_utc_datetime(end_iso)
        safe_start_sql = start_utc.isoformat()
        safe_end_sql = end_utc.isoformat()

        http_posts = self.get_posts(start_iso, end_iso)["posts"]
        http_queued = [p for p in http_posts if p.get("state") == "QUEUE" and p.get("error") is None]
        if self._queue_counts_hook is not None:
            counts = dict(self._queue_counts_hook(start_iso, end_iso))
            counts["http_root_posts"] = len(http_queued)
            return counts

        sql = (
            "SELECT "
            "COUNT(*), "
            'COUNT(*) FILTER (WHERE "parentPostId" IS NULL), '
            'COUNT(*) FILTER (WHERE "parentPostId" IS NOT NULL) '
            'FROM "Post" '
            'WHERE "deletedAt" IS NULL AND state = \'QUEUE\' '
            f"AND \"publishDate\" >= '{safe_start_sql}'::timestamptz "
            f"AND \"publishDate\" <= '{safe_end_sql}'::timestamptz;"
        )
        out = subprocess.check_output(
            [
                "docker",
                "exec",
                "-i",
                "postiz-postgres",
                "psql",
                "-U",
                "postiz-user",
                "-d",
                "postiz-db-local",
                "-t",
                "-A",
                "-F",
                "|",
                "-c",
                sql,
            ],
            text=True,
            timeout=10,
        ).strip()
        total_s, root_s, child_s = out.split("|")
        return {
            "http_root_posts": len(http_queued),
            "total_queued_rows": int(total_s),
            "root_queued_rows": int(root_s),
            "child_thread_rows": int(child_s),
        }


def normalize_manifest_post_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Normalize a post entry in postiz_schedule_manifest.json across minor field-name variants."""
    integ = entry.get("integration", {}) if isinstance(entry.get("integration"), dict) else {}
    channel = (
        entry.get("channel")
        or entry.get("platform")
        or entry.get("provider")
        or entry.get("providerIdentifier")
        or integ.get("providerIdentifier")
        or integ.get("identifier")
        or ""
    )
    integration_id = (
        entry.get("integration_id")
        or entry.get("integrationId")
        or integ.get("id")
        or ""
    )
    publish_date = entry.get("publish_date") or entry.get("publishDate") or ""
    post_id = entry.get("id") or entry.get("post_id") or entry.get("postId") or ""
    return {
        "id": str(post_id),
        "channel": str(channel).lower().strip(),
        "integration_id": str(integration_id).strip(),
        "publish_date": str(publish_date).strip(),
        "state": str(entry.get("state", "")).strip(),
        "content": entry.get("content", ""),
        "settings": parse_postiz_settings(entry.get("settings")),
    }


def validate_postiz_schedule_end_to_end(
    out_root: Path,
    postiz_client: PostizReadOnlyClient,
    voice_profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate F15 & F16 across postiz_schedule_manifest.json and live/mock Postiz GET endpoints."""
    sched_dir = out_root / "07_postiz_schedule"
    manifest_path = sched_dir / "postiz_schedule_manifest.json"
    report_path = sched_dir / "POSTIZ_SCHEDULE_REPORT.md"
    assert manifest_path.exists(), f"Missing postiz_schedule_manifest.json: {manifest_path}"
    assert report_path.exists() and report_path.stat().st_size > 50, (
        f"Missing or empty POSTIZ_SCHEDULE_REPORT.md: {report_path}"
    )

    manifest = load_json_file(manifest_path)
    assert manifest.get("scheduled_date") == "2026-11-27", (
        f"Expected scheduled_date '2026-11-27', got {manifest.get('scheduled_date')!r}"
    )
    assert manifest.get("verified_via_get_api") is True, "verified_via_get_api must be True"

    up_media = manifest.get("uploaded_media")
    assert isinstance(up_media, dict), "uploaded_media must be a dict"
    media_id = str(up_media.get("id", "")).strip()
    media_path = str(up_media.get("path", "")).strip()
    assert media_id and media_path.lower().endswith(".mp4"), (
        f"Invalid uploaded_media entry: {up_media!r}"
    )

    raw_posts = manifest.get("posts")
    assert isinstance(raw_posts, list) and len(raw_posts) == 3, (
        f"Expected exactly 3 scheduled posts in manifest, got {len(raw_posts) if isinstance(raw_posts, list) else type(raw_posts)}"
    )
    norm_manifest_posts = [normalize_manifest_post_entry(p) for p in raw_posts]

    manifest_by_channel: dict[str, dict[str, Any]] = {}
    manifest_utc_by_channel: dict[str, datetime] = {}
    for mp in norm_manifest_posts:
        ch = mp["channel"]
        assert ch in CANONICAL_POSTIZ_CHANNELS, f"Unexpected channel in manifest: {ch!r}"
        assert mp["integration_id"] == CANONICAL_POSTIZ_CHANNELS[ch], (
            f"Channel {ch} integration_id mismatch: {mp['integration_id']!r}"
        )
        try:
            dt_utc = parse_postiz_utc_datetime(mp["publish_date"])
        except ValueError as exc:
            raise AssertionError(
                f"Channel {ch} invalid publish_date for 2026-11-27: {mp['publish_date']!r} ({exc})"
            ) from None
        assert dt_utc.strftime("%Y-%m-%d") == "2026-11-27", (
            f"Channel {ch} UTC publish_date not on 2026-11-27: {mp['publish_date']!r} (UTC={dt_utc.isoformat()})"
        )
        assert dt_utc.weekday() == 4, f"2026-11-27 must be Friday (weekday=4), got {dt_utc.weekday()}"
        assert mp["state"] == "QUEUE", f"Channel {ch} state must be 'QUEUE', got {mp['state']!r}"
        dto_errs = validate_platform_post_dto(ch, mp["content"], mp["settings"], voice_profile=voice_profile)
        assert not dto_errs, f"Manifest copy/DTO errors on {ch}: {dto_errs}"
        manifest_by_channel[ch] = mp
        manifest_utc_by_channel[ch] = dt_utc

    assert set(manifest_by_channel.keys()) == {"youtube", "x", "linkedin"}, (
        f"Manifest missing channels: {set(manifest_by_channel.keys())}"
    )
    assert len(set(manifest_utc_by_channel.values())) == 3, (
        "All 3 channels must have distinct platform-tailored timestamps (3-call rule): "
        f"{[mp['publish_date'] for mp in norm_manifest_posts]}"
    )

    # Live / Mock Postiz verification
    conn = postiz_client.is_connected()
    assert conn, "Postiz /is-connected check returned empty response"

    integrations = postiz_client.get_integrations()
    integ_map = {(str(i.get("id")), str(i.get("identifier"))): i for i in integrations}
    for ch, expected_id in CANONICAL_POSTIZ_CHANNELS.items():
        assert (expected_id, ch) in integ_map, f"Missing active Postiz integration for ({expected_id}, {ch})"
        assert integ_map[(expected_id, ch)].get("disabled") is False, f"Integration {ch} is disabled"

    api_posts_resp = postiz_client.get_posts("2026-11-27T00:00:00.000Z", "2026-11-27T23:59:59.999Z")
    api_posts = api_posts_resp["posts"]

    def _is_nov27_api_post(post_item: dict[str, Any]) -> bool:
        raw_pd = str(post_item.get("publishDate", "")).strip()
        if raw_pd.startswith("2026-11-27T"):
            return True
        try:
            return parse_postiz_utc_datetime(raw_pd).strftime("%Y-%m-%d") == "2026-11-27"
        except ValueError:
            return False

    nov27_channel_posts = [
        p
        for p in api_posts
        if isinstance(p.get("integration"), dict)
        and p["integration"].get("providerIdentifier") in CANONICAL_POSTIZ_CHANNELS
        and _is_nov27_api_post(p)
    ]
    bad_state_posts = [
        p
        for p in nov27_channel_posts
        if p.get("state") in {"ERROR", "DRAFT"} or p.get("error") is not None
    ]
    assert not bad_state_posts, postiz_client._scrub_secret(
        f"Postiz 2026-11-27 schedule contains ERROR/DRAFT post(s): {[p.get('id') for p in bad_state_posts]}"
    )

    teaser_api_posts = [p for p in nov27_channel_posts if p.get("state") == "QUEUE"]
    assert len(teaser_api_posts) == 3, (
        f"Expected exactly 3 QUEUE posts on 2026-11-27 via GET /posts (0 duplicates), found {len(teaser_api_posts)}"
    )

    api_by_channel: dict[str, dict[str, Any]] = {}
    api_utc_by_channel: dict[str, datetime] = {}
    for ap in teaser_api_posts:
        ch = ap["integration"]["providerIdentifier"]
        assert ap["integration"]["id"] == CANONICAL_POSTIZ_CHANNELS[ch], postiz_client._scrub_secret(
            f"API post integration ID mismatch on {ch}: {ap['integration']}"
        )
        assert ap.get("error") is None, postiz_client._scrub_secret(
            f"API post on {ch} has non-null error: {ap.get('error')}"
        )
        try:
            ap_utc = parse_postiz_utc_datetime(str(ap.get("publishDate", "")).strip())
        except ValueError as exc:
            raise AssertionError(
                postiz_client._scrub_secret(f"Invalid API publishDate on {ch}: {ap.get('publishDate')!r} ({exc})")
            ) from None
        assert ap_utc.strftime("%Y-%m-%d") == "2026-11-27" and ap_utc.weekday() == 4, (
            f"API post on {ch} UTC publishDate is not Friday 2026-11-27: {ap.get('publishDate')!r}"
        )
        dto_errs = validate_platform_post_dto(
            ch, ap.get("content", ""), ap.get("settings"), voice_profile=voice_profile
        )
        assert not dto_errs, f"Live Postiz GET /posts copy/DTO errors on {ch}: {dto_errs}"
        api_by_channel[ch] = ap
        api_utc_by_channel[ch] = ap_utc

    assert set(api_by_channel.keys()) == {"youtube", "x", "linkedin"}, (
        f"GET /posts on 2026-11-27 missing channels: {set(api_by_channel.keys())}"
    )
    api_utc_instants = [api_utc_by_channel[ch] for ch in ("youtube", "x", "linkedin")]
    assert len(set(api_utc_instants)) == 3, (
        "Live Postiz GET /posts timestamps are identical across channels (single-call flatten bug): "
        f"{[api_by_channel[ch]['publishDate'] for ch in ('youtube', 'x', 'linkedin')]}"
    )

    for ch in ("youtube", "x", "linkedin"):
        mp_ch = manifest_by_channel[ch]
        ap_ch = api_by_channel[ch]
        assert mp_ch["content"].strip() == str(ap_ch.get("content", "")).strip(), (
            f"Manifest vs live Postiz content drift on {ch}"
        )
        mp_utc = manifest_utc_by_channel[ch]
        ap_utc = api_utc_by_channel[ch]
        assert abs((mp_utc - ap_utc).total_seconds()) < 60.0, (
            f"Manifest vs live Postiz publishDate UTC drift on {ch}: "
            f"{mp_ch['publish_date']!r} ({mp_utc.isoformat()}) != "
            f"{ap_ch.get('publishDate')!r} ({ap_utc.isoformat()})"
        )

    # Media verification via /media/{id}/status + /uploads/... probe + Post.image attachments
    media_status = postiz_client.get_media_status(media_id)
    s_media_status = postiz_client._scrub_secret(repr(media_status))
    assert media_status.get("status") == "ready", f"Postiz media {media_id} not ready: {s_media_status}"
    status_path_str = str(media_status.get("path", "")).strip()
    assert status_path_str.lower().endswith(".mp4"), (
        f"Postiz media path is not .mp4: {s_media_status}"
    )

    upload_probe = postiz_client.probe_upload_url(media_path)
    assert upload_probe.width == 1080 and upload_probe.height == 1440, (
        f"Uploaded Postiz MP4 dimensions {upload_probe.width}x{upload_probe.height} != 1080x1440"
    )
    assert 19.95 <= upload_probe.duration_s <= 30.05, (
        f"Uploaded Postiz MP4 duration {upload_probe.duration_s:.3f}s outside [20.0, 30.0]s"
    )

    expected_filenames = {
        urllib.parse.urlparse(media_path).path.rstrip("/").split("/")[-1],
        urllib.parse.urlparse(status_path_str).path.rstrip("/").split("/")[-1],
    } - {""}

    post_ids = [api_by_channel[ch]["id"] for ch in ("youtube", "x", "linkedin")]
    attachments = postiz_client.get_post_attachments(post_ids)
    for pid in post_ids:
        att_list = attachments.get(pid, [])
        assert att_list and any(str(a.get("path", "")).lower().endswith(".mp4") for a in att_list), (
            f"Post {pid} missing attached .mp4 in Post.image: {att_list!r}"
        )
        assert len(att_list) == 1, (
            f"Post {pid} expected exactly 1 media attachment in Post.image, got {len(att_list)}: {att_list!r}"
        )
        att = att_list[0]
        att_id = str(att.get("id", "")).strip()
        att_path = str(att.get("path", "")).strip()
        att_fname = urllib.parse.urlparse(att_path).path.rstrip("/").split("/")[-1]
        if att_id:
            assert att_id == media_id, (
                f"Post {pid} attached media id {att_id!r} != uploaded_media.id {media_id!r}"
            )
        assert att_fname and att_fname in expected_filenames, (
            f"Post {pid} attached media path {att_path!r} does not match uploaded_media {sorted(expected_filenames)}"
        )

    return {
        "manifest": manifest,
        "manifest_by_channel": manifest_by_channel,
        "api_by_channel": api_by_channel,
        "upload_probe": upload_probe,
    }


def validate_campaign_queue_non_regression(postiz_client: PostizReadOnlyClient) -> dict[str, Any]:
    """Validate S6 Monday Nov 30+ existing campaign queue non-regression (>=20 HTTP root & >=50 total QUEUE rows)."""
    start_iso = "2026-11-30T00:00:00.000Z"
    end_iso = "2026-12-31T23:59:59.999Z"
    posts = postiz_client.get_posts(start_iso, end_iso)["posts"]
    non_queue_posts = [p for p in posts if p.get("state") in {"DRAFT", "ERROR"} or p.get("error") is not None]
    assert not non_queue_posts, (
        f"Campaign queue on Nov 30+ contains DRAFT/ERROR post(s): {[p.get('id') for p in non_queue_posts]}"
    )

    queued_roots = [p for p in posts if p.get("state") == "QUEUE" and p.get("error") is None]
    x_roots = [
        p
        for p in queued_roots
        if isinstance(p.get("integration"), dict) and p["integration"].get("providerIdentifier") == "x"
    ]
    li_roots = [
        p
        for p in queued_roots
        if isinstance(p.get("integration"), dict) and p["integration"].get("providerIdentifier") == "linkedin"
    ]

    assert len(queued_roots) >= 20, f"Expected >=20 root QUEUE posts on Nov 30+, got {len(queued_roots)}"
    assert len(x_roots) >= 13, f"Expected >=13 X root QUEUE posts, got {len(x_roots)}"
    assert len(li_roots) >= 7, f"Expected >=7 LinkedIn root QUEUE posts, got {len(li_roots)}"

    counts = postiz_client.get_campaign_queue_counts(start_iso, end_iso)
    assert counts["total_queued_rows"] >= 50, f"Expected >=50 total QUEUE rows, got {counts}"
    assert counts["root_queued_rows"] >= 20, f"Expected >=20 root QUEUE rows, got {counts}"
    assert counts["child_thread_rows"] >= 30, f"Expected >=30 child thread QUEUE rows, got {counts}"

    r5_hits = scan_text_for_r5(json.dumps(posts))
    assert r5_hits == [], redact_r5_text(f"R5 violation in Nov 30+ campaign posts: {r5_hits}")
    return {
        "http_queued_roots": len(queued_roots),
        "x_roots": len(x_roots),
        "linkedin_roots": len(li_roots),
        "counts": counts,
    }


# ---------------------------------------------------------------------------
# Feature-Specific Opaque-Box Validators (F1, F2, F5..F12, F14, Ordering)
# ---------------------------------------------------------------------------
def validate_envato_session(out_root: Path) -> dict[str, Any]:
    """Validate F1 envato_session_status.json and envato_session_report.md."""
    env_dir = out_root / "00_envato_session_and_lookbook"
    status_path = env_dir / "envato_session_status.json"
    report_path = env_dir / "envato_session_report.md"
    assert status_path.exists(), f"Missing envato_session_status.json: {status_path}"
    assert report_path.exists() and report_path.stat().st_size > 40, (
        f"Missing or empty envato_session_report.md: {report_path}"
    )
    assert not scan_text_for_r5(report_path.read_text(encoding="utf-8")), (
        "R5 violation in envato_session_report.md"
    )

    data = load_json_file(status_path)
    checked = data.get("checked_at_utc")
    assert isinstance(checked, str) and checked.strip(), "checked_at_utc must be non-empty ISO string"
    datetime.fromisoformat(checked.replace("Z", "+00:00"))

    prof = str(data.get("profile_dir", "")).replace("\\", "/").rstrip("/")
    assert prof.endswith("data/browser_profile/envato_elements"), (
        f"Unexpected profile_dir: {data.get('profile_dir')!r}"
    )

    for b_key in ("cookies_present", "cookies_unexpired", "session_active", "relogin_required"):
        assert isinstance(data.get(b_key), bool), f"{b_key} must be bool, got {data.get(b_key)!r}"

    assert data["relogin_required"] == (not data["session_active"]), (
        f"relogin_required ({data['relogin_required']}) != not session_active ({data['session_active']})"
    )
    if not data["cookies_present"]:
        assert data["session_active"] is False, "session_active cannot be True when cookies_present is False"

    vm = data.get("verification_method")
    assert isinstance(vm, str) and len(vm.strip()) >= 5, f"Invalid verification_method: {vm!r}"

    benchmarks = data.get("reference_benchmarks")
    assert isinstance(benchmarks, list) and len(benchmarks) >= 3, (
        f"Expected >= 3 reference_benchmarks, got {benchmarks!r}"
    )
    urls_concat = " ".join(str(b.get("url", "")) for b in benchmarks if isinstance(b, dict))
    for req_uuid in ENVATO_REFERENCE_UUIDS:
        assert req_uuid in urls_concat, f"Missing Envato reference benchmark UUID {req_uuid} in {urls_concat}"

    for idx, b in enumerate(benchmarks):
        assert isinstance(b, dict), f"Benchmark {idx} must be dict"
        assert str(b.get("url", "")).startswith("https://app.envato.com/"), (
            f"Benchmark {idx} invalid URL: {b.get('url')!r}"
        )
        assert isinstance(b.get("title"), str) and b["title"].strip(), f"Benchmark {idx} missing title"
        assert float(b.get("duration_s", 0)) > 0.0, f"Benchmark {idx} duration_s must be > 0"
        assert float(b.get("estimated_bpm", 0)) > 0.0, f"Benchmark {idx} estimated_bpm must be > 0"
        assert isinstance(b.get("cut_cadence_summary"), str) and b["cut_cadence_summary"].strip(), (
            f"Benchmark {idx} missing cut_cadence_summary"
        )

    return data


def validate_candidate_lookbook(out_root: Path) -> dict[str, Any]:
    """Validate F2 candidate_lookbook_manifest.json and lookbook_previews/."""
    env_dir = out_root / "00_envato_session_and_lookbook"
    manifest_path = env_dir / "candidate_lookbook_manifest.json"
    previews_dir = env_dir / "lookbook_previews"
    assert manifest_path.exists(), f"Missing candidate_lookbook_manifest.json: {manifest_path}"
    assert previews_dir.exists() and previews_dir.is_dir(), f"Missing lookbook_previews/: {previews_dir}"

    manifest = load_json_file(manifest_path)
    assert manifest.get("aep_or_mogrt_used_in_cut") is False, (
        f"aep_or_mogrt_used_in_cut must be strictly False, got {manifest.get('aep_or_mogrt_used_in_cut')!r}"
    )
    shortcut_hits = find_forbidden_shortcuts_in_manifest(manifest, "candidate_lookbook_manifest.json")
    assert not shortcut_hits, (
        f"Forbidden .aep/.mogrt, AudioJungle, or voiceover shortcut in candidate_lookbook_manifest.json: {shortcut_hits}"
    )

    candidates = manifest.get("candidates")
    assert isinstance(candidates, list) and len(candidates) >= 1, "candidates must be a non-empty list"

    for idx, cand in enumerate(candidates):
        assert isinstance(cand, dict), f"Candidate {idx} must be a dict"
        raw_prev = extract_lookbook_preview_path_str(cand)
        assert not raw_prev.lower().endswith((".aep", ".mogrt")), (
            f"Candidate {idx} preview cannot be .aep/.mogrt: {raw_prev}"
        )
        prev_file = resolve_manifest_path(raw_prev, manifest_path, out_root)
        assert prev_file.exists() and prev_file.is_file() and prev_file.stat().st_size > 0, (
            f"Candidate {idx} preview file missing or empty: {prev_file}"
        )
        assert "lookbook_previews" in prev_file.parts, (
            f"Candidate {idx} preview must reside under lookbook_previews/: {prev_file}"
        )

    forbidden_files = [
        p for p in env_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".aep", ".mogrt"}
    ]
    assert not forbidden_files, f"Forbidden .aep/.mogrt files found in lookbook dir: {forbidden_files}"
    return manifest


def validate_ai_video_manifest(out_root: Path) -> dict[str, Any]:
    """Validate F5 ai_video_manifest.json and 1-2 1080x1440 (3:4) AI video clips."""
    manifest_path = out_root / "03_raw_and_generated_assets" / "ai_video" / "ai_video_manifest.json"
    assert manifest_path.exists(), f"Missing ai_video_manifest.json: {manifest_path}"
    manifest = load_json_file(manifest_path)

    clips = manifest.get("clips")
    assert isinstance(clips, list) and 1 <= len(clips) <= 2, (
        f"Expected 1 or 2 AI video clips, got {len(clips) if isinstance(clips, list) else type(clips)}"
    )

    for idx, clip in enumerate(clips):
        assert isinstance(clip, dict), f"AI clip {idx} must be dict"
        assert isinstance(clip.get("clip_id"), str) and clip["clip_id"].strip(), f"Clip {idx} missing clip_id"
        model = str(clip.get("model", "")).strip()
        assert model and ("veo" in model.lower() or "fallback" in json.dumps(clip).lower()), (
            f"Clip {idx} unexpected AI video model: {model!r}"
        )
        gcp_proj = str(clip.get("gcp_project", "")).strip()
        assert gcp_proj, f"Clip {idx} missing gcp_project"
        assert not scan_text_for_r5(gcp_proj), f"Clip {idx} gcp_project violates R5 firewall"

        assert int(clip.get("width", 0)) == 1080 and int(clip.get("height", 0)) == 1440, (
            f"Clip {idx} manifest dimensions {clip.get('width')}x{clip.get('height')} != 1080x1440"
        )
        assert float(clip.get("duration_s", 0.0)) > 0.0, f"Clip {idx} duration_s must be > 0"
        assert float(clip.get("fps", 0.0)) > 0.0, f"Clip {idx} fps must be > 0"

        clip_file = resolve_manifest_path(clip.get("path", ""), manifest_path, out_root)
        assert clip_file.exists() and clip_file.suffix.lower() == ".mp4", (
            f"Clip {idx} .mp4 missing: {clip_file}"
        )
        rc, err = verify_clean_decode(clip_file)
        assert rc == 0 and not err, f"AI clip {clip_file.name} decode error: {err}"
        probe = probe_media_json(clip_file)
        v_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
        assert v_streams, f"AI clip {clip_file.name} lacks video stream"
        vs = v_streams[0]
        assert int(vs.get("width", 0)) == 1080 and int(vs.get("height", 0)) == 1440, (
            f"AI clip {clip_file.name} ffprobe dimensions {vs.get('width')}x{vs.get('height')} != 1080x1440"
        )

    return manifest


def validate_stock_and_3d_manifest(out_root: Path) -> dict[str, Any]:
    """Validate F6 asset_manifest.json, .glb binary headers, and zero .aep/.mogrt/AudioJungle files."""
    assets_root = out_root / "03_raw_and_generated_assets"
    manifest_path = assets_root / "stock_and_3d" / "asset_manifest.json"
    assert manifest_path.exists(), f"Missing asset_manifest.json: {manifest_path}"
    manifest = load_json_file(manifest_path)

    for req_list_key in ("models_3d", "stock_assets", "textures_pbr", "tech_icons", "envato_raw_assets"):
        assert isinstance(manifest.get(req_list_key), list), f"{req_list_key} must be a list"

    assert len(manifest["models_3d"]) >= 1, "models_3d must be non-empty"
    assert len(manifest["stock_assets"]) >= 1, "stock_assets must be non-empty"

    for m_entry in manifest["models_3d"]:
        raw_p = extract_asset_path_str(m_entry)
        p = resolve_manifest_path(raw_p, manifest_path, out_root)
        assert p.exists() and p.suffix.lower() in {".glb", ".gltf"}, f"Invalid 3D model path: {p}"
        if p.suffix.lower() == ".glb":
            header = p.read_bytes()[:12]
            assert len(header) == 12 and header[:4] == b"glTF", (
                f"Invalid glTF binary (.glb) magic header in {p.name}: {header[:4]!r}"
            )

    for cat_key in ("models_3d", "stock_assets", "textures_pbr", "tech_icons", "envato_raw_assets"):
        for entry in manifest[cat_key]:
            raw_p = extract_asset_path_str(entry)
            lower_raw = raw_p.lower().replace("\\", "/")
            assert not lower_raw.endswith((".aep", ".mogrt")), (
                f"Forbidden .aep/.mogrt template in {cat_key}: {raw_p}"
            )
            assert "_quarantine_audiojungle" not in lower_raw and "audiojungle" not in lower_raw, (
                f"Quarantined AudioJungle asset referenced in {cat_key}: {raw_p}"
            )
            p = resolve_manifest_path(raw_p, manifest_path, out_root)
            assert p.exists() and p.is_file() and p.stat().st_size > 0, (
                f"Referenced asset in {cat_key} missing or empty: {p}"
            )
            r5_hits = scan_file_for_r5(p)
            assert not r5_hits, f"R5 violation in {cat_key} asset: {r5_hits}"
            receipt = p.parent / "license_receipt.json"
            if receipt.exists():
                rec_hits = scan_file_for_r5(receipt)
                assert not rec_hits, f"R5 violation in sibling license_receipt.json: {rec_hits}"

    shortcut_hits = find_forbidden_shortcuts_in_manifest(manifest, "asset_manifest.json")
    assert not shortcut_hits, (
        f"Forbidden .aep/.mogrt, AudioJungle, or voiceover shortcut in asset_manifest.json: {shortcut_hits}"
    )

    all_bad_ext = [
        p for p in assets_root.rglob("*") if p.is_file() and p.suffix.lower() in {".aep", ".mogrt"}
    ]
    assert not all_bad_ext, f"Forbidden .aep/.mogrt files under 03_raw_and_generated_assets: {all_bad_ext}"
    return manifest


def validate_platform_plates_manifest(out_root: Path) -> dict[str, Path]:
    """Validate F7 platform_plates_manifest.json covering all 6 canonical portfolio platforms."""
    manifest_path = (
        out_root / "03_raw_and_generated_assets" / "platform_plates" / "platform_plates_manifest.json"
    )
    assert manifest_path.exists(), f"Missing platform_plates_manifest.json: {manifest_path}"
    manifest = load_json_file(manifest_path)
    raw_platforms = manifest.get("platforms")
    assert isinstance(raw_platforms, (dict, list)) and raw_platforms, (
        "platforms must be a non-empty dict or list"
    )

    pairs: list[tuple[str, Any]] = []
    if isinstance(raw_platforms, dict):
        pairs = list(raw_platforms.items())
    else:
        for item in raw_platforms:
            assert isinstance(item, dict), f"Platform list item must be dict: {item!r}"
            p_name = item.get("name") or item.get("platform") or item.get("id") or ""
            pairs.append((str(p_name), item))

    resolved_by_canonical: dict[str, Path] = {}
    for raw_name, val in pairs:
        canon = normalize_platform_name(str(raw_name))
        if canon is None and isinstance(val, dict):
            canon = normalize_platform_name(str(val.get("name") or val.get("platform") or ""))
        assert canon is not None, f"Unrecognized portfolio platform name: {raw_name!r}"
        raw_p = extract_asset_path_str(val)
        plate_path = resolve_manifest_path(raw_p, manifest_path, out_root)
        assert plate_path.exists() and plate_path.is_file(), (
            f"Platform plate missing for {canon}: {plate_path}"
        )
        with Image.open(plate_path) as im:
            w, h = im.size
            assert min(w, h) >= 600, f"Platform plate for {canon} too low-res: {w}x{h}"
            rgb_arr = np.asarray(im.convert("RGB"), dtype=np.float32)
            spatial_std = float(np.max(np.std(rgb_arr, axis=(0, 1))))
            assert spatial_std >= 1.0, f"Platform plate for {canon} is blank/solid color"
        assert not scan_file_for_r5(plate_path), f"R5 violation in platform plate for {canon}"
        resolved_by_canonical[canon] = plate_path

    missing = REQUIRED_CANONICAL_PLATFORMS - set(resolved_by_canonical.keys())
    assert not missing, f"Missing required portfolio platform plates: {sorted(missing)}"
    return resolved_by_canonical


def extract_beat_timestamps(beat_data: dict[str, Any]) -> list[float]:
    for key in (
        "beats",
        "beat_timestamps",
        "beat_times_s",
        "beat_times",
        "beats_s",
        "transients",
        "onset_times",
        "timestamps",
        "downbeats",
    ):
        raw = beat_data.get(key)
        if isinstance(raw, list) and raw:
            out: list[float] = []
            for item in raw:
                if isinstance(item, (int, float)):
                    out.append(float(item))
                elif isinstance(item, dict):
                    for tk in ("time_s", "timestamp_s", "t", "start_s"):
                        if tk in item:
                            out.append(float(item[tk]))
                            break
            if out:
                return out
    raise AssertionError(f"No non-empty beat timestamp array found in beat_timing.json: {list(beat_data.keys())}")


def validate_audio_score_and_beat_grid(out_root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate F8 audio_manifest.json and beat_timing.json (ACE-Step 1.5, ascending beats, 0 VO)."""
    audio_dir = out_root / "04_audio"
    manifest_path = audio_dir / "audio_manifest.json"
    beat_path = audio_dir / "beat_timing.json"
    assert manifest_path.exists(), f"Missing audio_manifest.json: {manifest_path}"
    assert beat_path.exists(), f"Missing beat_timing.json: {beat_path}"

    audio_manifest = load_json_file(manifest_path)
    beat_data = load_json_file(beat_path)

    bgm_engine = str(audio_manifest.get("bgm_engine", ""))
    assert "ace-step" in bgm_engine.lower(), f"Expected ACE-Step-1.5 bgm_engine, got {bgm_engine!r}"
    assert audio_manifest.get("voiceover_present") is False, "voiceover_present must be strictly False"

    combined_dump = (json.dumps(audio_manifest) + " " + json.dumps(beat_data)).lower()
    assert "vo_video_13" not in combined_dump and "voiceovers/" not in combined_dump, (
        "Forbidden voiceover file referenced in 04_audio manifests"
    )
    shortcut_hits = find_forbidden_shortcuts_in_manifest(audio_manifest, "audio_manifest.json") + (
        find_forbidden_shortcuts_in_manifest(beat_data, "beat_timing.json")
    )
    assert not shortcut_hits, f"Forbidden voiceover/AudioJungle/template shortcut in 04_audio: {shortcut_hits}"

    bpm = float(beat_data.get("bpm", 0.0))
    assert 40.0 <= bpm <= 240.0, f"Invalid BPM in beat_timing.json: {bpm}"
    beats = extract_beat_timestamps(beat_data)
    assert len(beats) >= 8, f"Expected >= 8 beat timestamps, got {len(beats)}"
    for i in range(len(beats) - 1):
        assert beats[i] < beats[i + 1], f"Beat timestamps not strictly ascending at {i}: {beats[i]} >= {beats[i+1]}"
    dur = float(audio_manifest.get("duration_s", 25.0))
    assert beats[0] >= 0.0 and beats[-1] <= dur + 0.5, (
        f"Beat timestamps [{beats[0]}, {beats[-1]}] exceed audio duration {dur}s"
    )
    return audio_manifest, beat_data


def validate_audio_master_and_sfx(out_root: Path) -> dict[str, Any]:
    """Validate F9 teaser_master_audio.wav, -14+-2 LUFS, <0 dBTP, clean SFX cues, zero AudioJungle."""
    audio_dir = out_root / "04_audio"
    manifest_path = audio_dir / "audio_manifest.json"
    audio_manifest = load_json_file(manifest_path)

    assert audio_manifest.get("voiceover_present") is False, "voiceover_present must be strictly False"
    assert audio_manifest.get("watermark_free") is True, "watermark_free must be strictly True"
    assert int(audio_manifest.get("sample_rate", 0)) == 48000, "Manifest sample_rate must be 48000"
    assert int(audio_manifest.get("channels", 0)) == 2, "Manifest channels must be 2"

    m_lufs = float(audio_manifest.get("integrated_lufs", 0.0))
    m_tp = float(audio_manifest.get("true_peak_dbtp", 0.0))
    assert -16.0 <= m_lufs <= -12.0, f"Manifest integrated_lufs {m_lufs} outside [-16.0, -12.0]"
    assert m_tp < 0.0, f"Manifest true_peak_dbtp {m_tp} >= 0.0"

    sfx_cues = audio_manifest.get("sfx_cues")
    assert isinstance(sfx_cues, list) and len(sfx_cues) >= 3, "sfx_cues must contain >= 3 timestamped hits"
    dur = float(audio_manifest.get("duration_s", 0.0))
    assert 20.0 <= dur <= 30.0, f"Manifest duration_s {dur} outside [20.0, 30.0]"

    shortcut_hits = find_forbidden_shortcuts_in_manifest(audio_manifest, "audio_manifest.json")
    assert not shortcut_hits, (
        f"Forbidden AudioJungle, voiceover, or template shortcut in audio_manifest.json: {shortcut_hits}"
    )

    for idx, cue in enumerate(sfx_cues):
        assert isinstance(cue, dict), f"SFX cue {idx} must be dict"
        ts = None
        for tk in ("time_s", "timestamp_s", "t", "start_s"):
            if tk in cue and cue[tk] is not None:
                ts = float(cue[tk])
                break
        assert ts is not None and 0.0 <= ts <= dur + 0.1, f"SFX cue {idx} timestamp out of bounds: {cue!r}"

    raw_wav = audio_manifest.get("master_wav_path", "teaser_master_audio.wav")
    wav_path = resolve_manifest_path(raw_wav, manifest_path, out_root)
    canonical_wav = audio_dir / "teaser_master_audio.wav"
    assert canonical_wav.exists(), f"Missing canonical teaser_master_audio.wav: {canonical_wav}"
    assert wav_path.exists(), f"Missing master_wav_path: {wav_path}"

    wav_metrics = validate_master_wav_file(wav_path)
    assert abs(wav_metrics["duration_s"] - dur) <= 0.2, (
        f"WAV duration {wav_metrics['duration_s']:.3f}s != manifest duration_s {dur:.3f}s"
    )
    return wav_metrics


def validate_motion_studio_scenes(out_root: Path) -> list[dict[str, Any]]:
    """Validate F10 bespoke motion-studio 1080x1440 (3:4) scenes and anti-slop cleanliness."""
    scenes_dir = out_root / "05_scenes"
    manifest_path = scenes_dir / "scene_render_manifest.json"
    assert manifest_path.exists(), f"Missing scene_render_manifest.json: {manifest_path}"
    manifest = load_json_file(manifest_path)

    ms_scenes = manifest.get("motion_studio_scenes")
    assert isinstance(ms_scenes, list) and len(ms_scenes) >= 1, (
        "motion_studio_scenes must be a non-empty list"
    )

    scene_code_suffixes = {".html", ".htm", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}

    for idx, entry in enumerate(ms_scenes):
        if isinstance(entry, dict):
            has_explicit_slots = "text_slots" in entry or "visible_text_slots" in entry
            slots = entry.get("text_slots") if "text_slots" in entry else entry.get("visible_text_slots")
            if isinstance(slots, list):
                assert len(slots) <= 2, f"motion-studio scene {idx} exceeds <=2 text slots cap: {len(slots)}"
                for s_val in slots:
                    if isinstance(s_val, str) and s_val.strip():
                        copy_errs = validate_copy_guardrails(s_val)
                        assert not copy_errs, redact_r5_text(
                            f"motion-studio scene {idx} text_slots copy/watermark violation: {copy_errs}"
                        )
                        slop_slot_errs = check_scene_source_anti_slop(json.dumps(s_val))
                        assert not slop_slot_errs, redact_r5_text(
                            f"motion-studio scene {idx} text_slots anti-slop violation: {slop_slot_errs}"
                        )
            for inline_k in ("headline", "editorial_headline", "data_callout"):
                if isinstance(entry.get(inline_k), str) and entry[inline_k].strip():
                    copy_errs = validate_copy_guardrails(entry[inline_k])
                    assert not copy_errs, redact_r5_text(
                        f"motion-studio scene {idx} {inline_k} copy/watermark violation: {copy_errs}"
                    )

            for src_k in ("source_path", "html_path", "script_path", "project_path"):
                if isinstance(entry.get(src_k), str) and entry[src_k].strip():
                    src_target = resolve_manifest_path(entry[src_k], manifest_path, out_root)
                    assert src_target.exists(), f"motion-studio source missing: {src_target}"
                    if src_target.is_dir():
                        dir_files = sorted(
                            p
                            for p in src_target.rglob("*")
                            if p.is_file()
                            and not has_ignored_walk_part(p, src_target)
                            and p.suffix.lower() in scene_code_suffixes
                        )
                        assert dir_files, f"motion-studio project directory contains no scene source files: {src_target}"
                        for df in dir_files:
                            df_text = df.read_text(encoding="utf-8", errors="ignore")
                            slop_issues = check_scene_source_anti_slop(df_text)
                            assert not slop_issues, f"Anti-slop failure in {df.name}: {slop_issues}"
                            if not has_explicit_slots:
                                unmanifested_slots = count_unmanifested_scene_text_slots(df_text)
                                assert unmanifested_slots <= 2, (
                                    f"motion-studio scene {idx} ({df.name}) exceeds <=2 text slots cap: {unmanifested_slots}"
                                )
                    else:
                        file_text = src_target.read_text(encoding="utf-8", errors="ignore")
                        slop_issues = check_scene_source_anti_slop(file_text)
                        assert not slop_issues, f"Anti-slop failure in {src_target.name}: {slop_issues}"
                        if not has_explicit_slots:
                            unmanifested_slots = count_unmanifested_scene_text_slots(file_text)
                            assert unmanifested_slots <= 2, (
                                f"motion-studio scene {idx} ({src_target.name}) exceeds <=2 text slots cap: {unmanifested_slots}"
                            )

        clip_raw = extract_asset_path_str(entry)
        clip_file = resolve_manifest_path(clip_raw, manifest_path, out_root)
        assert clip_file.exists() and clip_file.suffix.lower() in {".mp4", ".mov"}, (
            f"motion-studio rendered clip missing or wrong ext: {clip_file}"
        )
        rc, err = verify_clean_decode(clip_file)
        assert rc == 0 and not err, f"motion-studio clip decode error ({clip_file.name}): {err}"
        probe = probe_media_json(clip_file)
        v_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
        assert v_streams, f"No video stream in motion-studio clip {clip_file.name}"
        vs = v_streams[0]
        assert int(vs.get("width", 0)) == 1080 and int(vs.get("height", 0)) == 1440, (
            f"motion-studio clip {clip_file.name} dimensions {vs.get('width')}x{vs.get('height')} != 1080x1440"
        )

    for src_p in scenes_dir.rglob("*"):
        if not src_p.is_file() or has_ignored_walk_part(src_p, scenes_dir):
            continue
        if src_p.suffix.lower() in scene_code_suffixes or src_p.suffix.lower() == ".ecproj" or src_p.name.lower().endswith(".ecproj.json"):
            issues = check_scene_source_anti_slop(src_p.read_text(encoding="utf-8", errors="ignore"))
            assert not issues, f"Anti-slop violation in scene source {src_p.name}: {issues}"

    return ms_scenes


def validate_effectcraft_scenes(out_root: Path) -> list[dict[str, Any]]:
    """Validate F11 EffectCraft 3:4 .ecproj stages and GPU-rendered 1080x1440 clips."""
    scenes_dir = out_root / "05_scenes"
    manifest_path = scenes_dir / "scene_render_manifest.json"
    assert manifest_path.exists(), f"Missing scene_render_manifest.json: {manifest_path}"
    manifest = load_json_file(manifest_path)

    ec_scenes = manifest.get("effectcraft_scenes")
    assert isinstance(ec_scenes, list) and len(ec_scenes) >= 1, (
        "effectcraft_scenes must be a non-empty list"
    )

    summaries: list[dict[str, Any]] = []
    for idx, entry in enumerate(ec_scenes):
        assert isinstance(entry, dict), f"EffectCraft scene {idx} entry must be dict"
        ecproj_raw = (
            entry.get("ecproj_path")
            or entry.get("project_path")
            or entry.get("source_path")
            or ""
        )
        assert isinstance(ecproj_raw, str) and ecproj_raw.strip(), (
            f"EffectCraft scene {idx} missing ecproj_path/project_path: {entry!r}"
        )
        ecproj_file = resolve_manifest_path(ecproj_raw, manifest_path, out_root)
        assert ecproj_file.exists(), f"EffectCraft project file missing: {ecproj_file}"

        summary = parse_ecproj_summary(ecproj_file)
        assert summary["width"] == 1080 and summary["height"] == 1440, (
            f"EffectCraft comp dimensions {summary['width']}x{summary['height']} != 1080x1440"
        )
        assert summary["gpu_acceleration"] is not False, "EffectCraft gpu_acceleration must not be False"
        assert summary["has_3d_or_camera"] is True, f"EffectCraft {ecproj_file.name} lacks 3D/camera rig"
        assert summary["text_layer_count"] <= 2, (
            f"EffectCraft {ecproj_file.name} exceeds <=2 text layers ({summary['text_layer_count']})"
        )

        clip_raw = extract_asset_path_str(entry)
        clip_file = resolve_manifest_path(clip_raw, manifest_path, out_root)
        assert clip_file.exists() and clip_file.suffix.lower() in {".mp4", ".mov"}, (
            f"EffectCraft rendered clip missing: {clip_file}"
        )
        rc, err = verify_clean_decode(clip_file)
        assert rc == 0 and not err, f"EffectCraft clip decode error ({clip_file.name}): {err}"
        probe = probe_media_json(clip_file)
        vs = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"][0]
        assert int(vs.get("width", 0)) == 1080 and int(vs.get("height", 0)) == 1440, (
            f"EffectCraft clip {clip_file.name} dimensions {vs.get('width')}x{vs.get('height')} != 1080x1440"
        )
        summaries.append(summary)

    return summaries


def validate_amalgamation_manifest(out_root: Path) -> dict[str, Any]:
    """Validate F12 4 engineering pillars + 6 platforms + AI clips + stock/3D + wordmark + 0 templates."""
    render_manifest_path = out_root / "05_scenes" / "scene_render_manifest.json"
    plan_manifest_path = out_root / "02_execution_plan" / "teaser_scene_manifest.json"
    render_manifest = load_json_file(render_manifest_path)
    plan_manifest = load_json_file(plan_manifest_path)

    forbidden = render_manifest.get("forbidden_templates_used")
    assert isinstance(forbidden, list) and len(forbidden) == 0, (
        f"forbidden_templates_used must be [], got {forbidden!r}"
    )
    shortcut_hits = find_forbidden_shortcuts_in_manifest(render_manifest, "scene_render_manifest.json")
    assert not shortcut_hits, (
        f"Forbidden .aep/.mogrt, AudioJungle, or voiceover shortcut in scene_render_manifest.json: {shortcut_hits}"
    )
    dump_lower = json.dumps(render_manifest).lower()
    assert ".aep" not in dump_lower and ".mogrt" not in dump_lower, (
        "Forbidden .aep/.mogrt referenced inside scene_render_manifest.json"
    )

    ai_used = render_manifest.get("ai_video_clips_used")
    assert isinstance(ai_used, list) and 1 <= len(ai_used) <= 2, (
        f"ai_video_clips_used must contain 1..2 paths, got {ai_used!r}"
    )
    for item in ai_used:
        p = resolve_manifest_path(extract_asset_path_str(item), render_manifest_path, out_root)
        assert p.exists() and p.suffix.lower() == ".mp4", f"Used AI clip missing: {p}"

    s3d_used = render_manifest.get("stock_and_3d_used")
    assert isinstance(s3d_used, list) and len(s3d_used) >= 2, (
        "stock_and_3d_used must reference both 3D model(s) and stock asset(s)"
    )
    resolved_s3d = [
        resolve_manifest_path(extract_asset_path_str(x), render_manifest_path, out_root) for x in s3d_used
    ]
    for p in resolved_s3d:
        assert p.exists(), f"stock_and_3d_used asset missing: {p}"
    assert any(p.suffix.lower() in {".glb", ".gltf"} for p in resolved_s3d), (
        "stock_and_3d_used must include at least one .glb/.gltf 3D asset"
    )

    plat_list = render_manifest.get("platforms_showcased")
    assert isinstance(plat_list, list), "platforms_showcased must be a list"
    norm_plats = {normalize_platform_name(str(p)) for p in plat_list} - {None}
    missing_plats = REQUIRED_CANONICAL_PLATFORMS - norm_plats
    assert not missing_plats, f"platforms_showcased missing platforms: {sorted(missing_plats)}"

    wm_raw = render_manifest.get("wordmark_asset_used")
    assert isinstance(wm_raw, str) and wm_raw.strip(), "wordmark_asset_used must be non-empty path"
    wm_path = resolve_manifest_path(wm_raw, render_manifest_path, out_root)
    assert wm_path.exists() and wm_path.suffix.lower() in {".png", ".svg"}, (
        f"wordmark_asset_used missing or invalid: {wm_path}"
    )
    assert "01_brandkit_wordmarks" in wm_path.parts, (
        f"wordmark_asset_used must point into 01_brandkit_wordmarks/: {wm_path}"
    )

    if "engineering_pillars" in render_manifest and render_manifest["engineering_pillars"] is not None:
        raw_pillars = render_manifest["engineering_pillars"]
    else:
        raw_pillars = plan_manifest.get("engineering_pillars", [])
    assert isinstance(raw_pillars, list) and len(raw_pillars) >= 4, (
        f"Expected >= 4 canonical engineering pillars, got {raw_pillars!r}"
    )
    matched_pillars = match_canonical_pillars([str(p) for p in raw_pillars])
    assert len(matched_pillars) == 4, f"Missing canonical engineering pillars: {sorted(matched_pillars)}"
    return render_manifest


def validate_storyboard_and_qa_reports(out_root: Path) -> dict[str, Any]:
    """Validate F14 3:4 storyboard packet, strips, animated WebP loops, slop linter, and judge rubric."""
    qa_dir = out_root / "06_final_cut_and_qa" / "qa_reports"
    sb_dir = out_root / "06_final_cut_and_qa" / "storyboard"
    packet_md = sb_dir / "hitl_storyboard_packet.md"
    slop_path = qa_dir / "visual_slop_linter_report.json"
    rubric_path = qa_dir / "multimodal_judge_rubric.json"

    assert packet_md.exists() and packet_md.stat().st_size > 150, (
        f"Missing or empty hitl_storyboard_packet.md: {packet_md}"
    )
    md_text = packet_md.read_text(encoding="utf-8")
    assert not scan_text_for_r5(md_text), "R5 violation in hitl_storyboard_packet.md"
    assert "SHOT 01" not in md_text and "LAYOUT:" not in md_text, (
        "Storyboard packet contains forbidden stamped badge markers"
    )

    strips = sorted(
        p
        for p in sb_dir.rglob("*")
        if p.is_file() and "strip" in p.name.lower() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    assert strips, f"No motion strip images (*strip*.jpg/.png) found in {sb_dir}"
    for sp in strips:
        with Image.open(sp) as im:
            sw, sh = im.size
            assert sw >= 1080 and 480 <= sh <= 620, (
                f"Storyboard strip {sp.name} dimensions {sw}x{sh} do not match 3:4 strip spec (480..620px high)"
            )

    webps = sorted(p for p in sb_dir.rglob("*.webp") if p.is_file())
    assert webps, f"No animated .webp scene preview loops found in {sb_dir}"
    for wp in webps:
        with Image.open(wp) as im:
            n_frames = int(getattr(im, "n_frames", 1))
            assert n_frames >= 2, f"Storyboard WebP {wp.name} is static (n_frames={n_frames} < 2)"
            ratio = im.width / im.height
            assert abs(ratio - 0.75) <= 0.02, (
                f"Storyboard WebP {wp.name} aspect ratio {ratio:.4f} != 0.75 (3:4)"
            )

    slop_report = load_json_file(slop_path)
    assert slop_report.get("passed") is True, f"visual_slop_linter_report passed != True: {slop_report}"
    assert slop_report.get("violations") == [], (
        f"visual_slop_linter_report has violations: {slop_report.get('violations')}"
    )

    rubric = load_json_file(rubric_path)
    assert rubric.get("all_passed") is True, f"multimodal_judge_rubric all_passed != True: {rubric}"
    for dim_key in (
        "anticipation_and_pacing",
        "audio_visual_sync",
        "typographic_and_platform_clarity_3x4",
        "cohesive_emotional_tone",
    ):
        assert dim_key in rubric, f"Rubric missing dimension {dim_key}"
        score = extract_rubric_score(rubric[dim_key])
        assert 4.0 <= score <= 5.0, f"Rubric dimension {dim_key} score {score} outside [4.0, 5.0]"

    return {
        "strips_count": len(strips),
        "webps_count": len(webps),
        "slop_report": slop_report,
        "rubric": rubric,
    }


def validate_mtime_prerender_ordering(out_root: Path) -> dict[str, float]:
    """Verify all M1 pre-render governance artifacts and wordmark SVGs/PNGs strictly precede final MP4 mtime."""
    mp4_path = out_root / "06_final_cut_and_qa" / "cirrus_cloud_lab_prelaunch_teaser_3x4.mp4"
    d00 = out_root / "00_envato_session_and_lookbook"
    d01 = out_root / "01_brandkit_wordmarks"
    d02 = out_root / "02_execution_plan"

    env_path = d00 / "envato_session_status.json"
    env_report_path = d00 / "envato_session_report.md"
    lookbook_path = d00 / "candidate_lookbook_manifest.json"
    wm_path = d01 / "wordmark_manifest.json"
    wm_rationale_path = d01 / "wordmark_selection_rationale.md"
    plan_md_path = d02 / "TEASER_EXECUTION_PLAN.md"
    plan_json_path = d02 / "teaser_scene_manifest.json"

    required_named: list[tuple[str, Path]] = [
        ("envato_session_status", env_path),
        ("envato_session_report", env_report_path),
        ("candidate_lookbook_manifest", lookbook_path),
        ("wordmark_manifest", wm_path),
        ("wordmark_selection_rationale", wm_rationale_path),
        ("execution_plan_md", plan_md_path),
        ("teaser_scene_manifest", plan_json_path),
    ]

    assert mp4_path.exists(), f"Missing required final MP4 for mtime ordering check: {mp4_path}"
    for _, p in required_named:
        assert p.exists(), f"Missing required M1 file for mtime ordering check: {p}"

    wm_manifest = load_json_file(wm_path)
    board_raw = wm_manifest.get("identity_board_path", "brandkit_identity_board.png")
    board_path = resolve_manifest_path(board_raw, wm_path, out_root)
    if not board_path.exists():
        board_path = d01 / "brandkit_identity_board.png"
    assert board_path.exists(), f"Missing brandkit_identity_board.png for mtime ordering check: {board_path}"
    required_named.append(("brandkit_identity_board", board_path))

    for opt in wm_manifest.get("options", []):
        if isinstance(opt, dict):
            for k in ("svg_path", "png_path", "transparent_png_path"):
                if isinstance(opt.get(k), str) and opt[k].strip():
                    asset_p = resolve_manifest_path(opt[k], wm_path, out_root)
                    assert asset_p.exists(), f"Missing wordmark asset for mtime ordering check: {asset_p}"
                    required_named.append((f"wordmark_{asset_p.name}", asset_p))

    for extra_wm in sorted(d01.rglob("*")):
        if extra_wm.is_file() and extra_wm.suffix.lower() in {".svg", ".png"}:
            required_named.append((f"wordmark_dir_{extra_wm.name}", extra_wm))

    mp4_mtime = mp4_path.stat().st_mtime
    mtimes: dict[str, float] = {"final_mp4": mp4_mtime}
    for label, p in required_named:
        mtimes[label] = p.stat().st_mtime

    for label, pre_mtime in mtimes.items():
        if label == "final_mp4":
            continue
        assert pre_mtime < mp4_mtime, (
            f"Pre-render gate ordering violated: {label} mtime ({pre_mtime:.3f}) >= final_mp4 mtime ({mp4_mtime:.3f})"
        )
    return mtimes
