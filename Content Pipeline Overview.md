# Content Pipeline: Comprehensive Architectural & Operational Overview

> **Single Source of Truth:** High-level system architecture, multi-agent lifecycle, skills inventory, creative guidelines, and technical operations for the autonomous Content Pipeline (Content OS).  
> **Workspace Root:** [`.`]()  
> **Version:** 2.5 (Multi-Agent, Hybrid Rendering, Headless AE, Studio Audio, & Anti-Slop Governance)

---

## Table of Contents
1. [Executive Summary & System Vision](#1-executive-summary--system-vision)
2. [End-to-End System Architecture](#2-end-to-end-system-architecture)
3. [Core Pipeline Lifecycle (Phases 1 through 3)](#3-core-pipeline-lifecycle-phases-1-through-3)
   - [Phase 1: Social Listening, Quant Analytics & Workspace Sync](#phase-1-social-listening-quant-analytics--workspace-sync)
   - [Phase 1.5: Campaign Architecture & Field Production](#phase-15-campaign-architecture--field-production)
   - [Phase 2: Strategy, Voice Personas & Human Scripting](#phase-2-strategy-voice-personas--human-scripting)
   - [Phase 3: Media Assembly, Hybrid Rendering & Technical QA](#phase-3-media-assembly-hybrid-rendering--technical-qa)
4. [The 8 Content Archetypes (`A1`–`A8`) & Dynamic Compositions (`C1`–`C5`)](#4-the-8-content-archetypes-a1a8--dynamic-compositions-c1c5)
5. [The Hard Anti-Slop Ban List & Visual Slop Linter](#5-the-hard-anti-slop-ban-list--visual-slop-linter)
6. [Complete Skills Inventory & Reference Manual (30 Skills)](#6-complete-skills-inventory--reference-manual-30-skills)
   - [Category A: Core Pipeline Orchestration & End-to-End Control](#category-a-core-pipeline-orchestration--end-to-end-control)
   - [Category B: Phase 1 — Social Listening & Intelligence Skills](#category-b-phase-1--social-listening--intelligence-skills)
   - [Category C: Phase 2 — Strategy & Scriptwriting Skills](#category-c-phase-2--strategy--scriptwriting-skills)
   - [Category D: Phase 3 — Media Assembly, Audio & Visual Quality Skills](#category-d-phase-3--media-assembly-audio--visual-quality-skills)
   - [Category E: Motion Graphics & Dynamic Studio Skills](#category-e-motion-graphics--dynamic-studio-skills)
   - [Category F: Visual Identity, Web & Frontend Design Skills](#category-f-visual-identity-web--frontend-design-skills)
7. [MCP Tool Server & Programmatic API](#7-mcp-tool-server--programmatic-api)
8. [Codebase Organization & Key File Directory](#8-codebase-organization--key-file-directory)
9. [CLI Quickstart & Execution Workflows](#9-cli-quickstart--execution-workflows)

---

## 1. Executive Summary & System Vision

The **Content Pipeline (Content OS)** is an autonomous, multi-agent AI media engineering ecosystem designed for Google Antigravity and Agent Skills (MCP). It bridges the gap between raw quantitative market research and broadcast-grade, high-retention video production.

### Core Philosophy
1. **Mathematical Rigor Over Hallucination:** Deterministic analytics (Outlier scores, Like-to-View ratios, Comment-to-View velocity) are executed through compiled Python statistical engines, never raw LLM arithmetic.
2. **Human Cadence Over AI Clichés:** Scripting rejects lazy bulleted "skeletal" outlines in favor of word-for-word, rhythmically natural dialogue mapped to **5 Scenario Voice Personas**.
3. **The Anti-Slop Mandate:** Generic AI templates, stacked vertical settings cards, fake terminal HUD markers (`//`), and bottom subtitle bars on faceless videos are systematically eliminated by automated linters.
4. **Hybrid Tiered Rendering:** Combines headless Adobe After Effects (`aerender.exe`), parametric Bezier speed-ramping, Remotion programmatic video, and full-stage Canvas2D/GSAP procedural animation.
5. **Two-Stage Human-in-the-Loop (HITL) Governance:** Creators retain creative sovereignty through interactive lookbook asset selection and pre-render storyboard motion packets before final media assembly.

---

## 2. End-to-End System Architecture

The following diagram illustrates how intelligence and assets flow from initial social listening through strategy, scripting, asset sourcing, hybrid rendering, and automated QA.

```mermaid
flowchart TD
    subgraph P1["Phase 1: Social Listening & Intelligence"]
        YT["YouTube API / Transcripts"] --> Ingest["Agent A: Ingestion Specialist\n(social-listening-ingestion)"]
        Ingest --> Quant["Agent B: Quant Analyst\n(social-listening-quant)"]
        Quant --> Strat["Agent C: Qualitative Strategist\n(social-listening-strategist)"]
        Strat --> GDoc["Google Docs Brief\n(google-workspace-sync)"]
        Quant --> GSheet["Google Sheets Content Tracker\n(google-workspace-sync)"]
    end

    subgraph P15["Phase 1.5: Campaign & Field Coordination"]
        GDoc --> CampMgr["Campaign Manager\n(campaign-manager)\n9-1-1 Ratio & Offer Alignment"]
        CampMgr --> FieldCoord["Field Coordinator\n(field-coordinator)\n120-min Shoot Batching & Coaching Cards"]
    end

    subgraph P2["Phase 2: Strategy, Voice & Scripting"]
        CampMgr & FieldCoord --> TH_Engine["Triple-Hook Matrix\n(triple-hook-angle-matrix)\nVerbal + Written + Visual"]
        TH_Engine --> ScriptWriter["Brand Voice Scriptwriter\n(brand-voice-scriptwriter)\n5 Voice Personas & A1-A8 Archetypes"]
        ScriptWriter --> HITL_Script{"HITL Script Checkpoint\n(DRAFT -> APPROVED)"}
    end

    subgraph P3A["Phase 3A: Asset Sourcing & Creative Direction"]
        HITL_Script -->|"READY_FOR_ASSEMBLY"| CD["Creative Director Agent\n(creative_director.py)"]
        CD --> Router["Multi-Source Asset Router\n(visual-asset-matcher)"]
        Router -->|"Tier 1: Free REST APIs"| FreeAPIs["Unsplash / Pexels / Pixabay\nSVGL / Iconify / PolyHaven\nFreesound / Openverse"]
        Router -->|"Tier 2 Fallback / .aep"| Envato["Playwright Envato Downloader\n(Lookbook HITL Gate)"]
        CD --> VO["Voiceover Synthesizer\n(voiceover-synthesizer)\nElevenLabs -> GCP TTS -> -14 LUFS"]
        CD --> AudioClean["Studio Audio Cleanup\n(studio-audio-cleanup)\nMossFormer2 + Pedalboard"]
    end

    subgraph P3B["Phase 3B: Hybrid Multi-Tier Rendering"]
        FreeAPIs & Envato --> Tier1["Tier 1: Headless aerender.exe\n(ae_template_bridge.py)\nDynamic JSX Slot Injection"]
        FreeAPIs --> Tier2["Tier 2: Parametric Speed-Ramp\n(speed_ramp_and_transitions.py)\nBezier Timing & Luma Mattes"]
        ScriptWriter --> Tier3["Tier 3: Native Stage-First Code\n(Canvas2D / GSAP / Remotion)\nArchetypes A1, A2, A5-A8"]
    end

    subgraph P3C["Phase 3C: Storyboard Gate & Final Assembly"]
        Tier1 & Tier2 & Tier3 --> SlopLinter["Visual Slop Linter\n(visual_slop_linter.py)"]
        SlopLinter -->|"Pass"| StoryboardHITL{"Stage B HITL Storyboard Packet\n(hitl_storyboard_packet.md)"}
        StoryboardHITL -->|"Approved"| Engine["Declarative Assembly Engine\n(engine.py / Remotion)"]
        VO & AudioClean --> Engine
        Engine --> Audit["Visual Evidence Audit Agent\n(visual-audit-agent)"]
        Audit --> Export["Final Broadcast Master MP4\n(EBU R128 -14 LUFS / 9:16 or 16:9)"]
    end
```

---

## 3. Core Pipeline Lifecycle (Phases 1 through 3)

### Phase 1: Social Listening, Quant Analytics & Workspace Sync
* **Ingestion (`social-listening-ingestion`):** Queries YouTube channel `uploads` playlists (conserving API quota vs. standard searches), downloads timestamped transcripts via `youtube-transcript-api` (zero quota cost), and filters comment threads.
* **Deterministic Quant (`social-listening-quant`):** Executes mathematical calculations via [`src/analytics/`](src/analytics/):
  $$\text{Outlier Score} = \frac{V_{\text{video}}}{V_{\text{avg\_last\_10\_videos}}}$$
  $$\text{Like-to-View (LTV)} = \left(\frac{\text{Likes}}{\text{Views}}\right) \times 100\% \quad (\ge 4.0\% \text{ benchmark})$$
  $$\text{Comment-to-View (CTV)} = \left(\frac{\text{Comments}}{\text{Views}}\right) \times 100\% \quad (\ge 0.2\% \text{ benchmark})$$
  $$\text{Velocity Acceleration} = \frac{\text{Views}_{\text{Day 7}} - \text{Views}_{\text{Day 1}}}{7}$$
* **Qualitative Strategy (`social-listening-strategist`):** Isolates the critical 0–7s verbal hook, classifies the psychological hook framework (e.g., Negative Framing, Curiosity Gap, Contrarian Axiom), clusters comment friction, and highlights audience content gaps.
* **Workspace Synchronization (`google-workspace-sync`):** Automatically appends structured rows to the client's Google Sheet **Content Tracker** and compiles styled Markdown briefs into Google Drive Google Docs, with automatic offline fallback to local CSV and Markdown.

---

### Phase 1.5: Campaign Architecture & Field Production
* **Campaign Manager (`campaign-manager`):** Bridges market research with editorial production. Implements Chris Do's **9-1-1 Give : Ask : Show** portfolio formula, maps leads through conversion funnels, and structures 10-video campaign sprints.
* **Field Coordinator (`field-coordinator`):** The on-location production strategist ("The Field Producer"). Groups scripts by location and lighting, batches A-roll into a time-boxed **2-hour (120-minute) shoot schedule**, triages B-roll (On-Set vs. Screen-Capture vs. Stock), and provides dual-mode coaching cards (Teleprompter text for line reads + Conversational Interview questions for natural off-the-cuff takes).

---

### Phase 2: Strategy, Voice Personas & Human Scripting
* **Triple-Hook Matrix (`triple-hook-angle-matrix`):** Constructs a synchronized 3-layer sensory trigger:
  1. *Verbal Hook (0–3.5s):* Spoken opening question or bold claim.
  2. *Written Hook (0–5.0s):* High-contrast screen text reinforcing or contextualizing the dialogue.
  3. *Visual Hook (0–2.0s):* Dynamic pattern interrupt or physical transformation.
* **5 Scenario Voice Personas (`brand-voice-scriptwriter`):** Scripting rejects monotone corporate phrasing. Scripts are generated word-for-word in human spoken cadence using:
  1. `INSIDER_SCOOP`: Conspiratorial behind-the-curtain tone with natural contractions (*"Almost nobody talks about this, but..."*).
  2. `AUTHORITATIVE_ARCHITECT`: Direct, calm operator conviction with concrete metrics and zero hype.
  3. `FRIENDLY_ADVISOR`: Warm, empathetic mentorship diagnosing everyday bottlenecks.
  4. `CONTRARIAN_CHALLENGER`: High-energy pattern interrupts calling out broken industry conventions.
  5. `STORY_INVESTIGATOR`: Cinematic documentary intrigue exploring cause and effect.
* **Beat-by-Beat Specification:** Every 3.0s–6.0s scene details spoken dialogue, editorial headline, visual transformation (`State A -> Action -> State B`), and virtual camera moves.
* **HITL Script Checkpoint:** Enforces approval progression (`DRAFT` $\to$ `REVISED` $\to$ `APPROVED` $\to$ `READY_FOR_ASSEMBLY`).

---

### Phase 3: Media Assembly, Hybrid Rendering & Technical QA
* **Audio Synthesis & Studio Cleanup:**
  - **Voiceover Engine (`voiceover-synthesizer`):** Multi-tier failover (ElevenLabs $\to$ Google Cloud TTS $\to$ local offline synthesis) normalized to broadcast standard **EBU R128 / -14 LUFS**.
  - **Studio Audio Cleanup (`studio-audio-cleanup`):** 5-stage neural processing via ClearerVoice-Studio (MossFormer2) and Spotify Pedalboard—eliminating lavalier P-pops (82–250 Hz spectral clamp), cutting proximity mud (250–620 Hz), and applying studio condenser air.
  - **Dialect Whisper Alignment (`dialect_whisper_processor.py`):** Word-level acoustic timing with **-80ms to -100ms lead-in offsets** for instantaneous caption pop.
* **Multi-Source Asset Router (`visual-asset-matcher`):**
  - *Tier 0:* Local indexed library (`data/assets/envato_elements/library_index.json`).
  - *Tier 1:* Free headless REST APIs (Unsplash, Pexels, Pixabay, SVGL, Iconify, PolyHaven, Freesound, Openverse, Nano Banana).
  - *Tier 2:* Browser-automated **Playwright Envato Elements Downloader** for `.aep`/`.mogrt` templates or universal fallback when primary assets score $< 0.78$.
* **Hybrid Tiered Rendering Engines:**
  - *Tier 1:* Headless Adobe After Effects 2026 (`aerender.exe`) injecting text, brand logos, and media into `.aep`/`.mogrt` templates via auto-generated `.jsx` ExtendScript.
  - *Tier 2:* Parametric speed-ramp engine executing cubic Bezier remapping (`1.0x -> 6.5x -> 1.0x`) with optical flow motion blur and FFmpeg luma matte transitions.
  - *Tier 3:* Native Stage-First code engine rendering full-stage Canvas2D/GSAP/Remotion graphics.
* **Quality Assurance & Verification:**
  - **`VisualSlopLinter`:** Automated pre-flight scan checking for banned strings, cards, and subtitle bars.
  - **Stage B Storyboard Packet (`hitl_storyboard_packet.md`):** Inline clean keyframes, animated `.webp` loops, and 3-frame motion strips for user sign-off.
  - **`VisualAuditAgent`:** Post-render computer-vision audit checking alpha transparency, subtitle collisions, face tracking, and loudness compliance.

---

## 4. The 8 Content Archetypes (`A1`–`A8`) & Dynamic Compositions (`C1`–`C5`)

Every script beat and video composition routes to one of 8 specialized visual archetypes (detailed in [`docs/CREATIVE_MOAT_AND_ARCHETYPES.md`](docs/CREATIVE_MOAT_AND_ARCHETYPES.md)):

| Archetype Code | Name | Visual Style & Best Use Case | Captioning Standard |
| :--- | :--- | :--- | :--- |
| **`A1`** | **UI System Illustrator** | Deep navy/charcoal atmospheric canvas, frameless interactive UI diagrams, latency meters, code transformations. Tech & software explainers. | **Zero Bottom Subtitle Bar** (Integrated top editorial headline is the text). |
| **`A2`** | **Tactile Metaphor Canvas** | Physical paper/stone/pitch stage, subject cutouts + 3D metaphorical objects (brain, stopwatch, spotlight) with soft contact shadows. | **Zero Bottom Subtitle Bar** (Sparse 1–3 words in physical scene space). |
| **`A3`** | **Split Authority Walkthrough** | Dynamic alternating layout: Full A-roll, `60/40` Split-Screen (interactive UI top, creator bottom), and UI cutaways. Tutorials & SaaS demos. | **Borderless Seam Punch** (64–76px text on 60/40 seam) or **Clean Lower-Third**. |
| **`A4`** | **Live Action Showdown** | High-energy kinetic cuts (1.5s–2.5s) comparing two processes or physical tests. Culinary, physical craft, before/after tests. | **Borderless Lower-Third** + Top-left active subject badge. |
| **`A5`** | **Vox Annotation Journalism** | Tactile newsprint grid (`#F5F2EB`) or dark archive table. Real documents/filings in 3D perspective with animated highlighter and pull-quotes. | **Zero Bottom Subtitle Bar** (Top editorial headline stamped on document). |
| **`A6`** | **Vector Ecosystem Explainer** | Flat-shaded geometric illustration world (cosmic indigo, warm coral, teal) modeling systems as living pipelines, valves, and conveyor belts. | **Zero Bottom Subtitle Bar** (Integrated top banner headline). |
| **`A7`** | **Cinematic Docu Parallax** | Moody 2.5D 3-plane parallax (blurred background, sharp cutout midground, drifting foreground light flares) with monumental display type. | **Zero Bottom Subtitle Bar** (Display title nested behind cutout subject). |
| **`A8`** | **Minimal Spatial Whiteboard** | High-contrast matte black (`#0A0B0E`) or warm paper infinite canvas. Real-time 2.5px vector strokes drawing nodes and mental models. | **Zero Bottom Subtitle Bar** (Minimal node labels + single top thesis). |

### Dynamic Composition Rotation (`C1`–`C5`)
To avoid repetitive layouts across scenes, videos must rotate across 3 to 5 spatial compositions:
* **`C1` (Center Hero Stack):** Monumental centered headline (`X = 540`) with frameless center transformation.
* **`C2` (Asymmetric Left Inspector):** Left-aligned editorial title with floating right-side UI inspector.
* **`C3` (Inverted Stage / Bottom Headline):** Key visual in upper focal zone (`Y: 420..1080`), monumental headline anchored in lower third (`Y: 1280..1520`).
* **`C4` (Mid-Bridge Callout):** Top radial metric + mid-canvas editorial bridge + bottom interactive track.
* **`C5` (Full-Bleed Conduit to Monumental Counter):** Full-width pipeline leading to a giant `150px+` tabular readout.

---

## 5. The Hard Anti-Slop Ban List & Visual Slop Linter

To guarantee broadcast distinction and ban generic "AI slop", the [`VisualSlopLinter`](src/audit/visual_slop_linter.py) enforces zero tolerance on these banned patterns:

```
[BANNED PATTERNS]
├── 1. Telemetry Headers: Double slashes ("//"), "CATEGORY // SUBTITLE", "BEAT 01 // ..."
├── 2. Internal Asset Labels: "ENVATO AE PACK", ".AEP", ".MOGRT", "PACK 01", "SLOT_"
├── 3. Fake Terminal Chrome: "SYS_OK", "BUS-01", "HUD_", "0x00F", corner targeting crosshairs (+)
├── 4. AI Clichés: "In today's fast-paced world", "Let's dive in", "Game-changer", "Revolutionize"
├── 5. Stacked Vertical Cards: >= 3 stacked rounded rectangle boxes down a 9:16 frame
├── 6. Card-in-Card Nesting: Placing an inner UI component inside an empty outer rounded container
├── 7. Corner Scene Markers: "01/08", "02/08", "SCENE 01" burned into corners
├── 8. Boxed 16:9 Renders: Shrinking horizontal clips into bordered boxes on a vertical frame
├── 9. Faceless Subtitle Bars: Rendering dark karaoke subtitle boxes on archetypes A1, A2, A5-A8
└── 10. Container Text Overflow: Text touching or overflowing container boundaries (< 44px padding)
```

---

## 6. Complete Skills Inventory & Reference Manual (30 Skills)

The workspace hosts **30 specialized agent skills** located in [`.agents/skills/`](.agents/skills/).

```mermaid
mindmap
  root((Content OS Skills))
    Core Pipeline
      content-pipeline-master
      campaign-manager
      field-coordinator
      full-output-enforcement
    Phase 1 Social Listening
      social-listening-orchestrator
      social-listening-ingestion
      social-listening-quant
      social-listening-strategist
      google-workspace-sync
    Phase 2 Strategy & Scripting
      triple-hook-angle-matrix
      brand-voice-scriptwriter
    Phase 3 Media Assembly
      media-assembly-orchestrator
      voiceover-synthesizer
      studio-audio-cleanup
      visual-asset-matcher
      visual-audit-agent
    Motion Studios
      motion-studio
      motion-carousels
    Design & Brand Systems
      brandkit
      design-taste-frontend
      design-taste-frontend-v1
      gpt-taste
      high-end-visual-design
      industrial-brutalist-ui
      minimalist-ui
      stitch-design-taste
      redesign-existing-projects
      image-to-code
      imagegen-frontend-web
      imagegen-frontend-mobile
```

### Category A: Core Pipeline Orchestration & End-to-End Control

#### 1. `content-pipeline-master`
* **Path:** [`.agents/skills/content-pipeline-master/SKILL.md`](.agents/skills/content-pipeline-master/SKILL.md)
* **Role:** Master conductor of the complete workflow. Directs transitions between Social Listening (Phase 1), Strategy & Scripting (Phase 2), and Media Assembly (Phase 3).
* **Key Operations:** Evaluates phase completion triggers, passes context between sub-agents, and guarantees pipeline state integrity.

#### 2. `campaign-manager`
* **Path:** [`.agents/skills/campaign-manager/SKILL.md`](.agents/skills/campaign-manager/SKILL.md)
* **Role:** Architect of multi-video content campaigns. Synthesizes qualitative insights into conversion offers, lead funnels, and sprint calendars.
* **Key Operations:** Enforces Chris Do's 9-1-1 Give:Ask:Show portfolio balance, defines lead magnets, and generates master campaign strategy documents.

#### 3. `field-coordinator`
* **Path:** [`.agents/skills/field-coordinator/SKILL.md`](.agents/skills/field-coordinator/SKILL.md)
* **Role:** On-location production strategist and shoot scheduler ("The Field Producer").
* **Key Operations:** Batches live A-roll capture by lighting and props into a time-boxed 120-minute shoot, triages B-roll assets (On-Set vs. Screen-Capture vs. Stock), generates dual-mode creator coaching cards (Teleprompter + Interview questions), and maintains a living post-shoot knowledge base.

#### 4. `full-output-enforcement`
* **Path:** [`.agents/skills/full-output-enforcement/SKILL.md`](.agents/skills/full-output-enforcement/SKILL.md)
* **Role:** Code completeness and anti-truncation governance.
* **Key Operations:** Overrides default LLM truncation behaviors, bans placeholder ellipses (`// ... rest of code`), and handles multi-part token limit code assembly.

---

### Category B: Phase 1 — Social Listening & Intelligence Skills

#### 5. `social-listening-orchestrator`
* **Path:** [`.agents/skills/social-listening-orchestrator/SKILL.md`](.agents/skills/social-listening-orchestrator/SKILL.md)
* **Role:** Multi-agent coordinator for Phase 1 social listening.
* **Key Operations:** Manages execution between Ingestion (Agent A), Quant (Agent B), and Strategist (Agent C), compiling outputs into client-facing deliverables.

#### 6. `social-listening-ingestion`
* **Path:** [`.agents/skills/social-listening-ingestion/SKILL.md`](.agents/skills/social-listening-ingestion/SKILL.md)
* **Role:** Data extraction specialist ("The Eyes").
* **Key Operations:** Pulls YouTube metadata, extracts 0–7s hook transcripts via `youtube-transcript-api`, and scrapes audience comments with quota-efficient methods.

#### 7. `social-listening-quant`
* **Path:** [`.agents/skills/social-listening-quant/SKILL.md`](.agents/skills/social-listening-quant/SKILL.md)
* **Role:** Mathematical analyst ("The Calculator").
* **Key Operations:** Executes deterministic statistical calculations for video Outlier scores, Like-to-View (LTV %), Comment-to-View (CTV %), and 7-day velocity acceleration.

#### 8. `social-listening-strategist`
* **Path:** [`.agents/skills/social-listening-strategist/SKILL.md`](.agents/skills/social-listening-strategist/SKILL.md)
* **Role:** Qualitative intelligence strategist ("The Brain").
* **Key Operations:** Deconstructs opening hook frameworks, isolates friction and objections from comment clusters, and identifies unmet competitor content gaps.

#### 9. `google-workspace-sync`
* **Path:** [`.agents/skills/google-workspace-sync/SKILL.md`](.agents/skills/google-workspace-sync/SKILL.md)
* **Role:** Google Cloud Workspace bridge.
* **Key Operations:** Appends analyzed metrics to the Google Sheets Content Tracker and exports formatted Markdown briefs directly into Google Drive Google Docs (with offline CSV/MD fallback).

---

### Category C: Phase 2 — Strategy & Scriptwriting Skills

#### 10. `triple-hook-angle-matrix`
* **Path:** [`.agents/skills/triple-hook-angle-matrix/SKILL.md`](.agents/skills/triple-hook-angle-matrix/SKILL.md)
* **Role:** Multi-sensory hook generator and angle router.
* **Key Operations:** Constructs synchronized 3-layer hooks (Verbal 0–3.5s, Written 0–5s, Visual 0–2s) and selects the narrative format (Talking Head, Visual Essay, Tutorial, Case Study).

#### 11. `brand-voice-scriptwriter`
* **Path:** [`.agents/skills/brand-voice-scriptwriter/SKILL.md`](.agents/skills/brand-voice-scriptwriter/SKILL.md)
* **Role:** Human-cadence production scriptwriter and HITL gate manager.
* **Key Operations:** Crafts complete, word-for-word spoken dialogue tailored to 5 Scenario Voice Personas, assigns beats to Archetypes `A1`–`A8`, details `State A -> Action -> State B` visual transformations, and governs script review status.

---

### Category D: Phase 3 — Media Assembly, Audio & Visual Quality Skills

#### 12. `media-assembly-orchestrator`
* **Path:** [`.agents/skills/media-assembly-orchestrator/SKILL.md`](.agents/skills/media-assembly-orchestrator/SKILL.md)
* **Role:** Master timeline director and compositor coordinator.
* **Key Operations:** Coordinates multitrack video timelines across dynamic layout switching (`60/40` split-screen, full A-roll, cutaways), Remotion kinetic subtitles, and multi-tier rendering engines.

#### 13. `voiceover-synthesizer`
* **Path:** [`.agents/skills/voiceover-synthesizer/SKILL.md`](.agents/skills/voiceover-synthesizer/SKILL.md)
* **Role:** Speech synthesis and loudness mastering.
* **Key Operations:** Implements multi-tier failover (ElevenLabs $\to$ GCP TTS $\to$ local fallback) with broadcast-standard **EBU R128 (-14 LUFS / -1 dBFS True-Peak)** loudness normalization.

#### 14. `studio-audio-cleanup`
* **Path:** [`.agents/skills/studio-audio-cleanup/SKILL.md`](.agents/skills/studio-audio-cleanup/SKILL.md)
* **Role:** 5-stage neural vocal cleanup and studio mastering.
* **Key Operations:** Powered by ClearerVoice-Studio (MossFormer2) and Spotify Pedalboard. Clamps lavalier P-pops (82–250 Hz), removes proximity mud (250–620 Hz), denoises room HVAC without destroying transient presence, and applies warm condenser air.

#### 15. `visual-asset-matcher`
* **Path:** [`.agents/skills/visual-asset-matcher/SKILL.md`](.agents/skills/visual-asset-matcher/SKILL.md)
* **Role:** Intelligent multi-source asset retriever.
* **Key Operations:** Queries primary free REST APIs first (Unsplash, Pexels, Pixabay, SVGL, Iconify, PolyHaven, Freesound, Openverse, Nano Banana) and coordinates the Playwright Envato Downloader for `.aep`/`.mogrt` templates and universal fallback ($\ge 0.78$ multimodal match score).

#### 16. `visual-audit-agent`
* **Path:** [`.agents/skills/visual-audit-agent/SKILL.md`](.agents/skills/visual-audit-agent/SKILL.md)
* **Role:** Autonomous visual evidence QA inspector.
* **Key Operations:** Evaluates rendered video frames for alpha transparency errors, subtitle-to-graphic spatial collisions, creator face presence, and audio compliance, compiling comprehensive audit logs.

---

### Category E: Motion Graphics & Dynamic Studio Skills

#### 17. `motion-studio`
* **Path:** [`.agents/skills/motion-studio/SKILL.md`](.agents/skills/motion-studio/SKILL.md)
* **Role:** Elite motion-design directing framework across 6 production levels (showreels, kinetic lyric videos, short cinematic stories, telemetry HUD overlays, event dynamics, hardware simulation).
* **Key Operations:** Deploys a 12-column Swiss asymmetric grid, 2.5D GSAP parallax rig, 4-layer ghost-stroke sandwich, and programmatic design verification (`design_audit.py`).

#### 18. `motion-carousels`
* **Path:** [`.agents/skills/motion-carousels/SKILL.md`](.agents/skills/motion-carousels/SKILL.md)
* **Role:** Programmatic motion carousel creator for Instagram, LinkedIn, and TikTok.
* **Key Operations:** Renders seamless $1080\times1350$ looping video slides with 3D-shaded physical protagonists on shared stages, plain-English callouts, and separated slide-by-slide SFX and background music.

---

### Category F: Visual Identity, Web & Frontend Design Skills

#### 19. `brandkit`
* **Path:** [`.agents/skills/brandkit/SKILL.md`](.agents/skills/brandkit/SKILL.md)
* **Role:** High-end brand identity and visual guidelines generator for logos, color systems, typography pairings, and identity decks.

#### 20. `design-taste-frontend`
* **Path:** [`.agents/skills/design-taste-frontend/SKILL.md`](.agents/skills/design-taste-frontend/SKILL.md)
* **Role:** Anti-slop frontend web engineering skill enforcing bespoke layouts, production design tokens, and audit-first redesigns.

#### 21. `design-taste-frontend-v1`
* **Path:** [`.agents/skills/design-taste-frontend-v1/SKILL.md`](.agents/skills/design-taste-frontend-v1/SKILL.md)
* **Role:** Preserved v1 baseline of the frontend taste skill for legacy compatibility.

#### 22. `gpt-taste`
* **Path:** [`.agents/skills/gpt-taste/SKILL.md`](.agents/skills/gpt-taste/SKILL.md)
* **Role:** Advanced GSAP motion and UX engineering enforcing Python-driven layout randomization, AIDA flow, and gapless bento grids.

#### 23. `high-end-visual-design`
* **Path:** [`.agents/skills/high-end-visual-design/SKILL.md`](.agents/skills/high-end-visual-design/SKILL.md)
* **Role:** Agency-grade design standards defining luxury typography, micro-spacing, and subtle elevations while blocking cheap AI defaults.

#### 24. `industrial-brutalist-ui`
* **Path:** [`.agents/skills/industrial-brutalist-ui/SKILL.md`](.agents/skills/industrial-brutalist-ui/SKILL.md)
* **Role:** Mechanical, Swiss typographic, and terminal interfaces featuring rigid grids, extreme scale contrasts, and utilitarian palettes.

#### 25. `minimalist-ui`
* **Path:** [`.agents/skills/minimalist-ui/SKILL.md`](.agents/skills/minimalist-ui/SKILL.md)
* **Role:** Clean editorial web interfaces featuring warm monochrome palettes, flat bento arrangements, and muted natural tones.

#### 26. `stitch-design-taste`
* **Path:** [`.agents/skills/stitch-design-taste/SKILL.md`](.agents/skills/stitch-design-taste/SKILL.md)
* **Role:** Semantic Design System skill for Google Stitch generating structured `DESIGN.md` token specifications.

#### 27. `redesign-existing-projects`
* **Path:** [`.agents/skills/redesign-existing-projects/SKILL.md`](.agents/skills/redesign-existing-projects/SKILL.md)
* **Role:** Upgrades existing web applications and websites to premium design standards without breaking existing codebase logic.

#### 28. `image-to-code`
* **Path:** [`.agents/skills/image-to-code/SKILL.md`](.agents/skills/image-to-code/SKILL.md)
* **Role:** Visual translation engine converting high-resolution reference images and design comps into clean, semantic frontend code.

#### 29. `imagegen-frontend-web`
* **Path:** [`.agents/skills/imagegen-frontend-web/SKILL.md`](.agents/skills/imagegen-frontend-web/SKILL.md)
* **Role:** Generates section-by-section horizontal design reference images for web landing pages and marketing campaigns.

#### 30. `imagegen-frontend-mobile`
* **Path:** [`.agents/skills/imagegen-frontend-mobile/SKILL.md`](.agents/skills/imagegen-frontend-mobile/SKILL.md)
* **Role:** Generates premium mobile app screen concepts and UI flows framed inside subtle modern device mockups.

---

## 7. MCP Tool Server & Programmatic API

The Content Pipeline exposes its core Python engines through an MCP (Model Context Protocol) server implemented in [`src/mcp_server.py`](src/mcp_server.py).

### Registered MCP Tools Overview

```
[MCP SERVER TOOLS]
├── Phase 1: Social Listening & Workspace
│   ├── fetch_platform_metrics          (Fetches views, likes, comments, upload dates)
│   ├── fetch_channel_recent_videos     (Retrieves channel playlist items quota-efficiently)
│   ├── extract_video_transcript        (Extracts 0-7s hook & timestamped dialogue)
│   ├── scrape_comment_thread           (Extracts top comments and replies)
│   ├── calculate_video_outlier_score   (Computes V_video / V_avg_last_10)
│   ├── calculate_engagement_ratios     (Computes LTV % and CTV %)
│   ├── calculate_velocity_metrics      (Calculates view velocity acceleration)
│   ├── deconstruct_verbal_hook         (Analyzes hook archetype and phrasing)
│   ├── extract_comment_pain_points     (Extracts audience objections and questions)
│   ├── detect_audience_content_gaps    (Identifies unmet competitor topics)
│   ├── sync_to_content_tracker_sheet   (Appends data to Google Sheets Content Tracker)
│   └── export_brief_to_google_docs     (Generates styled Google Doc brief in Drive)
│
├── Phase 2: Strategy & Scripting
│   ├── generate_triple_hook_matrix_tool (Generates Verbal, Written, and Visual hooks)
│   ├── select_content_angle_tool        (Selects optimal narrative format)
│   ├── build_skeletal_script_tool       (Constructs complete human production script)
│   └── update_script_status_tool        (Manages HITL script state transitions)
│
└── Phase 3: Media Assembly & Production
    ├── synthesize_voiceover_tool        (Executes ElevenLabs/GCP TTS with -14 LUFS)
    ├── search_envato_assets_tool        (Searches stock video, audio, and templates)
    ├── evaluate_asset_fit_tool          (Evaluates visual/thematic match >= 0.78)
    └── build_media_timeline_tool        (Constructs multitrack composite timeline)
```

---

## 8. Codebase Organization & Key File Directory

```

├── .agents\
│   ├── rules\
│   │   └── AGENTS.md                  # Project rules, anti-slop mandate & HITL policies
│   └── skills\                        # 30 specialized skill packages
├── assets\                            # Brand logos, sound effects, fonts, and stock media
├── data\
│   ├── assets\envato_elements\        # Unpacked AE templates, MOGRTs & indexed library
│   ├── input\                         # Raw creator footage, teleprompter notes, audio
│   └── output\
│       ├── briefs\                    # Local Markdown brief exports
│       ├── scripts\                   # Complete human production scripts (Markdown)
│       ├── sheets\                    # Offline CSV tracker backups
│       └── videos\                    # Final rendered MP4 compositions
├── docs\
│   ├── CREATIVE_MOAT_AND_ARCHETYPES.md # Creative moat, A1-A8 archetypes & scripting rules
│   ├── style_reference_catalog.md     # Visual style reference catalog
│   └── style_reference_lookbook.html  # Interactive visual style showcase
├── src\
│   ├── analytics\                     # Deterministic statistical calculation modules
│   │   ├── engagement_ratios.py       # LTV and CTV ratios
│   │   ├── outlier_score.py           # Outlier multiplier computation
│   │   └── velocity.py                # 7-day velocity acceleration
│   ├── audit\                         # Quality assurance and linting
│   │   ├── visual_slop_linter.py      # Pre-flight anti-slop enforcement
│   │   └── visual_audit_agent.py      # Post-render computer-vision QA
│   ├── ingestion\                     # YouTube and transcript scrapers
│   │   ├── youtube_client.py          # Quota-optimized YouTube Data API client
│   │   └── transcript_extractor.py    # Zero-quota transcript processor
│   ├── integrations\                  # External cloud workspace connectors
│   │   ├── google_docs.py             # Google Docs brief generator
│   │   └── google_sheets.py           # Google Sheets tracker synchronization
│   ├── production\                    # Hybrid media rendering & audio engines
│   │   ├── ae_template_bridge.py      # Headless AE aerender & ExtendScript bridge
│   │   ├── creative_director.py       # Beat-by-beat archetype & tier router
│   │   ├── engine.py                  # Core timeline compositor & assembly engine
│   │   ├── envato_playwright_downloader.py # Browser-automated template downloader
│   │   ├── multi_source_asset_router.py    # Unified free REST API asset router
│   │   ├── speed_ramp_and_transitions.py  # Parametric Bezier time-ramp engine
│   │   ├── studio_audio_cleanup.py    # MossFormer2 + Pedalboard vocal mastering
│   │   └── voiceover.py               # EBU R128 voiceover synthesizer
│   ├── remotion\                      # React programmatic video rendering project
│   ├── scripting\                     # Script generation and HITL governance
│   │   ├── hitl_checkpoint.py         # Script approval state machine
│   │   ├── skeletal_builder.py        # Complete production script builder
│   │   └── triple_hook.py             # Verbal/Written/Visual hook matrix
│   ├── strategy\                      # Qualitative intelligence synthesis
│   │   ├── content_gap_detector.py    # Unmet topic gap detector
│   │   └── hook_deconstructor.py      # Hook psychological framework analysis
│   └── mcp_server.py                  # Model Context Protocol server entry point
├── Content Pipeline Overview.md       # This comprehensive master document
├── README.md                          # Repository setup and quickstart guide
├── run_pipeline.py                    # Master CLI runner
└── V2 implementation plan.md          # Hybrid rendering & headless AE upgrade spec
```

---

## 9. CLI Quickstart & Execution Workflows

### Execution Commands

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# --- PHASE 1: Social Listening ---
# Analyze a specific YouTube URL
python run_pipeline.py phase1 --url "https://www.youtube.com/watch?v=EXAMPLE_ID"

# Run a topic discovery sprint
python run_pipeline.py phase1 --search "SaaS onboarding automation" --limit 5

# --- PHASE 2: Strategy & Human Scripting ---
# Generate a complete production script with Triple-Hook matrix
python run_pipeline.py phase2 --topic "Why Traditional Lead Forms Fail" --voice INSIDER_SCOOP --archetype A1

# Update HITL script status to approved
python -c "from src.scripting.hitl_checkpoint import HITLCheckpointManager; HITLCheckpointManager().update_status('script_id', 'APPROVED')"

# --- PHASE 3: Media Assembly & Production ---
# Assemble multitrack composition from approved script
python run_pipeline.py phase3 --script "./data/output/scripts/lead_forms_script.md" --aspect 9:16

# --- END-TO-END PIPELINE ---
# Run the complete autonomous pipeline demonstration
python run_pipeline.py full --topic "AI Automation Architecture" --voice AUTHORITATIVE_ARCHITECT
```

---

## Summary

The **Content Pipeline** represents a complete paradigm shift from brittle AI prompt-chains to a resilient, production-grade media engineering system. By coupling deterministic data analytics with authentic human-cadence voice personas, strict anti-slop visual standards, and a hybrid multi-tier rendering architecture, it produces high-retention content that stands out in any feed.
