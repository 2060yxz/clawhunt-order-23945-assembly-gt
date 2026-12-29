#!/usr/bin/env python3
"""Build the Order 23945 parametric gantry assembly GT in Blender.

Run with:
  /usr/local/bin/blender -b --python scripts/build_scene.py

The script is deterministic and generates all geometry, materials, textures,
drivers, constraints and animation data from code. It builds an editable
gantry-style assembly parameter system: base datum plate, two upright racks,
cross beam, travelling carriage plate, drive unit, linear shaft, service
cover, a Geometry Nodes fastener row, a two-bone armature and a 120 frame
carriage travel animation.

Rendering is done separately by scripts/render_evidence.py.
"""

from __future__ import annotations

import math
from pathlib import Path

import bpy
import mathutils


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BLEND_PATH = ROOT / "package" / "assembly_params_GT.blend"

# Assembly layout in metres. The gantry is 2.6 x 1.4 wide and 2.0 tall.
BASE_HALF_X = 1.30
BASE_HALF_Y = 0.62
BASE_TOP = 0.12
RAIL_X = 1.05
RAIL_TOP = 1.98
BEAM_Z = 1.86
BEAM_HALF_X = 1.15


def _box(parent, name, size, location, material, bevel=0.0):
    """Axis aligned box mesh: size is full width/depth/height."""
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    import bmesh

    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(
            bm,
            matrix=mathutils.Matrix.Diagonal((size[0], size[1], size[2], 1.0)).to_4x4(),
            verts=bm.verts,
        )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.data.materials.append(material)
    parent.objects.link(obj)
    if bevel > 0.0:
        modifier = obj.modifiers.new("Edge_Bevel", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        modifier.limit_method = "ANGLE"
    return obj


def _cylinder(parent, name, radius, depth, location, material, rotation=(0, 0, 0), segments=32):
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    import bmesh

    bm = bmesh.new()
    try:
        bmesh.ops.create_cone(
            bm,
            cap_tris=False,
            cap_ends=True,
            segments=segments,
            radius1=radius,
            radius2=radius,
            depth=depth,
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


def _clean_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    for material in list(bpy.data.materials):
        bpy.data.materials.remove(material, do_unlink=True)
    for image in list(bpy.data.images):
        bpy.data.images.remove(image, do_unlink=True)
    for node_group in list(bpy.data.node_groups):
        bpy.data.node_groups.remove(node_group, do_unlink=True)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action, do_unlink=True)
    for camera in list(bpy.data.cameras):
        bpy.data.cameras.remove(camera, do_unlink=True)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light, do_unlink=True)


def _make_material(name, base_color, roughness, metallic):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_fake_user = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return material


def _add_procedural_detail(material, scale=6.0, strength=0.25):
    """Add a subtle procedural roughness breakup (native shader nodes)."""
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4.0
    noise.location = (-620, -220)
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    base_rough = bsdf.inputs["Roughness"].default_value
    ramp.inputs["To Min"].default_value = base_rough - strength
    ramp.inputs["To Max"].default_value = base_rough + strength
    ramp.location = (-380, -220)
    links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    return noise


def _save_external_texture():
    """Generate a small CC0 scratch-map texture, save it and pack it."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    tex_path = ASSETS / "gt_surface_probe.png"
    width = height = 128
    pixels = []
    for y in range(height):
        for x in range(width):
            band = ((x * 5 + y * 3) % 37) / 36.0
            value = 0.55 + 0.45 * band
            pixels.extend((value, value, value, 1.0))
    image = bpy.data.images.new("GT_Surface_Probe", width=width, height=height, alpha=True)
    image.pixels = pixels
    image.filepath = str(tex_path)
    image.file_format = "PNG"
    image.save()
    image.source = "FILE"
    image.pack()
    return image, tex_path


def _make_fastener_pattern_gn(material):
    """Geometry Nodes: a parametric row of hex bolt heads.

    Inputs stay in this fixed order so a reviewer can drive them from the
    modifier panel: Fastener Spacing, Fastener Count, Nut Scale, Show Fasteners.
    """
    tree = bpy.data.node_groups.get("GT_Fastener_Pattern")
    if tree:
        bpy.data.node_groups.remove(tree)
    tree = bpy.data.node_groups.new("GT_Fastener_Pattern", "GeometryNodeTree")
    tree.description = "Parametric bolt row generated from spacing, count and nut scale."

    spacing = tree.interface.new_socket("Fastener Spacing", in_out="INPUT", socket_type="NodeSocketFloat")
    spacing.default_value = 0.22
    spacing.min_value = 0.08
    spacing.max_value = 0.60
    spacing.description = "Centre distance between bolt heads along the beam."

    count = tree.interface.new_socket("Fastener Count", in_out="INPUT", socket_type="NodeSocketInt")
    count.default_value = 7
    count.min_value = 2
    count.max_value = 16
    count.description = "Number of bolt heads in the row."

    nut_scale = tree.interface.new_socket("Nut Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    nut_scale.default_value = 1.0
    nut_scale.min_value = 0.4
    nut_scale.max_value = 2.0
    nut_scale.description = "Uniform scale of the generated bolt heads."

    show = tree.interface.new_socket("Show Fasteners", in_out="INPUT", socket_type="NodeSocketBool")
    show.default_value = True
    show.description = "Toggle the generated bolt row."

    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = tree.nodes
    links = tree.links
    group_in = nodes.new("NodeGroupInput")
    group_in.location = (-760, 0)
    group_out = nodes.new("NodeGroupOutput")
    group_out.location = (620, 0)

    bolt = nodes.new("GeometryNodeMeshCylinder")
    bolt.location = (-420, -220)
    bolt.inputs["Vertices"].default_value = 6
    bolt.inputs["Radius"].default_value = 0.045
    bolt.inputs["Depth"].default_value = 0.050
    bolt.fill_type = "NGON"

    orient = nodes.new("ShaderNodeCombineXYZ")
    orient.location = (-420, 60)
    orient.inputs["X"].default_value = math.pi / 2.0

    spacing_xyz = nodes.new("ShaderNodeCombineXYZ")
    spacing_xyz.location = (-600, 200)

    line = nodes.new("GeometryNodeMeshLine")
    line.location = (-420, 260)
    line.inputs["Count"].default_value = 7
    line.inputs["Start Location"].default_value = (-0.66, 0.0, 0.0)
    line.inputs["Offset"].default_value = (0.22, 0.0, 0.0)

    instance = nodes.new("GeometryNodeInstanceOnPoints")
    instance.location = (-40, 40)
    realize = nodes.new("GeometryNodeRealizeInstances")
    realize.location = (240, 40)
    set_material = nodes.new("GeometryNodeSetMaterial")
    set_material.location = (420, 40)
    set_material.inputs["Material"].default_value = material

    links.new(group_in.outputs["Fastener Count"], line.inputs["Count"])
    links.new(group_in.outputs["Fastener Spacing"], spacing_xyz.inputs["X"])
    links.new(spacing_xyz.outputs["Vector"], line.inputs["Offset"])
    links.new(line.outputs["Mesh"], instance.inputs["Points"])
    links.new(bolt.outputs["Mesh"], instance.inputs["Instance"])
    links.new(orient.outputs["Vector"], instance.inputs["Rotation"])
    links.new(group_in.outputs["Nut Scale"], instance.inputs["Scale"])
    links.new(instance.outputs["Instances"], realize.inputs["Geometry"])
    switch = nodes.new("GeometryNodeSwitch")
    switch.location = (430, 220)
    switch.input_type = "GEOMETRY"
    links.new(realize.outputs["Geometry"], set_material.inputs["Geometry"])
    links.new(group_in.outputs["Show Fasteners"], switch.inputs["Switch"])
    links.new(set_material.outputs["Geometry"], switch.inputs["True"])
    links.new(switch.outputs["Output"], group_out.inputs["Geometry"])
    return tree


def _set_transform_constraint(obj, target_obj):
    constraint = obj.constraints.new("TRANSFORM")
    constraint.name = "GT_Panel_Controller"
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


def _add_driver(obj, data_path, prop, expression="v", index=None):
    """Add a native driver reading a custom property from the controller."""
    if index is None:
        fcurve = obj.driver_add(data_path)
    else:
        fcurve = obj.driver_add(data_path, index)
    if isinstance(fcurve, list):
        fcurve = fcurve[0]
    driver = fcurve.driver
    variable = driver.variables.new()
    variable.name = "v"
    variable.type = "SINGLE_PROP"
    target = variable.targets[0]
    target.id_type = "OBJECT"
    target.id = bpy.data.objects["GT_Assembly_Controller"]
    target.data_path = f'["{prop}"]'
    driver.expression = expression
    return driver


def _add_studio(scene, collection):
    """Backdrop, three point lighting and a framed camera."""
    backdrop = _box(collection, "GT_Backdrop", (40.0, 40.0, 0.06), (0.0, 0.0, -0.03), None)
    backdrop.data.materials.append(None) if False else None
    backdrop_geo = bpy.data.objects["GT_Backdrop"]
    studio = _make_material("GT_Studio_Floor", (0.13, 0.14, 0.16), 0.52, 0.0)
    backdrop_geo.data.materials.clear()
    backdrop_geo.data.materials.append(studio)

    world = bpy.data.worlds.new("GT_World")
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.20, 0.23, 0.27, 1.0)
    background.inputs["Strength"].default_value = 0.70
    scene.world = world

    key_data = bpy.data.lights.new("GT_Key_Light", "AREA")
    key_data.shape = "RECTANGLE"
    key_data.size = 2.6
    key_data.size_y = 1.8
    key_data.energy = 700.0
    key = bpy.data.objects.new("GT_Key_Light", key_data)
    key.location = (2.4, -2.8, 3.4)
    key.rotation_euler = (math.radians(52.0), 0.0, math.radians(40.0))
    collection.objects.link(key)

    fill_data = bpy.data.lights.new("GT_Fill_Light", "AREA")
    fill_data.size = 3.0
    fill_data.energy = 240.0
    fill = bpy.data.objects.new("GT_Fill_Light", fill_data)
    fill.location = (-3.0, -2.2, 1.6)
    fill.rotation_euler = (math.radians(78.0), 0.0, math.radians(-52.0))
    collection.objects.link(fill)

    rim_data = bpy.data.lights.new("GT_Rim_Light", "AREA")
    rim_data.size = 2.0
    rim_data.energy = 380.0
    rim = bpy.data.objects.new("GT_Rim_Light", rim_data)
    rim.location = (-1.2, 3.2, 2.6)
    rim.rotation_euler = (math.radians(118.0), 0.0, math.radians(-160.0))
    collection.objects.link(rim)

    camera_data = bpy.data.cameras.new("GT_Camera")
    camera_data.lens = 52.0
    camera_data.clip_start = 0.05
    camera_data.clip_end = 100.0
    camera = bpy.data.objects.new("GT_Camera", camera_data)
    camera["gt_camera_purpose"] = "hero view of the gantry assembly"
    collection.objects.link(camera)
    scene.camera = camera
    _aim_camera(camera, mathutils.Vector((2.4, -3.0, 1.5)).normalized(), margin=1.15)

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.device = "GPU"
    scene.cycles.max_bounces = 6
    scene.render.film_transparent = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.1
    return camera


def _assembly_bounds():
    """World bounds of the assembly only (backdrop and lights excluded)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    low = mathutils.Vector((1e9, 1e9, 1e9))
    high = mathutils.Vector((-1e9, -1e9, -1e9))
    for obj in bpy.data.objects:
        if obj.type not in {"MESH", "FONT", "CURVE"} or obj.name == "GT_Backdrop":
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


