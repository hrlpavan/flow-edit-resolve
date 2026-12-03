#!/usr/bin/env python3
"""
Flow Edit Resolve Pipeline
Builds a Flow-style preview MP4 (3-point speed ramps, optical/glow/slide/echo/melt
transitions, overlays, underwater muffle) and exports a multi-track DaVinci Resolve
FCP7 XML (xmeml version="4") with beat markers and ResolveFX guide markers.
"""
import argparse
import os
import subprocess
import urllib.parse
import xml.etree.ElementTree as ET
from xml.dom import minidom

TRANSITION_GUIDES = {
    "glow": "FLOW_FX: Deep Glow / ResolveFX Soft Glow + Polygon Mask",
    "slide_left": "FLOW_FX: Transform Slide Left + Edges Reflect (CC Repetile)",
    "slide_right": "FLOW_FX: Transform Slide Right + Edges Reflect (CC Repetile)",
    "slide_up": "FLOW_FX: Transform Slide Up + Edges Reflect (CC Repetile)",
    "slide_down": "FLOW_FX: Transform Slide Down + Edges Reflect (CC Repetile)",
    "blur_dip": "FLOW_FX: S_Hotspot Luma Dip + ResolveFX Lens Blur (15->0)",
    "echo": "FLOW_FX: ResolveFX Trails / CC Wide Time (Low Shutter Echo)",
    "melt": "FLOW_FX: Fusion Displace + Grid (CC Card Dance / S_WarpBubble)",
    "glitch_split": "FLOW_FX: 1f Invert + Digital Glitch + Camera Shake",
}


def run(cmd):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{res.stderr[-1200:]}")
    return res


def probe_video(path):
    res = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=duration,r_frame_rate:format=duration",
            "-of", "default=noprint_wrappers=1", path,
        ],
        stdout=subprocess.PIPE, text=True, check=True,
    )
    info = {}
    for line in res.stdout.strip().splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            info[k.strip()] = v.strip()
    dur = float(info.get("duration") or 3.0)
    return dur


def probe_duration(path):
    res = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ],
        stdout=subprocess.PIPE, text=True, check=True,
    )
    return float(res.stdout.strip())


def detect_beats(song_path, num_cuts, default_dur=2.0):
    """Detect beat timestamps via librosa if available, else uniform spacing."""
    try:
        import librosa
        y, sr = librosa.load(song_path, sr=None)
        _, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        beats = librosa.frames_to_time(beat_frames, sr=sr).tolist()
        if len(beats) >= num_cuts:
            return [round(b, 3) for b in beats[: num_cuts + 2]]
    except Exception:
        pass
    return [round(i * default_dur, 3) for i in range(num_cuts + 2)]


def scale_crop_filter(width, height):
    return (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1"
    )


def transition_filter(kind, dur, fps):
    """Return an FFmpeg video filter approximating each Flow transition."""
    fade_d = min(0.28, dur * 0.25)
    t_out = max(0.05, dur - fade_d)
    if kind == "glow":
        return (
            f"gblur=sigma=8:steps=2:enable='between(t,0,{fade_d:.3f})',"
            f"eq=brightness=0.22:enable='between(t,0,{fade_d * 0.6:.3f})'"
        )
    if kind == "blur_dip":
        return (
            f"gblur=sigma=14:steps=2:enable='between(t,0,{fade_d:.3f})',"
            f"fade=t=in:st=0:d={fade_d:.3f},fade=t=out:st={t_out:.3f}:d={fade_d:.3f}"
        )
    if kind == "echo":
        return "tmix=frames=4:weights='1 0.65 0.4 0.2'"
    if kind == "melt":
        return f"boxblur=luma_radius=3:enable='between(t,0,{fade_d:.3f})'"
    if kind == "glitch_split":
        one_f = 1.0 / fps
        return f"negate=enable='between(t,0,{one_f * 2:.4f})'"
    if kind.startswith("slide_"):
        return f"fade=t=in:st=0:d={fade_d * 0.5:.3f}"
    return "null"


