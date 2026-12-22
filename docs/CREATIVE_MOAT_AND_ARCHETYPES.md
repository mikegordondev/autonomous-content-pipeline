# Content OS: Creative Moat, 8-Archetype Matrix & Human Scripting Bible

> **Purpose:** This document is the single source of truth for the Content OS creative style, visual architecture, scripting voice personas, captioning mechanics, and Human-in-the-Loop (HITL) quality gates. Every agent, subagent, script builder, and motion engine in this repository MUST enforce these rules without exception.

---

## 1. The Hard Anti-Slop Ban List (Zero-Tolerance Constraints)

The following visual and textual patterns are **permanently banned** across all scripts, HTML/Canvas2D/SVG scenes, After Effects injections, and final video renders. The automated [`VisualSlopLinter`](../src/audit/visual_slop_linter.py) will automatically fail any build that contains even one violation.

### A. Banned Text & Telemetry Patterns (Never Render on Screen)
1. **Double-Slash Telemetry Headers:** Never render strings matching `CATEGORY // SUBTITLE`, `BEAT 01 // ...`, `METRIC // ...`, `PHASE // ...`, or any uppercase `//` delimiter label.
2. **Internal Asset / Template Filenames:** Never render internal production labels on the video canvas (e.g., `ENVATO AE PACK`, `.AEP`, `.MOGRT`, `PACK 01`, `TEMPLATE_`, `SLOT_`).
3. **Fake Terminal / Sci-Fi HUD Chrome:** Never render fake system codes (`SYS_OK`, `BUS-01`, `HUD_`, `TELEMETRY_`, `PARADIGM SHIFT`, `LATENCY_MS`, `0x00F`, or corner coordinate timestamps).
4. **Robotic AI Copy Clichés:** Never write or render `"In today's fast-paced world"`, `"Let's dive in"`, `"Game-changer"`, `"Unleash"`, `"Delve"`, `"Revolutionize"`, or `"Paradigm shift"`.

### B. Banned Layout & Geometry Patterns
1. **Stacked Vertical Wrapper Cards (`>= 3` Boxes on `9:16`) & Redundant Outer Card Wrappers:**
   - Never stack 3 or 4 horizontal rounded-rectangle cards vertically down a `1080x1920` canvas like a mobile settings menu or dark SaaS dashboard, and never wrap a UI component inside a redundant empty outer rounded-rectangle container ("card-in-card").
   - **Law of Singular Focus:** Every scene is restricted to **1 Focal Visual Transformation** (`State A -> Action -> State B`) + **1 Editorial Headline** (with at most 2 side-by-side comparison elements when contrasting `Before` vs. `After`).
2. **Corner Scene / Beat Markers (`01/08`, `SCENE 01`):**
   - Never render scene index counters (`01/08`, `02/08`, `SCENE 1`) in the corners of a video canvas.
3. **Static Single-Layout Repetition (Mandatory 3–5 Spatial Composition Style Rotation):**
   - Never lock all scenes of a video into a single static layout skeleton (e.g., always placing a top-left 2-line headline above a centered card).
   - Every video must rotate across **3 to 5 distinct spatial compositions (`C1`–`C5`)** across its scenes:
     - **`C1` (`CENTER_HERO_STACK`):** Centered monumental headline (`X = 540`) + frameless center-stage visual transformation.
     - **`C2` (`ASYMMETRIC_LEFT_INSPECTOR`):** Left-aligned editorial title (`Italic Serif` lead + `Bold Sans`) + unfolding floating UI inspector.
     - **`C3` (`INVERTED_STAGE_TOP_HEADLINE_BOTTOM`):** Key interactive graphic/slider/prism positioned in the upper-middle focal zone (`Y: 420..1080`) with monumental kinetic typography anchored in the lower third (`Y: 1280..1520`).
     - **`C4` (`MID_BRIDGE_CALLOUT`):** Top frameless radial gauge/metric + mid-canvas editorial callout bridge + bottom interactive control track.
     - **`C5` (`FULL_BLEED_CONDUIT_TO_MONUMENTAL_COUNTER`):** Right-aligned or centered header + full-width frameless vector pipelines + monumental `150px+` tabular readout.