def _aim_camera(camera, direction, margin=1.30, target=None):
    """Place the camera on direction at a distance that frames the assembly."""
    low, high = _assembly_bounds()
    center = target if target is not None else (low + high) * 0.5
    radius = (high - low).length * 0.5
    scene = bpy.context.scene
    sensor = camera.data.sensor_width
    lens = camera.data.lens
    aspect = scene.render.resolution_x / max(scene.render.resolution_y, 1)
    horizontal_fov = 2.0 * math.atan(sensor / (2.0 * lens))
    vertical_fov = 2.0 * math.atan(math.tan(horizontal_fov * 0.5) / aspect)
    distance = radius * margin / math.tan(min(horizontal_fov, vertical_fov) * 0.5)
    camera.location = center + direction.normalized() * distance
    look = (center - camera.location).normalized()
    camera.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
    return camera


def _make_controller(collection):
    controller = bpy.data.objects.new("GT_Assembly_Controller", None)
    controller.empty_display_type = "ARROWS"
    controller.empty_display_size = 0.25
    controller.location = (0.0, 0.0, 0.0)
    controller["assembly_width"] = 2.60
    controller["assembly_depth"] = 1.24
    controller["axis_clearance"] = 0.35
    controller["rack_width"] = 3.20
    controller["panel_width"] = 1.60
    controller["fastener_spacing"] = 0.22
    controller["fastener_count"] = 7
    controller["rack_travel"] = 0.84
    controller["bolt_spacing"] = 0.0
    controller["show_fasteners"] = True
    controller["source_license"] = "CC0-1.0; generated by Order 23945 build script"
    controller["show_explosion"] = False
    collection.objects.link(controller)
    return controller


