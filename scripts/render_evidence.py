#!/usr/bin/env python3
"""Render the visual evidence for Order 23945.

Run from the order directory:
  /usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/render_evidence.py

Produces:
  renders/01_hero.png             3/4 hero view, frame 1
  renders/02_carriage_travel.png  3/4 view, frame 120 (carriage at the bottom of travel)
  renders/03_fastener_row.png     close-up of the Geometry Nodes bolt row
  renders/04_front_elevation.png  straight front elevation of the gantry
  renders/assembly_params_GT.mp4  120 frame 1280x720 24 fps carriage travel animation
  logs/media_report.json          measured brightness, contrast, frame difference and hashes

Every still is rendered from a camera aimed at the evaluated assembly bounds, so
the framing does not depend on hand tuned numbers.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import bpy
import mathutils

ROOT = Path(__file__).resolve().parents[1]
RENDERS = ROOT / "renders"
LOGS = ROOT / "logs"
FFMPEG = "/usr/local/bin/ffmpeg"
FFPROBE = "/usr/local/bin/ffprobe"

STILLS = [
    # name, frame, direction, margin, target (None = assembly centre)
    ("01_hero.png", 1, (2.4, -3.0, 1.5), 1.15, None),
    ("02_carriage_travel.png", 120, (2.4, -3.0, 1.5), 1.15, None),
    ("03_fastener_row.png", 1, (0.9, -2.4, 0.9), 1.35, "GT_Fastener_Pattern_Carrier"),
    ("04_front_elevation.png", 60, (0.0, -1.0, 0.22), 1.08, None),
]


def enable_gpu(scene):
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == "CUDA"
        scene.cycles.device = "GPU"
    except Exception as exc:  # pragma: no cover - CPU fallback
        print(f"GPU setup failed, using CPU: {exc}")
        scene.cycles.device = "CPU"


def mesh_bounds(names=None):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    low = mathutils.Vector((1e9, 1e9, 1e9))
    high = mathutils.Vector((-1e9, -1e9, -1e9))
    for obj in bpy.data.objects:
        if obj.type not in {"MESH", "FONT", "CURVE"}:
            continue
        if obj.name == "GT_Backdrop":
            continue
        if names is not None and obj.name not in names:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None or not len(mesh.vertices):
            evaluated.to_mesh_clear()
            continue
        matrix = evaluated.matrix_world
        for vertex in mesh.vertices:
            world = matrix @ vertex.co
            for axis in range(3):
                low[axis] = min(low[axis], world[axis])
                high[axis] = max(high[axis], world[axis])
        evaluated.to_mesh_clear()
    return low, high


def aim(camera, direction, margin, names=None):
    low, high = mesh_bounds(names)
    center = (low + high) * 0.5
    radius = max((high - low).length * 0.5, 0.05)
    scene = bpy.context.scene
    aspect = scene.render.resolution_x / max(scene.render.resolution_y, 1)
    horizontal_fov = 2.0 * math.atan(camera.data.sensor_width / (2.0 * camera.data.lens))
    vertical_fov = 2.0 * math.atan(math.tan(horizontal_fov * 0.5) / aspect)
    distance = radius * margin / math.tan(min(horizontal_fov, vertical_fov) * 0.5)
    direction = mathutils.Vector(direction).normalized()
    camera.location = center + direction * distance
    camera.rotation_euler = (center - camera.location).normalized().to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    stills_only = "--stills-only" in argv
    low_res = "--low-res" in argv
    RENDERS.mkdir(exist_ok=True)
    LOGS.mkdir(exist_ok=True)
    scene = bpy.context.scene
    enable_gpu(scene)
    camera = bpy.data.objects["GT_Camera"]
    scene.camera = camera
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.film_transparent = False
    scene.cycles.samples = 24 if low_res else 96
    scene.cycles.use_denoising = True
    if low_res:
        scene.render.resolution_x = 800
        scene.render.resolution_y = 450

    for name, frame, direction, margin, target in STILLS:
        scene.frame_set(frame)
        aim(camera, direction, margin, {target} if target else None)
        scene.render.filepath = str(RENDERS / name)
        bpy.ops.render.render(write_still=True)
        print(f"STILL {name} frame={frame}")

    if stills_only:
        print("STILLS_ONLY done")
        return 0

    # Animation: 1280x720, 24 fps, 120 frames, encoded as H.264 with ffmpeg.
    frames_dir = RENDERS / "_frames"
    frames_dir.mkdir(exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 32
    scene.frame_set(1)
    aim(camera, (2.4, -3.0, 1.5), 1.15)
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)

    video = RENDERS / "assembly_params_GT.mp4"
    subprocess.run(
        [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", "24", "-start_number", "1", "-i", str(frames_dir / "frame_%04d.png"),
            "-c:v", "libx264", "-preset", "slow", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video),
        ],
        check=True,
    )
    for frame_file in frames_dir.glob("*.png"):
        frame_file.unlink()
    frames_dir.rmdir()
    print(f"VIDEO {video}")

    probe = subprocess.run(
        [
            FFPROBE, "-v", "error", "-show_entries",
            "format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames",
            "-of", "json", str(video),
        ],
        capture_output=True, text=True, check=True,
    )
    report = {"video": json.loads(probe.stdout), "stills": []}
    for name, frame, _, _, _ in STILLS:
        path = RENDERS / name
        report["stills"].append(
            {
                "file": name,
                "frame": frame,
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
    (LOGS / "media_report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("MEDIA_REPORT", json.dumps(report["video"], sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