4. **Cramped Pills & Container Text Overflow (Deterministic Bounds Law):**
   - Every pill, badge, code window, and node must dynamically measure its text width (`ctx.measureText(text).width`) and enforce **`>= 44px` horizontal padding on each side** (`pillW = Math.max(minW, textW + padX * 2)`) or auto-scale font size via `fitTextToWidth()` so text never touches or overflows its container border.
5. **Double-Bezel HUD Frames & Corner Crosshairs:**
   - Never wrap scenes in concentric outer/inner HUD borders, corner registration crosshairs (`+`), or dashed technical targeting reticles.
6. **Shrinking `16:9` Renders into Bordered Cards (`drawAERenderCard` Ban):**
   - Never shrink a horizontal `16:9` After Effects render or video clip into a small bordered box in the middle of a `9:16` canvas.
   - All visual stages must either be **Full-Bleed `9:16` (`1080x1920`)**, **Clean `60/40` Split-Screen Panes**, or **RGBA Alpha Overlays**.
7. **Opaque Bottom Subtitle Bars on Faceless Reels (`drawSubtitleBar` Ban):**
   - On faceless visual archetypes (`A1`, `A2`, `A5`, `A6`, `A7`, `A8`), **never** render a bottom subtitle bar, dark pill box, or burned-in karaoke subtitle track at the bottom of the frame. The integrated top/scene editorial headline *is* the synchronized text.

---

## 2. The 8 Content Archetypes (`A1`–`A8`)

Every video produced by the Content OS must be assigned to one primary **Content Archetype** (or a deliberate hybrid of an Authority Split-Screen `A3` with cutaway beats from `A1`/`A5`/`A8`).

### `A1` — `UI_SYSTEM_ILLUSTRATOR`
* **Reference Inspiration:** *BreakingBreach — "31 Ways to Speed It Up"* (`Video examples #7`).
* **Best For:** Tech explainers, AI workflows, software architecture, business system breakdowns, numbered tips/optimizations.
* **Canvas & Substrate:** Deep atmospheric navy, slate indigo, or rich charcoal gradient (`#0B1021` -> `#141E38`) with subtle atmospheric radial light glow—never flat pitch-black HUD boxes.
* **Typography & Composition Rotation Rule:**
  - **Dynamic Composition Rotation (`C1`–`C5`):** Rotate where the mixed-font headline (`Space Grotesk Bold` + *`Instrument Serif Italic`*) sits in relation to the key graphic across the video (Top Centered Stack `C1`, Left Asymmetric Split `C2`, Inverted Bottom-Third Headline `C3`, Mid-Canvas Bridge `C4`, Right-Aligned / Monumental Metric `C5`).
  - **Zero Scene Markers:** Never render `01/08` corner scene markers.
  - **Captions:** **Zero bottom subtitle bar.**
* **Focal Visual & Camera Mechanics:**
  - **1 Frameless Interactive UI / System Diagram** occupying 75–85% of the stage width without a redundant outer wrapper card.
  - Shows a clear **`State A -> Action -> State B`** transformation (e.g., a legacy spinner card rupturing cleanly along a jagged polygon seam into two halves; a cursor toggling a setting and a latency meter dropping).
  - Virtual camera executes a smooth push-in (`1.00x -> 1.16x`) onto the active UI interaction at the midpoint of the beat.

---

### `A2` — `TACTILE_METAPHOR_CANVAS`
* **Reference Inspiration:** *Vane Motion — Iniesta Spatial Awareness* (`Video examples #1`).
* **Best For:** Psychological breakdowns, elite performer case studies, strategic mental models, founder stories.
* **Canvas & Substrate:** Tactile physical stage texture (warm archival paper, fine concrete stone, or textured pitch canvas) with realistic overhead studio lighting and soft contact shadows.
* **Typography & Caption Rule:**
  - Sparse, high-impact display words (`1–3 words`) placed *inside* the physical space (e.g., resting on the floor plane behind a subject cutout or revealed by a passing spotlight beam).
  - **Captions:** **Zero bottom subtitle bar.**
* **Focal Visual & Camera Mechanics:**
  - Combines high-contrast photo cutouts of subjects with tangible 3D metaphorical objects (e.g., a 3D brain, rotating eyeball, physical stopwatch, or volumetric spotlight cone).
  - Driven by continuous **2D/2.5D Virtual Camera Travel**—gliding horizontally, zooming into a detail, and pulling back to reveal spatial relationships.

---