def _build_assembly(structure, rig_collection, annotation, steel, accent):
    controller = _make_controller(structure)

    base = _box(structure, "GT_Base_Plate", (2.60, 1.24, BASE_TOP), (0.0, 0.0, BASE_TOP * 0.5), steel, bevel=0.012)
    base["part_id"] = "BASE-001"
    base["part_role"] = "assembly_datum"
    base["sourced_from"] = "script_generated"

    rack_left = _box(structure, "GT_Rack_Left", (0.14, 0.24, RAIL_TOP - BASE_TOP),
                     (RAIL_X, 0.0, BASE_TOP + (RAIL_TOP - BASE_TOP) * 0.5), steel, bevel=0.012)
    rack_right = _box(structure, "GT_Rack_Right", (0.14, 0.24, RAIL_TOP - BASE_TOP),
                      (-RAIL_X, 0.0, BASE_TOP + (RAIL_TOP - BASE_TOP) * 0.5), steel, bevel=0.012)
    rack_left["part_id"] = "RACK-LEFT-002"
    rack_right["part_id"] = "RACK-RIGHT-003"
    rack_left["part_role"] = "vertical_guide_left"
    rack_right["part_role"] = "vertical_guide_right"

    beam = _box(structure, "GT_Cross_Beam", (BEAM_HALF_X * 2.0, 0.26, 0.18),
                (0.0, 0.0, BEAM_Z), steel, bevel=0.010)
    beam["part_id"] = "BEAM-004"
    beam["part_role"] = "cross_member"

    panel = _box(structure, "GT_Panel_Top", (1.46, 0.08, 0.58), (0.0, -0.19, 1.44), accent, bevel=0.008)
    panel["part_id"] = "PANEL-TOP-005"
    panel["part_role"] = "travelling_carriage_plate"
    panel.lock_rotation = (False, False, True)

    # Tool head rides on the carriage plate, so its motion follows the panel.
    tool = _cylinder(structure, "GT_Tool_Head", 0.10, 0.30, (0.0, 0.0, -0.44), steel, segments=32)
    tool.data.materials.clear()
    tool.data.materials.append(steel)
    tool.parent = panel
    tool.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    tool["part_id"] = "TOOL-HEAD-011"
    tool["part_role"] = "carriage_tool_head"

    mount = _box(structure, "GT_Motor_Mount", (0.30, 0.34, 0.10), (0.86, 0.0, BASE_TOP + 0.05), steel, bevel=0.006)
    mount["part_id"] = "MOUNT-006"
    mount["part_role"] = "drive_bracket"

    motor = _cylinder(structure, "GT_Servo_Motor", 0.115, 0.30, (0.86, 0.0, BASE_TOP + 0.24), accent,
                      rotation=(0.0, 0.0, 0.0), segments=32)
    motor["part_id"] = "SERVO-007"
    motor["part_role"] = "drive_unit"

    shaft = _cylinder(structure, "GT_Linear_Shaft", 0.030, RAIL_TOP - BASE_TOP - 0.12,
                      (0.0, -0.06, BASE_TOP + (RAIL_TOP - BASE_TOP) * 0.5), steel,
                      rotation=(0.0, 0.0, 0.0), segments=24)
    shaft["part_id"] = "SHAFT-008"
    shaft["part_role"] = "linear_axis"
    shaft.data.materials.clear()
    shaft.data.materials.append(accent)

    cover = _box(structure, "GT_Service_Cover", (0.46, 0.05, 0.34), (-0.86, -0.085, BASE_TOP + 0.19), accent, bevel=0.005)
    cover["part_id"] = "COVER-009"
    cover["part_role"] = "service_access_cover"

    text_data = bpy.data.curves.new("GT_Info_Text", type="FONT")
    text_data.body = "GT 23945  PARAMETRIC GANTRY"
    text_data.align_x = "CENTER"
    text_data.size = 0.090
    text_data.extrude = 0.002
    text = bpy.data.objects.new("GT_Info_Text", text_data)
    text.location = (0.0, -0.33, BASE_TOP + 0.002)
    text.rotation_euler = (0.0, 0.0, 0.0)
    text.data.materials.append(accent)
    annotation.objects.link(text)

    _set_transform_constraint(panel, controller)

    # Native drivers: rail height, shaft height and cover explosion from the
    # controller properties. `axis_clearance / 0.35` is 1.0 at the default.
    _add_driver(rack_left, "scale", "axis_clearance", expression="v / 0.35", )
    _add_driver(rack_right, "scale", "axis_clearance", expression="v / 0.35")
    _add_driver(shaft, "scale", "axis_clearance", expression="v / 0.35")
    _add_driver(cover, "scale", "show_explosion", expression="1 + 0.6 * v")

    return controller, panel, motor


def _build_fasteners(structure, steel):
    tree = _make_fastener_pattern_gn(steel)
    carrier = _box(structure, "GT_Fastener_Pattern_Carrier", (0.01, 0.01, 0.01),
                   (0.0, -0.055, 0.06), steel)
    carrier.parent = bpy.data.objects["GT_Panel_Top"]
    carrier.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    carrier.data.materials.clear()
    carrier.data.materials.append(steel)
    modifier = carrier.modifiers.new("GT_Fastener_Pattern", "NODES")
    modifier.node_group = tree
    inputs = modifier.properties.inputs
    inputs.Socket_0.value = 0.22
    inputs.Socket_1.value = 7
    inputs.Socket_2.value = 1.0
    inputs.Socket_3.value = True
    carrier["part_id"] = "GN-PATTERN-010"
    carrier["part_role"] = "geometry_nodes_fastener_row"
    carrier.data.materials.clear()
    carrier["notes"] = "The carrier mesh is a 1 cm helper cube hidden inside the carriage plate; all visible bolts come from the GN modifier."
    return carrier, modifier


def _build_armature(rig_collection):
    armature_data = bpy.data.armatures.new("GT_Assembly_Armature")
    armature = bpy.data.objects.new("GT_Assembly_Armature", armature_data)
    rig_collection.objects.link(armature)
    armature.show_in_front = True
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    root = armature_data.edit_bones.new("GT_Root")
    root.head = (0.0, 0.0, BASE_TOP)
    root.tail = (0.0, 0.0, BEAM_Z)
    mast = armature_data.edit_bones.new("GT_Mast")
    mast.head = (0.0, 0.0, BEAM_Z)
    mast.tail = (RAIL_X, 0.0, BEAM_Z)
    mast.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.mode_set(mode="POSE")
    for bone in armature.pose.bones:
        bone.rotation_mode = "XYZ"
    bpy.ops.object.mode_set(mode="OBJECT")
    return armature


