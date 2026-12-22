# CIRRUS CLOUD LAB — Motion & Style Reference Catalog

Interactive HTML Lookbook: [`docs/style_reference_lookbook.html`](docs/style_reference_lookbook.html)
Reusable Z-Space & 3D Hero Library: [`.agents/skills/motion-carousels/shared/z-space-kit.js`](.agents/skills/motion-carousels/shared/z-space-kit.js)
Project-Local Envato Elements Folder: [`data/assets/envato_elements/`](data/assets/envato_elements/README.md)

---

## 1. Carousel Render Engine Acceleration Summary (`v3.2`)

| Metric | Baseline (Carousel #2 Initial) | Optimized Engine (`v3.2`) | Improvement |
| :--- | :--- | :--- | :--- |
| **Single-Slide Frame Time** | `1,647.5 ms/frame` | **`10.0 ms/frame`** (100 FPS) | **`164.7×` Faster** |
| **Full 5-Slide Strip Time** | `1,202.4 ms/frame` | **`62.7 ms/frame`** | **`19.2×` Faster** |
| **Techniques Applied** | Full-canvas CPU `ctx.filter` × 3 slides | Viewport Slide Frustum Culling (`05-render.js`) + `0.25×` Offscreen DOF Buffer (`withBlur`) + GPU Canvas Rasterization + Parallel Multi-Tab Video Workers (`capture.mjs`) | Zero visual quality loss |

---

## 2. Live Envato Motion Graphics Video Template References (`13` Templates Cached)

All video template previews below were queried live via the Envato Discovery API (`site=videohive.net`) and are embedded as interactive `<video>` players inside [`docs/style_reference_lookbook.html`](docs/style_reference_lookbook.html) with 1-click **Envato Elements** deep-links:

### Logo Stings & Brand Reveals (`logo_stings`)
- **Pipeline Application:** Outro brand signatures, 0.0s–1.2s authority stamps, and 3D emblem lighting choreography.
- **1-Click Envato Elements Category Search:** [Browse Logo Stings & Brand Reveals on Envato Elements](https://elements.envato.com/video-templates/minimalist-kinetic-logo-sting-reveal?q=minimalist%20kinetic%20logo%20sting%20reveal)

  - **Gold Letter M** (by `mikiriandi9`) — [Preview MP4](https://previews.customer.envatousercontent.com/464181d1-d56a-4f10-a0d7-d90ccb9ef3c7/watermarked_preview/watermarked_preview.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Gold-Letter-M?q=Gold%20Letter%20M) | Tags: `3d letter, 3d logo, 4k, alpha letter, alphabet, badge logo`
  - **Shiny Crescent Star Animation Overlay** (by `Dna_std`) — [Preview MP4](https://previews.customer.envatousercontent.com/video-previews/8bb177e0-f2cd-458f-841f-f2d9efbce51d/f62ee507-8d6b-4b85-b80b-e468d2849101/watermarked_preview.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Shiny-Crescent-Star-Animation-Overlay?q=Shiny%20Crescent%20Star%20Animation%20Overlay) | Tags: `3D metallic shape, abstract icon, alpha channel, background transparent video, branding element, broadcast graphics`

### Whip-Pan, Luma, & Tactile Transitions (`transitions`)
- **Pipeline Application:** 2.5s–4.0s talking-head pattern interrupts, carousel slide-to-slide whip seams, and Z-corridor cuts.
- **1-Click Envato Elements Category Search:** [Browse Whip-Pan, Luma, & Tactile Transitions on Envato Elements](https://elements.envato.com/video-templates/seamless-whip-pan-camera-transition-pack?q=seamless%20whip%20pan%20camera%20transition%20pack)

  - **Light & Zoom Transitions Pro for DaVinci Resolve - 12 Light Leak Zoom Transitions** (by `DaowiFX`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/14fb3b1c-416e-4951-aa17-eaf389dea419/65512612.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Light-%26-Zoom-Transitions-Pro-for-DaVinci-Resolve---12-Light-Leak-Zoom-Transitions?q=Light%20%26%20Zoom%20Transitions%20Pro%20for%20DaVinci%20Resolve%20-%2012%20Light%20Leak%20Zoom%20Transitions) | Tags: `4k, camera zoom, cinematic, davinci resolve, drag and drop, film`
  - **Dynamic Camera Movement Transitions Pack | Horizontal & Vertical** (by `M_K_U`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/b4591e2e-f0f5-4846-b828-177336797706/65085596.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Dynamic-Camera-Movement-Transitions-Pack-%7C-Horizontal-%26-Vertical?q=Dynamic%20Camera%20Movement%20Transitions%20Pack%20%7C%20Horizontal%20%26%20Vertical) | Tags: `4k, action transitions, adobe premiere, after effects, camera movement, camera shake`
  - **Torn Paper Transitions Pack** (by `Colorama`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/baa91be5-0762-4c45-983a-76ad57075220/10195396.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Torn-Paper-Transitions-Pack?q=Torn%20Paper%20Transitions%20Pack) | Tags: `animated, animation, art, artistic, broadcast, collage`
  - **Collage Freeze Frame** (by `peafowldesign`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/f93dcf52-8e16-41b1-9e22-eafaa4ea1b37/61564389.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Collage-Freeze-Frame?q=Collage%20Freeze%20Frame) | Tags: `collage, color grading, freeze frame, grunge, mask, media`

### Grunge, Film Burns, Halftone & Texture Overlays (`grunge_overlays`)
- **Pipeline Application:** Tactile anti-slop surface texture (Screen/Multiply blend modes) over flat backgrounds.
- **1-Click Envato Elements Category Search:** [Browse Grunge, Film Burns, Halftone & Texture Overlays on Envato Elements](https://elements.envato.com/stock-video/vintage-film-burn-light-leak-grain-overlay?q=vintage%20film%20burn%20light%20leak%20grain%20overlay)

  - **Vintage Super 8mm Film Burn Overlay with Warm Light Leak and Grain** (by `Aletha_Sirivennela`) — [Preview MP4](https://previews.customer.envatousercontent.com/9177079d-0bc1-4a6e-8437-b8d532a28eb5/watermarked_preview/watermarked_preview.mp4) | [Open in Envato Elements](https://elements.envato.com/stock-video/Vintage-Super-8mm-Film-Burn-Overlay-with-Warm-Light-Leak-and-Grain?q=Vintage%20Super%208mm%20Film%20Burn%20Overlay%20with%20Warm%20Light%20Leak%20and%20Grain) | Tags: `abstract, artistic, background, beam, blur, bokeh`
  - **Vintage Film Burn Overlay with Warm Light Leaks and Authentic Super 8mm Grain** (by `Aletha_Sirivennela`) — [Preview MP4](https://previews.customer.envatousercontent.com/0cbbaf07-c8e0-46f4-ab87-21eebe96b460/watermarked_preview/watermarked_preview.mp4) | [Open in Envato Elements](https://elements.envato.com/stock-video/Vintage-Film-Burn-Overlay-with-Warm-Light-Leaks-and-Authentic-Super-8mm-Grain?q=Vintage%20Film%20Burn%20Overlay%20with%20Warm%20Light%20Leaks%20and%20Authentic%20Super%208mm%20Grain) | Tags: `abstract, artistic, authentic, background, beam, blur`

### Kinetic Typography & Editorial Stomp Posters (`kinetic_titles`)
- **Pipeline Application:** Faceless voiceover explainers, carousel asymmetric headline lockups, and punchline emphasis.
- **1-Click Envato Elements Category Search:** [Browse Kinetic Typography & Editorial Stomp Posters on Envato Elements](https://elements.envato.com/video-templates/swiss-editorial-kinetic-typography-posters?q=swiss%20editorial%20kinetic%20typography%20posters)

  - **Kinetic Text Animation for Premiere Pro** (by `zoom_vfx`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/64ee4083-d2f8-4ebd-b25a-1e91938675f3/64816098.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Kinetic-Text-Animation-for-Premiere-Pro?q=Kinetic%20Text%20Animation%20for%20Premiere%20Pro) | Tags: `2d, ai, animated text, animated typography, app promo, artificial intelligence`
  - **Bold Typo Intro** (by `BobJacksonHive`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/321ec2f4-2f9d-412f-af88-465c5ef00303/3125381.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Bold-Typo-Intro?q=Bold%20Typo%20Intro) | Tags: `bold, corporate titles, fashion promo, fast teaser, FCPX template, intro`
  - **Magazine Promo Builder for After Effects – 100+ Animated Editorial Mockup Scenes** (by `Pixamins`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/9dca1bcb-8ee8-4602-9a4a-da2fca589792/2673925.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Magazine-Promo-Builder-for-After-Effects-%E2%80%93-100%2B-Animated-Editorial-Mockup-Scenes?q=Magazine%20Promo%20Builder%20for%20After%20Effects%20%E2%80%93%20100%2B%20Animated%20Editorial%20Mockup%20Scenes) | Tags: `4k, after effects, after effects template, animated logo intro, animated magazine, animated pages`

### 3D Callout Pills, Leader Lines & Data Schematics (`callouts_infographics`)
- **Pipeline Application:** 3D protagonist callout pills, segmented telemetry gauges, and living blueprint schematics.
- **1-Click Envato Elements Category Search:** [Browse 3D Callout Pills, Leader Lines & Data Schematics on Envato Elements](https://elements.envato.com/video-templates/clean-callout-titles-leader-line-pointer?q=clean%20callout%20titles%20leader%20line%20pointer)

  - **Infographics Dark** (by `Motion-Brothers`) — [Preview MP4](https://previews.customer.envatousercontent.com/h264-video-previews/9e7c4855-3627-41df-b75c-10531bbfe7d2/60655216.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Infographics-Dark?q=Infographics%20Dark) | Tags: `aftereffects, analytics, animation, business, business infographics, charts`
  - **Circular Progress Counter Bar Infographic** (by `ardnetwork`) — [Preview MP4](https://public-assets.content-platform.envatousercontent.com/ff1e4dba-ac5d-4d64-9f91-7d0883bfab86/11f5394d-767f-4eaf-9673-83ee8a7a928f/sd_watermarked_preview.mp4) | [Open in Envato Elements](https://elements.envato.com/video-templates/Circular-Progress-Counter-Bar-Infographic?q=Circular%20Progress%20Counter%20Bar%20Infographic) | Tags: `animation, app, bar, chart, circle, clean`