### `A3` — `SPLIT_AUTHORITY_WALKTHROUGH`
* **Reference Inspiration:** *Plotwise (`#4`), Tech With Tim (`#5`), Jason Murray (`#6`), FUTC (`#2`)*.
* **Best For:** Product demos, coding/automation tutorials, SaaS walkthroughs, commentary on real workflows or news.
* **Canvas & Substrate:**
  - Alternates dynamically between **Full-Screen Creator A-Roll (`9:16`)**, **`60/40` Split-Screen** (Top 60%: live interactive UI, node graph, terminal zoom, or nostalgic 1-bit dithered OS window; Bottom 40%: creator talking head), and **Full-Screen UI Cutaways**.
* **Typography & Caption Rule:**
  - **Choice of 2 Borderless Talking-Head Caption Styles:**
    1. **`BORDERLESS_SEAM_PUNCH` (*#4 Plotwise / #5 Tech With Tim*):** 1–3 large bold uppercase words (`Plus Jakarta Sans ExtraBold`, `64px–76px`) with crisp dark stroke/drop-shadow sitting directly on the horizontal seam between top and bottom panes (`Y: 1080..1160`), highlighting the active keyword in electric yellow/cyan/green.
    2. **`BORDERLESS_LOWER_THIRD` (*#6 Jason Murray*):** Clean, compact conversational phrase (`38px–44px`) positioned in the lower third (`Y: 1460`) with **zero background box**—just crisp white text with subtle shadow.
* **Focal Visual & Camera Mechanics:**
  - Top pane never shows a static screenshot; it pans/zooms smoothly to follow the active cursor click, node connection, or terminal execution while the bottom creator frame alternates between `1.0x` wide and `1.18x` punch-in.

---

### `A4` — `LIVE_ACTION_SHOWDOWN`
* **Reference Inspiration:** *Korean Pork Ribs vs. Black Pork Ribs* (`Video examples #3`).
* **Best For:** Head-to-head product comparisons, physical process showdowns, before/after field tests, culinary/craft/hardware comparisons.
* **Canvas & Substrate:** 100% full-bleed (`1080x1920`) high-energy live-action footage cut on tight `1.5s–2.5s` action beats (sizzling, slicing, building, testing).
* **Typography & Caption Rule:**
  - **Top-Left Active Subject Pill (`X: 60, Y: 140`):** Small, clean contextual badge with icon/flag + short subject name (e.g., `"Option A: Manual Setup"` vs. `"Option B: Automated Pipeline"`) so viewers instantly know which side they are watching.
  - **Captions:** **`BORDERLESS_LOWER_THIRD`** (clean conversational lower-third text with zero background box).
* **Focal Visual & Camera Mechanics:**
  - Driven by kinetic match-cuts, whip pans, and authentic acoustic foley (pops, sizzles, mechanical clicks).

---

### `A5` — `VOX_ANNOTATION_JOURNALISM`
* **Reference Inspiration:** *Vox / Johnny Harris / Cleo Abram*.
* **Best For:** Industry investigations, financial/market breakdowns, policy or pricing exposes, evidence-backed case studies.
* **Canvas & Substrate:** Tactile warm newsprint grid (`#F5F2EB` with subtle `1px` warm gray drafting lines) or dark archival microfiche table (`#121316`).
* **Typography & Caption Rule:**
  - Bold editorial headline (`Instrument Serif` + `Space Grotesk Bold`) stamped cleanly at the top margin of the document stage.
  - **Captions:** **Zero bottom subtitle bar.**
* **Focal Visual & Camera Mechanics:**
  - Real documents, pricing pages, contracts, or maps tilted in subtle 3D perspective (`rotateX(8deg) rotateY(-6deg)`).
  - **Signature Transformation (`State A -> Action -> State B`):** Camera zooms onto a specific clause or chart -> an animated **yellow highlighter stroke** sweeps across the key sentence (or a hand-drawn red ink circle rings the hidden fee) -> the highlighted excerpt lifts off the page (`scale 1.0 -> 1.15`) with a deep cast shadow while the background document blurs (`blur(6px)`).

---

### `A6` — `VECTOR_ECOSYSTEM_EXPLAINER`
* **Reference Inspiration:** *Kurzgesagt / PolyMatter (geometric flat-shaded world, minus literal birds)*.
* **Best For:** Explaining invisible or abstract systems (how leads leak out of a funnel, how an algorithm ranks content, how solar/battery/grid economics flow).
* **Canvas & Substrate:** Rich, saturated flat-shaded illustration world (deep cosmic indigo `#0F172A`, warm coral `#FF6B6B`, sunlit gold `#F59E0B`, mint teal `#10B981`).
* **Typography & Caption Rule:**
  - Integrated top editorial banner (`Plus Jakarta Sans ExtraBold` + *`Instrument Serif Italic`* accent).
  - **Captions:** **Zero bottom subtitle bar.**
* **Focal Visual & Camera Mechanics:**
  - Abstract business or technical concepts are rendered as a **living physical machine or ecosystem** (conveyor belts, glowing fluid pipes, sorting gates, valves).
  - Camera pans smoothly along the pipeline as items/packets travel from `State A (Input)` through `Action (Filter/Valve)` to `State B (Processed Output)`.

---

### `A7` — `CINEMATIC_DOCU_PARALLAX`
* **Reference Inspiration:** *MagnatesMedia / ColdFusion / Lemmino*.
* **Best For:** High-stakes business stories, founder rise-and-fall narratives, dramatic hooks, cautionary tales.
* **Canvas & Substrate:** Moody atmospheric stage with volumetric lighting, subtle 35mm film grain overlay, and soft edge vignette.
* **Typography & Caption Rule:**
  - Monumental display title (`Instrument Serif` or `Cabinet Grotesk`, `72px–96px`) placed in negative space or tucked in depth **behind** the foreground cutout subject (`Z-index sandwich`).
  - **Captions:** **Zero bottom subtitle bar.**
* **Focal Visual & Camera Mechanics:**
  - **3-Plane 2.5D Parallax Rig:**
    - `Background Plane` (blurred environment/architecture): scales slowly (`1.00x -> 0.96x`).
    - `Midground Plane` (sharp cutout protagonist/object): pushes forward (`1.00x -> 1.10x`).
    - `Foreground Plane` (out-of-focus particles, light flares, or foreground silhouette): drifts rapidly (`1.00x -> 1.22x`) with optical rack-focus (`ctx.filter = 'blur(Npx)'`).

---

### `A8` — `MINIMAL_SPATIAL_WHITEBOARD`
* **Reference Inspiration:** *Dan Koe / Ali Abdaal / Visual Thinker Essays*.
* **Best For:** Mental models, solo-founder frameworks, productivity/strategy philosophies, high-clarity conceptual synthesis.
* **Canvas & Substrate:** Infinite matte obsidian (`#0A0B0E`) or warm architectural paper (`#FAF7F2`) with ultra-clean `2.5px` vector strokes.
* **Typography & Caption Rule:**
  - Single top thesis statement in mixed `Space Grotesk` + *`Instrument Serif Italic`*, plus crisp minimal node labels (`24px–30px`) attached directly to diagram nodes.
  - **Captions:** **Zero bottom subtitle bar.**
* **Focal Visual & Camera Mechanics:**
  - Diagrams are never shown completed at frame 0. They draw in real time (`strokeDashoffset` line animation + spring-popping nodes) as the virtual camera pans and zooms across an expanding spatial map (`Node 1 -> Arrow -> Node 2 -> Zoom Out to Full System`).

---

## 3. Complete, Human-Cadence Production Scripts (No More "Skeletal" Outlines)

We do **not** generate incomplete "skeletal scripts" or improvisation bullet points. Phase 2 always outputs a **Complete, Word-for-Word Production Script** that sounds unmistakably human and is tailored to one of **5 Scenario Voice Personas**:

### The 5 Scenario Voice Personas
1. **`INSIDER_SCOOP` (Conversational Behind-the-Curtain):**
   - *Vibe:* Pulling a friend aside to show them what actually happens behind closed doors.
   - *Cadence:* Contractions (`here's`, `don't`, `you're`), conspiratorial openers (*"Almost nobody talks about this, but..."*, *"Here's what actually happens when..."*), short punchy sentences.
2. **`AUTHORITATIVE_ARCHITECT` (Calm Operator Conviction):**
   - *Vibe:* A seasoned engineer or founder diagnosing a system with zero fluff.
   - *Cadence:* Crisp, direct declaratives (*"Look at the bottleneck here."*, *"When you strip out the middle layer, two things happen immediately."*), concrete numbers, zero hype adjectives.
3. **`FRIENDLY_ADVISOR` (Warm, Practical Mentor):**
   - *Vibe:* Sitting across a coffee table helping a business owner fix a frustrating problem.
   - *Cadence:* Empathetic validation (*"If you've ever felt like you're doing everything right and still losing leads, it's not your fault."*), everyday analogies, encouraging clarity.
4. **`CONTRARIAN_CHALLENGER` (High-Energy Pattern Interrupt):**
   - *Vibe:* Calling out a broken industry habit and replacing it with a sharper play.
   - *Cadence:* Immediate hook friction (*"Stop paying for X until you fix Y."*), sharp `Old Way vs. New Way` contrast, fast rhythmic pacing.
5. **`STORY_INVESTIGATOR` (Documentary Narrative):**
   - *Vibe:* Uncovering a fascinating chain of cause and effect (*Vox / MagnatesMedia* style).
   - *Cadence:* Specific time/place anchors, open curiosity loops (*"At first glance, that looks like a mistake. Until you trace where the money actually goes."*).

### Mandatory Beat Specification in Every Script
Every single beat (`3.0s–6.0s`) in a Phase 2 script MUST define:
1. **`Spoken Dialogue (Word-for-Word)`:** Exact conversational sentences ready to record or synthesize verbatim.
2. **`Archetype Code`:** (`A1`–`A8`).
3. **`On-Screen Editorial Headline / Seam Caption`:** Exact mixed-font headline (`Bold Sans` + *`Italic Serif`*) or borderless seam punch words.
4. **`Visual Transformation (State A -> Action -> State B)`:**
   - `State A (Start)`: What is on stage at `t = 0.00s`.
   - `Action (Mid-Beat Trigger)`: What moves, highlights, clicks, or transforms.
   - `State B (End)`: The resolved visual state before cutting/panning to the next beat.
5. **`Virtual Camera & Audio Cues`:** Camera zoom/pan vector (`e.g., Push-in 1.0x -> 1.15x on center node`) + subtle tactile foley (`soft whoosh`, `mechanical pop`, `highlighter sweep`).

---

## 4. Native Stage-First Rule (Code vs. After Effects Routing)

1. **Code-Driven Interactive Stage (`FULL_STAGE_CODE` / `SPLIT_60_40_STAGE`) is Default:**
   - All `A1` (UI Illustrator), `A2` (Tactile Metaphor), `A5` (Vox Annotation), `A6` (Vector Ecosystem), `A7` (Docu Parallax), `A8` (Spatial Whiteboard), and `A3` top-pane UI animations are built directly in full-stage Canvas2D / SVG / GSAP (`1080x1920` or `1080x1152` split pane).
2. **Strict Native `9:16` / Alpha Rule for After Effects (`.aep` / `.mogrt`):**
   - After Effects templates may **only** be used when they are:
     - Native `9:16` (`1080x1920`) full-screen compositions, OR
     - Transparent RGBA alpha overlays (`ProRes 4444` / `WebM VP9 Alpha`) such as lower-thirds, iPhone notification banners, or matte transitions.
   - **Never** take a `16:9` horizontal AE render and place it inside a rounded card on a vertical canvas.

---

## 5. Motion-First HITL Checkpoint Protocol

Before committing CPU/GPU resources to final MP4 rendering, the pipeline MUST run:
1. **`VisualSlopLinter` Pre-Flight Gate:** Automatically scans all code, beat specs, and extracted frames. Any violation of Section 1 blocks the HITL gate until fixed.
2. **Self-Contained `hitl_storyboard_packet.md` Artifact:**
   - Auto-written to `<appDataDir>\brain\<conversation-id>\hitl_storyboard_packet.md` with `UserFacing: true`.
   - All visual assets are copied into `<appDataDir>\brain\<conversation-id>\` so they render inline without searching logs.
   - Includes:
     - **100% Clean, Un-Badged Frames** (no `SHOT 01` or `LAYOUT` stamps burned onto the video pixels).
     - **Per-Scene Animated `.webp` Loop (`scene_XX_loop.webp`)** showing the live motion and camera movement.
     - **Per-Scene 3-Frame Motion Strip (`scene_XX_strip.jpg`)** showing `START (State A) -> PEAK (Action) -> EXIT (State B)` side-by-side.
     - **Side-by-Side Alignment Table** pairing the exact word-for-word Voiceover, Integrated Headline, Visual Transformation, and Camera/SFX cues.
