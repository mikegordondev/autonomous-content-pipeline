"""
Domain Compliance & 3-Pillar Video Validity Checker
Audits every video across:
  1. Video Content: Political neutrality, factual/unit/date accuracy, and disclaimer/source compliance.
  2. Value Propositions: Extracts promised audience "gives" / CTAs and evaluates deliverable feasibility.
  3. Visual Alignment: Extracts timestamped contact sheets for visual review & flags potential visual/context mismatches.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_MEDIA_DIR = ROOT / "data" / "media"
DEFAULT_MANUAL_PATH = (
    ROOT / "data" / "production_manual.md"
)
DEFAULT_AUDIT_DIR = ROOT / "data" / "audit"

# Explicit mapping from local Media/*.mp4 filenames to manual slot IDs
FILENAME_TO_SLOT: Dict[str, str] = {
    "T_T_s_Energy_Lifeline (1).mp4": "W1-1A",
    "Why_T_T_s_Economy_Relies_on_Border_Gas (1).mp4": "W1-1B",
    "Why_Foreign_Exchange_Demand_Outpaces_Supply (1).mp4": "W1-2",
    "Why_Pointe-a-Pierre_s_Restart_Doesn_t_Add_Up.mp4": "W1-3",
    "How_Economic_Overheating_Forces_Caribbean_Regional_Integration.mp4": "W1-4",
    "Where_T_T_s_Tax_Dollars_Go_in_the_FY_2027_Budget.mp4": "W1-5",
    "Caribbean_Wealth_Funds.mp4": "W2-1A (Part 1)",
    "Caribbean_Wealth_Vaults.mp4": "W2-1A (Part 2)",
    "T_T_HSF_vs_Guyana_NRF.mp4": "W2-1A (Part 3)",
    "T_T_vs.mp4": "W2-1B",
    "Why_Low_Inflation_Still_Squeezes_Household_Budgets.mp4": "W2-2",
    "How_GranMorgu_Activates_Caribbean_Oil.mp4": "W2-3",
    "How_Barbados_Engineered_a_Debt-for-Climate_Swap.mp4": "W2-4",
    "The_Caribbean_s_Energy_Transition_Paradox.mp4": "W2-5",
}

PARTISAN_RISK_PATTERNS = [
    (r"\b(corrupt|incompetent|useless|crooked)\s+(government|minister|administration|regime|party)\b",
     "Partisan/editorializing attack phrasing detected"),
    (r"\b(pnm|unc|ppp/c|apnu|afc|jlp|pnp|dlp|blp)\b",
     "Political party acronym mentioned — verify strictly neutral institutional context"),
    (r"\b(black[- ]market\s+rate|guaranteed\s+devaluation|collapse\s+is\s+imminent)\b",
     "Speculative FX/macro claim — prohibited by Launch Pad guardrails"),
]

SLOT_SPECIFIC_TRAPS: Dict[str, List[Tuple[str, str]]] = {
    "W2-1A (Part 3)": [
        (r"6\.58\s*billion\s+(of\s+)?growth", "Do NOT say '$6.58B of growth' — $6.58B is total valuation (up from $5.98B)"),
    ],
    "W2-1B": [
        (r"fixed\s+interest\s+rate", "Do NOT call US Fed deposits a 'fixed interest rate' — yield tracks US rates"),
    ],
    "W2-2": [
        (r"september\s+2026\s+(inflation|headline|food\s+inflation|data\s+point)",
         "Do NOT call July 2026 CSO inflation figures 'September 2026 data points'"),
    ],
    "W1-3": [
        (r"\b(exxon|exxonmobil|shell|dragon|loran|petrotrin\s+blame)\b",
         "W1-3 scope guard: skip offshore gas/Exxon/Shell and 2018 Petrotrin blame games"),
    ],
}

INSTITUTIONAL_SOURCES = [
    "central bank", "cbtt", "imf", "international monetary fund", "meei",
    "ministry of energy", "ministry of finance", "parliament", "cso",
    "caribbean development bank", "cdb", "bank of guyana", "central bank of barbados",
    "energy chamber", "totalenergies", "staatsolie", "idb", "eib", "ric", "eia",
]


@dataclass
class Finding:
    pillar: str          # "content" | "value_prop" | "visual"
    severity: str        # "PASS" | "WARN" | "FAIL"
    timestamp: str       # e.g. "00:42" or "N/A"
    message: str
    recommendation: str = ""


@dataclass
class ValuePropAssessment:
    promised_give: str
    how_to_create: str
    feasibility: str     # "READY_NOW" | "NEEDS_ASSET_BUILD" | "ADJUST_CTA"
    notes: str


@dataclass
class VideoAuditResult:
    filename: str
    slot: str
    duration_sec: float
    resolution: str
    status: str          # "PASS" | "WARN" | "FAIL"
    transcript_excerpt: str
    findings: List[Finding] = field(default_factory=list)
    value_prop: Optional[ValuePropAssessment] = None
    contact_sheet_path: Optional[str] = None


def format_ts(seconds: float) -> str:
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


def probe_video(video_path: Path) -> Tuple[float, str]:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-show_entries", "stream=codec_type,width,height",
        "-of", "json", str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    dur = float(data["format"]["duration"])
    v = next((s for s in data["streams"] if s.get("codec_type") == "video"), {})
    resolution = f"{v.get('width', '?')}x{v.get('height', '?')}"
    return dur, resolution


def extract_contact_sheet(video_path: Path, duration: float, out_path: Path) -> Optional[str]:
    """Extract a 3x3 timestamped contact sheet for Pillar 3 visual alignment review."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Pick 9 evenly spaced frames across the video
    fps_val = max(0.05, 9.0 / max(duration, 1.0))
    vf = (
        f"fps={fps_val:.4f},"
        "scale=480:-1,"
        "drawbox=x=0:y=0:w=130:h=34:color=black@0.7:t=fill,"
        "drawtext=text='%{pts\\:hms}':x=8:y=8:fontsize=18:fontcolor=white,"
        "tile=3x3"
    )
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vf", vf, "-frames:v", "1", str(out_path),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return str(out_path)
    except subprocess.CalledProcessError:
        return None