def _setup_animation(scene, controller, panel, motor, armature):
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24

    controller["show_fasteners"] = True
    controller.keyframe_insert('["show_fasteners"]', frame=1)
    controller["show_fasteners"] = False
    controller.keyframe_insert('["show_fasteners"]', frame=90)
    controller.animation_data.action.name = "GT_Assembly_Preset"

    top = 1.62
    travel = 0.84
    for frame, z in ((1, top), (30, top - travel * 0.35), (90, top - travel * 0.85), (120, top - travel)):
        panel.location.z = z
        panel.keyframe_insert("location", index=2, frame=frame)
    panel.animation_data.action.name = "GT_Carriage_Travel"

    motor.keyframe_insert("rotation_euler", index=2, frame=1)
    motor.rotation_euler.z = math.radians(720.0)
    motor.keyframe_insert("rotation_euler", index=2, frame=120)
    motor.animation_data.action.name = "GT_Servo_Spin"

    pose_bone = armature.pose.bones["GT_Mast"]
    pose_bone.keyframe_insert("location", index=0, frame=1)
    pose_bone.location.x = 0.06
    pose_bone.keyframe_insert("location", index=0, frame=60)
    pose_bone.location.x = 0.0
    pose_bone.keyframe_insert("location", index=0, frame=120)
    return panel


def _setup_scene():
    _clean_scene()
    scene = bpy.context.scene
    scene.name = "GT_Assembly_Params"
    scene["gt_id"] = "ORDER-23945"
    scene["gt_purpose"] = "parametric_assembly_reference"
    scene["blender_version_expected"] = "5.3.1"
    scene["source_license"] = "CC0-1.0 plus script-generated original content"

    root = bpy.data.collections.new("GT_Assembly_Params")
    scene.collection.children.link(root)
    structure = bpy.data.collections.new("GT_Structure")
    rig_collection = bpy.data.collections.new("GT_Rig_and_Motion")
    annotation = bpy.data.collections.new("GT_Annotation")
    for child in (structure, rig_collection, annotation):
        root.children.link(child)

    steel = _make_material("GT_Steel_Anodized", (0.20, 0.22, 0.25), 0.32, 0.90)
    accent = _make_material("GT_Orange_Technical", (0.55, 0.19, 0.05), 0.40, 0.10)
    _add_procedural_detail(steel, scale=14.0, strength=0.10)
    _add_procedural_detail(accent, scale=22.0, strength=0.10)
    image, texture_path = _save_external_texture()

    controller, panel, motor = _build_assembly(structure, rig_collection, annotation, steel, accent)
    controller["texture_path"] = str(texture_path)
    carrier, _ = _build_fasteners(structure, steel)
    armature = _build_armature(rig_collection)
    _add_studio(scene, rig_collection)
    _setup_animation(scene, controller, panel, motor, armature)
    scene.frame_set(1)
    return scene, controller, carrier, armature


def main():
    BLEND_PATH.parent.mkdir(parents=True, exist_ok=True)
    scene, controller, carrier, armature = _setup_scene()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH), compress=True, relative_remap=True)
    print(f"Saved blend: {BLEND_PATH}")
    print("Objects:")
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        print(f"  {obj.name}: type={obj.type}, modifiers={len(obj.modifiers)}, constraints={len(obj.constraints)}")


if __name__ == "__main__":
    main()
