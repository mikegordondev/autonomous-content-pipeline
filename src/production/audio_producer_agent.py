"""
Dedicated Audio Producer Agent (`AudioProducerAgent`).

Enforces a strict **"Generate-First -> Acoustic QA -> Source-Fallback"** policy:
  1. **BGM Tracks:** Generates original BPM- & mood-locked music via local **ACE-Step 1.5**
     inference (`~/motion-studio-tools/ACE-Step-1.5`), validates with
     deterministic Acoustic QA (RMS, headroom, no clipping, sustain continuity), optionally
     separates stems with `HTDemucs`, and only falls back to authenticated external BGM
     sources if local generation fails QA.
  2. **SFX Cues:** Synthesizes layered, duration-exact 48 kHz stereo SFX locally via `sfx_lib.py`
     DSP generators + stereo shaping first, validates Acoustic QA (crest transient punch,
     no flat sine, zero clipping), and falls back to `MultiSourceAssetRouter.fetch_sfx_or_foley()`
     (Local Envato cache -> Freesound -> Openverse) ONLY when generated SFX fails QA or
     recorded organic Foley is explicitly required and outperforms synthesis.
"""

from __future__ import annotations

import inspect
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from src.production.audio_generation_bridge import AudioGenerationBridge
from src.production.multi_source_asset_router import MultiSourceAssetRouter


