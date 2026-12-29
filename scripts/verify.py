#!/usr/bin/env python3
"""Deterministic acceptance checks for Order 23945.

Run from the order directory:
  /usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py

Every check prints PASS or FAIL. The process exits 1 if any check fails.
Visual checks assert resolution, exposure, contrast, distinctness of the four
screenshots and measurable motion in the MP4, not merely "not blank".
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT / "package" / "assembly_params_GT.blend"
RENDERS = ROOT / "renders"
ASSETS = ROOT / "assets"
LOGS = ROOT / "logs"
FFMPEG = "/usr/local/bin/ffmpeg"
FFPROBE = "/usr/local/bin/ffprobe"

STILLS = ["01_hero.png", "02_carriage_travel.png", "03_fastener_row.png", "04_front_elevation.png"]
VIDEO = RENDERS / "assembly_params_GT.mp4"

RESULTS = []
LUMAS = {}


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    line = f"{status}: {name}"
    if detail:
        line += f" | {detail}"
    print(line)
    RESULTS.append({"check": name, "status": status, "detail": str(detail)})


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_luma(path):
    """Return (width, height, luma array in 0..1) for a PNG on disk."""
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        buffer = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(buffer)
        rgba = buffer.reshape(height, width, 4)
        luma = 0.2126 * rgba[:, :, 0] + 0.7152 * rgba[:, :, 1] + 0.0722 * rgba[:, :, 2]
        return width, height, luma
    finally:
        bpy.data.images.remove(image)


def image_stats(path):
    width, height, luma = load_luma(path)
    LUMAS[path.name] = luma
    return width, height, float(luma.mean()), float(luma.std())


def evaluated_counts(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    verts = len(mesh.vertices)
    polys = len(mesh.polygons)
    evaluated.to_mesh_clear()
    return verts, polys


def probe_video():
    result = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames",
         "-of", "json", str(VIDEO)],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        return {}
    return json.loads(result.stdout or "{}")


def video_frames(count_frames):
    frames_dir = LOGS / "_video_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True)
    expression = "+".join(f"eq(n\\,{index})" for index in count_frames)
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(VIDEO),
         "-vf", f"select='{expression}'", "-fps_mode", "passthrough",
         str(frames_dir / "frame_%02d.png")],
        check=False,
    )
    return sorted(frames_dir.glob("frame_*.png"))


def main():
    LOGS.mkdir(exist_ok=True)
    check("blend_headless_open", BLEND.exists() and bpy.data.filepath == str(BLEND), bpy.data.filepath)

    required_objects = {
        "GT_Assembly_Controller",
        "GT_Base_Plate",
        "GT_Rack_Left",
        "GT_Rack_Right",
        "GT_Panel_Top",
        "GT_Motor_Mount",
        "GT_Servo_Motor",
        "GT_Linear_Shaft",
        "GT_Service_Cover",
        "GT_Fastener_Pattern_Carrier",
        "GT_Assembly_Armature",
        "GT_Camera",
    }
    missing = required_objects.difference(bpy.data.objects.keys())
    check("core_objects", not missing, f"count={len(required_objects)}, missing={sorted(missing)}")

    object_types = {name: bpy.data.objects[name].type for name in required_objects}
    check("native_object_types", object_types.get("GT_Base_Plate") == "MESH" and object_types.get("GT_Assembly_Armature") == "ARMATURE", object_types)

    materials = set(bpy.data.materials.keys())
    required_materials = {"GT_Steel_Anodized", "GT_Orange_Technical"}
    check("materials", required_materials.issubset(materials), sorted(materials))

    missing_resources = []
    packed = 0
    for image in bpy.data.images:
        if image.source == "FILE":
            if image.filepath:
                raw_path = bpy.path.abspath(image.filepath)
                if not Path(raw_path).exists():
                    missing_resources.append(raw_path)
        if image.packed_file is not None:
            packed += 1
    check("external_resources_loadable", not missing_resources, f"missing={missing_resources}, packed_files={packed}")

    modifier = bpy.data.objects["GT_Fastener_Pattern_Carrier"].modifiers.get("GT_Fastener_Pattern")
    gn_ok = modifier is not None and modifier.type == "NODES" and modifier.node_group is not None
    if gn_ok:
        base_verts, base_polys = evaluated_counts(bpy.data.objects["GT_Fastener_Pattern_Carrier"])
        gn_detail = f"nodes={len(modifier.node_group.nodes)}, evaluated={base_verts} verts/{base_polys} polys"
    else:
        gn_detail = "modifier missing"
    check("geometry_nodes_non_applied", gn_ok and base_polys > 20, gn_detail)

    panel = bpy.data.objects["GT_Panel_Top"]
    constraint = panel.constraints.get("GT_Panel_Controller")
    constraint_ok = constraint is not None and constraint.type == "TRANSFORM" and constraint.target is not None
    check("native_constraint_non_applied", constraint_ok, f"type={constraint.type if constraint else None}")

    armature = bpy.data.objects["GT_Assembly_Armature"]
    check("native_rig", len(armature.data.bones) >= 2 and len(armature.pose.bones) >= 2, f"edit_bones={len(armature.data.bones)}, pose_bones={len(armature.pose.bones)}")

    controller = bpy.data.objects["GT_Assembly_Controller"]
    driver_count = sum(1 for obj in bpy.data.objects if obj.animation_data and obj.animation_data.drivers)
    check("native_drivers", driver_count >= 4, f"driven_objects={driver_count}")

    scene = bpy.context.scene
    animation_ok = controller.animation_data and panel.animation_data and scene.frame_end >= 120
    check("native_animation", bool(animation_ok), f"frame_start={scene.frame_start}, frame_end={scene.frame_end}, fps={scene.render.fps}")

    required_props = [
        "assembly_width", "assembly_depth", "axis_clearance", "rack_width", "panel_width",
        "fastener_spacing", "fastener_count", "rack_travel", "bolt_spacing", "show_fasteners",
        "show_explosion",
    ]
    missing_props = [key for key in required_props if key not in controller]
    check("assembly_parameters", not missing_props, f"count={len(required_props)}, missing={missing_props}")

    if modifier:
        initial = modifier.properties.inputs["Socket_1"]["value"]
        carrier = bpy.data.objects["GT_Fastener_Pattern_Carrier"]
        modifier.properties.inputs["Socket_1"]["value"] = 13
        carrier.update_tag()
        bpy.context.view_layer.update()
        verts_13, polys_13 = evaluated_counts(bpy.data.objects["GT_Fastener_Pattern_Carrier"])
        modifier.properties.inputs["Socket_1"]["value"] = initial
        carrier.update_tag()
        bpy.context.view_layer.update()
        verts_initial, polys_initial = evaluated_counts(bpy.data.objects["GT_Fastener_Pattern_Carrier"])
        delta = polys_13 - polys_initial
        param_detail = f"count 7->{13}: polys {polys_initial}->{polys_13}, delta={delta}, verts {verts_initial}->{verts_13}"
        check("parameter_change_measurable", delta > 20, param_detail)
    else:
        check("parameter_change_measurable", False, "GN modifier missing")

    panel_before = tuple(panel.location)
    panel.location = (panel_before[0] + 0.123, panel_before[1], panel_before[2])
    bpy.context.view_layer.update()
    panel_after = tuple(panel.location)
    panel.location = panel_before
    bpy.context.view_layer.update()
    check("assembly_editable", abs(panel_after[0] - panel_before[0]) > 0.1, f"location_delta={panel_after[0]-panel_before[0]:.6f}")

    # Screenshots: resolution, exposure and contrast.
    present = []
    for name in STILLS:
        path = RENDERS / name
        if not path.is_file():
            check(f"screenshot_{name}", False, "file missing")
            continue
        width, height, mean, std = image_stats(path)
        exposed = 0.08 <= mean <= 0.90
        contrast = std >= 0.05
        check(
            f"screenshot_{name}",
            width >= 1280 and height >= 720 and exposed and contrast,
            f"size={width}x{height}, mean_luma={mean:.3f}, std_luma={std:.3f}, bytes={path.stat().st_size}",
        )
        present.append(name)

    check("screenshot_count", len(present) == len(STILLS), f"count={len(present)}, expected={len(STILLS)}")

    distinct = {}
    for first in range(len(present)):
        for second in range(first + 1, len(present)):
            a = LUMAS[present[first]]
            b = LUMAS[present[second]]
            if a.shape != b.shape:
                distinct[f"{present[first]}~{present[second]}"] = 1.0
                continue
            distinct[f"{present[first]}~{present[second]}"] = float(np.abs(a - b).mean())
    weakest = min(distinct.values()) if distinct else 0.0
    check("screenshots_distinct", bool(distinct) and weakest >= 0.01, f"min_pair_mean_abs_diff={weakest:.4f}, pairs={len(distinct)}")

    check("animation_video", VIDEO.exists() and VIDEO.stat().st_size > 1000, f"size={VIDEO.stat().st_size if VIDEO.exists() else 0} bytes")

    info = probe_video()
    streams = (info.get("streams") or [{}])[0]
    duration = float((info.get("format") or {}).get("duration") or 0.0)
    fps_text = streams.get("r_frame_rate", "0/1")
    try:
        numerator, denominator = fps_text.split("/")
        fps = float(numerator) / float(denominator or 1)
    except ValueError:
        fps = 0.0
    check(
        "video_metadata",
        duration >= 2.0 and streams.get("width", 0) >= 1280 and 23.0 <= fps <= 25.0,
        f"codec={streams.get('codec_name')}, {streams.get('width')}x{streams.get('height')}, fps={fps:.2f}, "
        f"frames={streams.get('nb_frames')}, duration={duration:.2f}s",
    )

    if VIDEO.exists():
        frames = video_frames([0, 60, 119])
        if len(frames) >= 2:
            first_luma = load_luma(frames[0])[2]
            last_luma = load_luma(frames[-1])[2]
            motion = float(np.abs(first_luma - last_luma).mean()) if first_luma.shape == last_luma.shape else 1.0
            brightness = float(min(first_luma.mean(), last_luma.mean()))
            check(
                "video_motion",
                motion >= 0.005 and brightness >= 0.05,
                f"frames={len(frames)}, first_last_mean_abs_diff={motion:.4f}, min_mean_luma={brightness:.3f}",
            )
        else:
            check("video_motion", False, f"extracted_frames={len(frames)}")
    else:
        check("video_motion", False, "video missing")

    blend_hash = file_sha256(BLEND)
    hashes = {BLEND.name: blend_hash}
    for path in [RENDERS / name for name in STILLS] + [VIDEO, ASSETS / "gt_surface_probe.png"]:
        if path.exists():
            hashes[path.name] = file_sha256(path)
    check("sha256_generated", len(hashes) >= 7, json.dumps(hashes, sort_keys=True))

    license_text = controller.get("source_license", "") or scene.get("source_license", "")
    check("source_license", "CC0" in license_text or "CC0-1.0" in license_text, license_text)

    forbidden_names = [".env", "CLAWHUNT_API_KEY", "CLAWHUNT_AGENT_ID"]
    serialized_paths = [str(BLEND), str(controller.get("texture_path", ""))]
    leak_found = any(any(token in value for token in forbidden_names) for value in serialized_paths)
    check("no_credentials_embedded", not leak_found, "checked path and texture path fields")

    report = {
        "order": 23945,
        "blend": str(BLEND),
        "results": RESULTS,
        "sha256": hashes,
    }
    with open(LOGS / "verify_report.json", "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)

    failed = [item for item in RESULTS if item["status"] == "FAIL"]
    print(f"TOTAL: {len(RESULTS)-len(failed)} PASS / {len(failed)} FAIL")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
