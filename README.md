# Flow Edit Resolve

Create **Flow-style edits** (cinematic speed-ramped, seamless-transition, SFX-driven edits inspired by [Nothigra](https://youtu.be/dhKExHkvOTc) and [jayd3nfx](https://youtu.be/yr1E5WffuUA)) and export them as both a **rendered preview MP4** and a **multi-track editable DaVinci Resolve FCP7 XML (`xmeml version="4"`)** with beat markers, overlay tracks, SFX placement, and Resolve/Fusion FX guide markers.

## Features

- **Beat-Synced Timeline & Markers**: Uses `librosa` to detect beats from your music track and writes `<marker>` entries directly into the FCP7 XML sequence so every cut and transition aligns to the beat in DaVinci Resolve.
- **Flow Speed-Ramp Curve**: Implements the signature 3-point Flow curve (`fast entry -> slow/held focal middle -> sharp fast exit`) with smooth optical/blend interpolation.
- **Flow Transitions & Effects**:
  - Masked Glow / Light-Bloom (`Deep Glow` → ResolveFX Glow / Soft Glow)
  - Directional Slide with Mirrored Edges (`CC Repetile` → Transform Edge Reflect)
  - Luma / Hotspot Dip & Camera Lens Blur (`S_Hotspot` + `Camera Lens Blur`)
  - Echo / Low-Shutter Trail (`CC Wide Time` / `Echo` → ResolveFX Trails)
  - Distortion / Ripple / Melt (`CC Card Dance` / `S_WarpBubble` → Fusion Displace)
  - Underwater Audio Muffle (Low-pass + Reverb)
- **DaVinci Resolve FCP7 XML (`resolve_flow_editable.xml`)**:
  - `V1`: Source clips linked via `file://` URLs with frame-accurate `in`/`out`
  - `V2`: Overlays / Light-leaks / Bokeh track
  - `V3`: Flow FX guide markers (`Text` generators naming the exact Resolve/Fusion effect)
  - `A1`: Music track (48kHz WAV, unlocked)
  - `A2`: SFX / Foley track (whooshes, risers, impacts aligned to cuts)

## Quick Start

```bash
python3 scripts/flow_pipeline.py \
  --clips /path/to/clip1.mp4,/path/to/clip2.mp4,/path/to/clip3.mp4 \
  --song /path/to/song.wav \
  --fps 24 \
  --width 1920 --height 800 \
  --transitions glow,slide_right,blur_dip,echo,melt \
  --out-dir ./flow_output
```

Then in **DaVinci Resolve**:
`File -> Import -> Timeline... -> Select flow_output/resolve_flow_editable.xml`

## Resources

See [references/resources.md](references/resources.md) for all curated footage, overlay, and SFX packs referenced in the tutorials, and [references/resolve-flow-mapping.md](references/resolve-flow-mapping.md) for the complete After Effects → DaVinci Resolve / Fusion effect mapping.