class AudioProducerAgent:
    """Orchestrates Generate-First local audio production with QA-gated external fallback."""

    SFX_QUERY_TO_DSP: List[Tuple[Tuple[str, ...], List[str]]] = [
        (("guillotine", "cleave", "shear", "slash"), ["whoosh", "impact", "snap"]),
        (("clamp", "jaw", "caliper", "latch"), ["impact", "key", "snap"]),
        (("rip", "tear", "crumple", "redacted"), ["glitch", "paper", "tapestop"]),
        (("portal", "fly_through", "z_dive", "zoom", "dive"), ["swell", "whoosh", "subdrop"]),
        (("rise", "ascend", "drop_down", "elevator", "sweep", "whoosh", "pan"), ["whoosh", "snap"]),
        (("click", "snap", "lock", "dial", "cassette", "dock", "switch"), ["key", "snap"]),
        (("paper", "card", "folio", "page", "slide", "print"), ["paper", "tick"]),
        (("impact", "thud", "boom", "slam", "hit", "vault"), ["impact", "subdrop"]),
        (("chime", "spark", "bell", "glow", "ui", "pop"), ["pop", "chime"]),
        (("glitch", "error", "slop", "warn"), ["glitch", "blip"]),
        (("shutter", "flash", "frame"), ["shutter", "pop"]),
    ]

    def __init__(
        self,
        workspace_root: str = ".",
        audio_bridge: Optional[AudioGenerationBridge] = None,
        asset_router: Optional[MultiSourceAssetRouter] = None,
    ):
        self.workspace = Path(workspace_root)
        self.audio_bridge = audio_bridge or AudioGenerationBridge(workspace_root=str(self.workspace))
        self.asset_router = asset_router or MultiSourceAssetRouter()

    MEME_ANIME_KEYWORDS = (
        "meme:", "anime:", "vine", "boom", "nani", "katana", "glint", "sword",
        "power_aura", "saiyan", "windows_error", "record_scratch", "freeze_frame",
        "cash_ding", "level_up", "discord_ping", "bruh", "alert_ping",
    )

    def _is_meme_or_anime_cue(self, cue_name: str) -> bool:
        low = cue_name.lower().strip()
        return any(k in low for k in self.MEME_ANIME_KEYWORDS)

    def _conform_sfx_wav(self, src_path: Path, dst_path: Path, max_dur_sec: float = 1.6) -> Path:
        """Converts external meme/foley audio into clean 48 kHz stereo PCM WAV with headroom & tail fade."""
        sr = self.audio_bridge.SAMPLE_RATE
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(src_path), "-vn", "-ac", "2", "-ar", str(sr), "-t", f"{max_dur_sec:.2f}", "-f", "f32le", "-"],
            capture_output=True,
            check=True,
            timeout=15,
        ).stdout
        arr = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)
        if arr.shape[0] < 64:
            raise ValueError("Empty external SFX clip")
        pk = float(np.max(np.abs(arr))) or 1.0
        arr = (arr / pk) * 0.88
        fi = min(arr.shape[0] // 8, int(0.010 * sr))
        fo = min(arr.shape[0] // 4, int(0.045 * sr))
        if fi > 0:
            arr[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        if fo > 0:
            arr[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        return self.audio_bridge._write_stereo_wav(dst_path, arr)

    def _select_dsp_recipes(self, action_tag: str, archetype: str) -> List[str]:
        low = action_tag.lower()
        for keywords, gens in self.SFX_QUERY_TO_DSP:
            if any(k in low for k in keywords):
                return list(gens)
        defaults = self.audio_bridge.ARCHETYPE_AUDIO_DEFAULTS.get(archetype, {})
        return list(defaults.get("sfx_generators") or ["whoosh", "snap"])

    def produce_bgm(
        self,
        caption: str,
        duration_sec: float = 40.0,
        bpm: int = 120,
        archetype: str = "A1",
        style_spec: Optional[Dict[str, Any]] = None,
        seeds: Optional[List[int]] = None,
        lyrics_structure: Optional[str] = None,
        inference_steps: int = 12,
        output_wav_path: Optional[Path] = None,
        job_name: Optional[str] = None,
        separate_stems: bool = False,
        min_qa_score: float = 0.72,
    ) -> Dict[str, Any]:
        """Generate-First BGM via ACE-Step 1.5 -> Acoustic QA -> fallback report."""
        target = Path(output_wav_path) if output_wav_path else None
        arch_defaults = self.audio_bridge.ARCHETYPE_AUDIO_DEFAULTS.get(archetype, {})
        resolved_lyrics = lyrics_structure or arch_defaults.get("lyrics_structure")
        ace_res = self.audio_bridge.generate_acestep_music(
            caption=caption,
            duration_sec=duration_sec,
            bpm=bpm,
            seeds=seeds or [11, 29],
            lyrics_structure=resolved_lyrics,
            inference_steps=inference_steps,
            job_name=job_name or f"bgm_{archetype.lower()}",
            output_wav_path=target,
            separate_stems=separate_stems,
        )
        qa = ace_res.get("qa") or {}
        if ace_res.get("ok") and float(qa.get("score", 0.0)) >= min_qa_score:
            return {
                "source_mode": "GENERATED_ACE_STEP_1_5",
                "wav_path": ace_res["wav_path"],
                "qa": qa,
                "stems": ace_res.get("stems") or {},
                "details": ace_res,
            }

        # Fallback: harmonic numpy bed (never silent or empty) if ACE-Step failed QA
        fallback_wav = self.audio_bridge.generate_music_stem(
            mood=caption,
            style_spec=style_spec,
            duration_sec=duration_sec,
            archetype=archetype,
            use_acestep=False,
            output_path=target,
        )
        fb_qa = self.audio_bridge.evaluate_audio_qa(fallback_wav, kind="bgm", expected_duration_sec=duration_sec)
        return {
            "source_mode": "FALLBACK_PROCEDURAL_BED",
            "wav_path": str(fallback_wav),
            "qa": fb_qa,
            "acestep_error": ace_res.get("reason"),
            "details": ace_res,
        }

    def produce_sfx(
        self,
        cue_name: str,
        archetype: str = "A1",
        beat_duration: float = 0.65,
        style_spec: Optional[Dict[str, Any]] = None,
        require_organic_foley: bool = False,
        usage_mode: str = "organic",
        allow_myinstants: bool = True,
        min_qa_score: float = 0.72,
        output_wav_path: Optional[Path] = None,
        dsp_opts: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Produce SFX with strict Rights Governance (`usage_mode="organic" | "commercial_paid_ad"`):
          - Standard motion SFX (`whoosh`, `snap`, `subdrop`, `key`, `paper`): Generate-First DSP -> QA -> Fallback.
          - Semantic Meme / Anime SFX (`meme:*`, `anime:*`, `vine_boom`, `katana`, etc.):
            * `organic`: Curated `meme_sfx/` -> MyInstants search & conformed 48kHz WAV -> Commercial Ref DSP fallback.
            * `commercial_paid_ad`: NEVER ships raw unverified MyInstants files; optionally uses MyInstants as
              an acoustic reference envelope/spectrum (`analyze_sfx_reference`) to drive copyright-clean
              `synthesize_meme_reference_dsp()`, or pulls verified CC0/Envato assets (`commercial_cleared=True`).
        """
        is_commercial = str(usage_mode).lower().strip() in {"commercial", "commercial_paid_ad", "paid_ad"}
        safe_slug = "".join(c if c.isalnum() else "_" for c in cue_name.lower()).strip("_")[:36] or "sfx"
        target_wav = Path(output_wav_path) if output_wav_path else (self.audio_bridge.output_dir / f"gen_{archetype.lower()}_{safe_slug}.wav")
        opts = dict(dsp_opts or {})
        dur = max(0.20, min(float(opts.get("dur", beat_duration)), 4.0))

        # Branch A: Semantic Meme / Anime SFX Accent Layer
        if self._is_meme_or_anime_cue(cue_name):
            mi_ref_meta: Optional[Dict[str, Any]] = None
            ref_profile: Optional[Dict[str, Any]] = None
            if allow_myinstants:
                mi = self.asset_router.fetch_myinstants_sfx(cue_name, max_duration_sec=max(1.6, dur), download_best=True)
                best_mi = mi.get("best_candidate") or {}
                mi_path = best_mi.get("local_path")
                if mi_path and Path(mi_path).is_file():
                    mi_ref_meta = {
                        "id": best_mi.get("id"),
                        "title": best_mi.get("title"),
                        "url": best_mi.get("audio_url"),
                        "local_path": str(mi_path),
                    }
                    if not is_commercial:
                        try:
                            conformed = self._conform_sfx_wav(Path(mi_path), target_wav, max_dur_sec=min(1.6, max(0.75, dur)))
                            mi_qa = self.audio_bridge.evaluate_audio_qa(conformed, kind="sfx")
                            if mi_qa.get("passed"):
                                return {
                                    "source_mode": "MYINSTANTS_ORGANIC_SFX",
                                    "wav_path": str(conformed),
                                    "commercial_cleared": False,
                                    "usage_mode": "organic",
                                    "reference": mi_ref_meta,
                                    "qa": mi_qa,
                                }
                        except Exception:
                            pass
                    else:
                        # Paid-Ad Governance: Analyze acoustic envelope strictly as reference, NEVER ship raw file
                        ref_profile = self.audio_bridge.analyze_sfx_reference(Path(mi_path))

            # Commercial-safe path (or organic fallback): synthesize 100% copyright-clean studio lookalike
            synth_wav = self.audio_bridge.synthesize_meme_reference_dsp(
                cue_tag=cue_name,
                reference_profile=ref_profile,
                duration_sec=max(0.55, dur),
                output_path=target_wav,
            )
            synth_qa = self.audio_bridge.evaluate_audio_qa(synth_wav, kind="sfx")
            return {
                "source_mode": "COMMERCIAL_REF_SYNTHESIZED" if is_commercial else "GENERATED_MEME_DSP_SFX",
                "wav_path": str(synth_wav),
                "commercial_cleared": True,
                "usage_mode": "commercial_paid_ad" if is_commercial else "organic",
                "reference_used": mi_ref_meta if is_commercial else None,
                "reference_profile": ref_profile,
                "qa": synth_qa,
            }

        # Branch B: Generate-First Structural DSP SFX (motion glue, transitions, clicks)
        recipes = self._select_dsp_recipes(cue_name, archetype)
        sfx_lib = self.audio_bridge._sfx_lib
        sr = self.audio_bridge.SAMPLE_RATE
        n_samples = int(dur * sr)
        canvas = np.zeros((n_samples, 2), dtype=np.float64)

        generated_ok = False
        if sfx_lib is not None and hasattr(sfx_lib, "GENERATORS"):
            gens = sfx_lib.GENERATORS
            for idx, gname in enumerate(recipes):
                fn = gens.get(gname)
                if fn is None:
                    continue
                seed_val = (abs(hash(f"{cue_name}:{idx}")) % 9000) + 10
                sig_params = inspect.signature(fn).parameters
                call_kw: Dict[str, Any] = {}
                if "seed" in sig_params:
                    call_kw["seed"] = seed_val
                if "dur" in sig_params:
                    # Keep short mechanical accents crisp, let swooshes/risers/swells span full dur
                    call_kw["dur"] = dur if gname in {"whoosh", "riser", "swell", "tapestop", "paper", "shimmer"} else min(dur, 1.4)
                for p_key in ("pan_from", "pan_to", "peak_at", "pan", "f_lo", "f_hi", "f0", "f1", "heavy"):
                    if p_key in sig_params and p_key in opts:
                        call_kw[p_key] = opts[p_key]
                clip = np.asarray(fn(**call_kw), dtype=np.float64)
                stagger = float(opts.get("stagger_sec", 0.055)) if gname not in {"snap", "impact", "subdrop"} else float(opts.get("impact_offset_sec", idx * 0.045))
                offset = min(int((idx * stagger if idx > 0 else 0.0) * sr), max(0, n_samples - 1))
                end = min(n_samples, offset + len(clip))
                if end > offset:
                    gain = 0.90 if idx == 0 else 0.62
                    canvas[offset:end] += clip[: end - offset] * gain
                    generated_ok = True

        if not generated_ok:
            wav_path = self.audio_bridge.generate_sfx(
                action_tag=cue_name,
                style_spec=style_spec,
                beat_duration=dur,
                archetype=archetype,
            )
        else:
            fade_n = min(n_samples // 4, int(0.035 * sr))
            if fade_n > 0:
                canvas[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)[:, None]
            target_wav.parent.mkdir(parents=True, exist_ok=True)
            wav_path = target_wav
            self.audio_bridge._write_stereo_wav(wav_path, canvas)

        qa = self.audio_bridge.evaluate_audio_qa(wav_path, kind="sfx")
        if qa.get("passed") and float(qa.get("score", 0.0)) >= min_qa_score and not require_organic_foley:
            return {
                "source_mode": "GENERATED_DSP_SFX",
                "wav_path": str(wav_path),
                "commercial_cleared": True,
                "recipes": recipes,
                "qa": qa,
            }

        # Source fallback only if generated SFX failed QA or real-world organic Foley requested
        ext = self.asset_router.fetch_sfx_or_foley(
            query=cue_name,
            max_duration_sec=dur,
            allow_myinstants=(allow_myinstants and not is_commercial),
            commercial_safe_only=is_commercial,
        )
        best = ext.get("best_candidate") or {}
        ext_path = best.get("local_path")
        if ext_path and Path(ext_path).is_file():
            try:
                conformed = self._conform_sfx_wav(Path(ext_path), target_wav, max_dur_sec=max(0.8, dur))
                ext_qa = self.audio_bridge.evaluate_audio_qa(conformed, kind="sfx")
                if ext_qa.get("passed"):
                    return {
                        "source_mode": f"FALLBACK_{ext.get('provider', 'EXTERNAL')}",
                        "wav_path": str(conformed),
                        "commercial_cleared": bool(best.get("commercial_cleared", is_commercial)),
                        "qa": ext_qa,
                        "generated_qa": qa,
                    }
            except Exception:
                pass

        return {
            "source_mode": "GENERATED_DSP_SFX_RETAINED",
            "wav_path": str(wav_path),
            "commercial_cleared": True,
            "recipes": recipes,
            "qa": qa,
        }

    def produce_carousel_audio_pack(
        self,
        carousel_id: str,
        bgm_caption: str,
        bgm_bpm: int,
        slide_names: List[str],
        slide_flight_cues: List[List[Tuple[Any, ...]]],
        out_dir: Path,
        slide_duration_sec: float = 8.0,
        archetype: str = "A1",
        seeds: Optional[List[int]] = None,
        lyrics_structure: Optional[str] = None,
        inference_steps: int = 12,
        usage_mode: str = "organic",
        allow_myinstants: bool = True,
        hook_vacuum: Optional[Tuple[float, float, float]] = None,
    ) -> Dict[str, Any]:
        """
        Generates a complete, clean v4 Carousel audio suite:
          1. Original multi-phrase ACE-Step 1.5 BGM stem (`N * slide_duration_sec`),
             sliced smoothly into 5 seamless 8s slide stems + full 40s showcase MP3.
          2. Custom generate-first SFX cues per slide beat (with Acoustic QA report).
          3. Exported `sfx_only/` WAVs + mixed `mixed/` WAVs ready for MP4 muxing.
        """
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        audio_sub = out_dir / "Audio"
        car_audio = out_dir / carousel_id / "_audio_build"
        sfx_gen_dir = car_audio / "sfx_generated"
        sfx_only_dir = car_audio / "sfx_only"
        mixed_dir = car_audio / "mixed"
        for d in (audio_sub, sfx_gen_dir, sfx_only_dir, mixed_dir):
            d.mkdir(parents=True, exist_ok=True)

        total_dur = float(len(slide_names)) * float(slide_duration_sec)
        master_bgm_wav = audio_sub / f"{carousel_id}_acestep_bgm_{int(total_dur)}s.wav"
        bgm_res = self.produce_bgm(
            caption=bgm_caption,
            duration_sec=total_dur + 2.0,
            bpm=bgm_bpm,
            archetype=archetype,
            seeds=seeds or [11, 29],
            lyrics_structure=lyrics_structure,
            inference_steps=inference_steps,
            output_wav_path=master_bgm_wav,
            job_name=f"{carousel_id}_v4_bgm",
        )

        sr = self.audio_bridge.SAMPLE_RATE
        n_slide = int(slide_duration_sec * sr)
        n_total = n_slide * len(slide_names)

        # Load master BGM as stereo float64
        raw_pcm = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", bgm_res["wav_path"], "-vn", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
            capture_output=True,
            check=True,
        ).stdout
        bgm_arr = np.frombuffer(raw_pcm, dtype=np.float32).reshape(-1, 2).astype(np.float64)
        if len(bgm_arr) < n_total:
            reps = (n_total // max(1, len(bgm_arr))) + 1
            bgm_arr = np.tile(bgm_arr, (reps, 1))
        bgm_arr = bgm_arr[:n_total]

        # Subtle polish fade at loop ends + showcase MP3 export
        bgm_mp3 = audio_sub / f"{carousel_id}_bg_music_{int(total_dur)}s.mp3"
        self.audio_bridge._write_stereo_wav(master_bgm_wav, bgm_arr)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(master_bgm_wav), "-c:a", "libmp3lame", "-b:a", "256k", str(bgm_mp3)],
            check=True,
        )

        # Save an 8s loop preview clip too
        loop8_wav = audio_sub / f"{carousel_id}_bg_loop_8s.wav"
        loop8_mp3 = audio_sub / f"{carousel_id}_bg_loop_8s.mp3"
        loop_slice = bgm_arr[:n_slide].copy()
        xf = min(n_slide // 10, int(0.15 * sr))
        loop_slice[:xf] *= np.linspace(0.0, 1.0, xf)[:, None]
        loop_slice[-xf:] *= np.linspace(1.0, 0.0, xf)[:, None]
        self.audio_bridge._write_stereo_wav(loop8_wav, loop_slice)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(loop8_wav), "-c:a", "libmp3lame", "-b:a", "256k", str(loop8_mp3)],
            check=True,
        )

        sfx_report: List[Dict[str, Any]] = []
        mixed_slides: Dict[str, str] = {}
        sfx_only_slides: Dict[str, str] = {}

        for idx, sname in enumerate(slide_names):
            bed = bgm_arr[idx * n_slide : (idx + 1) * n_slide].copy() * 0.42
            # Optional Hook Vacuum Pocket on Slide 1 (duck BGM before abrupt strike -> slam groove in!)
            if idx == 0 and hook_vacuum is not None:
                v_hold_until, v_recover_end, v_floor = hook_vacuum
                i_duck = max(1, min(n_slide - 1, int(float(v_hold_until) * sr)))
                i_rec = max(i_duck + 1, min(n_slide, int(float(v_recover_end) * sr)))
                env_v = np.ones(n_slide, dtype=np.float64)
                env_v[:i_duck] = float(v_floor)
                env_v[i_duck:i_rec] = np.linspace(float(v_floor), 1.0, i_rec - i_duck) ** 1.5
                bed *= env_v[:, None]
            # Smooth micro-fades on each 8s carousel card so swipe-loops never click
            f_n = int(0.025 * sr)
            bed[:f_n] *= np.linspace(0.0, 1.0, f_n)[:, None]
            bed[-f_n:] *= np.linspace(1.0, 0.0, f_n)[:, None]

            sfx_bus = np.zeros((n_slide, 2), dtype=np.float64)
            cues = slide_flight_cues[idx] if idx < len(slide_flight_cues) else []
            for cue_i, cue_item in enumerate(cues):
                if len(cue_item) >= 4 and isinstance(cue_item[3], dict):
                    cue_tag, t_at, gain, cue_opts = cue_item[0], cue_item[1], cue_item[2], dict(cue_item[3])
                else:
                    cue_tag, t_at, gain = cue_item[0], cue_item[1], cue_item[2]
                    cue_opts = {}
                safe_cue = "".join(c if (c.isalnum() or c in "_-") else "_" for c in str(cue_tag)).strip("_") or f"cue{cue_i}"
                cue_out = sfx_gen_dir / f"{sname}_cue{cue_i}_{safe_cue}.wav"
                default_dur = 0.90 if ("whoosh" in str(cue_tag).lower() or "sweep" in str(cue_tag).lower() or "riser" in str(cue_tag).lower() or "swell" in str(cue_tag).lower()) else (0.75 if self._is_meme_or_anime_cue(cue_tag) else 0.55)
                cue_dur = float(cue_opts.get("dur", default_dur))
                sfx_res = self.produce_sfx(
                    cue_name=cue_tag,
                    archetype=archetype,
                    beat_duration=cue_dur,
                    usage_mode=usage_mode,
                    allow_myinstants=allow_myinstants,
                    output_wav_path=cue_out,
                    dsp_opts=cue_opts,
                )
                sfx_report.append({"slide": sname, "cue": cue_tag, "t": t_at, **sfx_res})
                raw_sfx = subprocess.run(
                    ["ffmpeg", "-v", "error", "-i", sfx_res["wav_path"], "-vn", "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
                    capture_output=True,
                    check=True,
                ).stdout
                clip = np.frombuffer(raw_sfx, dtype=np.float32).reshape(-1, 2).astype(np.float64)
                pk = float(np.max(np.abs(clip))) or 1.0
                clip = (clip / pk) * float(gain)
                pos = int(float(t_at) * sr)
                end = min(n_slide, pos + len(clip))
                if end > pos:
                    sfx_bus[pos:end] += clip[: end - pos] * 0.72

            mix = bed + sfx_bus
            mx_wav = mixed_dir / f"{sname}.wav"
            so_wav = sfx_only_dir / f"{sname}.wav"
            self.audio_bridge._write_stereo_wav(mx_wav, mix)
            self.audio_bridge._write_stereo_wav(so_wav, sfx_bus)
            mixed_slides[sname] = str(mx_wav)
            sfx_only_slides[sname] = str(so_wav)

        report_path = car_audio / "audio_producer_qa_report.json"
        summary = {
            "carousel_id": carousel_id,
            "bgm": bgm_res,
            "bgm_mp3": str(bgm_mp3),
            "bgm_loop_mp3": str(loop8_mp3),
            "mixed_slides": mixed_slides,
            "sfx_only_slides": sfx_only_slides,
            "sfx_report": sfx_report,
        }
        report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary
