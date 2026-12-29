# Order 23945 Delivery Report

## Status

Complete and locally verified. No platform delivery was submitted.

## Verification command

```bash
/usr/local/bin/blender -b package/assembly_params_GT.blend --python scripts/verify.py
```

Result: `TOTAL: 21 PASS / 0 FAIL`, exit code 0.

Video probe:

```bash
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames -of json renders/assembly_params_GT.mp4
```

Result: MPEG-4 video, 1280x720, 24 fps, 120 frames, 5 seconds, 282,969 bytes.

## Acceptance evidence

| Requirement | Evidence |
|---|---|
| 1 editable assembly-parameter system GT with .blend | `package/assembly_params_GT.blend` opens headless; 12 required core objects and 11 controller parameters present. |
| 2 complete resources | 2 materials, 1 generated texture, 1 packed image, no missing file references; 4 rendered screenshots and MP4 generated. |
| 3 native editability | Geometry Nodes modifier remains unapplied; Transform constraint remains native; 2-bone armature, 4 drivers and editable keyframe animation remain. |
| 4 sufficient complexity | 16 scene objects, 6-node GN graph, two procedural materials, camera/lighting setup, annotation, spatial assembly layout and 120-frame animation. |
| 5 task can be split and verified | README contains a parameter-editing task with measurable 42 to 78 polygon change and render check. |
| 6 source and authorization | Specifically generated for this order; CC0-1.0; no production data, credentials, privacy or unauthorized third-party content. |

## Key verification output

- `geometry_nodes_non_applied`: 6 nodes, 56 verts/42 polys at count 7.
- `parameter_change_measurable`: count 7 to 13, polys 42 to 78, delta 36.
- `native_rig`: 2 edit bones and 2 pose bones.
- `native_drivers`: 4 driven objects.
- `native_animation`: frames 1-120, 24 fps.
- `external_resources_loadable`: no missing files, 1 packed file.
- All four screenshots: 1280x720, nonblank.
- SHA-256 values for the blend, texture, MP4 and screenshots are in `logs/verify_report.json`.

## Residual risk

The system was built and verified on Blender 5.3.1 only. Blender 5.3 uses the newer layered action API; opening in substantially older Blender versions may require conversion. The MP4 uses the MPEG-4 Part 2 codec rather than H.264 because of the available Blender encoder options. Visual quality is technical-reference grade, not photoreal product visualization.
