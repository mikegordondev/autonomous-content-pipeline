# Content Pipeline Integration Plan: Chameleon Motion Studio, Automated Envato Elements Downloader, Headless AE/MOGRT Injector & Multi-API Asset Router

## Goal Description
Formally integrate the upgraded **`motion-studio`** capabilities, a **Browser-Automated Envato Elements Downloader**, a **Headless Adobe After Effects (`aerender.exe`) & `.mogrt` Introspection/Injection Bridge**, a **Parametric Speed-Ramp & Mask Transition Engine**, and **4 Headless Free REST API Suites** into the [**`Content pipeline`**](README.md) project (`.`).

This plan is designed to be **100% portable**: every file path, class interface, ExtendScript (`.jsx`) template, and verification command references the exact architecture of `Content pipeline` so you can either execute it directly or carry it straight into a `Content pipeline` workspace session.

---

## Architecture Overview

```mermaid
flowchart TD
    subgraph P2["Phase 2: Strategy & Skeletal Script"]
        Script["Skeletal Script & Shot List\n(src/scripting/skeletal_builder.py)"]
    end

    subgraph CD["Phase 3A: Creative Director & Beat Router"]
        Script --> Director["Creative Director Agent\n(src/production/creative_director.py)"]
        Director -->|"Selects P1-P8 Paradigm\n& Scores Each Beat"| BeatRouter{"Beat Execution Tier"}
    end

    subgraph Sourcing["Phase 3B: Multi-Source Asset & Template Retrieval (Primary APIs First -> Envato Fallback)"]
        BeatRouter -->|"1. Primary Search:\nStock Video/Photo, Vectors,\nApp Icons, 3D, Foley, Bespoke Plates"| FreeAPIs["Primary Multi-Source Asset Router\n(src/production/multi_source_asset_router.py)\nUnsplash + Pexels + Pixabay | Iconify + SVGL |\nPolyHaven 3D/Textures | Freesound + Openverse | Nano Banana"]
        FreeAPIs -->|"If Score < 0.78 Fallback\nOR Needs .aep/.mogrt Template"| EnvatoPW["Playwright Envato Elements Downloader\n(src/production/envato_playwright_downloader.py)\nTemplates (.aep/.mogrt) + Fallback Stock Video, Photos, Vectors, 3D, SFX"]
        EnvatoPW -->|"Stage 1: Scrape Preview MP4s/Thumbs"| LookbookHITL{"HITL Lookbook Gate\n(Approve Candidate Asset/Pack)"}
        LookbookHITL -->|"Stage 2: Auto-License, Download\n& Unpack to data/assets/envato_elements/"| AEInspector["Headless AE/MOGRT JSX Inspector & Asset Indexer\n(src/production/ae_template_bridge.py)"]
    end

    subgraph Execution["Phase 3C: Hybrid Tiered Rendering Engines"]
        AEInspector -->|"Sub-Comp Schema + Thumbnails\n+ Dynamic JSX Slot Injection"| AERender["Tier 1: Headless aerender.exe\n(iPhone Notifications, Lower-Thirds,\nLogo Stings, AE Mask Transitions)"]
        FreeAPIs --> AERender
        
        BeatRouter -->|"Real Estate Whip / Clip Bridge"| SpeedMask["Tier 2: Parametric Speed-Ramp &\nFFmpeg Luma/Alpha Mask Engine\n(src/production/speed_ramp_and_transitions.py)"]
        
        BeatRouter -->|"Custom Data Storytelling,\nSchematics, 3D Collage"| HyperFrames["Tier 3: Chameleon Motion Studio\n(HyperFrames + GSAP + Nano Banana\nStyle Frame Lock & 6 Optical Engines)"]
    end

    subgraph Assembly["Phase 3D: Storyboard HITL Gate & Master Assembly"]
        AERender & SpeedMask & HyperFrames --> StoryboardHITL{"Pre-Render Storyboard HITL Gate\n(Contact Sheet + AE Slot Mapping Table)"}
        StoryboardHITL -->|"Approved"| MasterEngine["Declarative Assembly Engine\n(src/production/engine.py)\nFinal 9:16 or 16:9 MP4 (-14 LUFS)"]
    end
```

---

## Locked Design Decisions (From `/grill-me` Alignment)