def render_flow_clip(src, out_mp4, seg_dur, width, height, fps, trans_kind, film_look):
    """Render one Flow speed-ramped clip with transition FX."""
    src_dur = probe_video(src)
    use_dur = min(src_dur, max(seg_dur * 1.4, seg_dur))
    # 3-point flow speed curve: fast entry -> slow focal middle -> fast exit
    pts_expr = (
        f"'if(lt(T,{use_dur * 0.25:.3f}),0.65*PTS,"
        f"if(lt(T,{use_dur * 0.75:.3f}),1.25*PTS,0.55*PTS))'"
    )
    vf_parts = [
        scale_crop_filter(width, height),
        f"setpts={pts_expr}",
        f"fps={fps}",
        transition_filter(trans_kind, seg_dur, fps),
    ]
    if film_look:
        vf_parts.append("eq=contrast=1.08:saturation=0.94,noise=alls=6:allf=t")
    vf_parts.append("format=yuv420p")
    vf = ",".join(p for p in vf_parts if p != "null")

    run([
        "ffmpeg", "-y", "-t", f"{use_dur:.3f}", "-i", src,
        "-vf", vf, "-t", f"{seg_dur:.3f}", "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", out_mp4,
    ])


def add_rate(parent, fps):
    r = ET.SubElement(parent, "rate")
    ET.SubElement(r, "timebase").text = str(fps)
    ET.SubElement(r, "ntsc").text = "FALSE"


