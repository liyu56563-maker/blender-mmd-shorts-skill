"""
Universal Airy Soft-Light GPU Raytracing Preset for Blender 5.3+ MMD Shorts.

Delivers a dreamy, high-key, translucent "creamy window-light" anime look
(inspired by soft Cycles indoor/editorial renders) across ANY scene — bright
rooms, neutral 2.5D stages, or dark/neon stages — by combining:
  1. Auto-detected GPU Raytracing (Cycles OPTIX/CUDA/HIP/METAL/ONEAPI or
     EEVEE Next hardware-accelerated raytracing fallback)
  2. Character-relative 3-point soft lighting (huge window key, glossy-hidden
     bounce fill to keep shadows airy even in dark scenes, soft rim light)
  3. AgX low-contrast creamy color management + high diffuse/transparent bounces
  4. Non-destructive PMX Z-fighting fix + semi-realistic anime material patch
     (subtle pinkish-peach skin SSS, velvet cloth sheen, gentle roughness)
  5. Eye-locked shallow bokeh DOF camera tuning
  6. Blender 5.3 compositing_node_group Fog Glow + subtle warm/cool polish

Usage inside Blender Python / Blender MCP:
    import sys
    sys.path.append("/path/to/skills/blender-mmd-shorts/scripts")
    from apply_airy_raytracing_preset import apply_airy_raytracing_preset

    apply_airy_raytracing_preset(
        character_mesh_name="Character_mesh",  # optional: auto-detects largest mesh
        mood="bright_airy",                    # "bright_airy" | "neutral_studio" | "night_glow"
        engine="CYCLES_GPU",                   # "CYCLES_GPU" | "EEVEE_RT"
        quality="preview",                     # "preview" | "final"
    )
"""

import math
import bpy
from mathutils import Vector, Matrix


MOOD_PRESETS = {
    "bright_airy": {
        "description": "High-key soft natural light for bright interiors or sunlit scenes",
        "exposure": 0.20,
        "world_color": (0.86, 0.90, 0.98, 1.0),
        "world_strength": 0.45,
        "key_energy_factor": 1.00,
        "key_color": (1.00, 0.95, 0.89),       # warm soft daylight (~5300K)
        "key_spread_deg": 88.0,
        "fill_energy_factor": 0.24,
        "fill_color": (0.95, 0.97, 1.00),      # clean neutral-cool bounce
        "rim_energy_factor": 0.42,
        "rim_color": (1.00, 0.96, 0.92),       # soft halo rim
        "glare_threshold": 0.90,
        "glare_strength": 0.28,
        "glare_size": 7,
    },
    "neutral_studio": {
        "description": "Balanced airy portrait look for 2.5D stages and graphic backdrops",
        "exposure": 0.12,
        "world_color": (0.82, 0.86, 0.95, 1.0),
        "world_strength": 0.30,
        "key_energy_factor": 0.92,
        "key_color": (1.00, 0.96, 0.91),
        "key_spread_deg": 82.0,
        "fill_energy_factor": 0.22,
        "fill_color": (0.93, 0.96, 1.00),
        "rim_energy_factor": 0.48,
        "rim_color": (0.96, 0.98, 1.00),
        "glare_threshold": 0.95,
        "glare_strength": 0.24,
        "glare_size": 7,
    },
    "night_glow": {
        "description": "Soft luminous character isolation inside dark / neon / night stages",
        "exposure": 0.05,
        "world_color": (0.38, 0.46, 0.72, 1.0),
        "world_strength": 0.12,
        "key_energy_factor": 0.78,
        "key_color": (1.00, 0.94, 0.88),
        "key_spread_deg": 72.0,
        "fill_energy_factor": 0.20,
        "fill_color": (0.84, 0.90, 1.00),      # cool atmospheric fill keeps skin clean
        "rim_energy_factor": 0.65,
        "rim_color": (0.88, 0.94, 1.00),       # stronger dreamy separation rim
        "glare_threshold": 0.85,
        "glare_strength": 0.32,
        "glare_size": 8,
    },
}