> [!IMPORTANT]
> **5 Core Architectural Decisions Locked for Execution:**
> 1. **Hybrid Tiered Rendering Engine (`Q1`)**:
>    - **Tier 1 (`Headless Adobe After Effects 2026`)**: Uses `C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe` + auto-generated ExtendScript (`.jsx`) to dynamically inject logos, app icons, pre-approved text, and A/B clips into Envato Elements `.aep` and unpacked `.mogrt` templates (e.g., iPhone notifications, lower-thirds, logo stings, multi-layer mask transitions).
>    - **Tier 2 (`Parametric Speed-Ramp & Luma/Alpha Mask Engine`)**: Uses deterministic cubic Bezier time-remapping (`1.0x -> 6.5x -> 1.0x`) + optical-flow motion blur + aerodynamic whoosh SFX for real-estate/product B-roll speed-ramps, and FFmpeg `alphamerge`/`blend` for luma-matte transitions.
>    - **Tier 3 (`Chameleon Motion Studio — HyperFrames + GSAP + Nano Banana`)**: Uses the 8-Paradigm Style Matrix (`P1`–`P8`), Nano Banana Style Frame Lock, and 6 Camera/Optical-FX engines for custom data visualizations, animated schematics, and 3D spatial collages.
> 2. **Envato Elements Browser Downloader Flow (`Q2` + Inline Feedback — Template Source & Universal Fallback)**:
>    - **Primary Sources First for Stock/Vectors/3D/Bespoke Plates (`80–100%` Fit)**: For stock video, photography, vectors, 3D models, textures, and foley, `MultiSourceAssetRouter` queries **Pexels, Pixabay, Unsplash, SVGL, Iconify, PolyHaven, Freesound, Openverse, and Nano Banana** first, since these often deliver a higher, more tailored fit (`>= 0.78`) than generic Envato stock.
>    - **Envato Elements as Universal Fallback (`50–80%` Fit Backup) + Primary for `.aep`/`.mogrt` Templates**: Whenever primary sources score below threshold (`< 0.78`)—or when sourcing `.aep`/`.mogrt` templates (notifications, lower-thirds, mask transitions, logo stings)—the router automatically falls back to the **Envato Elements Playwright Downloader** across all Envato asset types (`stock-video`, `photos`, `graphics` / `vectors`, `3d`, `sound-effects`, `video-templates`, `add-ons`).
>    - **Lookbook Approval Before Download**: Playwright scrapes lightweight preview `.mp4`s / thumbnails and metadata from `elements.envato.com` first, presents candidate previews in an interactive HITL Lookbook card, and only licenses/downloads/unpacks the full `.zip`/`.mogrt`/`.eps`/`.mp4` you approve (caching all unpacked assets and internal sub-comps permanently in `data/assets/envato_elements/`).
> 3. **Headless AE/MOGRT Introspection & Slot Sign-Off (`Q3`)**:
>    - Combines **Automated JSX Deep-Inspector + Visual Sub-Comp Catalog** (dumping all editable text layers, logo drop-zones, and A/B clip placeholders to `template_schema.json` + rendering 1-frame sub-comp thumbnails) **AND** displays the populated field mapping table (`Logo -> ...`, `Title -> ...`, `Clip A / Clip B -> ...`) in the Pre-Render Storyboard HITL gate before final render.
> 4. **4 Free Headless REST API Suites (`Q4`)**:
>    - Integrates **(1) Iconify + SVGL APIs** (keyless vector app icons & official brand logos rasterized to PNG/SVG for notification templates), **(2) PolyHaven API** (keyless CC0 3D `.glb` models, PBR textures, HDRIs), **(3) Freesound + Openverse Audio APIs** (foley, UI chimes, whooshes, risers), and **(4) Unified Unsplash + Pexels + Pixabay Router** (4K B-roll & editorial textures).
> 5. **8-Paradigm Chameleon Style Matrix & Beat-Level Creative Director Router (`Q5`)**:
>    - Upgrades `Content pipeline`'s [`AGENTS.md`](.agents/rules/AGENTS.md) Section 6B from "Dark Obsidian Only" to the **8-Paradigm Chameleon Style Matrix (`P1`–`P8`)** (retaining Forensic Obsidian as `P4/Telemetry`) with beat-by-beat Creative Director routing.

