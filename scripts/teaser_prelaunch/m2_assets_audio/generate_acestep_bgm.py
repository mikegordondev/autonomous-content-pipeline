import os
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
sys.dont_write_bytecode = True

"""
Milestone 2 Deliverable 4a (F8): Local CUDA ACE-Step 1.5 Two-Process Rising-Anticipation Score Runner.

Executes two isolated subprocesses on ~/motion-studio-tools/ACE-Step-1.5:
  1. --stage latents : Generates 5Hz semantic audio codes + DiT latents (use_cot_caption=False,
                       use_cot_metas=False, use_cot_language=False, thinking=True, bpm=120,
                       keyscale="D minor", duration=28.0, instrumental=True, ACESTEP_SAVE_MEMORY=1),
                       saving seed<N>.latents.pt without loading the VAE and deleting silent UUID WAVs.
  2. --stage decode  : Loads only AutoencoderOobleck VAE to decode 48000 Hz stereo WAV takes.
  3. Orchestrator    : Scores decoded takes via AudioGenerationBridge.evaluate_audio_qa() + audiolib
                       and copies the winning score to 04_audio/bgm_acestep_raw.wav.
"""

import glob
import io
import json
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = (
    PROJECT_ROOT
    / "data"
    / "campaigns"
    / "google_dev_debut_2026"
    / "outputs"
    / "prelaunch_teaser_2026_11_27"
)
DIR_AUDIO = OUT_ROOT / "04_audio"
DIR_TAKES = DIR_AUDIO / "acestep_takes"

ACE_ROOT = Path(os.environ.get("ACE_STEP_ROOT", str(Path.home() / "motion-studio-tools" / "ACE-Step-1.5")))
ACE_PYTHON = ACE_ROOT / ".venv" / "Scripts" / "python.exe"

CAPTION = (
    "Dark architectural cinema tech teaser score, 120 bpm, D minor, instrumental, "
    "deep Moog sub-bass pulse in Intro, crisp dry studio rimshot and tight analog "
    "synth arpeggio entering at 3.5s, driving percussive bassline step-up at 10s, "
    "accelerating tension filter sweep into monumental wide analog brass and punchy "
    "drum drop at 20s, clean studio master, zero vocals"
)

LYRICS_STRUCTURE = (
    "[Intro - deep analog sub pulse and sparse tension tick, no drums]\n"
    "[Verse - crisp dry rimshot pocket and tight D minor synth ostinato]\n"
    "[Pre-Drop - driving bassline step-up and rising resonant filter sweep]\n"
    "[Drop - monumental wide analog synth chord impact and punchy drum groove]\n"
    "[Outro - clean resonant chord sustain]"
)

DEFAULT_SEEDS = [11, 29]


