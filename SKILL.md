---
name: flow-edit-resolve
description: Create cinematic Flow-style edits (fast-slow-fast speed ramps, seamless optical/glow/slide/echo/melt transitions, overlays, and layered SFX) and export an editable multi-track DaVinci Resolve FCP7 XML timeline with beat markers. Use when the user asks for a flow edit, cinematic transition edit, DaVinci Resolve XML flow timeline, or references Nothigra/jayd3nfx flow editing.
---

# Flow Edit Resolve

End-to-end workflow to build a **Flow-style edit** (inspired by [Nothigra's Full Flow Tutorial](https://youtu.be/dhKExHkvOTc) and [jayd3nfx's Flow Style EP. 1](https://youtu.be/yr1E5WffuUA)), render a preview MP4, and export a **multi-track DaVinci Resolve FCP7 `.xml` timeline** (`xmeml version="4"`) for finishing in DaVinci Resolve.

## Prerequisites
- `ffmpeg` & `ffprobe`
- `yt-dlp` (optional, for downloading music tracks)
- Python 3.11+ with `librosa`, `soundfile`, `numpy` (optional for beat detection; falls back cleanly to uniform/custom beat intervals)
- DaVinci Resolve (Free or Studio; Studio recommended for Optical Flow Speed Warp & ResolveFX Lens Blur/Glow)

## Workflow

1. **Gather Clips, Music, & Specs**
   - Use **cinematic non-square framing**: default `1920x800` (2.40:1 cinema) or `1920x1080` (16:9) or `1080x1920` (9:16 Reels/Shorts).
   - Frame rate: **`24 fps`** (cinematic film standard / low-shutter flow) or **`60 fps`** (ultra-smooth Twixtor/Optical Flow).
   - If the user has a single long raw clip, scout high-motion / high-contrast shots using an `ffmpeg` contact sheet (`tile=5x6`) and inspect with `read_file`.
   - Fetch or locate the music track (48kHz stereo WAV) and optional overlays/SFX (see [references/resources.md](references/resources.md)).

2. **Detect Beats & Plan Flow Transitions**
   - Extract beat timestamps with `librosa.beat.beat_track` (or use `--beats` / `--clip-dur`).
   - Assign each cut a **Flow transition archetype** from the tutorials:
     - `glow` — Masked Deep Glow / Light-Bloom into next shot
     - `slide_left` / `slide_right` / `slide_up` / `slide_down` — Directional slide with mirrored edges (`CC Repetile` / Resolve Edge Reflect)
     - `blur_dip` — `S_Hotspot` luma dip-to-black + `Camera Lens Blur` (`15 -> 0`)
     - `echo` — `CC Wide Time` / `Echo` low-shutter motion trail
     - `melt` — `CC Card Dance` / `S_WarpBubble` / `Displace` organic warp
     - `glitch_split` — 1-frame `Invert` flash + subtle glitch + `S_DissolveShake`

3. **Run the Flow Pipeline (`scripts/flow_pipeline.py`)**
   ```bash
   python3 scripts/flow_pipeline.py \
     --clips /path/to/clip1.mp4,/path/to/clip2.mp4,/path/to/clip3.mp4 \
     --song /path/to/song.wav \
     --fps 24 \
     --width 1920 --height 800 \
     --transitions glow,slide_right,blur_dip \
     --out-dir ./flow_output
   ```
   - Generates:
     - `flow_output/flow_preview.mp4` — Preview render with 3-point flow speed ramps (`fast -> slow hold -> fast exit`), transitions, film look, optional overlays (`Screen` blend), and SFX/underwater muffle.
     - `flow_output/resolve_flow_editable.xml` — DaVinci Resolve FCP7 XML (`xmeml version="4"`).

4. **Import into DaVinci Resolve & Finish**
   - In DaVinci Resolve: **File → Import → Timeline...** → select `resolve_flow_editable.xml`.
   - Uncheck *"Automatically import source clips into media pool"* only if clips are already in the Media Pool; otherwise leave checked so Resolve links `file://` URLs automatically.
   - Timeline structure imported:
     - `V1`: Source clips with frame-accurate `in`/`out` and beat-aligned cuts + **Sequence Beat Markers** (`<marker>`).
     - `V2`: Overlay clips (bokeh, light leaks, flares) ready for **Composite Mode: Screen**.
     - `V3`: `FLOW_FX:` guide markers showing exact Resolve/Fusion effects per cut.
     - `A1`: Music track (48kHz WAV, unlocked).
     - `A2`: Layered SFX track (whooshes, risers, impacts).
   - Apply native DaVinci Resolve Retime Curves (Optical Flow + Speed Warp) and ResolveFX / Fusion effects using [references/resolve-flow-mapping.md](references/resolve-flow-mapping.md).
