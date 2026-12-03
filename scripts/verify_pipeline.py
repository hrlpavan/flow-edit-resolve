#!/usr/bin/env python3
"""Smoke test for flow_pipeline.py: generates synthetic clips/audio and validates MP4 + Resolve XML."""
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    pipeline = os.path.join(script_dir, "flow_pipeline.py")

    with tempfile.TemporaryDirectory() as tmp:
        c1 = os.path.join(tmp, "c1.mp4")
        c2 = os.path.join(tmp, "c2.mp4")
        song = os.path.join(tmp, "song.wav")
        sfx = os.path.join(tmp, "whoosh.wav")
        out_dir = os.path.join(tmp, "out")

        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24", "-t", "2.0", c1], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "smptebars=size=640x360:rate=24", "-t", "2.0", c2], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000", "-t", "5.0", song], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=660:sample_rate=48000", "-t", "0.5", sfx], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        subprocess.run([
            "python3", pipeline,
            "--clips", f"{c1},{c2}",
            "--song", song,
            "--sfx", sfx,
            "--beats", "0,1.5,3.0",
            "--transitions", "glow,blur_dip",
            "--underwater-clips", "2",
            "--width", "640", "--height", "360", "--fps", "24",
            "--out-dir", out_dir,
        ], check=True)

        mp4 = os.path.join(out_dir, "flow_preview.mp4")
        xml_path = os.path.join(out_dir, "resolve_flow_editable.xml")
        assert os.path.getsize(mp4) > 1000, "flow_preview.mp4 is empty"

        tree = ET.parse(xml_path)
        root = tree.getroot()
        assert root.tag == "xmeml" and root.attrib.get("version") == "4"
        markers = root.findall(".//sequence/marker")
        assert len(markers) >= 2, f"Expected >=2 beat markers, got {len(markers)}"
        v1_clips = root.findall(".//video/track[1]/clipitem")
        assert len(v1_clips) == 2, f"Expected 2 V1 clips, got {len(v1_clips)}"
        v3_guides = root.findall(".//video/track[3]/generatoritem")
        assert len(v3_guides) == 2, f"Expected 2 V3 FX guides, got {len(v3_guides)}"
        a1_clips = root.findall(".//audio/track[1]/clipitem")
        assert len(a1_clips) == 1, "Expected 1 A1 music clip"
        a2_sfx = root.findall(".//audio/track[2]/clipitem")
        assert len(a2_sfx) == 1, "Expected 1 A2 SFX clip"
        print("PASS: flow_preview.mp4 and resolve_flow_editable.xml verified!")


if __name__ == "__main__":
    main()