SKIN_KEYWORDS = ("肌", "体", "顔", "颜", "skin", "face", "body", "head")
EXCLUDE_SKIN_KEYWORDS = (
    "目", "瞳", "眼", "白目", "睫", "眉", "口", "歯", "舌", "赤", "blush",
    "eye", "lash", "brow", "mouth", "teeth", "tongue", "hair", "髪", "发",
)
CLOTH_KEYWORDS = ("服", "衣", "裙", "袖", "リボン", "帯", "cloth", "dress", "fabric", "sleeve", "ribbon", "fur", "毛")
HAIR_KEYWORDS = ("髪", "发", "hair")
BLUSH_KEYWORDS = ("颜赤", "顔赤", "赤面", "頬", "blush", "cheek")

RIG_COLLECTION_NAME = "AiryRT_Preset_Rig"


def _set_enum_safely(owner, prop_name, candidates):
    """Set a Blender enum property to the first supported value in candidates."""
    prop = owner.bl_rna.properties.get(prop_name)
    if prop is None:
        return None
    valid = {item.identifier for item in prop.enum_items}
    for cand in candidates:
        if cand in valid:
            setattr(owner, prop_name, cand)
            return cand
    return None


def configure_gpu_raytracing(scene, engine="CYCLES_GPU", quality="preview"):
    """
    Configure Cycles GPU hardware raytracing (OPTIX > CUDA > HIP > METAL > ONEAPI)
    or EEVEE GPU real-time raytracing. Returns a dict describing active backend.
    """
    info = {"engine": engine, "backend": "CPU", "devices": []}

    if engine == "EEVEE_RT":
        chosen = _set_enum_safely(scene.render, "engine", ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"])
        info["engine"] = chosen or "BLENDER_EEVEE"
        info["backend"] = "GPU_EEVEE_RT"
        eevee = scene.eevee
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = True
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = 32 if quality == "preview" else 96
        if hasattr(eevee, "use_gtao"):
            eevee.use_gtao = True
        if hasattr(eevee, "ray_tracing_options"):
            rto = eevee.ray_tracing_options
            if hasattr(rto, "resolution_scale"):
                _set_enum_safely(rto, "resolution_scale", ["2", "1"] if quality == "preview" else ["1", "2"])
            if hasattr(rto, "use_denoise"):
                rto.use_denoise = True
        return info

    # Default: CYCLES_GPU
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    selected_backend = "CPU"
    enabled_devices = []

    addon = bpy.context.preferences.addons.get("cycles")
    if addon is not None:
        cprefs = addon.preferences
        for backend in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                cprefs.compute_device_type = backend
                if hasattr(cprefs, "refresh_devices"):
                    cprefs.refresh_devices()
                elif hasattr(cprefs, "get_devices"):
                    cprefs.get_devices()
                gpu_devs = [d for d in cprefs.devices if d.type == backend]
                if gpu_devs:
                    for d in cprefs.devices:
                        d.use = (d.type == backend)
                    selected_backend = backend
                    enabled_devices = [d.name for d in gpu_devs]
                    break
            except Exception:
                continue

    cycles.device = "GPU" if selected_backend != "CPU" else "CPU"
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.03 if quality == "preview" else 0.012
    cycles.samples = 48 if quality == "preview" else 144

    # High diffuse & transparent bounces are critical for airy bright bounce light
    # and stacked MMD alpha lashes / hair / blush layers without black artifacts.
    cycles.max_bounces = 10
    cycles.diffuse_bounces = 5
    cycles.glossy_bounces = 4
    cycles.transmission_bounces = 6
    cycles.transparent_max_bounces = 12
    cycles.sample_clamp_direct = 10.0
    cycles.sample_clamp_indirect = 8.0
    if hasattr(cycles, "use_light_tree"):
        cycles.use_light_tree = True

    # OIDN with Albedo + Normal preserves fine anime facial features & hair lines.
    cycles.use_denoising = True
    _set_enum_safely(cycles, "denoiser", ["OPENIMAGEDENOISE", "OPTIX"])
    if hasattr(cycles, "denoising_input_passes"):
        _set_enum_safely(cycles, "denoising_input_passes", ["RGB_ALBEDO_NORMAL", "RGB_ALBEDO"])

    info["engine"] = "CYCLES"
    info["backend"] = selected_backend
    info["devices"] = enabled_devices
    return info


def configure_creamy_color_management(scene, mood_cfg):
    """Apply AgX low-contrast roll-off so highlights stay soft and creamy."""
    vs = scene.view_settings
    _set_enum_safely(vs, "view_transform", ["AgX", "Filmic", "Standard"])
    _set_enum_safely(
        vs,
        "look",
        ["AgX - Low Contrast", "AgX - Medium Low Contrast", "None"],
    )
    vs.exposure = mood_cfg["exposure"]
    vs.gamma = 1.0


def find_character_target(scene, character_mesh_name=None):
    """
    Locate the character mesh and compute its world-space height, chest/head
    anchor, and facing direction so the light rig scales to ANY scene.
    """
    mesh_obj = None
    if character_mesh_name:
        mesh_obj = bpy.data.objects.get(character_mesh_name)
    if mesh_obj is None:
        meshes = [o for o in scene.objects if o.type == "MESH" and o.visible_get()]
        if meshes:
            mesh_obj = max(meshes, key=lambda o: len(o.data.polygons))

    if mesh_obj is None:
        return None, None, Vector((0.0, 0.0, 1.35)), Vector((0.0, -1.0, 0.0)), 1.6

    armature = mesh_obj.find_armature() if hasattr(mesh_obj, "find_armature") else None
    if armature is None and mesh_obj.parent and mesh_obj.parent.type == "ARMATURE":
        armature = mesh_obj.parent

    # World bounding box of the character mesh
    corners = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    min_v = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    max_v = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    height = max(0.5, max_v.z - min_v.z)
    center_xy = Vector(((min_v.x + max_v.x) * 0.5, (min_v.y + max_v.y) * 0.5, 0.0))

    # Prefer the head / upper-chest bone for exact focus & light aiming
    anchor = Vector((center_xy.x, center_xy.y, min_v.z + height * 0.80))
    forward = Vector((0.0, -1.0, 0.0))  # MMD default character faces -Y

    if armature is not None and armature.pose:
        for bone_name in ("頭", "Head", "head", "上半身2", "UpperBody2"):
            pb = armature.pose.bones.get(bone_name)
            if pb is not None:
                anchor = armature.matrix_world @ pb.head
                break
        # Character facing direction derived from armature world rotation (-Y local)
        arm_fwd = (armature.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0)))
        arm_fwd.z = 0.0
        if arm_fwd.length > 1e-4:
            forward = arm_fwd.normalized()

    return mesh_obj, armature, anchor, forward, height


