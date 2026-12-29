# Order 23945 Delivery Report

## Status

Complete and locally verified. A v1 was previously submitted to the platform; this report describes the current local revision.

## Verification command

```bash
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py
```

Result: `TOTAL: 25 PASS / 0 FAIL`, exit code 0.

Visual media probe:

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames -of json renders/assembly_params_GT.mp4
```

Result: H.264, 1280x720, 24 fps, 120 frames, 5.00 s.

## Acceptance evidence

| Requirement | Evidence |
|---|---|
| 1 editable assembly-parameter system GT with .blend | `package/assembly_params_GT.blend` opens headless; 12 required core objects and 12 controller parameters present. |
| 2 complete resources | 2 assembly materials, 1 generated texture (packed and on disk), no missing file references; 4 stills plus MP4 rendered from the delivered blend. |
| 3 native editability | Geometry Nodes modifier remains unapplied; Transform constraint remains native; 2-bone armature, 12 driver curves and keyframe animation remain. |
| 4 sufficient complexity | 19 objects, 12 meshes, 8 modifiers, 10-node GN graph, two procedural materials, studio lighting, annotation text and a 120-frame animation. |
| 5 task can be split and verified | README contains a fastener-count task with a measurable 56 to 104 polygon change and a render check. |
| 6 source and authorization | Generated for this order; CC0-1.0; no production data, credentials, privacy or unauthorised third-party content. |

## Key verification output

- `geometry_nodes_non_applied`: 10 nodes, 84 verts / 56 polys at fastener count 7.
- `parameter_change_measurable`: count 7 to 13, polys 56 to 104, delta 48.
- `native_rig`: 2 edit bones and 2 pose bones.
- `native_drivers`: 4 driven objects, 12 driver curves.
- `native_animation`: frames 1-120, 24 fps.
- `external_resources_loadable`: no missing files, 1 packed image.
- Screenshots: 4 at 1920x1080, mean luma 0.389-0.455, std luma 0.201-0.235; the weakest pair differs by 0.021 mean absolute luma, so no two frames are duplicates.
- Video: 120 frames, 5.00 s, H.264 High, first-to-last frame mean absolute luma difference 0.021 with mean luma 0.43, i.e. visible carriage travel.

## Visual design

The scene is a bench-scale gantry: a 2.6 x 1.24 m base plate with engraved orange `GT 23945 PARAMETRIC GANTRY` lettering, twin anodised uprights, a cross beam at 1.86 m, an orange carriage sliding from z = 1.62 down to z = 0.78, a vertical linear shaft, an offset servo motor and a service cover. The seven fasteners are evaluated by Geometry Nodes on the carriage face, so they move with it.

## Residual risk

The system was built and verified on Blender 5.3.1 only; Blender 5.3 uses the newer layered action and slotted-action API, and opening in substantially older versions may require conversion. Renders use Cycles on a consumer GPU with denoising, which is technical-reference grade rather than photoreal product visualisation. Lighting and framing are tuned for the delivered camera; other cameras need re-framing.
