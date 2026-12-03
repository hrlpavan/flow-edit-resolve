# After Effects → DaVinci Resolve Flow Mapping

Complete 1-to-1 mapping from the After Effects / Sapphire / BCC effects taught in both tutorials to native **DaVinci Resolve** (Edit Page, Fusion Page, ResolveFX, and Fairlight).

| Tutorial Technique (AE / Plugin) | DaVinci Resolve Native Equivalent | Key Parameters & Workflow |
|---|---|---|
| **Twixtor Pro / Time Remap** (`130–150% → 20%` or `fast → slow → fast`) | **Retime Controls (`Cmd+R`) + Retime Curve** | Set **Retime Process: Optical Flow**, **Motion Estimation: Speed Warp** (Studio) or **Enhanced Better**. Add speed points at entry, focal hold, and exit; ease handles in Retime Curve. |
| **Deep Glow (Masked Light Bloom)** | **Color / Fusion: Polygon Mask + ResolveFX Glow / Soft Glow** | Duplicate clip on `V2` or mask in Color/Fusion; feather mask (`~150–170px` equivalent), animate Glow **Shine Threshold** & **Spread / Gain** (`0 → 1+`). |
| **CC Repetile / Motion Tile** (Edge Expand / Mirror) | **Edit Inspector Transform / Fusion Transform** | Set **Edges: Mirror** (in Fusion `Transform` node) or **ResolveFX Transform** edge behavior to **Reflect** so slides/shakes never show black borders. |
| **Null-Parented Directional Slide** | **Adjustment Clip + Transform (Position X/Y)** | Span an Adjustment Clip across the cut; keyframe X/Y position with **Ease Out → Sharp In** spline in Fusion or Edit Keyframe Editor. |
| **S_Hotspot (Luma Dip-to-Black)** | **ResolveFX Glow / Luma Keyer + Dip to Color** | Animate Luma Keyer threshold or Exposure/Gain down to black and back up (`threshold high → 0`) to isolate highlights before cutting. |
| **Camera Lens Blur / Fast Bokeh** | **ResolveFX Lens Blur** | Place on Adjustment Clip over cut; animate **Blur Size** (`15 → 0`) for optical defocus entry/exit. |
| **Optical Flare (Point Light Sweep)** | **ResolveFX Lens Flare** (or `Screen` overlay) | Set Blend Mode to **Screen**; hide secondary rings if aiming for a subtle glow; animate **Brightness** (`0 → 50 → 170 → 0`) + **Gaussian Blur** (`~21`). |
| **CC Card Dance (Quicksand Pixel Melt)** | **Fusion: `Displace` + `Grid` / `Duplicate3D`** | Use Clip 1 luminance as displacement map driving `Displace` Refraction Strength (`0 → 2 → 0`) + subtle Z-zoom compensation in `Transform`. |
| **S_WarpBubble / Bulge / Displacement** | **ResolveFX Dent / Waviness / Fusion `Displace`** | Subtle organic liquid distortion across cuts (`Amplitude 3.4 → 0` or `Bulge 0 → 68 → 0`). |
| **Minimax (Horizontal Motion Streak)** | **ResolveFX Directional Blur / Fusion `Blur` (X-only)** | Animate horizontal blur/erode from high → `0` on entry frames to accentuate horizontal whip speed. |
| **CC Wide Time / Echo / S_TimeSlice** | **ResolveFX Trails / Fusion `Trails` or `Optical Flow`** | Set `2–5` trailing frames with decay (`Echo Time` / `Trails` feedback) for low-shutter dreamy motion. |
| **3-Frame Grid Split + Invert Flash + Glitchify** | **V1/V2/V3 Cropped Stacks + `Invert Color` (1 frame) + `Digital Glitch`** | Stack 3 cropped clips, add 1-frame `Invert` on spawn, `Digital Glitch` (`48 → 0`, disable color glitch if desired), thin solid divider bars with `Drop Shadow`. |
| **Optics Compensation (Curved Edge)** | **ResolveFX Lens Distortion** | Slight negative/positive distortion (`-10` to `+15`) on Adjustment Clip for anamorphic curve. |
| **BCC Pencil Sketch Flash** | **ResolveFX Pencil Sketch / Edge Detect** | Place on Adjustment Clip for 2–6 frames; keyframe **Blend / Opacity** (`100% → 0%`). |
| **S_DissolveShake / Micro-Zoom** | **ResolveFX Camera Shake** | Subtle `0 → 10 → 0` amplitude across cut; 1-frame `Zoom 1.0 → 1.07–1.10` on beat. |
| **FilmConvert Nitrate (KD400)** | **ResolveFX Film Look Creator / Film Grain + Halation** | Top Adjustment Clip above all video tracks at `85%` opacity; KD400-style contrast curve + `~45%` fine grain. |
| **Overlays (Bokeh, Light Leaks, HUD Lines)** | **`V2` Track with Composite Mode: Screen** | Rotate HUD lines `-88°` for vertical accents; use **Color / Tint** (Tritone equivalent) to match scene palette; animate Opacity. |
| **Underwater Audio Muffle** | **Fairlight EQ (Low-Pass) + Reverb** | Cut music segment under water scene; apply Low-Pass filter (`~350–500 Hz`) + Wet Reverb (`100%` wet / `-6 dB` dry) + Bass boost. |