---

## Proposed Changes

### Component 1: `Content pipeline` Rules & Skill Synchronization

Synchronize the upgraded `motion-studio` skill into `Content pipeline/.agents/skills/motion-studio/` and update the workspace rules and Phase 3 skill instructions.

#### [MODIFY] [AGENTS.md](.agents/rules/AGENTS.md)
- Replace the rigid Section 6B ("Forensic Utility / Investigative Telemetry Only") with the **8-Paradigm Chameleon Style Matrix (`P1`–`P8`)** and **Hybrid Tiered Beat Routing Rules**:
  - `P1`: Tactile Mixed-Media Collage & Paper Stop-Motion
  - `P2`: Kinetic Swiss Brutalism & High-Contrast Acid Grid
  - `P3`: Optical Glass, Fluted Refraction & Editorial Atelier
  - `P4`: Dark Luxury Sculpture & Forensic Telemetry (`#08090C` Obsidian)
  - `P5`: Kinetic Typography Split-Grid & Rhythmic Stomp
  - `P6`: Narrative Data Storytelling & Art-Filled Charts
  - `P7`: High-Velocity Vlog, Speed-Ramp & Street Energy
  - `P8`: Neo-Bauhaus Geometric Pop & Tactile 3D Icons
- Add Rule 7B: **Two-Stage HITL Governance**:
  1. **Envato Elements Candidate Lookbook Gate** (before downloading large `.zip`/`.mogrt` packs).
  2. **Pre-Render Storyboard + AE Slot Mapping Gate** (showing keyframe contact sheet + populated `.aep`/`.mogrt` text/logo/clip assignments before final encoding).

#### [NEW] `.agents\skills\motion-studio\`
- Copy the upgraded `motion-studio` skill directory (including `SKILL.md`, `references/art-direction.md`, `references/motion-camera-transitions.md`, `references/design-principles.md`, `references/nano-banana-visuals.md`, `scripts/visuals/gen_visuals.py`, and `scripts/qa/design_audit.py`) into `.agents/skills/motion-studio/`.

#### [MODIFY] [visual-asset-matcher/SKILL.md](.agents/skills/visual-asset-matcher/SKILL.md) & [media-assembly-orchestrator/SKILL.md](.agents/skills/media-assembly-orchestrator/SKILL.md)
- Update `visual-asset-matcher` to document the 4 Free REST API suites (`Iconify + SVGL`, `PolyHaven`, `Freesound + Openverse`, `Unsplash + Pexels + Pixabay`) and the Playwright Envato Elements Lookbook flow.
- Update `media-assembly-orchestrator` to document the Creative Director beat router across Tier 1 (`aerender.exe` `.aep`/`.mogrt` injection), Tier 2 (Parametric Speed-Ramp & Mask Transitions), and Tier 3 (Chameleon HyperFrames + Nano Banana).

---

### Component 2: Browser-Automated Envato Elements Downloader (`Lookbook Approval -> Auto-License & Unpack`)

Upgrade [`envato_elements_manager.py`](src/production/envato_elements_manager.py) and add the Playwright browser automation module.

#### [NEW] `src\production\envato_playwright_downloader.py`
- **Authentication & Session Persistence**:
  - Uses a persistent Chromium user data directory (`data/browser_profile/envato_elements`) or attaches to an existing Chrome session via `--cdp-url` so you only log into `elements.envato.com` once.