def _get_or_create_rig_collection(scene):
    col = bpy.data.collections.get(RIG_COLLECTION_NAME)
    if col is None:
        col = bpy.data.collections.new(RIG_COLLECTION_NAME)
        scene.collection.children.link(col)
    else:
        # Remove previous preset objects so re-running is cleanly idempotent
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    return col


def _aim_object_at(obj, target_pos):
    direction = (target_pos - obj.location).normalized()
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_character_relative_soft_lights(scene, anchor, forward, height, mood_cfg):
    """
    Create a 3-point character-relative soft light rig scaled by character height:
      - Key:  Huge warm-white window area light (front-left-high)
      - Fill: Broad bounce card light (front-right-low, glossy-invisible so eyes stay clean)
      - Rim:  Soft halo backlight (back-left/top-high) for glowing hair & shoulder edge
    """
    col = _get_or_create_rig_collection(scene)
    up = Vector((0.0, 0.0, 1.0))
    # When forward = (0, -1, 0) and up = (0, 0, 1), forward x up = (-1, 0, 0) = viewer's LEFT.
    viewer_left = forward.cross(up).normalized()
    viewer_right = -viewer_left

    scale = height / 1.60  # Normalize light distance & power to standard 1.6m anime character
    power_scale = scale * scale

    created = {}

    def add_area_light(name, pos, size_x, size_y, energy, color, spread_deg, visible_glossy=True):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size_x * scale
        ldata.size_y = size_y * scale
        ldata.energy = energy * power_scale
        ldata.color = color
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        col.objects.link(lobj)
        lobj.location = pos
        _aim_object_at(lobj, anchor)
        if hasattr(lobj, "visible_glossy"):
            lobj.visible_glossy = visible_glossy
        if hasattr(lobj, "visible_camera"):
            lobj.visible_camera = False
        created[name] = lobj
        return lobj

    # 1. Huge Window Key Light (viewer upper-left, soft wrap across face & collarbone)
    key_pos = anchor + (forward * 2.1 + viewer_left * 2.2 + up * 1.4) * scale
    add_area_light(
        "AiryRT_WindowKey",
        pos=key_pos,
        size_x=2.6,
        size_y=2.8,
        energy=185.0 * mood_cfg["key_energy_factor"],
        color=mood_cfg["key_color"],
        spread_deg=mood_cfg["key_spread_deg"],
        visible_glossy=True,
    )

    # 2. Invisible Bounce Fill (simulates soft environmental bounce in ANY scene)
    fill_pos = anchor + (forward * 2.3 + viewer_right * 2.1 - up * 0.45) * scale
    add_area_light(
        "AiryRT_BounceFill",
        pos=fill_pos,
        size_x=3.2,
        size_y=2.4,
        energy=185.0 * mood_cfg["fill_energy_factor"],
        color=mood_cfg["fill_color"],
        spread_deg=115.0,
        visible_glossy=False,  # Keeps anime eye catchlights clean and uncluttered
    )

    # 3. Soft Airy Rim / Halo Light (back-left high, lights hair edges & shoulder contour)
    rim_pos = anchor + (-forward * 1.9 + viewer_left * 1.1 + up * 1.55) * scale
    add_area_light(
        "AiryRT_SoftRim",
        pos=rim_pos,
        size_x=1.8,
        size_y=1.6,
        energy=160.0 * mood_cfg["rim_energy_factor"],
        color=mood_cfg["rim_color"],
        spread_deg=70.0,
        visible_glossy=True,
    )

    # Configure clean world ambient fill if world exists or create one
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("AiryRT_World")
        scene.world = world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    if nt is not None:
        bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
        if bg is not None and not bg.inputs["Color"].is_linked:
            bg.inputs["Color"].default_value = mood_cfg["world_color"]
            bg.inputs["Strength"].default_value = mood_cfg["world_strength"]
        elif bg is not None:
            # Respect existing HDRI, just balance its strength to stay airy
            bg.inputs["Strength"].default_value = mood_cfg["world_strength"]

    return col, created


