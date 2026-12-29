# Order 23945 - Parametric Assembly GT

## Deliverable

This is a self-contained Blender 5.3.1 assembly-parameter reference system for generating and validating a Blender task. It is not a merged final mesh: the source objects, materials, armature, constraint, drivers and Geometry Nodes modifier remain editable.

## Files

- `package/assembly_params_GT.blend`: main editable Blender scene.
- `scripts/build_scene.py`: deterministic build script for the complete scene and media.
- `scripts/verify.py`: acceptance checker, prints PASS/FAIL and exits nonzero on failure.
- `assets/gt_surface_probe.png`: generated texture, also packed in the blend.
- `renders/assembly_params_GT.mp4`: 120 frame, 1280x720, 24 fps assembly animation.
- `renders/hero.png`, `exploded.png`, `home.png`, `detail_constraints.png`: key screenshots.
- `logs/verify_report.json`: machine-readable verification report and SHA-256 values.
- `REPORT.md`: concise evidence report.
- `DELIVERY_TEXT.md`: draft platform delivery text, not submitted.
- `SHA256SUMS.txt`: hashes for the main construction and media artifacts.

## System contents

- 12 required objects across structure, rig/motion and annotation collections.
- Controller with 11 custom assembly parameters, including width, depth, clearances, fastener count/spacing, rack travel and visibility.
- Unapplied Geometry Nodes modifier with 6 nodes, producing a measurable fastener pattern.
- Native Transform constraint on `GT_Panel_Top`.
- 2-bone armature (`GT_Assembly_Armature`) with pose bones.
- 4 native drivers on assembly part visibility.
- 120-frame keyframe animation at 24 fps.
- Two procedural materials, one generated texture and packed image data.

## Run

From this directory:

```bash
/usr/local/bin/blender -b --python scripts/build_scene.py
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py
```

The build command overwrites the package, renders and assets. Verification does not write the blend and restores parameter changes it makes.

## Source and license

All geometry, Python code, textures and animation in this GT were generated specifically for Order 23945 by the ClawHunt delivery team on 2026-12-29. No third-party models, production data, personal data, credentials or customer content are included.

Released as CC0-1.0. This permits AI internal evaluation, analysis, modification, adaptation and use as source material for derivative task construction. No attribution is required.

## Suggested executable task

Open `assembly_params_GT.blend`, change `GT_Fastener_Pattern_Carrier > GT_Fastener_Pattern > Fastener Count` from 7 to 13, update `Fastener Spacing` to keep the row within the top panel, and render frame 1 to `render_task.png`. Acceptance: the file opens without missing resources; the evaluated mesh changes from 42 polygons to 78 polygons; the rendered row is visible and contains 13 evenly spaced fasteners.