- **Stage 1: Candidate Discovery & Lightweight Preview Scrape (`scrape_elements_candidates`)**:
  ```python
  class EnvatoPlaywrightDownloader:
      ELEMENTS_CATEGORIES = {
          "notifications": ("video-templates", "compatible-with-after-effects"),
          "lower_thirds": ("video-templates", "compatible-with-after-effects"),
          "mask_transitions": ("video-templates", "compatible-with-after-effects"),
          "speed_ramps": ("video-templates", "compatible-with-after-effects"),
          "intros_outros": ("video-templates", "compatible-with-after-effects"),
          "logo_stings": ("video-templates", "compatible-with-after-effects"),
          "mogrt_packs": ("video-templates", "compatible-with-premiere-pro"),
          "stock_video": ("stock-video", "orientation-vertical"),
          "stock_photos": ("photos", ""),
          "vectors_graphics": ("graphics", ""),
          "3d_assets": ("3d", ""),
          "sfx": ("sound-effects", ""),
          "music": ("audio", ""),
          "add_ons_luts": ("add-ons", ""),
      }

      def scrape_candidates(
          self,
          query: str,
          asset_category: str = "notifications",
          max_candidates: int = 4,
          script_context: str = "",
      ) -> Dict[str, Any]:
          """
          1. Checks local `library_index.json` first (zero download if a matching pack is already cached).
          2. Navigates headless/headed Playwright to `https://elements.envato.com/<type>/<slug>`.
          3. Extracts top `max_candidates` items: title, item URL, item slug, author, applications supported
             (After Effects / Premiere Pro MOGRT), and `<video>` preview MP4 URL + poster thumbnail.
          4. Downloads the lightweight (1–4 MB) preview `.mp4` and `.jpg` into
             `data/assets/envato_elements/candidates/<query_slug>/`.
          5. Runs `AssetEvaluator.evaluate_asset()` and generates `lookbook_candidates.html` + `.json`.
          """
  ```
- **Stage 2: Approved Pack Licensing, Download & Smart Unpacking (`download_and_unpack_approved_item`)**:
  ```python
      def download_and_unpack_approved_item(
          self,
          item_url: str,
          category_folder: str,
          project_license_name: str = "Antigravity_Content_Pipeline",
      ) -> Dict[str, Any]:
          """
          1. Opens `item_url` in the authenticated Playwright context.
          2. Clicks `[data-testid="download-button"]` (or 'Download').
          3. Selects or inputs `project_license_name` and clicks 'Add & Download'.
          4. Captures the Playwright download stream into `data/assets/envato_elements/<category_folder>/<item_slug>/`.
          5. Automatically unzips `.zip` archives; if `.mogrt` files are found, unpacks `.mogrt`
             (`definition.json` + `project.aegraphic` -> `.aep`).
          6. Calls `AETemplateBridge.inspect_pack()` to index all internal sub-compositions, text slots,
             logo drop-zones, and A/B clip placeholders into `library_index.json`.
          """
  ```

---

### Component 3: Headless After Effects (`aerender.exe`) & `.mogrt` Introspector + Dynamic Injector

Leverage your local installation at `C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe` and `AfterFX.com` to inspect `.aep` / `.mogrt` packs once on download and dynamically render customized overlays/transitions per beat.

#### [NEW] `src\production\ae_template_bridge.py`
- **Binary Paths & Configuration**:
  - Default `AERENDER_PATH = r"C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe"`
  - Default `AFTERFX_COM_PATH = r"C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\AfterFX.com"`
- **1. Unpack & Deep-Inspect `.mogrt` and `.aep` Packs (`inspect_pack`)**:
  - **For `.mogrt` files**:
    - Unzips `<name>.mogrt` into `<pack_dir>/unpacked_mogrt/<name>/`.
    - Parses `definition.json` to extract all exposed Essential Graphics controllers (`clientControls`: text strings, color values, sliders, media replacement drop-zones).
    - Unzips the embedded `project.aegraphic` archive to expose the underlying `.aep` project file so `aerender.exe` can render it directly without Premiere Pro!
  - **For `.aep` files (via Auto-Generated `inspect_aep.jsx`)**:
    - Generates and executes a headless ExtendScript (`AfterFX.com -noui -r inspect_aep.jsx`) that walks `app.project.items`:
      - Identifies all renderable compositions (e.g., `Notification_01`, `Notification_02`, `Lower_Third_04`, `Mask_Transition_02`) vs. pre-comp placeholders (`Logo_Placeholder`, `App_Icon`, `Shot_01`, `Shot_02`, `Text_Edit_01`).
      - Extracts every `TextLayer` (`layer.name`, default `Source Text` string, font, max character length heuristic) and every replaceable `AVLayer` / `FootageItem` slot (`width`, `height`, `duration`).
      - Writes `template_schema.json` into the pack directory.
    - **Visual Sub-Comp Cataloger**: Invokes `aerender.exe -project <file.aep> -comp <comp_name> -s <mid_frame> -e <mid_frame> -RStemplate "Best Settings" -OMtemplate "JPEG" -output <thumb_path>` to render a 1-frame visual preview thumbnail (`subcomp_thumbs/<comp_name>.jpg`) for each sub-composition in the pack so the Creative Director can visually inspect and pick the best style.
- **2. Dynamic JSX Slot Injection & Headless Render (`render_customized_template`)**:
  ```python
  class AETemplateBridge:
      def render_customized_template(
          self,
          pack_dir: Path,
          comp_name: str,
          text_replacements: Dict[str, str],       # e.g. {"App_Name": "WhatsApp", "Title": "New Solar Inquiry", "Body": "+$4,200 system quote requested"}
          image_replacements: Dict[str, Path],     # e.g. {"Logo_Placeholder": Path(".../whatsapp_icon.png")}
          footage_replacements: Dict[str, Path],   # e.g. {"Shot_01": Path("clip_a.mp4"), "Shot_02": Path("clip_b.mp4")}
          output_path: Path,
          transparent_alpha: bool = True,
      ) -> Path:
          """
          1. Generates a self-contained `inject_render_<job_id>.jsx` script that:
             - Opens the `.aep` with `app.openFast()` / `app.open()` and `app.beginSuppressDialogs()`.
             - Iterates matching compositions/layers and updates `property("Source Text").setValue(TextDocument)`.
             - Calls `footageItem.replace(new File(img_or_video_path))` on matching logo/icon/clip placeholders
                and auto-scales replacement layers (`fitToComp`) so logos/clips never clip or distort.
             - Saves a temporary `<job_id>_injected.aep`.
          2. Executes `aerender.exe -project <job_id>_injected.aep -comp <comp_name> ... -output <temp_mov>`.
          3. If `transparent_alpha=True`, transcodes the rendered alpha `.mov` to VP9 alpha `.webm` (or keeps ProRes 4444 `.mov`)
             ready for `DeclarativeAssemblyEngine` overlay compositing.
          """
  ```

---

### Component 4: Multi-Source Free Headless REST API Asset Router

Create a unified, zero-cost REST API client for icons/logos, 3D/textures, foley/UI chimes, and 4K B-roll/photos.

#### [NEW] `src\production\multi_source_asset_router.py`
- **1. Iconify (`api.iconify.design`) & SVGL (`api.svgl.app`) Brand/UI Icon Fetcher (Keyless)**:
  - `fetch_vector_logo_or_icon(query: str, output_png: Path, size: int = 512) -> Optional[Path]`:
    - Queries `https://api.svgl.app?search=<query>` for official full-color brand SVG logos (e.g., `WhatsApp`, `Apple`, `Instagram`, `Gmail`, `Stripe`, `YouTube`, `Google`) and falls back to `https://api.iconify.design/search?query=<query>` (200,000+ UI icons across `logos:`, `mdi:`, `lucide:`, `solar:`).
    - Downloads the `.svg` and renders a crisp `512x512` (or custom size) transparent `.png` so iPhone Notification `.aep`/`.mogrt` templates and HyperFrames callout cards always have authentic, sharp app icons and logos.
- **2. PolyHaven API (`api.polyhaven.com`) 3D Models, PBR Textures & HDRIs (Keyless CC0)**:
  - `fetch_polyhaven_asset(query: str, asset_type: str = "textures", resolution: str = "2k") -> Optional[Path]`:
    - Queries `https://api.polyhaven.com/assets?t=<textures|models|hdris>` and downloads CC0 `.glb` 3D models, PBR diffuse/roughness/normal maps (concrete, brushed steel, fluted glass, paper), or studio HDRIs into `data/assets/polyhaven/`.
- **3. Freesound API (`freesound.org/apiv2`) & Openverse Audio API (`api.openverse.org/v1/audio/`)**:
  - `fetch_sfx_or_foley(query: str, max_duration_sec: float = 4.0) -> Optional[Path]`:
    - Searches local `data/assets/envato_elements/sfx/` first, then queries **Freesound API** (`FREESOUND_API_KEY`, filtering `duration:[0.1 TO 4.0]`) and **Openverse Audio API** (keyless/OAuth CC0 audio search) for iOS notification chimes, camera shutters, paper rips, aerodynamic whooshes, and sub-bass impacts.
- **4. Unified Stock B-Roll & Editorial Photo Router (`Unsplash` + `Pexels` + `Pixabay`)**:
  - `fetch_stock_media(query: str, media_type: str = "video", orientation: str = "portrait") -> Optional[Path]`:
    - Chains local curated cache $\to$ **Pexels Video/Photo API** (`PEXELS_API_KEY`) $\to$ **Pixabay Video/Photo API** (`PIXABAY_API_KEY`) $\to$ **Unsplash Photo API** (`UNSPLASH_ACCESS_KEY`) with automatic aspect-ratio conforming (`1080x1920` or `1920x1080`) and `AssetEvaluator` scoring (`>= 0.78`).
- **5. Universal Envato Elements Fallback (`resolve_with_envato_fallback`)**:
  - Whenever primary sources (`Unsplash`, `Pexels`, `Pixabay`, `SVGL/Iconify`, `PolyHaven`, `Freesound/Openverse`, or `Nano Banana`) return no match or score below the `0.78` quality threshold, `resolve_with_envato_fallback()` automatically triggers `EnvatoPlaywrightDownloader.scrape_candidates()` for the corresponding Envato category (`stock_video`, `stock_photos`, `vectors_graphics`, `3d_assets`, `sfx`, or `video-templates`) so you still get a solid `50–80%+` fallback candidate in the Lookbook gate.

#### [MODIFY] [.env.example](.env.example)
- Add optional environment variable entries for `UNSPLASH_ACCESS_KEY`, `FREESOUND_API_KEY`, `PIXABAY_API_KEY`, `PEXELS_API_KEY`, and `AERENDER_PATH` (while noting that `SVGL`, `Iconify`, `PolyHaven`, and `Openverse` work out-of-the-box with zero API keys).

---

### Component 5: Creative Director Agent, Speed-Ramp / Mask Engine & Storyboard HITL Upgrade

Connect Phase 2 Skeletal Scripts to our 3-Tier execution engines and upgrade the Pre-Render Storyboard gate.

#### [NEW] `src\production\speed_ramp_and_transitions.py`
- **`apply_bezier_speed_ramp(clip_path, output_path, ramp_in_sec, ramp_out_sec, peak_speed=6.0, add_motion_blur=True, add_whoosh_sfx=True)`**:
  -Splits the clip into 3 continuous segments (`normal_pre` $\to$ `accelerated_ramp` with cubic time-remapping `setpts` + `tblend=all_mode=average` directional frame-blended motion blur $\to$ `normal_post` landing on the focal reveal) and muxes a synchronized low-end aerodynamic whoosh peaking at the ramp midpoint. Ideal for real-estate walk-throughs, drone establishing shots, and product B-roll cutaways.
- **`apply_mask_transition(clip_a_path, clip_b_path, output_path, transition_type="luma_matte", matte_or_aep_path=None, duration_sec=0.85)`**:
  - Supports **Mode A (FFmpeg Luma/Alpha Matte Wipe)**: Uses any Envato `.mp4`/`.mov` luma matte or procedural vertical/diagonal column wipe (`alphamerge` + `overlay`) to reveal `clip_b` inside the moving mask over `clip_a`.
  - Supports **Mode B (Headless AE Multi-Layer Mask Transition)**: Calls `AETemplateBridge.render_customized_template()` with `footage_replacements={"Shot_01": clip_a_path, "Shot_02": clip_b_path}` when using an Envato `.aep` mask transition template with built-in lens distortion and camera shake.

#### [NEW] `src\production\creative_director.py`
- **`CreativeDirectorAgent`**:
  - **`select_paradigm_for_script(script_payload)`**: Chooses the primary visual paradigm (`P1`–`P8`) based on niche, angle, and emotional tone, and locks a Nano Banana `style_frame` palette.
  - **`plan_beat_execution(segments)`**: Analyses each beat/segment in the Phase 2 shot list and assigns a rich `creative_spec` per segment:
    - **Contextual UI / Social Proof Cues** (e.g., script mentions a customer message, payment alert, booking notification, or speaker introduction) $\to$ Assigns **`TIER_1_AE_TEMPLATE`** (`category="notifications"` or `"lower_thirds"`), automatically queries `SVGL`/`Iconify` for the matching app icon/logo (e.g., WhatsApp, iMessage, Stripe, Solar icon), extracts the pre-approved short text from the script beat, and maps it to the `.aep`/`.mogrt` slots.
    - **Dramatic Clip Bridges & Real Estate / B-Roll Reveals** $\to$ Assigns **`TIER_2_SPEEDRAMP_OR_MASK`** (`apply_bezier_speed_ramp` or `apply_mask_transition`).
    - **Technical Mechanisms, Cost Comparisons, & Schematics** $\to$ Assigns **`TIER_3_HYPERFRAMES_CHAMELEON`** (`motion-studio` with `P1`–`P8` paradigm + Nano Banana assets + 6 Camera/Optical engines).

#### [MODIFY] [pre_render_checkpoint.py](src/production/pre_render_checkpoint.py), [storyboard_generator.py](src/production/storyboard_generator.py), [engine.py](src/production/engine.py), & [mcp_server.py](src/mcp_server.py)
- **`storyboard_generator.py` & `pre_render_checkpoint.py`**:
  - Add an **AE/MOGRT Slot Mapping & Visual Paradigm Inspector Table** to `storyboard.html` and `storyboard_summary.md` showing:
    - Selected Paradigm (`P1`–`P8`) & Nano Banana Style Frame preview
    - Every `.aep`/`.mogrt` sub-comp thumbnail (`thumb_<comp>.jpg`) alongside its exact injected parameters (`Logo -> whatsapp.png`, `Title -> "New Solar Quote"`, `Body -> "..."`, `Clip A / Clip B -> ...`)
    - Every Speed-Ramp / Mask Transition assignment
- **`engine.py` (`DeclarativeAssemblyEngine.assemble`)**:
  - Extend the segment compositor loop to execute `TIER_1_AE_TEMPLATE`, `TIER_2_SPEEDRAMP_OR_MASK`, and `TIER_3_HYPERFRAMES_CHAMELEON` segments cleanly before final EBU R128 (`-14 LUFS`) muxing.
- **`mcp_server.py`**:
  - Register 5 new Phase 3 MCP tools:
    1. `scrape_envato_elements_lookbook_tool`
    2. `license_and_unpack_envato_item_tool`
    3. `inspect_and_render_ae_template_tool`
    4. `fetch_multi_source_free_asset_tool`
    5. `plan_creative_director_timeline_tool`

---

## Verification Plan

### Automated Tests
All new modules will be verified using `pytest` inside `.`:
```powershell
# 1. Run unit & integration tests for the new Creative Director, Multi-Source API Router, Speed-Ramp Engine, and AE Bridge
cd "."
.\.venv\Scripts\python.exe -m pytest tests/ -v
```
Specifically, we will add `tests/test_creative_director_and_bridges.py` covering:
1. **`test_svgl_and_iconify_logo_fetch`**: Verifies keyless retrieval of an SVG logo (`whatsapp` / `apple`) and rasterization to a transparent `.png` for notification template injection.
2. **`test_polyhaven_and_openverse_fetch`**: Verifies keyless metadata & asset retrieval from PolyHaven and Openverse APIs.
3. **`test_mogrt_unpack_and_jsx_generation`**: Creates a synthetic `.mogrt` archive (`definition.json` + `.aegraphic`), verifies automatic unpacking, schema parsing, and deterministic ExtendScript (`inject_and_render.jsx`) generation.
4. **`test_bezier_speed_ramp_and_luma_mask`**: Runs `apply_bezier_speed_ramp()` and `apply_mask_transition()` on synthetic 60fps test clips and verifies output duration, frame rate, and audio stream integrity via `ffprobe`.
5. **`test_creative_director_beat_routing_and_storyboard_gate`**: Verifies that a Phase 2 script beat containing a notification cue, a B-roll transition cue, and a data metric cue routes to Tier 1, Tier 2, and Tier 3 respectively and populates the Pre-Render Storyboard slot-mapping table.

### Live End-to-End Verification
1. Run `AETemplateBridge` against `C:\Program Files\Adobe\Adobe After Effects 2026\Support Files\aerender.exe -help` to verify CLI readiness.
2. Execute a dry-run Phase 3 Creative Director pass in `Content pipeline` producing the **Candidate Lookbook Gate** and the **Enhanced Pre-Render Storyboard HTML Gallery**.
