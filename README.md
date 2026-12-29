# Order 23945 - Parametric Assembly GT

## Deliverable

A self-contained Blender 5.3.1 parametric gantry assembly, authored as editable native structures rather than a merged mesh: source objects, materials, armature, constraint, drivers and a Geometry Nodes modifier all remain live and adjustable.

## Files

- `package/assembly_params_GT.blend`: main editable Blender scene.
- `scripts/build_scene.py`: deterministic build script for the complete scene.
- `scripts/render_evidence.py`: renders the four stills and the MP4, then writes `logs/media_report.json`.
- `scripts/verify.py`: acceptance checker, prints PASS/FAIL and exits nonzero on failure.
- `assets/gt_surface_probe.png`: generated brushed-metal texture, also packed in the blend.
- `renders/01_hero.png`: 1920x1080 three-quarter view of the gantry at frame 1.
- `renders/02_carriage_travel.png`: same camera at frame 120, carriage lowered to the bottom of its stroke.
- `renders/03_fastener_row.png`: close-up of the seven Geometry Nodes fasteners.
- `renders/04_front_elevation.png`: straight-on elevation at frame 60.
- `renders/assembly_params_GT.mp4`: 120 frame, 1280x720, 24 fps H.264 animation (5.0 s).
- `logs/verify_report.json`: machine-readable verification report and SHA-256 values.
- `logs/media_report.json`: measured still/video metadata written by the render script.
- `REPORT.md`: concise evidence report.
- `DELIVERY_TEXT.md`: draft platform delivery text.
- `SHA256SUMS.txt`: hashes for the main construction and media artifacts.

## System contents

- 19 scene objects (12 meshes) in four collections: structure, rig/motion, annotation, presentation.
- `GT_Assembly_Controller` with 12 custom parameters: assembly width/depth, axis clearance, rack width, panel width, fastener spacing/count, rack travel, bolt spacing, fastener and explosion visibility.
- Unapplied Geometry Nodes modifier `GT_Fastener_Pattern` (10 nodes) on `GT_Fastener_Pattern_Carrier`, producing a parametric row of hex bolt heads.
- Native Transform constraint `GT_Panel_Controller` on `GT_Panel_Top`, driving carriage height from `rack_travel`.
- 2-bone armature (`GT_Assembly_Armature`) with pose bones.
- 4 driven objects (12 driver curves) bound to controller properties.
- 120-frame keyframe animation at 24 fps: carriage travel, shaft and servo follow.
- Two procedural materials (`GT_Steel_Anodized`, `GT_Orange_Technical`), one generated and packed texture.

## Run

From this directory:

```bash
/usr/local/bin/blender -b --python scripts/build_scene.py
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/render_evidence.py
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py
```

The build command overwrites the package and assets; the render command overwrites `renders/`. Verification does not write the blend and restores any parameter changes it makes.

## Source and license

All geometry, Python code, textures and animation in this GT were generated specifically for Order 23945 by the ClawHunt delivery team on 2026-12-29. No third-party models, production data, personal data, credentials or customer content are included.

Released as CC0-1.0. This permits AI internal evaluation, analysis, modification, adaptation and use as source material for derivative task construction. No attribution is required.

## Suggested executable task

Open `assembly_params_GT.blend`, select `GT_Fastener_Pattern_Carrier`, and change `GT_Fastener_Pattern > Fastener Count` from 7 to 13, then reduce `Fastener Spacing` so the row still fits inside the 1.46 m top panel. Render frame 1 to `render_task.png`.

Acceptance: the file opens with no missing resources; the evaluated carrier mesh changes from 56 to 104 polygons; the rendered row shows 13 evenly spaced fasteners with no overlap; the rest of the scene is unchanged.
