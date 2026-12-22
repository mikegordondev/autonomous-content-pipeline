# Autonomous Multi-Agent Content Pipeline

[![Python](https://img.shields.io/badge/Language-Python_3.11+-3776AB?style=flat-square&logo=python)](https://python.org)
[![Remotion](https://img.shields.io/badge/Compositor-Remotion_React-0B84F3?style=flat-square&logo=react)](https://remotion.dev)
[![Google Cloud](https://img.shields.io/badge/Cloud-Google_Workspace_&_TTS-4285F4?style=flat-square&logo=google-cloud)](https://cloud.google.com)
[![Audio](https://img.shields.io/badge/Audio-EBU_R128_-14_LUFS-FF6F00?style=flat-square)](https://en.wikipedia.org/wiki/EBU_R_128)
[![License](https://img.shields.io/badge/License-MIT-blue.style=flat-square)](LICENSE)
[![CI Pipeline](https://github.com/mikegordondev/autonomous-content-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/mikegordondev/autonomous-content-pipeline/actions/workflows/ci.yml)

> **Repository Provenance:** *Sanitized reference architecture extracted from a commercial client/internal production deployment. Proprietary credentials, client domain identifiers, tenant records, and pre-sanitization commit history were scrubbed prior to open-source publication.*

An end-to-end, autonomous multi-agent content intelligence, scripting, and media synthesis pipeline designed for high-velocity social video production.

The pipeline integrates three core phases: **Social Listening & Quantitative Outlier Scoring**, **Strategy & Skeletal Scripting with Triple-Hook Angle Optimization**, and **Automated Media Assembly with Loudness-Normalized Audio & Kinetic Video Rendering**.

---

### Architectural Overview

```mermaid
flowchart TD
    subgraph P1["Phase 1: Social Listening & Outlier Intelligence"]
        YT["YouTube Video Ingestion<br/>(YouTube Data API v3)"] --> Ingest["Ingestion Worker"]
        Ingest --> Quant["Quantitative Velocity Engine<br/>(View-to-Subscriber Ratio & Z-Scores)"]
        Quant --> Strat["Strategic Angle Deconstructor"]
        Strat --> Brief["Structured Content Brief<br/>(Google Docs API Export)"]
        Quant --> Sheet["Real-Time Content Tracker<br/>(Google Sheets API)"]
    end

    subgraph P2["Phase 2: Strategy & Skeletal Scripting"]
        Brief --> TH_Matrix["Triple-Hook Matrix Engine<br/>(Verbal, Written & Visual Hook Variations)"]
        TH_Matrix --> Angle["Angle Selector<br/>(Visual Essay, Case Study, Rapid Teardown)"]
        Angle --> ScriptWriter["Brand Voice Scriptwriter<br/>(Timestamped Shot Lists & Pacing Tokens)"]
        ScriptWriter --> HITL{"Human-in-the-Loop (HITL) Gate<br/>(DRAFT ➔ APPROVED ➔ ASSEMBLY)"}
    end

    subgraph P3["Phase 3: Media Assembly & Audio/Video Synthesis"]
        HITL -->|APPROVED| TimelineDir["Master Timeline Orchestrator"]
        TimelineDir --> VOSynth["Voiceover Synthesis Engine<br/>(ElevenLabs with GCP Cloud TTS Failover)"]
        VOSynth --> Loudness["Loudness Normalization<br/>(FFmpeg EBU R128: -14 LUFS Target)"]
        TimelineDir --> AssetMatch["Visual Asset Matcher<br/>(Envato Elements API / Local B-Roll)"]
        AssetMatch --> QualityPass["Multimodal Frame Quality Filter<br/>(Confidence >= 0.78)"]
        TimelineDir --> Compositor["Remotion Compositor<br/>(Kinetic Typography, Motion Overlays, Layering)"]
        Loudness --> Compositor
        Compositor --> Export["Rendered MP4 Deliverables<br/>(9:16 Vertical / 16:9 Landscape)"]
    end
```

---

### Key Capabilities & Engineering Standards

#### 1. Phase 1: Quantitative Outlier Discovery
- Ingests niche video feeds through the **YouTube Data API v3**.
- Computes baseline view-velocity algorithms to identify statistical outliers (videos outperforming an account's median baseline by $>3.5\sigma$).
- Deconstructs high-performing hooks and formats, appending structured metadata directly into a Google Sheets production tracking ledger and generating Google Docs research briefs.

#### 2. Phase 2: Skeletal Scripting & Triple-Hook Matrix
- Generates 3 concurrent hook modalities for every concept:
  - **Verbal Hook:** Spoken audio line designed to create an instant pattern-interrupt.
  - **Written Hook:** On-screen text graphic reinforcing the verbal statement with cognitive contrast.
  - **Visual Hook:** Specific B-roll, camera punch-in, or graphic cue occurring at $0.0\text{s} - 2.5\text{s}$.
- Exports structured skeletal scripts with strict token pacing and timecoded shot lists.
- Enforces an automated state machine (`DRAFT` $\rightarrow$ `REVIEW` $\rightarrow$ `APPROVED` $\rightarrow$ `READY_FOR_ASSEMBLY`).

#### 3. Phase 3: Media Assembly & Audio Engineering
- **Voiceover Synthesis Failover:** Automatically routes speech synthesis through **ElevenLabs**, failing over seamlessly to **Google Cloud Text-to-Speech (Neural2)** in the event of rate limits or service interruptions.
- **Broadcast Audio Standards:** Post-processes all voiceovers through an automated FFmpeg filtergraph enforcing broadcast loudness compliance (**EBU R128 / $-14\text{ LUFS}$ integrated**, $-1.0\text{ dBFS}$ true peak).
- **Programmatic Video Composition:** Integrates with **Remotion** (React-based video framework) to generate responsive vertical (9:16) compositions with animated kinetic captions, sound design synchronization, and automated B-roll asset slicing.

---

### Project Structure

```
autonomous-content-pipeline/
├── src/
│   ├── analytics/         # View velocity math & outlier scoring
│   ├── audit/             # Script quality & brand compliance checks
│   ├── ingestion/         # YouTube API & social listening collectors
│   ├── integrations/      # Google Sheets & Google Docs API connectors
│   ├── production/        # Voiceover synthesis, loudness filter & asset matching
│   ├── remotion/          # React video templates, typography & transitions
│   ├── scripting/         # Triple-hook matrix & shot list generation
│   └── strategy/          # Content angle selection & pacing algorithms
├── scripts/               # Maintenance, batch runner & test utilities
├── docs/                  # Architectural documentation & phase workflows
├── tests/                 # Unit & integration test suites
├── run_pipeline.py        # Master pipeline CLI runner
├── sprint_runner.py       # Batch production campaign runner
├── requirements.txt       # Python dependencies
└── .env.example           # Sanitized environment template
```

---

### Getting Started

#### 1. Setup Environment
```bash
# Clone the repository
git clone https://github.com/mikegordondev/autonomous-content-pipeline.git
cd autonomous-content-pipeline

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. Configure Credentials
```bash
cp .env.example .env
```
Provide your API keys:
- `YOUTUBE_API_KEY`
- `GOOGLE_APPLICATION_CREDENTIALS` (Service account path for Workspace API)
- `GOOGLE_SHEET_ID` & `GOOGLE_DRIVE_FOLDER_ID`
- `ENVATO_TOKEN`
- `ELEVENLABS_API_KEY` (Optional; falls back to GCP TTS)

#### 3. Run Pipeline Execution
```bash
# Execute master end-to-end pipeline
python run_pipeline.py --niche "technology" --format "vertical"

# Run batch campaign sprint
python sprint_runner.py --campaign "q1-growth"
```

---

<div align="center">
  <sub>Architected for algorithmic rigor, multi-agent coordination, and automated creative scale.</sub>
</div>