def transcribe_video(video_path: Path, model=None) -> List[Tuple[float, float, str]]:
    """Transcribe audio into (start_sec, end_sec, text) segments via faster-whisper."""
    if model is None:
        return []
    segments, _ = model.transcribe(str(video_path), beam_size=3, vad_filter=True)
    return [(seg.start, seg.end, seg.text.strip()) for seg in segments]


def check_content_pillar(
    slot: str,
    segments: List[Tuple[float, float, str]],
) -> List[Finding]:
    findings: List[Finding] = []
    if not segments:
        findings.append(Finding(
            pillar="content",
            severity="WARN",
            timestamp="N/A",
            message="No transcript available (transcription skipped or empty audio).",
            recommendation="Run with faster-whisper enabled to verify spoken facts & neutrality.",
        ))
        return findings

    full_text = " ".join(t for _, _, t in segments)
    full_lower = full_text.lower()

    # 1. Partisan / speculative checks
    for start, _, text in segments:
        t_low = text.lower()
        for pattern, msg in PARTISAN_RISK_PATTERNS:
            if re.search(pattern, t_low):
                findings.append(Finding(
                    pillar="content",
                    severity="FAIL",
                    timestamp=format_ts(start),
                    message=f"{msg} (\"{text}\")",
                    recommendation="Rewrite/re-voice to keep strictly structural, non-partisan framing.",
                ))

        # Slot-specific factual traps from 2-week manual
        for pattern, msg in SLOT_SPECIFIC_TRAPS.get(slot, []):
            if re.search(pattern, t_low):
                findings.append(Finding(
                    pillar="content",
                    severity="FAIL",
                    timestamp=format_ts(start),
                    message=f"{msg} (\"{text}\")",
                    recommendation="Correct narration/caption to match primary institutional filing.",
                ))

    # 2. Ambiguous dollar sign without currency qualifier (e.g. "$6.58 billion" without US$/TT$/G$/BDS$)
    for start, _, text in segments:
        # Look for spoken "dollars" or "$" without Trinidad/US/Guyana/Barbados/EC context nearby
        if re.search(r"\b\d+(?:\.\d+)?\s+(?:million|billion)\s+dollars\b", text.lower()):
            if not re.search(r"\b(us|u\.s\.|trinidad|tt|ttd|guyana|gyd|barbados|bds|ec|eastern caribbean)\b", text.lower()):
                findings.append(Finding(
                    pillar="content",
                    severity="WARN",
                    timestamp=format_ts(start),
                    message=f"Currency qualifier may be ambiguous: \"{text}\"",
                    recommendation="Ensure on-screen graphic or narration specifies USD vs. TTD/GYD/BDS$.",
                ))

    # 3. Mandatory educational disclaimer check
    has_disclaimer = (
        "educational" in full_lower and ("not financial" in full_lower or "investment advice" in full_lower)
    )
    if not has_disclaimer:
        findings.append(Finding(
            pillar="content",
            severity="WARN",
            timestamp="END",
            message="Spoken educational disclaimer not detected in video audio.",
            recommendation="Ensure our Outro / Upload Default carries the verbatim disclaimer.",
        ))

    # 4. Institutional source attribution check
    has_source = any(src in full_lower for src in INSTITUTIONAL_SOURCES)
    if not has_source:
        findings.append(Finding(
            pillar="content",
            severity="WARN",
            timestamp="N/A",
            message="No primary institutional source name detected in spoken audio.",
            recommendation="Add SourceCitationLowerThird overlay (e.g. Source: CBTT, 2026).",
        ))

    if not findings:
        findings.append(Finding(
            pillar="content",
            severity="PASS",
            timestamp="ALL",
            message="Passed non-partisan neutrality, unit/date trap checks, and compliance checks.",
        ))
    return findings