def build_resolve_xml(
    out_xml, clips, clip_durs, transitions, song_path, overlays, sfx_list,
    width, height, fps, beat_frames,
):
    """Generate DaVinci Resolve compatible FCP7 XML (xmeml version 4)."""
    total_f = sum(int(round(d * fps)) for d in clip_durs)
    xmeml = ET.Element("xmeml", version="4")
    seq = ET.SubElement(xmeml, "sequence")
    ET.SubElement(seq, "name").text = "Flow_Edit_Editable"
    ET.SubElement(seq, "duration").text = str(total_f)
    add_rate(seq, fps)

    for idx, bf in enumerate(beat_frames, start=1):
        if bf <= total_f:
            mk = ET.SubElement(seq, "marker")
            ET.SubElement(mk, "name").text = f"Beat_{idx:02d}"
            ET.SubElement(mk, "comment").text = "Flow Beat Marker"
            ET.SubElement(mk, "in").text = str(bf)
            ET.SubElement(mk, "out").text = "-1"

    media = ET.SubElement(seq, "media")
    video = ET.SubElement(media, "video")
    sc = ET.SubElement(ET.SubElement(video, "format"), "samplecharacteristics")
    ET.SubElement(sc, "width").text = str(width)
    ET.SubElement(sc, "height").text = str(height)

    v1 = ET.SubElement(video, "track")  # Source clips
    v2 = ET.SubElement(video, "track")  # Overlays (Screen blend)
    v3 = ET.SubElement(video, "track")  # FLOW_FX guide markers

    cur = 0
    for idx, (clip_path, dur, tr) in enumerate(zip(clips, clip_durs, transitions), start=1):
        tl_f = int(round(dur * fps))
        src_f = max(tl_f, int(round(probe_video(clip_path) * fps)))
        ci = ET.SubElement(v1, "clipitem", id=f"v1-clip-{idx}")
        ET.SubElement(ci, "name").text = f"Flow_{idx:02d}_{os.path.basename(clip_path)}"
        ET.SubElement(ci, "duration").text = str(src_f)
        add_rate(ci, fps)
        ET.SubElement(ci, "start").text = str(cur)
        ET.SubElement(ci, "end").text = str(cur + tl_f)
        ET.SubElement(ci, "in").text = "0"
        ET.SubElement(ci, "out").text = str(tl_f)
        fe = ET.SubElement(ci, "file", id=f"file-v1-{idx}")
        ET.SubElement(fe, "name").text = os.path.basename(clip_path)
        ET.SubElement(fe, "pathurl").text = "file://" + urllib.parse.quote(os.path.abspath(clip_path))
        ET.SubElement(fe, "duration").text = str(src_f)
        add_rate(fe, fps)

        # V3 guide marker for DaVinci ResolveFX / Fusion finishing
        gi = ET.SubElement(v3, "generatoritem", id=f"fx-guide-{idx}")
        guide_label = TRANSITION_GUIDES.get(tr, f"FLOW_FX: {tr}")
        ET.SubElement(gi, "name").text = guide_label
        ET.SubElement(gi, "start").text = str(cur)
        ET.SubElement(gi, "end").text = str(min(total_f, cur + max(6, int(round(0.35 * fps)))))
        ge = ET.SubElement(gi, "effect")
        ET.SubElement(ge, "name").text = "Text"
        ET.SubElement(ge, "effectid").text = "Text"
        p = ET.SubElement(ge, "parameter")
        ET.SubElement(p, "parameterid").text = "str"
        ET.SubElement(p, "name").text = "Text"
        ET.SubElement(p, "value").text = guide_label

        cur += tl_f

    # V2 Overlays
    if overlays:
        ov_cur = 0
        for idx, ov in enumerate(overlays, start=1):
            ov_dur = min(probe_duration(ov), max(1.0, total_f / fps - ov_cur / fps))
            ov_f = int(round(ov_dur * fps))
            if ov_f <= 0:
                break
            oci = ET.SubElement(v2, "clipitem", id=f"v2-ov-{idx}")
            ET.SubElement(oci, "name").text = f"Overlay_{idx:02d}_{os.path.basename(ov)}"
            ET.SubElement(oci, "duration").text = str(ov_f)
            add_rate(oci, fps)
            ET.SubElement(oci, "start").text = str(ov_cur)
            ET.SubElement(oci, "end").text = str(ov_cur + ov_f)
            ET.SubElement(oci, "in").text = "0"
            ET.SubElement(oci, "out").text = str(ov_f)
            ofe = ET.SubElement(oci, "file", id=f"file-ov-{idx}")
            ET.SubElement(ofe, "name").text = os.path.basename(ov)
            ET.SubElement(ofe, "pathurl").text = "file://" + urllib.parse.quote(os.path.abspath(ov))
            ET.SubElement(ofe, "duration").text = str(ov_f)
            add_rate(ofe, fps)
            ov_cur += ov_f

    # Audio tracks: A1 Music, A2 SFX
    audio = ET.SubElement(media, "audio")
    a1 = ET.SubElement(audio, "track")
    a2 = ET.SubElement(audio, "track")

    if song_path and os.path.exists(song_path):
        song_f = max(total_f, int(round(probe_duration(song_path) * fps)))
        mci = ET.SubElement(a1, "clipitem", id="a1-music-1")
        ET.SubElement(mci, "name").text = os.path.basename(song_path)
        ET.SubElement(mci, "duration").text = str(song_f)
        add_rate(mci, fps)
        ET.SubElement(mci, "start").text = "0"
        ET.SubElement(mci, "end").text = str(total_f)
        ET.SubElement(mci, "in").text = "0"
        ET.SubElement(mci, "out").text = str(total_f)
        mf = ET.SubElement(mci, "file", id="file-song")
        ET.SubElement(mf, "name").text = os.path.basename(song_path)
        ET.SubElement(mf, "pathurl").text = "file://" + urllib.parse.quote(os.path.abspath(song_path))
        ET.SubElement(mf, "duration").text = str(song_f)
        add_rate(mf, fps)

    if sfx_list:
        cut_pos = 0
        for idx, dur in enumerate(clip_durs[:-1]):
            cut_pos += int(round(dur * fps))
            sfx = sfx_list[idx % len(sfx_list)]
            sfx_f = max(1, int(round(probe_duration(sfx) * fps)))
            start_f = max(0, cut_pos - min(sfx_f // 2, int(round(0.2 * fps))))
            sci = ET.SubElement(a2, "clipitem", id=f"a2-sfx-{idx + 1}")
            ET.SubElement(sci, "name").text = f"SFX_{idx + 1:02d}_{os.path.basename(sfx)}"
            ET.SubElement(sci, "duration").text = str(sfx_f)
            add_rate(sci, fps)
            ET.SubElement(sci, "start").text = str(start_f)
            ET.SubElement(sci, "end").text = str(min(total_f, start_f + sfx_f))
            ET.SubElement(sci, "in").text = "0"
            ET.SubElement(sci, "out").text = str(min(sfx_f, total_f - start_f))
            sf = ET.SubElement(sci, "file", id=f"file-sfx-{idx + 1}")
            ET.SubElement(sf, "name").text = os.path.basename(sfx)
            ET.SubElement(sf, "pathurl").text = "file://" + urllib.parse.quote(os.path.abspath(sfx))
            ET.SubElement(sf, "duration").text = str(sfx_f)
            add_rate(sf, fps)

    xml_str = minidom.parseString(ET.tostring(xmeml)).toprettyxml(indent="  ")
    with open(out_xml, "w", encoding="utf-8") as f:
        f.write(xml_str)


def main():
    ap = argparse.ArgumentParser(description="Flow Edit Resolve Pipeline")
    ap.add_argument("--clips", required=True, help="Comma-separated paths to source video clips")
    ap.add_argument("--song", default=None, help="Path to music WAV/MP3 file")
    ap.add_argument("--overlays", default=None, help="Optional comma-separated overlay video paths")
    ap.add_argument("--sfx", default=None, help="Optional comma-separated SFX WAV/MP3 paths")
    ap.add_argument("--transitions", default="glow,slide_right,blur_dip,echo,melt", help="Comma-separated transition names")
    ap.add_argument("--beats", default=None, help="Optional comma-separated beat timestamps (sec)")
    ap.add_argument("--clip-dur", type=float, default=2.0, help="Fallback duration per clip in seconds")
    ap.add_argument("--underwater-clips", default="", help="Comma-separated 1-based clip indices for underwater muffle")
    ap.add_argument("--no-film-look", action="store_true", help="Disable KD400-style contrast/grain pass")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=800)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--out-dir", default="./flow_output")
    args = ap.parse_args()

    clips = [c.strip() for c in args.clips.split(",") if c.strip()]
    overlays = [o.strip() for o in args.overlays.split(",") if o.strip()] if args.overlays else []
    sfx_list = [s.strip() for s in args.sfx.split(",") if s.strip()] if args.sfx else []
    tr_cycle = [t.strip() for t in args.transitions.split(",") if t.strip()] or ["glow"]
    transitions = [tr_cycle[i % len(tr_cycle)] for i in range(len(clips))]

    os.makedirs(args.out_dir, exist_ok=True)
    seg_dir = os.path.join(args.out_dir, "segments")
    os.makedirs(seg_dir, exist_ok=True)

    if args.beats:
        beats = [float(b.strip()) for b in args.beats.split(",") if b.strip()]
    elif args.song and os.path.exists(args.song):
        beats = detect_beats(args.song, len(clips), args.clip_dur)
    else:
        beats = [round(i * args.clip_dur, 3) for i in range(len(clips) + 1)]

    clip_durs = []
    for i in range(len(clips)):
        if i + 1 < len(beats) and beats[i + 1] > beats[i]:
            clip_durs.append(round(max(0.5, beats[i + 1] - beats[i]), 3))
        else:
            clip_durs.append(args.clip_dur)

    seg_files = []
    for idx, (clip, dur, tr) in enumerate(zip(clips, clip_durs, transitions), start=1):
        seg_mp4 = os.path.join(seg_dir, f"seg_{idx:02d}.mp4")
        render_flow_clip(
            clip, seg_mp4, dur, args.width, args.height, args.fps, tr,
            film_look=not args.no_film_look,
        )
        seg_files.append(seg_mp4)

    concat_txt = os.path.join(seg_dir, "concat.txt")
    with open(concat_txt, "w") as f:
        for sf in seg_files:
            f.write(f"file '{os.path.abspath(sf)}'\n")

    raw_video = os.path.join(seg_dir, "video_only.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", raw_video])

    out_mp4 = os.path.join(args.out_dir, "flow_preview.mp4")
    total_dur = sum(clip_durs)

    if args.song and os.path.exists(args.song):
        uw_indices = {int(x.strip()) for x in args.underwater_clips.split(",") if x.strip()}
        af = "anull"
        if uw_indices:
            ranges = []
            t_cur = 0.0
            for idx, d in enumerate(clip_durs, start=1):
                if idx in uw_indices:
                    ranges.append(f"between(t,{t_cur:.3f},{t_cur + d:.3f})")
                t_cur += d
            if ranges:
                cond = "+".join(ranges)
                af = f"lowpass=f=420:enable='{cond}',aecho=0.8:0.7:45:0.4"
        run([
            "ffmpeg", "-y", "-i", raw_video, "-i", args.song,
            "-af", af, "-t", f"{total_dur:.3f}",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-map", "0:v:0", "-map", "1:a:0", out_mp4,
        ])
    else:
        os.replace(raw_video, out_mp4)

    beat_frames = [int(round(b * args.fps)) for b in beats]
    out_xml = os.path.join(args.out_dir, "resolve_flow_editable.xml")
    build_resolve_xml(
        out_xml, clips, clip_durs, transitions, args.song, overlays, sfx_list,
        args.width, args.height, args.fps, beat_frames,
    )
    print(f"Done! Preview MP4: {out_mp4} | Resolve XML: {out_xml}")


if __name__ == "__main__":
    main()
