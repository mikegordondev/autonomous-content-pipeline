#!/usr/bin/env python3
"""
Cirrus Cloud Lab — Voice DNA & Speech Calibration Loop
======================================================
Progressively calibrates video scripts toward Michael Gordon's real spoken
Trinidadian Standard English (TSE) delivery while preserving high-retention
social media pacing (scroll-stopping hooks, 2.5s-4.0s visual beats, crisp
international clarity).

Capabilities:
1. Manual phrasing calibration (`add_calibration_swap`) — e.g. from the live
   Content Studio UI while practicing a script.
2. Post-shoot Whisper transcript diffing (`analyze_transcript_diff`) — aligns
   an actual recorded transcript against the written script to learn spoken
   cadence, natural substitutions, and Whisper caption corrections.
3. Living Markdown compilation (`render_calibration_markdown`) — keeps
   `docs/cirrus_cloud_lab_context/06_voice_calibration_log.md` always current
   for every future scripting agent.
4. Whisper Bias Lexicon export (`get_whisper_bias_addendum`) — feeds learned
   Trinidadian + technical terms straight into `DialectWhisperProcessor`.
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONTEXT_DIR = PROJECT_ROOT / "docs" / "cirrus_cloud_lab_context"
CONSOLIDATED_CONTEXT_DIR = PROJECT_ROOT / "data" / "campaigns" / "cirrus_cloud_lab" / "brand_context"
PROFILE_PATH = CONTEXT_DIR / "voice_profile.json"
LOG_MD_PATH = CONTEXT_DIR / "06_voice_calibration_log.md"


def load_voice_profile(profile_path: Path = PROFILE_PATH) -> Dict[str, Any]:
    if not profile_path.exists():
        return {
            "version": "1.0",
            "speaker": "Michael Gordon",
            "brand": "Cirrus Cloud Lab",
            "dialect_baseline": "Trinidadian Standard English (TSE)",
            "balance_rule": {
                "target_authenticity_pct": 75,
                "target_retention_nudge_pct": 25,
                "philosophy": "Keep high-retention hook structure while using Michael's natural spoken phrasing.",
            },
            "cadence_profile": {
                "target_clause_words": [7, 14],
                "natural_openers": [],
                "natural_connectors": [],
                "light_tse_contractions": [],
                "avoid_stiff_phrases": [],
            },
            "whisper_lexicon_terms": [],
            "whisper_caption_corrections": [],
            "learned_swaps": [],
            "transcript_diffs": [],
        }
    return json.loads(profile_path.read_text(encoding="utf-8"))


def save_voice_profile(profile: Dict[str, Any], profile_path: Path = PROFILE_PATH) -> None:
    payload = json.dumps(profile, indent=2, ensure_ascii=False) + "\n"
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text(payload, encoding="utf-8")
    if CONSOLIDATED_CONTEXT_DIR.exists() and profile_path == PROFILE_PATH:
        (CONSOLIDATED_CONTEXT_DIR / "voice_profile.json").write_text(payload, encoding="utf-8")


def render_calibration_markdown(profile: Dict[str, Any], out_path: Path = LOG_MD_PATH) -> str:
    bal = profile.get("balance_rule", {})
    cad = profile.get("cadence_profile", {})
    swaps = profile.get("learned_swaps", [])
    lex = profile.get("whisper_lexicon_terms", [])
    corrs = profile.get("whisper_caption_corrections", [])
    diffs = profile.get("transcript_diffs", [])

    lines: List[str] = [
        "# 06 — Voice DNA & Speech Calibration Log (Living Learning Loop)",
        "",
        f"**Speaker:** {profile.get('speaker', 'Michael Gordon')} ({profile.get('brand', 'Cirrus Cloud Lab')})  ",
        f"**Baseline:** {profile.get('dialect_baseline', 'Trinidadian Standard English (TSE)')}  ",
        f"**Calibration Ratio:** `{bal.get('target_authenticity_pct', 75)}%` Authentic Spoken Phrasing / `{bal.get('target_retention_nudge_pct', 25)}%` Social Retention Nudge  ",
        f"**Learned Swaps Logged:** `{len(swaps)}` | **Transcript Diffs Analyzed:** `{len(diffs)}`",
        "",
        "---",
        "",
        "## 1. The Retention vs. Authenticity Calibration Rule",
        "",
        f"> {bal.get('philosophy', '')}",
        "",
        "* **What we adapt to Michael's natural speech:** Openers (`Aight, so...`), crisp verbs (`lock in`, `wire up`), light TSE imperatives (`Doh let...`), and familiar nouns (`Antigravity`, `web development`, `platform`) so beats map cleanly to motion plates and Whisper needs fewer manual caption fixes.",
        "* **What we ALWAYS nudge toward social attention:** Zero slow warm-ups or filler throat-clearing in `0:00–0:05`, tight `7–14` word breath clauses, one clear visual proof per `3s–5s` beat, and a single crisp closing question/CTA.",
        "",
        "---",
        "",
        "## 2. Learned Phrasing Swaps (`Scripted -> Spoken`)",
        "",
        "| ID | Asset | Category | Stiff / Written Draft | Calibrated Spoken Delivery (Use This Style) | Retention Guardrail |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for s in swaps:
        sc = str(s.get("scripted", "")).replace("|", "\\|").replace("\n", " ")
        sp = str(s.get("spoken", "")).replace("|", "\\|").replace("\n", " ")
        rr = str(s.get("retention_rule", s.get("note", ""))).replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| `{s.get('id', '')}` | `{s.get('asset_id', 'GLOBAL')}` | `{s.get('category', 'PHRASING')}` | {sc} | **{sp}** | {rr} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3. Cadence & Phrasing Signatures",
        "",
        f"* **Target Clause Length:** `{cad.get('target_clause_words', [7, 14])[0]}–{cad.get('target_clause_words', [7, 14])[1]}` words per breath line.",
        f"* **Natural Openers:** {', '.join(f'`{x}`' for x in cad.get('natural_openers', []))}",
        f"* **Preferred Verbs & Connectors:** {', '.join(f'`{x}`' for x in cad.get('natural_connectors', []))}",
        f"* **Light TSE Markers (Natural, Globally Clear):** {', '.join(f'`{x}`' for x in cad.get('light_tse_contractions', []))}",
        f"* **Avoid Stiff Formulations:** {', '.join(f'`{x}`' for x in cad.get('avoid_stiff_phrases', []))}",
        "",
        "---",
        "",
        "## 4. Whisper ASR Bias Lexicon & Caption Auto-Corrections",
        "",
        "Synced automatically into `DialectWhisperProcessor` (`src/production/dialect_whisper_processor.py`) so Caribbean cadence and Cirrus technical terms transcribe cleanly on Take 1:",
        "",
        f"* **Priority Terms:** {', '.join(f'`{t}`' for t in lex)}",
        "* **Auto-Corrections:** " + ", ".join(f"`{c['heard']}` → `{c['preferred']}`" for c in corrs),
        "",
    ])

    if diffs:
        lines.extend([
            "---",
            "",
            "## 5. Post-Shoot Whisper Transcript Calibration Runs",
            "",
        ])
        for d in diffs[-10:]:
            lines.append(
                f"* **`{d.get('asset_id', 'UNKNOWN')}`** ({d.get('analyzed_at', '')[:10]}): "
                f"Similarity `{d.get('similarity_pct', 0)}%`, avg spoken sentence `{d.get('avg_clause_words', 0)}` words, "
                f"`{len(d.get('candidate_swaps', []))}` phrasing divergences logged."
            )
        lines.append("")

    content = "\n".join(lines).strip() + "\n"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    if CONSOLIDATED_CONTEXT_DIR.exists() and out_path == LOG_MD_PATH:
        (CONSOLIDATED_CONTEXT_DIR / "06_voice_calibration_log.md").write_text(content, encoding="utf-8")
    return content


def add_calibration_swap(
    scripted: str,
    spoken: str,
    asset_id: str = "GLOBAL",
    category: str = "PHRASING",
    note: str = "",
    retention_rule: str = "Keep 0:00-0:05 hook punch and 8-14 word breath rhythm.",
    extra_lexicon_terms: Optional[List[str]] = None,
    profile_path: Path = PROFILE_PATH,
    log_path: Path = LOG_MD_PATH,
) -> Dict[str, Any]:
    scripted = scripted.strip()
    spoken = spoken.strip()
    if not spoken:
        raise ValueError("spoken text is required")

    profile = load_voice_profile(profile_path)
    swaps = profile.setdefault("learned_swaps", [])

    # Deduplicate by normalized spoken+scripted pair
    for existing in swaps:
        if existing.get("scripted", "").strip().lower() == scripted.lower() and existing.get("spoken", "").strip().lower() == spoken.lower():
            if note:
                existing["note"] = note
            save_voice_profile(profile, profile_path)
            render_calibration_markdown(profile, log_path)
            return existing

    next_num = len(swaps) + 1
    entry = {
        "id": f"cal-{next_num:03d}",
        "asset_id": asset_id.upper().strip() or "GLOBAL",
        "category": category.upper().strip() or "PHRASING",
        "scripted": scripted,
        "spoken": spoken,
        "note": note.strip(),
        "retention_rule": retention_rule.strip(),
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    swaps.append(entry)

    # Auto-add any stiff phrase to avoid list if concise
    if scripted and len(scripted) <= 70:
        avoid = profile.setdefault("cadence_profile", {}).setdefault("avoid_stiff_phrases", [])
        if scripted not in avoid:
            avoid.append(scripted)

    # Auto-detect notable capitalized tech terms or light TSE tokens for Whisper lexicon
    lex = profile.setdefault("whisper_lexicon_terms", [])
    candidates = list(extra_lexicon_terms or [])
    for tok in re.findall(r"\b(?:Aight|Doh|doh|Antigravity|CompetitorLens|Meridian|Cloud Run|Firestore|QuickBooks|[A-Z][a-z]+[A-Z]\w*)\b", spoken):
        candidates.append(tok)
    for term in candidates:
        t_clean = term.strip()
        if t_clean and t_clean.lower() not in {x.lower() for x in lex}:
            lex.append(t_clean)

    save_voice_profile(profile, profile_path)
    render_calibration_markdown(profile, log_path)
    return entry


def _extract_teleprompter_text(script_md: str) -> str:
    m = re.search(
        r"## Full Word-for-Word Teleprompter Read-Through[^\n]*\n(.*?)\n---\s*\n+## Section 1",
        script_md,
        re.S,
    )
    raw = m.group(1) if m else script_md
    cleaned_lines = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("`[") or s.startswith("["):
            continue
        cleaned_lines.append(s)
    return " ".join(cleaned_lines)


def _tokenize_words(text: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9'’-]+", text)


def analyze_transcript_diff(
    script_text: str,
    spoken_transcript: str,
    asset_id: str = "UNKNOWN",
    persist: bool = True,
    profile_path: Path = PROFILE_PATH,
    log_path: Path = LOG_MD_PATH,
) -> Dict[str, Any]:
    """
    Compares a written teleprompter script against Michael's actual Whisper
    transcript to extract deterministic phrasing divergences & speaking cadence.
    """
    ref_clean = _extract_teleprompter_text(script_text) if "## Full Word-for-Word Teleprompter" in script_text else script_text.strip()
    ref_words = _tokenize_words(ref_clean)
    hyp_words = _tokenize_words(spoken_transcript)

    matcher = difflib.SequenceMatcher(
        None,
        [w.lower() for w in ref_words],
        [w.lower() for w in hyp_words],
    )
    similarity_pct = round(matcher.ratio() * 100.0, 1)

    candidate_swaps: List[Dict[str, str]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "replace":
            s_span = " ".join(ref_words[i1:i2]).strip()
            h_span = " ".join(hyp_words[j1:j2]).strip()
            if s_span and h_span and s_span.lower() != h_span.lower():
                candidate_swaps.append({"scripted": s_span, "spoken": h_span})

    # Compute average clause length from punctuation splits
    clauses = [c.strip() for c in re.split(r"[.!?;\n]+", spoken_transcript) if len(_tokenize_words(c)) >= 2]
    avg_clause_words = round(
        sum(len(_tokenize_words(c)) for c in clauses) / max(1, len(clauses)),
        1,
    )

    summary = {
        "asset_id": asset_id.upper().strip() or "UNKNOWN",
        "analyzed_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "similarity_pct": similarity_pct,
        "script_word_count": len(ref_words),
        "spoken_word_count": len(hyp_words),
        "avg_clause_words": avg_clause_words,
        "candidate_swaps": candidate_swaps[:20],
    }

    if persist:
        profile = load_voice_profile(profile_path)
        profile.setdefault("transcript_diffs", []).append(summary)
        save_voice_profile(profile, profile_path)
        render_calibration_markdown(profile, log_path)

    return summary


def get_whisper_bias_addendum(profile_path: Path = PROFILE_PATH) -> Tuple[str, List[Dict[str, str]]]:
    """Returns extra bias prompt string and correction pairs for DialectWhisperProcessor."""
    if not profile_path.exists():
        return "", []
    profile = load_voice_profile(profile_path)
    terms = profile.get("whisper_lexicon_terms", [])
    corrs = profile.get("whisper_caption_corrections", [])
    addendum = ""
    if terms:
        addendum = " Cirrus Cloud Lab & Michael Gordon spoken vocabulary: " + ", ".join(terms) + "."
    return addendum, corrs


def main() -> None:
    parser = argparse.ArgumentParser(description="Cirrus Cloud Lab Voice DNA & Speech Calibrator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="Log a Scripted -> Spoken calibration pair")
    p_add.add_argument("--asset", default="GLOBAL")
    p_add.add_argument("--category", default="PHRASING")
    p_add.add_argument("--scripted", required=True)
    p_add.add_argument("--spoken", required=True)
    p_add.add_argument("--note", default="")
    p_add.add_argument("--retention", default="Keep tight hook tension and 8-14 word breath beats.")

    p_diff = sub.add_parser("diff", help="Diff a written script .md against a Whisper transcript .txt")
    p_diff.add_argument("--asset", required=True)
    p_diff.add_argument("--script", required=True)
    p_diff.add_argument("--transcript", required=True)

    sub.add_parser("render", help="Recompile 06_voice_calibration_log.md from voice_profile.json")

    args = parser.parse_args()
    if args.cmd == "add":
        res = add_calibration_swap(
            scripted=args.scripted,
            spoken=args.spoken,
            asset_id=args.asset,
            category=args.category,
            note=args.note,
            retention_rule=args.retention,
        )
        print(json.dumps(res, indent=2))
    elif args.cmd == "diff":
        sc_txt = Path(args.script).read_text(encoding="utf-8")
        tr_txt = Path(args.transcript).read_text(encoding="utf-8")
        res = analyze_transcript_diff(sc_txt, tr_txt, asset_id=args.asset, persist=True)
        print(json.dumps(res, indent=2))
    elif args.cmd == "render":
        prof = load_voice_profile()
        render_calibration_markdown(prof)
        print(f"Rendered {LOG_MD_PATH}")


if __name__ == "__main__":
    main()