def _find_typed_input(node, name, socket_type, fallback_idx):
    for sock in node.inputs:
        if sock.name == name and getattr(sock, "type", None) == socket_type:
            return sock
    return node.inputs[fallback_idx]


def _maybe_convert_mmd_materials_to_principled(mesh_obj):
    """If PMX materials still use raw mmd_shader nodes, convert them to Principled BSDF."""
    needs_convert = False
    for slot in mesh_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        nodes = mat.node_tree.nodes
        has_principled = any(n.type == "BSDF_PRINCIPLED" for n in nodes)
        has_mmd = any("mmd_shader" in n.name.lower() or "mmdshader" in n.name.lower() for n in nodes)
        if has_mmd and not has_principled:
            needs_convert = True
            break
    if not needs_convert or not hasattr(bpy.ops, "mmd_tools") or not hasattr(bpy.ops.mmd_tools, "convert_materials"):
        return False

    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    for reg in area.regions:
                        if reg.type == "WINDOW":
                            override = {"window": win, "screen": win.screen, "area": area, "region": reg, "active_object": mesh_obj, "selected_objects": [mesh_obj]}
                            with bpy.context.temp_override(**override):
                                bpy.ops.mmd_tools.convert_materials()
                            return True
    except Exception:
        return False
    return False


def patch_anime_materials_for_airy_rt(mesh_obj, convert_mmd_materials=True):
    """
    Non-destructively refine PMX Principled BSDF materials for soft Cycles/EEVEE
    raytraced anime look:
      - Optionally converts raw mmd_shader materials to Principled BSDF first
      - Skin: subtle pinkish-peach SSS + soft matte roughness (0.48)
      - Cloth/Dress: elevated velvet sheen (0.65)
      - Hair: soft glossy roughness (0.40)
      - Z-fighting guard: hide coplanar alpha==0 blush or '+' backface slots
        in Cycles via Geometry Nodes deletion modifier
    """
    if mesh_obj is None or mesh_obj.type != "MESH":
        return {"converted_mmd": False, "patched_skin": 0, "patched_cloth": 0, "patched_hair": 0, "zfight_slots": []}

    converted = _maybe_convert_mmd_materials_to_principled(mesh_obj) if convert_mmd_materials else False
    stats = {"converted_mmd": converted, "patched_skin": 0, "patched_cloth": 0, "patched_hair": 0, "zfight_slots": []}
    zfight_indices = []

    for idx, slot in enumerate(mesh_obj.material_slots):
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        name_l = mat.name.lower()

        # Detect classic PMX coplanar '+' backface duplicate meshes
        if mat.name.endswith("+") or "+." in mat.name:
            zfight_indices.append(idx)
            stats["zfight_slots"].append(mat.name)
            continue

        # Detect alpha==0 unused blush slots that cause black Z-fighting in Cycles
        if any(k in name_l for k in BLUSH_KEYWORDS):
            if hasattr(mat, "mmd_material") and getattr(mat.mmd_material, "alpha", 1.0) <= 0.001:
                zfight_indices.append(idx)
                stats["zfight_slots"].append(mat.name)
                continue

        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue

        is_excluded = any(k in name_l for k in EXCLUDE_SKIN_KEYWORDS)
        if (not is_excluded) and any(k in name_l for k in SKIN_KEYWORDS):
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.22
            if "Subsurface Scale" in bsdf.inputs:
                bsdf.inputs["Subsurface Scale"].default_value = 0.015
            if "Subsurface Radius" in bsdf.inputs:
                bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.25)
            if hasattr(bsdf, "subsurface_method"):
                _set_enum_safely(bsdf, "subsurface_method", ["RANDOM_WALK_SKIN", "RANDOM_WALK"])
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = 0.48
            if "Specular IOR Level" in bsdf.inputs and not bsdf.inputs["Specular IOR Level"].is_linked:
                bsdf.inputs["Specular IOR Level"].default_value = 0.35
            stats["patched_skin"] += 1

        elif any(k in name_l for k in CLOTH_KEYWORDS):
            if "Sheen Weight" in bsdf.inputs:
                bsdf.inputs["Sheen Weight"].default_value = 0.65
            if "Sheen Roughness" in bsdf.inputs:
                bsdf.inputs["Sheen Roughness"].default_value = 0.50
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = 0.68
            stats["patched_cloth"] += 1

        elif any(k in name_l for k in HAIR_KEYWORDS):
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = 0.40
            if "Specular IOR Level" in bsdf.inputs and not bsdf.inputs["Specular IOR Level"].is_linked:
                bsdf.inputs["Specular IOR Level"].default_value = 0.45
            stats["patched_hair"] += 1

    # Add non-destructive Geometry Nodes modifier to strip Cycles Z-fighting slots
    mod_name = "AiryRT_ZFightFix"
    old_mod = mesh_obj.modifiers.get(mod_name)
    if old_mod is not None:
        mesh_obj.modifiers.remove(old_mod)

    if zfight_indices:
        ng_name = f"GN_{mod_name}"
        old_ng = bpy.data.node_groups.get(ng_name)
        if old_ng is not None:
            bpy.data.node_groups.remove(old_ng)

        ng = bpy.data.node_groups.new(ng_name, "GeometryNodeTree")
        if hasattr(ng, "interface"):
            ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
            ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

        n_in = ng.nodes.new("NodeGroupInput")
        n_out = ng.nodes.new("NodeGroupOutput")
        n_mat_idx = ng.nodes.new("GeometryNodeInputMaterialIndex")
        n_del = ng.nodes.new("GeometryNodeDeleteGeometry")
        n_del.domain = "FACE"

        prev_bool = None
        for slot_i in zfight_indices:
            n_cmp = ng.nodes.new("FunctionNodeCompare")
            n_cmp.data_type = "INT"
            n_cmp.operation = "EQUAL"
            sock_a = _find_typed_input(n_cmp, "A", "INT", 2)
            sock_b = _find_typed_input(n_cmp, "B", "INT", 3)
            sock_b.default_value = slot_i
            ng.links.new(n_mat_idx.outputs[0], sock_a)
            if prev_bool is None:
                prev_bool = n_cmp.outputs[0]
            else:
                n_or = ng.nodes.new("FunctionNodeBooleanMath")
                n_or.operation = "OR"
                ng.links.new(prev_bool, n_or.inputs[0])
                ng.links.new(n_cmp.outputs[0], n_or.inputs[1])
                prev_bool = n_or.outputs[0]

        ng.links.new(n_in.outputs[0], n_del.inputs["Geometry"])
        ng.links.new(prev_bool, n_del.inputs["Selection"])
        ng.links.new(n_del.outputs["Geometry"], n_out.inputs[0])

        mod = mesh_obj.modifiers.new(name=mod_name, type="NODES")
        mod.node_group = ng

    return stats