def check_value_prop_pillar(slot: str, segments: List[Tuple[float, float, str]]) -> ValuePropAssessment:
    """Assess promised audience 'gives' / CTAs and how to deliver them."""
    full_lower = " ".join(t.lower() for _, _, t in segments)

    if "W2-5" in slot:
        return ValuePropAssessment(
            promised_give="Full 15-island 2026 power-cost comparison table in The Friday Ledger (link in bio/pinned comment).",
            how_to_create="Compile 15-territory fuel surcharge table from Xenogyre/CARILEC/RIC sources into Substack/Beehiiv Issue #2 + pin link.",
            feasibility="NEEDS_ASSET_BUILD",
            notes="Must draft & publish The Friday Ledger Issue #2 before Dec 11 @ 8:00 AM AST; clickable YT Shorts pinned link requires Video/ID verification.",
        )
    if "W2-1A" in slot or "W2-1B" in slot:
        return ValuePropAssessment(
            promised_give="Side-by-side HSF vs. NRF metric sheet in The Friday Ledger + link from Short to Long-Form.",
            how_to_create="Export 2-column HSF vs. NRF comparison table into Friday Ledger Issue #2; use YT Shorts 'Related Video' feature.",
            feasibility="NEEDS_ASSET_BUILD",
            notes="Requires YT Advanced Features (Video/ID verification) for Shorts Related Video & clickable pinned link.",
        )
    if "friday ledger" in full_lower or "newsletter" in full_lower or slot.startswith("W2-"):
        return ValuePropAssessment(
            promised_give="Weekly unit-verified Caribbean macro tables in The Friday Ledger (pinned link).",
            how_to_create="Publish weekly Substack/Beehiiv digest summarizing Week 1/Week 2 charts and link via Upload Defaults.",
            feasibility="READY_NOW",
            notes="Achievable with Substack/Beehiiv setup + ShortsOutro CTA card.",
        )
    if slot == "W1-1B":
        return ValuePropAssessment(
            promised_give="Route viewers to the full 12-minute Monday breakdown (link in bio/pinned comment).",
            how_to_create="Attach W1-1A as the YouTube Shorts 'Related Video' + add ShortsOutro pointing to channel.",
            feasibility="READY_NOW",
            notes="Note: W1-1A actual runtime is 7m49s (469s), not 12m — update copy if it says '12-minute'.",
        )
    return ValuePropAssessment(
        promised_give="Comment engagement / loop-back CTA to next daily episode.",
        how_to_create="Handled natively via ShortsOutro / LongFormOutro + pinned comment prompt.",
        feasibility="READY_NOW",
        notes="No external lead-magnet asset required; ready to publish.",
    )


