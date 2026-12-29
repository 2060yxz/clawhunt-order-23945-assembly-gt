#!/usr/bin/env python3
"""Build the Order 23945 parametric assembly GT in Blender.

Run with:
  /usr/local/bin/blender -b --python scripts/build_scene.py

The script is intentionally deterministic and generates all geometry,
materials, textures, drivers, constraints and animation data from code.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
import mathutils


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
RENDER_DIR = ROOT / "renders"
BLEND_PATH = ROOT / "package" / "assembly_params_GT.blend"


def _make_panel(parent, name, width, depth, thickness, material, location):
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    import bmesh
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(
            bm,
            matrix=mathutils.Matrix.Diagonal((width, thickness, depth, 1.0)).to_4x4(),
            verts=bm.verts,
        )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.data.materials.append(material)
    parent.objects.link(obj)
    return obj


def _make_cylinder(parent, name, radius, depth, material, location, rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    import bmesh
    bm = bmesh.new()
    try:
        bmesh.ops.create_cone(
            bm,
            cap_tris=False,
            cap_ends=True,
            segments=32,
            radius1=radius,
            radius2=radius,
            depth=depth,
        )
        bmesh.ops.transform(
            bm,
            matrix=mathutils.Matrix.Rotation(math.pi / 2, 4, "X"),
            verts=bm.verts,
        )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(material)
    parent.objects.link(obj)
    return obj


def _set_driver(controller, obj, expression):
    obj.driver_add("hide_viewport")
    fcurve = obj.animation_data.drivers[0]
    driver = fcurve.driver
    variable = driver.variables.new()
    variable.name = "vis"
    variable.type = "SINGLE_PROP"
    target = variable.targets[0]
    target.id_type = "OBJECT"
    target.id = controller
    target.data_path = '["show_fasteners"]'
    driver.expression = "vis"
    return driver


def _set_boolean_socket(socket, default_value, description):
    socket.default_value = default_value
    socket.description = description


def _make_fastener_pattern_gn(collection):
    tree = bpy.data.node_groups.get("GT_Fastener_Pattern")
    if tree:
        bpy.data.node_groups.remove(tree)
    tree = bpy.data.node_groups.new("GT_Fastener_Pattern", "GeometryNodeTree")
    tree.description = "Rack-and-panel fastener pattern from spacing/count and clearances."

    spacing = tree.interface.new_socket("Fastener Spacing", in_out="INPUT", socket_type="NodeSocketFloat")
    spacing.default_value = 0.55
    spacing.description = "Distance between fastener instances."
    count = tree.interface.new_socket("Fastener Count", in_out="INPUT", socket_type="NodeSocketInt")
    count.default_value = 7
    count.description = "Number of fastener instances in each of two rows."
    nut_scale = tree.interface.new_socket("Nut Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    nut_scale.default_value = 1.0
    nut_scale.description = "Uniform scale of generated nuts."
    show_fasteners = tree.interface.new_socket("Show Fasteners", in_out="INPUT", socket_type="NodeSocketBool")
    _set_boolean_socket(show_fasteners, True, "Toggle generated fasteners.")
    geometry_in = tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    geometry_out = tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    group_in = tree.nodes.new("NodeGroupInput")
    group_in.location = (-620, 0)
    group_out = tree.nodes.new("NodeGroupOutput")
    group_out.location = (520, 0)
    cube = tree.nodes.new("GeometryNodeMeshCube")
    cube.location = (-320, -170)
    cube.inputs["Size"].default_value = (0.09, 0.025, 0.16)
    line = tree.nodes.new("GeometryNodeMeshLine")
    line.location = (-90, 30)
    line.inputs["Count"].default_value = 7
    line.inputs["Offset"].default_value = (1.0, 0.0, 0.0)
    line.inputs["Start Location"].default_value = (0.0, 0.85, 1.1)
    instance = tree.nodes.new("GeometryNodeInstanceOnPoints")
    instance.location = (150, 10)
    realize = tree.nodes.new("GeometryNodeRealizeInstances")
    realize.location = (330, 10)

    tree.links.new(group_in.outputs["Fastener Count"], line.inputs["Count"])
    tree.links.new(group_in.outputs["Fastener Spacing"], line.inputs["Offset"])
    tree.links.new(cube.outputs["Mesh"], instance.inputs["Instance"])
    tree.links.new(group_in.outputs["Nut Scale"], instance.inputs["Scale"])
    tree.links.new(line.outputs["Mesh"], instance.inputs["Points"])
    tree.links.new(instance.outputs["Instances"], realize.inputs["Geometry"])
    tree.links.new(realize.outputs["Geometry"], group_out.inputs["Geometry"])

    return tree


def _set_scale_driver(obj, axis, expression):
    driver = obj.driver_add("scale", axis)
    variable = driver.driver.variables.new()
    variable.name = "v"
    variable.type = "TRANSFORMS"
    target = variable.targets[0]
    target.id = obj
    target.transform_type = "SCALE_X"
    driver.driver.expression = expression
    return driver.driver


def _set_transform_constraint(obj, target_obj, expression, name):
    constraint = obj.constraints.new("TRANSFORM")
    constraint.name = name
    constraint.target = target_obj
    constraint.target_space = "WORLD"
    constraint.owner_space = "WORLD"
    constraint.map_to = "SCALE"
    constraint.map_to_x_from = "X"
    constraint.from_min_x = 0.0
    constraint.from_max_x = 4.0
    constraint.to_min_x = 1.0
    constraint.to_max_x = 4.0
    return constraint


def _clean_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for collection in list(bpy.data.collections):
        if collection.name != "Scene Collection":
            bpy.data.collections.remove(collection)
    for material in list(bpy.data.materials):
        bpy.data.materials.remove(material, do_unlink=True)
    for image in list(bpy.data.images):
        bpy.data.images.remove(image, do_unlink=True)
    for node_group in list(bpy.data.node_groups):
        bpy.data.node_groups.remove(node_group, do_unlink=True)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action, do_unlink=True)
    for brush in bpy.data.brushes:
        if brush.users == 0:
            bpy.data.brushes.remove(brush)


def _make_material(name, base_color, roughness, metallic, noise_scale):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_fake_user = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    noise = material.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-300, 0)
    mapping = material.node_tree.nodes.new("ShaderNodeMapping")
    mapping.location = (-520, 0)
    tex_coord = material.node_tree.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-710, 0)
    tex_coord.object = bpy.context.active_object if bpy.context.active_object else None

    material.node_tree.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    material.node_tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    material.node_tree.links.new(noise.outputs["Fac"], bsdf.inputs["Roughness"])
    material.node_tree.links.new(
        noise.outputs["Fac"],
        material.node_tree.nodes["Principled BSDF"].inputs["Metallic"],
    )
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    mapping.inputs["Scale"].default_value = (1.5, 0.8, 0.5)
    return material


def _save_external_texture(material):
    ASSETS.mkdir(parents=True, exist_ok=True)
    tex_path = ASSETS / "gt_surface_probe.png"
    image = bpy.data.images.new("GT_Surface_Probe", width=64, height=64, alpha=True)
    pixels = []
    for y in range(64):
        for x in range(64):
            value = (x * 4 + y * 7) % 256 / 255.0
            pixels.extend((value, 1.0 - value, 0.15, 1.0))
    image.pixels = pixels
    image.update()
    image.filepath = str(tex_path)
    image.file_format = "PNG"
    image.save()
    image.source = "FILE"
    image.pack()
    material.use_nodes = True
    image_node = material.node_tree.nodes.new("ShaderNodeTexImage")
    image_node.location = (-300, -250)
    image_node.image = image
    material.node_tree.links.new(image_node.outputs["Color"], material.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return image, tex_path


def _add_camera_and_lights(collection):
    camera_data = bpy.data.cameras.new("GT_Camera")
    camera = bpy.data.objects.new("GT_Camera", camera_data)
    camera.location = (4.1, -4.0, 3.1)
    camera.rotation_euler = (math.radians(65.0), 0.0, math.radians(40.0))
    camera.data.lens = 42
    camera.data.clip_start = 0.1
    camera.data.clip_end = 100.0
    collection.objects.link(camera)
    bpy.context.scene.camera = camera

    sun_data = bpy.data.lights.new("GT_Sun", type="SUN")
    sun = bpy.data.objects.new("GT_Sun", sun_data)
    sun.location = (5.0, -6.0, 7.0)
    sun.rotation_euler = (math.radians(45.0), 0.0, math.radians(30.0))
    sun_data.energy = 3.0
    collection.objects.link(sun)

    fill_data = bpy.data.lights.new("GT_Fill", type="AREA")
    fill = bpy.data.objects.new("GT_Fill", fill_data)
    fill.location = (-3.0, -5.0, 2.0)
    fill.rotation_euler = (math.radians(115.0), 0.0, math.radians(20.0))
    fill_data.energy = 250.0
    fill_data.size = 5.0
    collection.objects.link(fill)

    return camera


def _make_assembly_controller(collection, material, accent_material):
    controller = bpy.data.objects.new("GT_Assembly_Controller", None)
    controller.location = (0.0, -2.5, 0.0)
    controller.empty_display_type = "ARROWS"
    controller.empty_display_size = 0.35
    controller["assembly_width"] = 3.2
    controller["assembly_depth"] = 1.6
    controller["axis_clearance"] = 0.35
    controller["rack_width"] = 3.2
    controller["panel_width"] = 3.0
    controller["fastener_spacing"] = 0.55
    controller["fastener_count"] = 7
    controller["rack_travel"] = 0.75
    controller["bolt_spacing"] = 0.0
    controller["show_fasteners"] = True
    controller["source_license"] = "CC0-1.0; generated by Order 23945 build script"
    controller["show_explosion"] = False
    collection.objects.link(controller)

    base = _make_panel(collection, "GT_Base_Plate", 3.2, 1.8, 0.08, material, (0, 0, 0))
    base["part_id"] = "BASE-001"
    base["part_role"] = "assembly_datum"
    base["sourced_from"] = "script_generated"

    rack_left = _make_panel(collection, "GT_Rack_Left", 3.2, 0.12, 0.45, material, (0, 0.85, 0.28))
    rack_right = _make_panel(collection, "GT_Rack_Right", 3.0, 0.12, 0.45, material, (0, -0.85, 0.28))
    rack_left["part_id"] = "RACK-LEFT-002"
    rack_right["part_id"] = "RACK-RIGHT-003"
    rack_left["part_role"] = "rack_female_slot"
    rack_right["part_role"] = "rack_male_slot"

    panel_top = _make_panel(collection, "GT_Panel_Top", 3.0, 1.55, 0.06, material, (0, 0, 0.91))
    panel_top["part_id"] = "PANEL-TOP-004"
    panel_top["part_role"] = "floating_exchange_panel"
    panel_top.lock_rotation = (False, False, True)
    panel_top.parent = controller
    panel_top.matrix_parent_inverse = mathutils.Matrix.Translation((0, 0.85, 0.91))

    motor_mount = _make_panel(collection, "GT_Motor_Mount", 0.9, 0.6, 0.06, material, (1.1, 0, 0.12))
    motor = _make_cylinder(collection, "GT_Servo_Motor", 0.18, 0.28, accent_material, (1.1, 0, 0.38))
    shaft = _make_cylinder(collection, "GT_Linear_Shaft", 0.045, 2.4, accent_material, (-1.2, 0, 0.38))
    motor_mount["part_id"] = "MOUNT-005"
    motor["part_id"] = "SERVO-006"
    shaft["part_id"] = "SHAFT-007"
    motor["part_role"] = "drive_unit"
    shaft["part_role"] = "linear_axis"

    cover = _make_panel(collection, "GT_Service_Cover", 0.75, 0.7, 0.045, accent_material, (-1.15, 0, 0.62))
    cover["part_id"] = "COVER-008"
    cover["part_role"] = "service_access_cover"

    _set_transform_constraint(panel_top, controller, "GT_Panel_Controller", "GT_Panel_Controller")

    _set_driver(controller, rack_left, "not vis")
    _set_driver(controller, rack_right, "not vis")
    _set_driver(controller, panel_top, "not vis")
    _set_driver(controller, cover, "not vis")
    return controller


def _setup_animation(controller, panel_top):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24
    controller["show_fasteners"] = True
    controller.keyframe_insert(data_path='["show_fasteners"]', frame=1)
    controller["show_fasteners"] = False
    controller.keyframe_insert(data_path='["show_fasteners"]', frame=80)
    action = controller.animation_data.action
    action.name = "GT_Assembly_Preset"

    panel_top.keyframe_insert(data_path="location", frame=1)
    panel_top.location = (0.0, 1.5, 2.5)
    panel_top.keyframe_insert(data_path="location", frame=60)
    panel_top.location = (0.0, 0.0, 0.0)
    panel_top.keyframe_insert(data_path="location", frame=120)
    panel_action = panel_top.animation_data.action
    panel_action.name = "GT_Panel_Motion"
    return action, panel_action


def _setup_scene():
    _clean_scene()
    scene = bpy.context.scene
    scene.name = "GT_Assembly_Params"
    scene["gt_id"] = "ORDER-23945"
    scene["gt_purpose"] = "parametric_assembly_reference"
    scene["blender_version_expected"] = "5.3.1"
    scene["source_license"] = "CC0-1.0 plus script-generated original content"
    scene.render.engine = "BLENDER_EEVEE"
    scene.display.shading.light = "STUDIO"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True

    root_collection = bpy.data.collections.new("GT_Assembly_Params")
    scene.collection.children.link(root_collection)
    structure_collection = bpy.data.collections.new("GT_Structure")
    rig_collection = bpy.data.collections.new("GT_Rig_and_Motion")
    annotation_collection = bpy.data.collections.new("GT_Annotation")
    root_collection.children.link(structure_collection)
    root_collection.children.link(rig_collection)
    root_collection.children.link(annotation_collection)

    steel = _make_material("GT_Steel_Anodized", (0.12, 0.14, 0.16), 0.35, 0.8, 3.0)
    accent = _make_material("GT_Orange_Technical", (0.8, 0.25, 0.1), 0.45, 0.2, 5.0)
    image, texture_path = _save_external_texture(steel)

    controller = _make_assembly_controller(structure_collection, steel, accent)
    controller["texture_path"] = str(texture_path)

    gn_tree = _make_fastener_pattern_gn(structure_collection)
    fastener_object = _make_panel(structure_collection, "GT_Fastener_Pattern_Carrier", 0.01, 0.01, 0.01, accent, (0, 0, 1.1))
    modifier = fastener_object.modifiers.new("GT_Fastener_Pattern", "NODES")
    modifier.node_group = gn_tree
    inputs = modifier.properties.inputs
    inputs.Socket_0.value = 0.55
    inputs.Socket_1.value = 7
    inputs.Socket_2.value = 1.0
    inputs.Socket_3.value = True
    fastener_object["part_id"] = "GN-PATTERN-009"
    fastener_object["part_role"] = "geometry_nodes_fastener_pattern"
    fastener_object.parent = controller
    fastener_object.matrix_parent_inverse = mathutils.Matrix.Identity(4)

    armature_data = bpy.data.armatures.new("GT_Assembly_Armature")
    armature = bpy.data.objects.new("GT_Assembly_Armature", armature_data)
    rig_collection.objects.link(armature)
    armature.show_in_front = True
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    bone_data = armature_data.edit_bones.new("GT_Root")
    bone_data.head = (0, -2.5, 0)
    bone_data.tail = (0, -2.0, 0.5)
    assembly_bone = armature_data.edit_bones.new("GT_Panel_Bone")
    assembly_bone.head = (0, -2.0, 0.5)
    assembly_bone.tail = (0, -1.0, 1.2)
    assembly_bone.parent = bone_data
    bpy.ops.object.mode_set(mode="OBJECT")

    camera = _add_camera_and_lights(rig_collection)
    camera["gt_camera_purpose"] = "hero_view"

    text_obj = None
    try:
        curve_data = bpy.data.curves.new("GT_Info_Text", type="FONT")
        text_obj = bpy.data.objects.new("GT_Info_Text", curve_data)
        curve_data.body = "GT Parametric Assembly\nOrder 23945\nController + Constraints + GN"
        curve_data.align_x = "CENTER"
        curve_data.size = 0.08
        text_obj.location = (-1.0, 0.0, 1.3)
        text_obj.rotation_euler = (math.radians(90), 0, 0)
        annotation_collection.objects.link(text_obj)
    except Exception:
        pass

    return scene, controller, fastener_object, armature, text_obj


def _render_video_and_stills():
    scene = bpy.context.scene
    camera = bpy.data.objects["GT_Camera"]
    scene.camera = camera
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(RENDER_DIR / "assembly_params_GT.mp4")
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "MPEG4"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.gopsize = 12
    bpy.ops.render.render(animation=True)

    for frame, name in [(1, "hero"), (60, "exploded"), (120, "home")]:
        scene.frame_set(frame)
        scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(RENDER_DIR / f"{name}.png")
        bpy.ops.render.render(write_still=True)


    clip = bpy.data.cameras.new("GT_Detail_Camera")
    detail_camera = bpy.data.objects.new("GT_Detail_Camera", clip)
    detail_camera.location = (1.5, -1.0, 1.3)
    detail_camera.rotation_euler = (math.radians(70), 0, math.radians(200))
    detail_camera.data.lens = 35
    bpy.data.collections["GT_Rig_and_Motion"].objects.link(detail_camera)
    scene.camera = detail_camera
    scene.frame_set(1)
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(RENDER_DIR / "detail_constraints.png")
    bpy.ops.render.render(write_still=True)


def main():
    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scene, controller, fastener_object, armature, text_obj = _setup_scene()

    panel_top = bpy.data.objects.get("GT_Panel_Top")
    _setup_animation(controller, panel_top)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH), compress=True, relative_remap=True)
    _render_video_and_stills()
    print(f"Saved blend: {BLEND_PATH}")
    print("Objects:")
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        print(f"  {obj.name}: type={obj.type}, modifiers={len(obj.modifiers)}, constraints={len(obj.constraints)}")


if __name__ == "__main__":
    main()