def configure_bokeh_dof(scene, rig_collection, armature, anchor, fstop=1.8):
    """Lock active camera DOF onto a focus target at the character's head/eyes."""
    cam = scene.camera
    if cam is None or cam.type != "CAMERA":
        return None

    focus_empty = bpy.data.objects.new("AiryRT_FocusTarget", None)
    focus_empty.empty_display_type = "SPHERE"
    focus_empty.empty_display_size = 0.08
    rig_collection.objects.link(focus_empty)
    focus_empty.location = anchor

    if armature is not None and armature.pose:
        for bone_name in ("頭", "Head", "head"):
            if bone_name in armature.pose.bones:
                c = focus_empty.constraints.new("COPY_LOCATION")
                c.target = armature
                c.subtarget = bone_name
                break

    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = focus_empty
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.aperture_blades = 7
    if cam.data.lens < 45.0:
        cam.data.lens = 58.0
    return focus_empty


def configure_creamy_compositor(scene, mood_cfg):
    """
    Build a Blender 5.3 compositing_node_group (with legacy fallback) adding:
      - Restrained Fog Glow (creamy halo on window light, halo, and skin highlights)
      - Subtle warm-highlight / cool-shadow color balance polish
    """
    group_name = f"AiryRT_Compositor_{scene.name}"

    # Blender 5.0+ uses scene.compositing_node_group
    if hasattr(scene, "compositing_node_group"):
        old_ng = bpy.data.node_groups.get(group_name)
        if old_ng is not None:
            bpy.data.node_groups.remove(old_ng)
        nt = bpy.data.node_groups.new(group_name, "CompositorNodeTree")
        if hasattr(nt, "interface"):
            nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositing_node_group = nt
        out_node = nt.nodes.new("NodeGroupOutput")
    else:
        scene.use_nodes = True
        nt = scene.node_tree
        nt.nodes.clear()
        out_node = nt.nodes.new("CompositorNodeComposite")

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.scene = scene
    rl.location = (-400, 0)

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.location = (-120, 0)
    if hasattr(glare, "glare_type"):
        glare.glare_type = "FOG_GLOW"
    if hasattr(glare, "quality"):
        glare.quality = "HIGH"

    # Blender 5.0+ moved Glare parameters to node inputs; support both APIs cleanly.
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = mood_cfg["glare_threshold"]
    elif hasattr(glare, "threshold"):
        glare.threshold = mood_cfg["glare_threshold"]

    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = mood_cfg["glare_strength"]
    elif hasattr(glare, "mix"):
        # Legacy mix in [-1, 1]: -1 = original, 0 = 50/50 -> map strength conservatively
        glare.mix = max(-0.95, min(0.0, -1.0 + mood_cfg["glare_strength"] * 1.2))

    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = mood_cfg["glare_size"]
    elif hasattr(glare, "size"):
        glare.size = mood_cfg["glare_size"]

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.location = (160, 0)
    if hasattr(cb, "correction_method"):
        cb.correction_method = "LIFT_GAMMA_GAIN"
    # Very subtle cool shadows + creamy warm highlights (1–2% tint)
    if hasattr(cb, "lift"):
        cb.lift = (0.99, 0.995, 1.01)
    if hasattr(cb, "gamma"):
        cb.gamma = (1.00, 1.00, 1.00)
    if hasattr(cb, "gain"):
        cb.gain = (1.02, 1.01, 0.99)

    out_node.location = (440, 0)

    nt.links.new(rl.outputs["Image"], glare.inputs[0])
    nt.links.new(glare.outputs[0], cb.inputs["Image"])
    nt.links.new(cb.outputs["Image"], out_node.inputs[0])
    return nt