def audit_all(
    media_dir: Path = DEFAULT_MEDIA_DIR,
    out_dir: Path = DEFAULT_AUDIT_DIR,
    skip_transcribe: bool = False,
) -> List[VideoAuditResult]:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    model = None
    if not skip_transcribe:
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel("base", device="cpu", compute_type="int8")
        except Exception as exc:
            print(f"[WARN] faster-whisper unavailable ({exc}); continuing without audio transcription.")

    results: List[VideoAuditResult] = []
    mp4s = sorted(media_dir.glob("*.mp4"))
    for mp4 in mp4s:
        slot = FILENAME_TO_SLOT.get(mp4.name, "UNMAPPED")
        dur, res = probe_video(mp4)
        segments = transcribe_video(mp4, model=model)
        excerpt = " ".join(t for _, _, t in segments)[:360] if segments else "(transcription skipped)"

        findings = check_content_pillar(slot, segments)
        vp = check_value_prop_pillar(slot, segments)
        if vp.feasibility != "READY_NOW":
            findings.append(Finding(
                pillar="value_prop",
                severity="WARN",
                timestamp="CTA",
                message=f"Promised give requires prep ({vp.feasibility}): {vp.promised_give}",
                recommendation=vp.notes,
            ))

        sheet_path = extract_contact_sheet(mp4, dur, frames_dir / f"{mp4.stem}_sheet.jpg")
        findings.append(Finding(
            pillar="visual",
            severity="PASS" if sheet_path else "WARN",
            timestamp="00:00–END",
            message=(
                f"9-frame timestamped visual contact sheet extracted for alignment review: {Path(sheet_path).name}"
                if sheet_path else "Failed to extract visual contact sheet."
            ),
            recommendation="Review sheet for off-context AI imagery (e.g. wrong region/demographics) or text clipping.",
        ))

        severities = {f.severity for f in findings}
        overall = "FAIL" if "FAIL" in severities else ("WARN" if "WARN" in severities else "PASS")

        results.append(VideoAuditResult(
            filename=mp4.name,
            slot=slot,
            duration_sec=round(dur, 2),
            resolution=res,
            status=overall,
            transcript_excerpt=excerpt,
            findings=findings,
            value_prop=vp,
            contact_sheet_path=sheet_path,
        ))

    # Write JSON & Markdown Reports
    json_path = out_dir / "validity_report.json"
    json_path.write_text(json.dumps([asdict(r) for r in results], indent=2), encoding="utf-8")

    md_lines = [
        "# Island & Energy — 3-Pillar Video Validity Audit Report",
        "",
        f"Audited **{len(results)}** video files in `{media_dir}`.",
        "",
        "| Slot | File | Duration | Res | Status | Value Prop | Contact Sheet |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        vp_tag = r.value_prop.feasibility if r.value_prop else "N/A"
        sheet_name = Path(r.contact_sheet_path).name if r.contact_sheet_path else "None"
        md_lines.append(
            f"| {r.slot} | `{r.filename}` | {r.duration_sec}s | {r.resolution} | **{r.status}** | {vp_tag} | `{sheet_name}` |"
        )
    md_lines.append("")

    for r in results:
        md_lines.append(f"## {r.slot} — `{r.filename}` ({r.status})")
        md_lines.append(f"- **Duration / Resolution:** {r.duration_sec}s | {r.resolution}")
        if r.value_prop:
            md_lines.append(f"- **Value Prop Give:** {r.value_prop.promised_give}")
            md_lines.append(f"- **How to Create:** {r.value_prop.how_to_create}")
            md_lines.append(f"- **Feasibility (`{r.value_prop.feasibility}`):** {r.value_prop.notes}")
        md_lines.append("- **Findings:**")
        for f in r.findings:
            md_lines.append(f"  - `[{f.severity}]` ({f.pillar} @ `{f.timestamp}`): {f.message}")
            if f.recommendation:
                md_lines.append(f"    - *Action:* {f.recommendation}")
        md_lines.append("")

    (out_dir / "validity_report.md").write_text("\n".join(md_lines), encoding="utf-8")
    return results


def main():
    parser = argparse.ArgumentParser(description="Island & Energy 3-Pillar Video Validity Checker")
    parser.add_argument("--media-dir", type=Path, default=DEFAULT_MEDIA_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_AUDIT_DIR)
    parser.add_argument("--skip-transcribe", action="store_true")
    args = parser.parse_args()
    results = audit_all(args.media_dir, args.out_dir, skip_transcribe=args.skip_transcribe)
    print(f"Audited {len(results)} videos -> {args.out_dir / 'validity_report.md'}")


if __name__ == "__main__":
    main()
