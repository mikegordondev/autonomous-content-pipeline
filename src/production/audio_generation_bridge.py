"""
Style-Aware Audio Generation & Foley Synthesis Bridge (`AudioGenerationBridge`).

Eliminates generic cyber-slop audio defaults by binding sound effects (SFX) and
background musical stems directly to the active Style Spec v2 (`audio_grammar`)
and the 8 Content OS Archetypes (`A1`–`A8`).

Capabilities:
  1. Auto-discovers locally cached open-weights audio models (`ACE-Step 1.5`,
     `AudioCraft`/`MusicGen`, `AudioLDM`, `Stable Audio`) in HuggingFace, ComfyUI,
     Pinokio, or workspace `models/` directories.
  2. Composes style-bound SFX and BGM prompts while deterministically scrubbing
     every forbidden sonic cliché listed in `audio_grammar.banned_audio`.
  3. Synthesizes real, playable 48 kHz stereo `.wav` foley cues and atmospheric
     music stems locally ($0 cost) via `motion-studio`'s `sfx_lib.py` procedural
     DSP generators so every beat has immediate tactile audio on disk.
"""

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np


class AudioGenerationBridge:
    """
    Connects Phase 3 Beat Choreography & Style Specs to local audio model discovery
    and deterministic 48 kHz tactile WAV synthesis.
    """

    SAMPLE_RATE = 48000

    # Complete 8-Archetype Sonic Matrix (A1 - A8) — Non-Generic Producer Captions
    ARCHETYPE_AUDIO_DEFAULTS: Dict[str, Dict[str, Any]] = {
        "A1": {
            "sfx_palette": "subtle glass tap, soft mechanical switch, clean low sub-thud",
            "bgm_style": (
                "tight dry Juno-60 bassline pluck, crisp muted rimshot and brushed hat pocket, "
                "warm close-mic Rhodes minor-9th stabs, tape saturation, zero slushy reverb, 118 bpm"
            ),
            "lyrics_structure": (
                "[Intro - stripped analog sub pulse and rim click]\n"
                "[Verse - syncopated bass pocket enters]\n"
                "[Pre-Drop - rising resonant sweep]\n"
                "[Drop - crisp percussive synth chord groove]\n"
                "[Outro - dry sustain release]"
            ),
            "sfx_generators": ["pop", "snap"],
            "banned": ["8-bit coin", "cartoon pop", "harsh laser", "cyberpunk glitch siren", "corporate ukulele"],
        },
        "A2": {
            "sfx_palette": "crisp cardstock rustle, physical paper tear, scissor snip, camera shutter",
            "bgm_style": (
                "close-mic upright acoustic bass fingerstyle pocket, dry brushed jazz kit snare, "
                "warm felt upright piano hammers with woody room ambiance, crisp acoustic percussion, 108 bpm"
            ),
            "lyrics_structure": (
                "[Intro - dry upright bass riff and brush sweep]\n"
                "[Verse - felt piano chord stabs enter]\n"
                "[Bridge - percussion turnaround fill]\n"
                "[Drop - warm acoustic pocket groove]\n"
                "[Outro - clean chord sustain]"
            ),
            "sfx_generators": ["paper", "shutter"],
            "banned": ["cyberpunk synth", "digital glitch", "laser zap", "EDM riser", "sci-fi whoosh"],
        },
        "A3": {
            "sfx_palette": "tactile mechanical key click, magnetic timeline snap, subtle air whoosh",
            "bgm_style": (
                "dry close-mic Wurlitzer 200A electric piano through light tape drive, muted electric "
                "bass pocket, crisp ghost-note snare rimshot, neo-soul minor voicings, zero vocal mud, 96 bpm"
            ),
            "lyrics_structure": (
                "[Intro - stripped Wurlitzer chord motif]\n"
                "[Verse - tight rimshot drum pocket]\n"
                "[Pre-Drop - crisp drum fill turnaround]\n"
                "[Drop - warm bass and Wurlitzer lock-in]\n"
                "[Outro - mellow decay]"
            ),
            "sfx_generators": ["key", "snap"],
            "banned": ["cartoon boing", "airhorn", "harsh dubstep bass"],
        },
        "A4": {
            "sfx_palette": "crisp whip pan air whoosh, punchy low impact thud, stopwatch tick",
            "bgm_style": (
                "punchy live funk drum break, slap muted bassline groove, dry brass horn stabs, "
                "tight handclap pocket, dry studio mix, high kinetic forward drive, 124 bpm"
            ),
            "lyrics_structure": (
                "[Intro - tight kick and dry snare pickup]\n"
                "[Verse - driving muted bass pocket]\n"
                "[Drop - punchy drum break and stab hook]\n"
                "[Outro - clean tail stop]"
            ),
            "sfx_generators": ["whoosh", "impact"],
            "banned": ["sleepy ambient drone", "sci-fi laser zap", "8-bit arcade"],
        },
        "A5": {
            "sfx_palette": "felt-tip highlighter marker squeak on paper, microfiche click, archival folder slap",
            "bgm_style": (
                "investigative wooden marimba ostinato, spiccato muted cello pizzicato pulse, "
                "ticking studio woodblock pocket, noir analog Rhodes undertone, 112 bpm"
            ),
            "lyrics_structure": (
                "[Intro - woodblock tick and solo marimba]\n"
                "[Verse - pizzicato cello groove enters]\n"
                "[Pre-Drop - rising tension ostinato]\n"
                "[Drop - full investigative pulse]\n"
                "[Outro - crisp pizzicato stop]"
            ),
            "sfx_generators": ["paper", "tick"],
            "banned": ["upbeat corporate ukulele", "trap hi-hats", "heavy metal", "EDM drop"],
        },
        "A6": {
            "sfx_palette": "warm harmonic marimba blip, gentle pneumatic valve hiss, soft bell chime",
            "bgm_style": (
                "curious tactile Moog bass arpeggio, warm acoustic xylophone and celesta motif, "
                "dry tight indie electro percussion, crisp wooden shakers, 116 bpm"
            ),
            "lyrics_structure": (
                "[Intro - celesta motif and soft shaker]\n"
                "[Verse - bouncy analog bass arpeggio]\n"
                "[Drop - playful synth lead and percussion]\n"
                "[Outro - bell sustain]"
            ),
            "sfx_generators": ["blip", "chime"],
            "banned": ["harsh industrial screech", "horror drone", "cartoon horn"],
        },
        "A7": {
            "sfx_palette": "deep 45Hz sub-bass drop, vintage 35mm projector click, dark atmospheric swell",
            "bgm_style": (
                "cinematic solo bowed cello phrase, deep contrabass swell, subtle analog Prophet-5 "
                "brass pad, crisp orchestral timpani punctuation, tense documentary pacing, 92 bpm"
            ),
            "lyrics_structure": (
                "[Intro - low contrabass tension drone]\n"
                "[Verse - solo cello motif enters]\n"
                "[Pre-Drop - bowed string swell]\n"
                "[Drop - deep sub-impact and percussive pulse]\n"
                "[Outro - resonant bowed tail]"
            ),
            "sfx_generators": ["subdrop", "shutter"],
            "banned": ["happy whistling", "bright corporate pop", "cartoon boing", "ukulele"],
        },
        "A8": {
            "sfx_palette": "fine fountain pen nib scratch, subtle dry chalk stroke, soft warm chime",
            "bgm_style": (
                "sparse intimate felt piano intervals with damper pedal mechanical warmth, "
                "subdued warm tape drone, soft brush pulse, minimalist open headspace, 88 bpm"
            ),
            "lyrics_structure": (
                "[Intro - sparse solo piano notes]\n"
                "[Verse - subtle warm tape pad support]\n"
                "[Drop - delicate emotional motif]\n"
                "[Outro - quiet felt decay]"
            ),
            "sfx_generators": ["tick", "paper"],
            "banned": ["busy percussion", "vocals", "aggressive EDM", "trap drums"],
        },
    }

    KNOWN_MODEL_KEYWORDS = ("ace-step", "acestep", "audiocraft", "musicgen", "audioldm", "stable-audio")

    def __init__(self, workspace_root: str = "."):
        self.workspace = Path(workspace_root)
        self.output_dir = self.workspace / "data" / "output" / "audio"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._sfx_lib = self._load_sfx_lib()
        self._audiolib = self._load_audiolib()
        self.acestep_info = self._discover_acestep_checkout()
        self.local_model_info = self.discover_local_model()

    def _load_audiolib(self) -> Optional[Any]:
        """Loads `motion-studio`'s deterministic `audiolib.py` QA utilities."""
        candidates = [
            self.workspace / ".agents" / "skills" / "motion-studio" / "scripts" / "music" / "audiolib.py",
            Path(__file__).resolve().parents[2] / ".agents" / "skills" / "motion-studio" / "scripts" / "music" / "audiolib.py",
        ]
        for path in candidates:
            if path.exists():
                try:
                    spec = importlib.util.spec_from_file_location("motion_studio_audiolib", str(path))
                    if spec and spec.loader:
                        mod = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(mod)
                        return mod
                except Exception:
                    continue
        return None

    def _discover_acestep_checkout(self) -> Dict[str, Any]:
        """
        Resolves the local ACE-Step 1.5 checkout via `MOTION_STUDIO_ACESTEP`,
        `.agents/skills/motion-studio/.acestep`, or `~/motion-studio-tools/ACE-Step-1.5`.
        """
        pointer_files = [
            self.workspace / ".agents" / "skills" / "motion-studio" / ".acestep",
            Path(__file__).resolve().parents[2] / ".agents" / "skills" / "motion-studio" / ".acestep",
        ]
        candidates: List[Optional[Path]] = []
        env_root = os.environ.get("MOTION_STUDIO_ACESTEP")
        if env_root:
            candidates.append(Path(env_root))
        for pf in pointer_files:
            if pf.is_file():
                txt = pf.read_text(encoding="utf-8").strip()
                if txt:
                    candidates.append(Path(txt))
        candidates.append(Path.home() / "motion-studio-tools" / "ACE-Step-1.5")

        for root in candidates:
            if not root or not root.exists():
                continue
            py_win = root / ".venv" / "Scripts" / "python.exe"
            py_nix = root / ".venv" / "bin" / "python"
            py_exe = py_win if py_win.is_file() else (py_nix if py_nix.is_file() else None)
            ckpt_dir = root / "checkpoints"
            if py_exe and (root / "acestep").is_dir() and ckpt_dir.is_dir():
                return {
                    "available": True,
                    "root": str(root),
                    "python_exe": str(py_exe),
                    "checkpoints_dir": str(ckpt_dir),
                    "gen_song_script": str(
                        Path(__file__).resolve().parents[2]
                        / ".agents" / "skills" / "motion-studio" / "scripts" / "music" / "gen_song.py"
                    ),
                    "decode_script": str(
                        Path(__file__).resolve().parents[2]
                        / ".agents" / "skills" / "motion-studio" / "scripts" / "music" / "decode_latents.py"
                    ),
                }
        return {"available": False, "root": None, "python_exe": None}

    def _load_sfx_lib(self) -> Optional[Any]:
        """Loads procedural 48 kHz DSP generators from `.agents/skills/motion-studio/scripts/sfx/sfx_lib.py`."""
        candidates = [
            self.workspace / ".agents" / "skills" / "motion-studio" / "scripts" / "sfx" / "sfx_lib.py",
            Path(__file__).resolve().parents[2] / ".agents" / "skills" / "motion-studio" / "scripts" / "sfx" / "sfx_lib.py",
        ]
        for path in candidates:
            if path.exists():
                try:
                    spec = importlib.util.spec_from_file_location("motion_studio_sfx_lib", str(path))
                    if spec and spec.loader:
                        mod = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(mod)
                        return mod
                except Exception:
                    continue
        return None

    def discover_local_model(self) -> Dict[str, Any]:
        """
        Scans local ACE-Step checkout first, then standard local model caches
        (HuggingFace Hub, workspace `models/`, ComfyUI, Pinokio).
        """
        if getattr(self, "acestep_info", None) and self.acestep_info.get("available"):
            return {
                "available": True,
                "engine": "ACE-Step-1.5",
                "model_dir": self.acestep_info["root"],
                "weights_path": self.acestep_info["checkpoints_dir"],
                "python_exe": self.acestep_info["python_exe"],
            }

        search_roots = [
            Path.home() / ".cache" / "huggingface" / "hub",
            self.workspace / "models",
            Path.home() / "ComfyUI" / "models" / "audio",
            Path.home() / "pinokio" / "api",
        ]

        for root in search_roots:
            if not root.exists():
                continue
            try:
                for entry in root.iterdir():
                    low_name = entry.name.lower()
                    if any(k in low_name for k in self.KNOWN_MODEL_KEYWORDS):
                        weight_file: Optional[Path] = None
                        if entry.is_dir():
                            for ext in ("*.safetensors", "*.bin", "*.pt"):
                                matches = list(entry.rglob(ext))
                                if matches:
                                    weight_file = matches[0]
                                    break
                        elif entry.suffix in {".safetensors", ".bin", ".pt"}:
                            weight_file = entry

                        engine_family = "ACE-Step" if ("ace-step" in low_name or "acestep" in low_name) else entry.name
                        return {
                            "available": True,
                            "engine": engine_family,
                            "model_dir": str(entry),
                            "weights_path": str(weight_file) if weight_file else str(entry),
                        }
            except Exception:
                continue

        return {
            "available": False,
            "engine": "procedural_dsp_fallback",
            "model_dir": None,
            "weights_path": None,
        }

    @staticmethod
    def _scrub_banned_terms(prompt_text: str, banned_terms: List[str]) -> str:
        cleaned = prompt_text
        for term in banned_terms:
            if not term:
                continue
            cleaned = re.sub(re.escape(term), "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,;-")
        return cleaned

    def compose_audio_prompt(
        self,
        beat_data: Dict[str, Any],
        style_spec: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Constructs archetype- and Style-Spec-bound SFX & BGM prompts, stripping any
        forbidden sonic clichés in `banned_audio`.
        """
        style_spec = style_spec or {}
        raw_arch = str(
            style_spec.get("archetype")
            or style_spec.get("archetype_binding")
            or beat_data.get("archetype")
            or "A1"
        ).upper()
        arch_code = raw_arch[:2] if raw_arch[:2] in self.ARCHETYPE_AUDIO_DEFAULTS else "A1"
        defaults = self.ARCHETYPE_AUDIO_DEFAULTS[arch_code]

        audio_grammar = style_spec.get("audio_grammar") or {}
        sfx_palette = audio_grammar.get("sfx_palette") or defaults["sfx_palette"]
        bgm_style = audio_grammar.get("bgm_style") or defaults["bgm_style"]

        banned_list: List[str] = list(
            dict.fromkeys([*(defaults.get("banned") or []), *(audio_grammar.get("banned_audio") or [])])
        )

        motion = beat_data.get("motion_grammar") or {}
        action = str(
            motion.get("transformation")
            or beat_data.get("visual_transformation")
            or beat_data.get("sfx_cue")
            or "smooth transition"
        )

        raw_sfx_prompt = (
            f"Foley sound effect for '{action}', sonic texture: {sfx_palette}, "
            f"dry studio recording, crisp transient, zero reverb tail"
        )
        raw_bgm_prompt = (
            f"Instrumental underscore: {bgm_style}, scooped 1kHz vocal pocket, "
            f"broadcast mastered, loop-ready stem"
        )

        sfx_prompt = self._scrub_banned_terms(raw_sfx_prompt, banned_list)
        bgm_prompt = self._scrub_banned_terms(raw_bgm_prompt, banned_list)

        return {
            "archetype": arch_code,
            "sfx_prompt": sfx_prompt,
            "bgm_prompt": bgm_prompt,
            "banned_audio": banned_list,
            "local_model": self.local_model_info,
        }

    def _load_audio_mono_48k(self, audio_path: Path) -> np.ndarray:
        """Reads WAV/MP3 cleanly into mono float32 [-1, 1] at 48 kHz using wave or ffmpeg."""
        if audio_path.suffix.lower() == ".wav":
            try:
                with wave.open(str(audio_path), "rb") as wf:
                    ch = wf.getnchannels()
                    sw = wf.getsampwidth()
                    raw = wf.readframes(wf.getnframes())
                dtype_map = {2: np.int16, 4: np.int32}
                if sw in dtype_map:
                    arr = np.frombuffer(raw, dtype=dtype_map[sw]).astype(np.float32)
                    arr /= float(2 ** (8 * sw - 1))
                    if ch > 1:
                        arr = arr.reshape(-1, ch).mean(axis=1)
                    return arr
            except Exception:
                pass
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", str(self.SAMPLE_RATE), "-f", "f32le", "-"],
            capture_output=True,
            check=True,
        )
        return np.frombuffer(proc.stdout, dtype=np.float32).copy()

    def evaluate_audio_qa(
        self,
        audio_path: Path,
        kind: str = "sfx",
        expected_duration_sec: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Deterministic acoustic QA for generated or sourced audio.
        Checks clipping, dead silence, RMS energy, transient crest factor (SFX),
        and musical sustain continuity (BGM).
        """
        p = Path(audio_path)
        if not p.is_file() or p.stat().st_size < 256:
            return {"passed": False, "score": 0.0, "reason": "missing_or_empty_file", "metrics": {}}

        samples = self._load_audio_mono_48k(p)
        if samples.size < 480:
            return {"passed": False, "score": 0.0, "reason": "too_short", "metrics": {}}

        dur = float(samples.size) / float(self.SAMPLE_RATE)
        peak = float(np.max(np.abs(samples)))
        rms = float(np.sqrt(np.mean(samples ** 2)))
        rms_db = float(20.0 * np.log10(max(rms, 1e-7)))
        peak_db = float(20.0 * np.log10(max(peak, 1e-7)))
        crest_db = peak_db - rms_db
        active_ratio = float(np.mean(np.abs(samples) > 0.004))

        metrics: Dict[str, Any] = {
            "duration_sec": round(dur, 2),
            "peak": round(peak, 4),
            "rms_db": round(rms_db, 2),
            "crest_db": round(crest_db, 2),
            "active_ratio": round(active_ratio, 3),
        }

        if peak < 0.005 or rms_db < -54.0:
            return {"passed": False, "score": 0.1, "reason": "silent_or_under_modulated", "metrics": metrics}
        if peak >= 0.998:
            clipped_frac = float(np.mean(np.abs(samples) >= 0.998))
            metrics["clipped_frac"] = round(clipped_frac, 4)
            if clipped_frac > 0.01:
                return {"passed": False, "score": 0.3, "reason": "digital_clipping", "metrics": metrics}

        score = 0.85
        if kind == "bgm":
            if expected_duration_sec and dur < expected_duration_sec * 0.80:
                return {"passed": False, "score": 0.4, "reason": "truncated_duration", "metrics": metrics}
            if self._audiolib is not None:
                try:
                    x22 = self._audiolib.load(str(p))
                    m_end = float(self._audiolib.musical_end(x22))
                    s_end = float(self._audiolib.sustain_end(x22))
                    metrics["musical_end_sec"] = m_end
                    metrics["sustain_end_sec"] = s_end
                    if m_end < dur * 0.72:
                        return {"passed": False, "score": 0.45, "reason": "early_music_dropout", "metrics": metrics}
                    score = min(0.98, 0.78 + 0.20 * (m_end / max(dur, 1.0)))
                except Exception:
                    pass
            if active_ratio < 0.45:
                return {"passed": False, "score": 0.45, "reason": "sparse_dead_gaps", "metrics": metrics}
        else:
            # SFX QA: ensure crisp transient or textured sweep rather than flat hum
            if crest_db < 3.0 and active_ratio > 0.95:
                return {"passed": False, "score": 0.50, "reason": "flat_sine_or_no_transient", "metrics": metrics}
            score = min(0.96, 0.75 + min(crest_db, 18.0) * 0.01)

        return {"passed": True, "score": round(score, 3), "reason": "ok", "metrics": metrics}

    def generate_acestep_music(
        self,
        caption: str,
        duration_sec: float = 40.0,
        bpm: int = 118,
        seeds: Optional[List[int]] = None,
        job_name: Optional[str] = None,
        lm_model: str = "acestep-5Hz-lm-0.6B",
        inference_steps: int = 12,
        lyrics_structure: Optional[str] = None,
        shift: float = 3.2,
        output_wav_path: Optional[Path] = None,
        separate_stems: bool = False,
        timeout_sec: int = 600,
    ) -> Dict[str, Any]:
        """
        Executes real two-stage ACE-Step 1.5 inference (DiT+LM -> latents -> VAE decode)
        inside `~/motion-studio-tools/ACE-Step-1.5` using its `.venv` Python.
        Supports `lyrics_structure` structural arrangement tags while remaining purely instrumental.
        """
        if not self.acestep_info.get("available"):
            return {"ok": False, "reason": "acestep_checkout_not_found"}

        seeds = seeds or [11, 29]
        safe_job = re.sub(r"[^a-zA-Z0-9_-]+", "_", (job_name or "acestep_bgm")).strip("_") or "acestep_bgm"
        job_dir = (self.output_dir / "acestep_jobs" / safe_job).resolve()
        audio_dir = job_dir / "audio"
        takes_dir = audio_dir / "takes"
        audio_dir.mkdir(parents=True, exist_ok=True)
        takes_dir.mkdir(parents=True, exist_ok=True)

        song_cfg = {
            "mode": "score",
            "caption": caption,
            "lyrics": lyrics_structure or self.ARCHETYPE_AUDIO_DEFAULTS["A1"]["lyrics_structure"],
            "instrumental": True,
            "use_cot_caption": False,
            "language": "en",
            "bpm": int(bpm),
            "timesignature": "4",
            "duration": float(duration_sec),
            "target_duration": max(4.0, float(duration_sec) - 1.5),
            "inference_steps": int(inference_steps),
            "shift": float(shift),
            "lm": lm_model,
            "seeds": [int(s) for s in seeds],
        }
        (audio_dir / "song.json").write_text(json.dumps(song_cfg, indent=2), encoding="utf-8")

        ace_root = self.acestep_info["root"]
        py_exe = self.acestep_info["python_exe"]
        gen_script = self.acestep_info["gen_song_script"]
        dec_script = self.acestep_info["decode_script"]

        env = os.environ.copy()
        env.update(
            {
                "TOKENIZERS_PARALLELISM": "false",
                "ACESTEP_SAVE_MEMORY": "1",
                "PYTHONUNBUFFERED": "1",
                "PYTHONIOENCODING": "utf-8",
            }
        )

        # Remove stale UUID placeholder WAVs if re-running same job dir
        gen_proc = subprocess.run(
            [py_exe, gen_script, str(job_dir), *[str(s) for s in seeds]],
            cwd=ace_root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        (audio_dir / "gen.log").write_text((gen_proc.stdout or "") + "\n" + (gen_proc.stderr or ""), encoding="utf-8")
        if gen_proc.returncode != 0:
            return {
                "ok": False,
                "reason": f"gen_song_failed_rc_{gen_proc.returncode}",
                "log_path": str(audio_dir / "gen.log"),
                "stderr_tail": (gen_proc.stderr or gen_proc.stdout or "")[-600:],
            }

        dec_proc = subprocess.run(
            [py_exe, dec_script, str(job_dir)],
            cwd=ace_root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        (audio_dir / "decode.log").write_text((dec_proc.stdout or "") + "\n" + (dec_proc.stderr or ""), encoding="utf-8")
        if dec_proc.returncode != 0:
            return {
                "ok": False,
                "reason": f"decode_latents_failed_rc_{dec_proc.returncode}",
                "log_path": str(audio_dir / "decode.log"),
                "stderr_tail": (dec_proc.stderr or dec_proc.stdout or "")[-600:],
            }

        # Clean UUID placeholder files generated internally by ACE-Step
        for p in takes_dir.glob("*-*-*-*-*.wav"):
            p.unlink(missing_ok=True)

        takes = sorted(takes_dir.glob("seed*.wav"))
        if not takes:
            return {"ok": False, "reason": "no_decoded_seed_wavs", "takes_dir": str(takes_dir)}

        scored: List[Dict[str, Any]] = []
        for tk in takes:
            qa = self.evaluate_audio_qa(tk, kind="bgm", expected_duration_sec=duration_sec)
            scored.append({"path": str(tk), **qa})
        scored.sort(key=lambda item: item.get("score", 0.0), reverse=True)
        winner = scored[0]
        winner_path = Path(winner["path"])

        final_path = Path(output_wav_path) if output_wav_path else (self.output_dir / f"{safe_job}_acestep.wav")
        final_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(winner_path, final_path)

        stems: Dict[str, str] = {}
        if separate_stems and winner.get("passed"):
            stems_out = audio_dir / "stems"
            stem_proc = subprocess.run(
                [py_exe, "-m", "demucs", "-n", "htdemucs", "-o", str(stems_out), str(final_path)],
                cwd=ace_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            if stem_proc.returncode == 0:
                ht_dir = stems_out / "htdemucs" / final_path.stem
                if ht_dir.is_dir():
                    for st in ht_dir.glob("*.wav"):
                        stems[st.stem] = str(st)

        return {
            "ok": bool(winner.get("passed")),
            "engine": "ACE_STEP_1_5_INFERENCE",
            "wav_path": str(final_path),
            "winner_seed_wav": str(winner_path),
            "qa": winner,
            "all_takes": scored,
            "stems": stems,
            "job_dir": str(job_dir),
        }

    def _write_stereo_wav(self, path: Path, samples: np.ndarray) -> Path:
        arr = np.asarray(samples, dtype=np.float64)
        if arr.ndim == 1:
            arr = np.stack([arr, arr], axis=1)
        peak = float(np.max(np.abs(arr))) if arr.size else 0.0
        if peak > 0.98:
            arr = arr * (0.95 / peak)
        pcm = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(self.SAMPLE_RATE)
            wf.writeframes(pcm.tobytes())
        return path

    def generate_sfx(
        self,
        action_tag: str,
        style_spec: Optional[Dict[str, Any]] = None,
        beat_duration: float = 1.2,
        archetype: str = "A1",
    ) -> Path:
        """
        Synthesizes a deterministic, style-matched 48 kHz stereo `.wav` foley effect
        and writes a sidecar `.prompt.json` provenance record.
        """
        style_spec = style_spec or {}
        prompt_bundle = self.compose_audio_prompt(
            {"archetype": archetype, "motion_grammar": {"transformation": action_tag}},
            style_spec,
        )
        arch_code = prompt_bundle["archetype"]
        gen_names = self.ARCHETYPE_AUDIO_DEFAULTS[arch_code]["sfx_generators"]

        digest = hashlib.md5(f"{arch_code}:{action_tag}:{prompt_bundle['sfx_prompt']}".encode("utf-8")).hexdigest()[:10]
        safe_tag = re.sub(r"[^a-zA-Z0-9_]+", "_", action_tag.lower()).strip("_")[:24] or "cue"
        wav_path = self.output_dir / f"sfx_{arch_code.lower()}_{safe_tag}_{digest}.wav"
        meta_path = self.output_dir / f"sfx_{arch_code.lower()}_{safe_tag}_{digest}.prompt.json"

        n_samples = max(int(0.25 * self.SAMPLE_RATE), int(min(beat_duration, 3.0) * self.SAMPLE_RATE))
        canvas = np.zeros((n_samples, 2), dtype=np.float64)

        if self._sfx_lib is not None and hasattr(self._sfx_lib, "GENERATORS"):
            generators = self._sfx_lib.GENERATORS
            for idx, g_name in enumerate(gen_names):
                fn = generators.get(g_name)
                if fn is None:
                    continue
                clip = np.asarray(fn(), dtype=np.float64)
                offset = min(idx * int(0.08 * self.SAMPLE_RATE), max(0, n_samples - 1))
                end = min(n_samples, offset + len(clip))
                if end > offset:
                    canvas[offset:end] += clip[: end - offset] * (0.85 if idx == 0 else 0.55)
        else:
            # Pure numpy fallback transient
            t = np.arange(n_samples) / self.SAMPLE_RATE
            freq = 180.0 if arch_code in {"A2", "A5", "A7"} else 420.0
            mono = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.08) * 0.6
            canvas = np.stack([mono, mono], axis=1)

        self._write_stereo_wav(wav_path, canvas)
        meta_path.write_text(json.dumps(prompt_bundle, indent=2), encoding="utf-8")
        return wav_path

    def generate_music_stem(
        self,
        mood: str,
        style_spec: Optional[Dict[str, Any]] = None,
        duration_sec: float = 6.0,
        archetype: str = "A1",
        use_acestep: bool = True,
        bpm: Optional[int] = None,
        seeds: Optional[List[int]] = None,
        output_path: Optional[Path] = None,
    ) -> Path:
        """
        Generates a musical underscore stem (`.wav`).
        When `use_acestep=True` and ACE-Step 1.5 is available locally, executes real
        ACE-Step 1.5 DiT+VAE inference first and falls back to the 1 kHz-scooped
        harmonic numpy bed only if inference is unavailable or fails Acoustic QA.
        """
        style_spec = style_spec or {}
        prompt_bundle = self.compose_audio_prompt(
            {"archetype": archetype, "sfx_cue": mood},
            style_spec,
        )
        arch_code = prompt_bundle["archetype"]
        digest = hashlib.md5(f"bgm:{arch_code}:{mood}:{duration_sec}:{prompt_bundle['bgm_prompt']}".encode("utf-8")).hexdigest()[:10]
        wav_path = Path(output_path) if output_path else (self.output_dir / f"bgm_{arch_code.lower()}_{digest}.wav")
        wav_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path = wav_path.with_suffix(".prompt.json")

        if use_acestep and self.acestep_info.get("available"):
            target_bpm = int(bpm or (style_spec.get("audio_grammar") or {}).get("bpm") or 116)
            caption = f"{mood}, {prompt_bundle['bgm_prompt']}"
            ace_res = self.generate_acestep_music(
                caption=caption,
                duration_sec=max(4.0, float(duration_sec)),
                bpm=target_bpm,
                seeds=seeds or [11],
                job_name=f"bgm_{arch_code.lower()}_{digest}",
                output_wav_path=wav_path,
            )
            prompt_bundle["acestep_result"] = {k: v for k, v in ace_res.items() if k != "all_takes"}
            if ace_res.get("ok") and wav_path.is_file():
                prompt_bundle["engine_used"] = "ACE_STEP_1_5_INFERENCE"
                meta_path.write_text(json.dumps(prompt_bundle, indent=2), encoding="utf-8")
                return wav_path

        dur = max(1.0, float(duration_sec))
        n_samples = int(dur * self.SAMPLE_RATE)
        t = np.arange(n_samples) / self.SAMPLE_RATE

        # Root frequency tailored to archetype emotional register (scooped around 1kHz)
        root_hz_map = {
            "A1": 110.0,   # A2 dark minimal pulse
            "A2": 146.83,  # D3 warm upright pizzicato root
            "A3": 130.81,  # C3 studio Rhodes warm root
            "A4": 98.0,    # G2 driving bass
            "A5": 164.81,  # E3 investigative ostinato
            "A6": 196.0,   # G3 optimistic analog pad
            "A7": 65.41,   # C2 neo-classical deep cello
            "A8": 138.59,  # C#3 contemplative drone
        }
        root = root_hz_map.get(arch_code, 110.0)

        # Warm sub + fifth interval (< 500 Hz, leaving 800Hz-3kHz vocal pocket wide open)
        pad_l = 0.22 * np.sin(2 * np.pi * root * t) + 0.12 * np.sin(2 * np.pi * (root * 1.5) * t + 0.3)
        pad_r = 0.22 * np.sin(2 * np.pi * root * t + 0.15) + 0.12 * np.sin(2 * np.pi * (root * 1.5) * t + 0.6)
        env = np.minimum(1.0, t / 0.35) * np.minimum(1.0, (dur - t) / 0.45)
        stereo_bed = np.stack([pad_l * env, pad_r * env], axis=1)

        if self._sfx_lib is not None and hasattr(self._sfx_lib, "room_tone"):
            try:
                room = np.asarray(self._sfx_lib.room_tone(dur), dtype=np.float64)
                if len(room) >= n_samples:
                    stereo_bed += room[:n_samples] * 0.12
            except Exception:
                pass

        self._write_stereo_wav(wav_path, stereo_bed)
        meta_path.write_text(json.dumps(prompt_bundle, indent=2), encoding="utf-8")
        return wav_path

    # ------------------------------------------------------------------
    # Commercial-Safe Acoustic Reference Analysis & Meme/Anime Lookalikes
    # ------------------------------------------------------------------
    def analyze_sfx_reference(self, ref_audio_path: Path) -> Dict[str, Any]:
        """
        Extracts acoustic shape descriptors (duration, attack, decay slope, spectral sub/mid/high ratios)
        from any downloaded reference sound (e.g., MyInstants clip) so a 100% copyright-clean studio
        DSP equivalent can be synthesized for paid commercial ads.
        """
        sr = self.SAMPLE_RATE
        try:
            raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(ref_audio_path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                capture_output=True,
                check=True,
                timeout=12,
            ).stdout
            arr = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
        except Exception:
            return {"duration_sec": 0.75, "sub_ratio": 0.4, "high_ratio": 0.3, "decay_speed": 4.5}

        if arr.size < 200:
            return {"duration_sec": 0.75, "sub_ratio": 0.4, "high_ratio": 0.3, "decay_speed": 4.5}

        dur = min(2.2, max(0.35, float(len(arr)) / sr))
        env = np.abs(arr)
        peak_idx = int(np.argmax(env))
        attack_sec = max(0.004, float(peak_idx) / sr)

        spec = np.abs(np.fft.rfft(arr[: min(len(arr), sr * 2)]))
        freqs = np.fft.rfftfreq(min(len(arr), sr * 2), 1.0 / sr)
        total_e = float(np.sum(spec ** 2)) + 1e-12
        sub_ratio = float(np.sum(spec[freqs < 160.0] ** 2) / total_e)
        high_ratio = float(np.sum(spec[freqs > 2800.0] ** 2) / total_e)
        return {
            "duration_sec": round(dur, 3),
            "attack_sec": round(attack_sec, 4),
            "sub_ratio": round(sub_ratio, 3),
            "high_ratio": round(high_ratio, 3),
            "dominant_register": "sub_heavy" if sub_ratio > 0.38 else ("bright_metallic" if high_ratio > 0.32 else "mid_punch"),
        }

    def synthesize_meme_reference_dsp(
        self,
        cue_tag: str,
        reference_profile: Optional[Dict[str, Any]] = None,
        duration_sec: float = 0.85,
        output_path: Optional[Path] = None,
    ) -> Path:
        """
        Synthesizes 100% royalty-free 48 kHz stereo SFX modeled after popular meme & anime sound
        archetypes (`vine_boom`, `anime_glint`, `katana`, `power_aura`, `windows_error`, `record_scratch`,
        `cash_ding`, `nani`), shaped by optional `reference_profile` envelope/register analysis.
        """
        sr = self.SAMPLE_RATE
        prof = reference_profile or {}
        dur = min(2.0, max(0.35, float(prof.get("duration_sec") or duration_sec)))
        n = int(dur * sr)
        t = np.arange(n, dtype=np.float64) / sr
        low = cue_tag.lower()
        rng = np.random.default_rng(abs(hash(cue_tag)) % (2**31))

        if any(k in low for k in ("vine", "boom", "808", "dramatic", "bruh")):
            # Heavy 808 pitch-drop boom + chest transient click (vine-boom archetype)
            freq_curve = 38.0 + 92.0 * np.exp(-t / 0.055)
            phase = 2.0 * np.pi * np.cumsum(freq_curve) / sr
            sub = np.tanh(np.sin(phase) * 2.1) * np.exp(-t / max(0.28, dur * 0.42))
            crack = rng.standard_normal(n) * np.exp(-t / 0.012) * 0.55
            mono = (sub * 0.85 + crack * 0.35)
            st = np.stack([mono, np.roll(mono, 3) * 0.96], axis=1)
        elif any(k in low for k in ("anime", "katana", "glint", "sword", "nani", "shimmer")):
            # Metallic FM sword/eye-glint + stereo harmonic shimmer
            air = rng.standard_normal(n) * np.exp(-t / 0.065) * 0.45
            sweep = np.sin(2.0 * np.pi * (1400.0 + 3600.0 * (t / dur)) * t)
            bell = (
                0.65 * np.sin(2.0 * np.pi * 2480.0 * t + 1.8 * np.sin(2.0 * np.pi * 620.0 * t) * np.exp(-t / 0.08))
                + 0.45 * np.sin(2.0 * np.pi * 3720.0 * t)
            ) * np.exp(-t / 0.24)
            env = np.minimum(1.0, t / 0.008)
            left = (bell + air * 0.4 + sweep * np.exp(-t / 0.09) * 0.22) * env
            right = (bell * 0.94 + np.roll(air, 19) * 0.4 - sweep * np.exp(-t / 0.09) * 0.20) * env
            st = np.stack([left, right], axis=1)
        elif any(k in low for k in ("aura", "power", "saiyan", "riser")):
            # Rising harmonic aura swell into impact punch
            f_up = 160.0 * (2.2 ** (t / dur))
            phase = 2.0 * np.pi * np.cumsum(f_up) / sr
            saw = (np.sin(phase) + 0.5 * np.sin(2.0 * phase) + 0.3 * np.sin(3.0 * phase)) * 0.45
            env = (t / dur) ** 1.4
            st = np.stack([saw * env, np.roll(saw, 27) * env], axis=1)
        elif any(k in low for k in ("error", "windows", "slop", "warn")):
            # Retro two-tone dissonant OS alert chime
            tone1 = (np.sin(2 * np.pi * 659.25 * t) + 0.35 * np.sin(2 * np.pi * 987.77 * t)) * (t < dur * 0.42)
            t2 = np.maximum(0.0, t - dur * 0.22)
            tone2 = (np.sin(2 * np.pi * 493.88 * t2) + 0.4 * np.sin(2 * np.pi * 739.99 * t2)) * (t >= dur * 0.22) * np.exp(-t2 / 0.16)
            mono = (tone1 * np.exp(-t / 0.14) + tone2) * 0.58
            st = np.stack([mono, mono * 0.95], axis=1)
        elif any(k in low for k in ("scratch", "freeze", "record")):
            # Fast vinyl scrub zip + deadpan tape drop
            f_scrub = 520.0 + 980.0 * np.sin(2.0 * np.pi * 11.0 * t) * np.exp(-t / 0.28)
            phase = 2.0 * np.pi * np.cumsum(f_scrub) / sr
            noise = rng.standard_normal(n) * 0.25
            mono = (np.sin(phase) * 0.65 + noise) * np.exp(-t / 0.22)
            st = np.stack([mono, np.roll(mono, 11)], axis=1)
        else:
            # Crisp two-note level-up / cash-ding UI sparkle
            h1 = np.sin(2 * np.pi * 1567.98 * t) * np.exp(-t / 0.14)
            t2 = np.maximum(0.0, t - 0.085)
            h2 = np.sin(2 * np.pi * 2093.00 * t2) * (t >= 0.085) * np.exp(-t2 / 0.26)
            mono = (h1 * 0.6 + h2 * 0.85) * 0.65
            st = np.stack([mono, mono * 0.97], axis=1)

        # Clean edges so zero boundary clicks
        f_in = min(n // 8, int(0.008 * sr))
        f_out = min(n // 4, int(0.040 * sr))
        if f_in > 0:
            st[:f_in] *= np.linspace(0.0, 1.0, f_in)[:, None]
        if f_out > 0:
            st[-f_out:] *= np.linspace(1.0, 0.0, f_out)[:, None]

        safe = re.sub(r"[^a-zA-Z0-9_]+", "_", cue_tag.lower()).strip("_")[:36] or "meme_ref"
        out = Path(output_path) if output_path else (self.output_dir / f"sfx_refsynth_{safe}.wav")
        out.parent.mkdir(parents=True, exist_ok=True)
        return self._write_stereo_wav(out, st)