def run_stage_latents(seeds: List[int]) -> int:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

    from acestep.handler import AceStepHandler  # type: ignore
    from acestep.inference import GenerationConfig, GenerationParams, generate_music  # type: ignore
    from acestep.llm_inference import LLMHandler  # type: ignore

    DIR_TAKES.mkdir(parents=True, exist_ok=True)
    ace_cwd = str(ACE_ROOT)

    params = GenerationParams(
        task_type="text2music",
        caption=CAPTION,
        lyrics=LYRICS_STRUCTURE,
        instrumental=True,
        vocal_language="unknown",
        bpm=120,
        keyscale="D minor",
        timesignature="4",
        duration=28.0,
        inference_steps=12,
        shift=3.2,
        thinking=True,
        use_cot_caption=False,
        use_cot_metas=False,
        use_cot_language=False,
    )

    dit = AceStepHandler()
    status, ok = dit.initialize_service(
        project_root=ace_cwd,
        config_path="acestep-v15-turbo",
        device="auto",
        use_mlx_dit=False,
    )
    print(f"[M2.ACESTEP.LATENTS] DiT init: {status}", flush=True)
    if not ok:
        return 1

    import torch  # type: ignore

    dit.use_mlx_vae = False
    dit.mlx_vae = None
    current_state = {"seed": None}

    def save_latents_instead_of_decoding(latents: Any, *args: Any, **kwargs: Any) -> Any:
        pt_path = DIR_TAKES / f"seed{current_state['seed']}.latents.pt"
        torch.save(latents.detach().float().cpu(), str(pt_path))
        print(f"[M2.ACESTEP.LATENTS] Saved latents {tuple(latents.shape)} -> {pt_path}", flush=True)
        return torch.zeros(latents.shape[0], 2, latents.shape[-1] * 1920)

    dit.tiled_decode = save_latents_instead_of_decoding

    lm = LLMHandler()
    lm_status, lm_ok = lm.initialize(
        checkpoint_dir=str(ACE_ROOT / "checkpoints"),
        lm_model_path="acestep-5Hz-lm-0.6B",
        backend="pt",
        device="auto",
    )
    print(f"[M2.ACESTEP.LATENTS] LM init: {lm_status}", flush=True)
    if not lm_ok:
        return 1

    for seed in seeds:
        lat_pt = DIR_TAKES / f"seed{seed}.latents.pt"
        if lat_pt.is_file() and lat_pt.stat().st_size > 50_000:
            print(f"[M2.ACESTEP.LATENTS] Existing latents found for seed {seed}, reusing.", flush=True)
            continue
        current_state["seed"] = seed
        config = GenerationConfig(batch_size=1, seeds=[seed], use_random_seed=False, audio_format="wav")
        res = generate_music(dit, lm, params, config, save_dir=str(DIR_TAKES))
        if not res.success:
            print(f"[M2.ACESTEP.LATENTS] Seed {seed} failed: {res.error}", flush=True)
            continue
        print(f"[M2.ACESTEP.LATENTS] Seed {seed} latents complete.", flush=True)

    # Purge any silent zero-peak UUID placeholder WAVs written by generate_music when tiled_decode returns zeros
    for uuid_wav in glob.glob(str(DIR_TAKES / "*-*-*-*-*.wav")):
        try:
            os.remove(uuid_wav)
            print(f"[M2.ACESTEP.LATENTS] Deleted silent UUID placeholder: {Path(uuid_wav).name}", flush=True)
        except OSError:
            pass
    for meta_json in glob.glob(str(DIR_TAKES / "*-*-*-*-*.json")):
        try:
            os.remove(meta_json)
        except OSError:
            pass

    return 0


def run_stage_decode() -> int:
    import numpy as np
    import torch  # type: ignore
    from diffusers.models import AutoencoderOobleck  # type: ignore

    chunk, overlap, hop = 128, 16, 1920
    torch.set_num_threads(os.cpu_count() or 8)
    vae = AutoencoderOobleck.from_pretrained(str(ACE_ROOT / "checkpoints" / "vae")).float().eval()

    @torch.inference_mode()
    def decode_tensor(lat: Any) -> Any:
        frames = lat.shape[-1]
        out_chunks = []
        start = 0
        while start < frames:
            a = max(0, start - overlap)
            b = min(frames, start + chunk + overlap)
            wav_seg = vae.decode(lat[:, :, a:b]).sample
            keep_from = (start - a) * hop
            keep_to = keep_from + (min(start + chunk, frames) - start) * hop
            out_chunks.append(wav_seg[:, :, keep_from:keep_to])
            start += chunk
        return torch.cat(out_chunks, dim=-1)

    latent_files = sorted(DIR_TAKES.glob("seed*.latents.pt"))
    if not latent_files:
        raise RuntimeError(f"No seed*.latents.pt files found in {DIR_TAKES}")

    for pt_path in latent_files:
        wav_path = pt_path.with_name(pt_path.name.replace(".latents.pt", ".wav"))
        if wav_path.is_file() and wav_path.stat().st_size > 500_000:
            print(f"[M2.ACESTEP.DECODE] Existing decoded WAV found: {wav_path.name}", flush=True)
            continue
        lat = torch.load(str(pt_path), map_location="cpu")
        wav_np = decode_tensor(lat)[0].clamp(-1, 1).numpy()
        peak = float(np.abs(wav_np).max()) or 1.0
        pcm = (wav_np / max(peak, 1e-6) * 0.89 * 32767.0).astype(np.int16).T
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(int(pcm.shape[1]))
            wf.setsampwidth(2)
            wf.setframerate(48000)
            wf.writeframes(pcm.tobytes())
        print(
            f"[M2.ACESTEP.DECODE] Decoded {wav_path.name}: {pcm.shape[0] / 48000.0:.2f}s @ 48000 Hz stereo",
            flush=True,
        )
    return 0