def apply_airy_raytracing_preset(
    character_mesh_name=None,
    mood="bright_airy",
    engine="CYCLES_GPU",
    quality="preview",
    patch_materials=True,
    enable_dof=True,
    fstop=1.8,
    scene=None,
):
    """
    One-call universal Airy Soft-Light GPU Raytracing preset for any Blender 5.3 scene.
    """
    if mood not in MOOD_PRESETS:
        raise ValueError(f"Unknown mood '{mood}'. Choose from: {list(MOOD_PRESETS.keys())}")

    sc = scene or bpy.context.scene
    mood_cfg = MOOD_PRESETS[mood]

    rt_info = configure_gpu_raytracing(sc, engine=engine, quality=quality)
    configure_creamy_color_management(sc, mood_cfg)

    mesh_obj, armature, anchor, forward, height = find_character_target(sc, character_mesh_name)
    rig_col, lights = build_character_relative_soft_lights(sc, anchor, forward, height, mood_cfg)

    mat_stats = patch_anime_materials_for_airy_rt(mesh_obj) if patch_materials else {}
    focus_empty = configure_bokeh_dof(sc, rig_col, armature, anchor, fstop=fstop) if enable_dof else None
    configure_creamy_compositor(sc, mood_cfg)

    summary = {
        "scene": sc.name,
        "mood": mood,
        "render": rt_info,
        "character": mesh_obj.name if mesh_obj else None,
        "char_height": round(height, 3),
        "lights": list(lights.keys()),
        "materials": mat_stats,
        "dof_target": focus_empty.name if focus_empty else None,
    }
    print("[AiryRT Preset Applied]", summary)
    return summary


if __name__ == "__main__":
    apply_airy_raytracing_preset()