def run_orchestrator() -> int:
    if not ACE_PYTHON.is_file():
        raise FileNotFoundError(f"Missing ACE-Step 1.5 Python interpreter: {ACE_PYTHON}")

    DIR_AUDIO.mkdir(parents=True, exist_ok=True)
    DIR_TAKES.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env.update(
        {
            "PYTHONDONTWRITEBYTECODE": "1",
            "TOKENIZERS_PARALLELISM": "false",
            "ACESTEP_SAVE_MEMORY": "1",
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
        }
    )

    script_self = str(Path(__file__).resolve())
    print("[M2.ACESTEP] Launching isolated Subprocess 1 (--stage latents)...", flush=True)
    p1 = subprocess.run(
        [str(ACE_PYTHON), "-B", script_self, "--stage", "latents"],
        cwd=str(ACE_ROOT),
        env=env,
    )
    if p1.returncode != 0:
        raise RuntimeError(f"ACE-Step Stage 1 (latents) exited with {p1.returncode}")

    print("[M2.ACESTEP] Launching isolated Subprocess 2 (--stage decode)...", flush=True)
    p2 = subprocess.run(
        [str(ACE_PYTHON), "-B", script_self, "--stage", "decode"],
        cwd=str(ACE_ROOT),
        env=env,
    )
    if p2.returncode != 0:
        raise RuntimeError(f"ACE-Step Stage 2 (decode) exited with {p2.returncode}")

    # Purge any stray UUID WAVs if present
    for stray in DIR_TAKES.glob("*-*-*-*-*.wav"):
        stray.unlink(missing_ok=True)

    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    sys.path.insert(0, str(PROJECT_ROOT / ".agents" / "skills" / "motion-studio" / "scripts" / "music"))

    import audiolib as A  # type: ignore
    from src.production.audio_generation_bridge import AudioGenerationBridge  # noqa: E402

    scored_takes: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="agb_qa_") as tmp_ws:
        bridge = AudioGenerationBridge(workspace_root=tmp_ws)
        for wav_fp in sorted(DIR_TAKES.glob("seed*.wav")):
            qa = bridge.evaluate_audio_qa(wav_fp, kind="bgm", expected_duration_sec=25.0)
            mono = A.load(str(wav_fp))
            s_end = A.sustain_end(mono)
            m_end = A.musical_end(mono)
            drop_t, drop_jump = A.find_drop(mono, 15.0, 23.0)
            rank_score = float(qa.get("score", 0.0)) + (0.10 if s_end >= 23.0 else 0.0) + max(0.0, drop_jump * 0.01)
            entry = {
                "take": wav_fp.name,
                "path": str(wav_fp.resolve()),
                "qa": qa,
                "sustain_end_s": s_end,
                "musical_end_s": m_end,
                "drop_t_s": drop_t,
                "drop_jump_db": drop_jump,
                "rank_score": round(rank_score, 4),
            }
            print(
                f"[M2.ACESTEP] Take {wav_fp.name}: qa_passed={qa.get('passed')}, "
                f"qa_score={qa.get('score')}, sustain_end={s_end}s, rank={entry['rank_score']}",
                flush=True,
            )
            scored_takes.append(entry)

    if not scored_takes:
        raise RuntimeError("No decoded seed*.wav takes found to score")

    scored_takes.sort(key=lambda d: (bool(d["qa"].get("passed")), d["rank_score"]), reverse=True)
    winner = scored_takes[0]
    if not winner["qa"].get("passed"):
        raise RuntimeError(f"Best ACE-Step take failed Acoustic QA: {winner}")

    raw_bgm_dest = DIR_AUDIO / "bgm_acestep_raw.wav"
    shutil.copyfile(winner["path"], raw_bgm_dest)

    summary_path = DIR_AUDIO / "acestep_generation_report.json"
    summary_path.write_text(
        json.dumps(
            {
                "engine": "ACE-Step-1.5",
                "dit_model": "acestep-v15-turbo",
                "lm_model": "acestep-5Hz-lm-0.6B",
                "bpm": 120.0,
                "keyscale": "D minor",
                "instrumental": True,
                "use_cot_caption": False,
                "use_cot_metas": False,
                "use_cot_language": False,
                "thinking": True,
                "caption": CAPTION,
                "lyrics_structure": LYRICS_STRUCTURE,
                "selected_take": winner,
                "all_takes": scored_takes,
                "raw_bgm_wav_path": str(raw_bgm_dest.resolve()),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[M2.ACESTEP] Selected {winner['take']} -> {raw_bgm_dest}", flush=True)
    return 0


def main() -> int:
    args = sys.argv[1:]
    if "--stage" in args:
        idx = args.index("--stage")
        stage = args[idx + 1]
        if stage == "latents":
            return run_stage_latents(DEFAULT_SEEDS)
        if stage == "decode":
            return run_stage_decode()
        raise ValueError(f"Unknown stage: {stage}")
    return run_orchestrator()


if __name__ == "__main__":
    raise SystemExit(main())
