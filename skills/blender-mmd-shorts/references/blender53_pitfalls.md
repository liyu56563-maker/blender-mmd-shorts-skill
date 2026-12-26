# Blender 5.3+ MMD Technical Reference & Pitfalls

Distilled Blender 5.3 API fixes, universal math formulas, and reusable shader /
GPU raytracing reference patterns for MMD workflows (`mmd_tools`, `CheryStage`,
`QiLight_MMD`, `CyclesTooner`, and native Cycles GPU / EEVEE RT).

---

## 1. Blender MCP & Context Safety

- **Never call `bpy.ops.wm.read_factory_settings()`** — it resets preferences
  and disconnects the Blender MCP addon. Clear objects directly with
  `bpy.data.objects.remove(obj, do_unlink=True)` or use
  `bpy.ops.wm.read_homefile(use_empty=True)` with a `VIEW_3D` override.
- **`mmd_tools` operators require a `VIEW_3D` context override** under MCP:
  ```python
  def get_view3d_override():
      for win in bpy.context.window_manager.windows:
          for area in win.screen.areas:
              if area.type == 'VIEW_3D':
                  for reg in area.regions:
                      if reg.type == 'WINDOW':
                          return {'window': win, 'screen': win.screen, 'area': area, 'region': reg}
  ```
- **Windows PowerShell**: Avoid complex nested quotes in inline `python -c`;
  write small `.py` scripts to disk and execute them cleanly.

---

## 2. Blender 5.3 API Pitfalls

| Area | Pitfall | Correct Blender 5.3 Pattern |
| :--- | :--- | :--- |
| Audio playback | Confusing `use_audio` with legacy `use_audio_mute` | `scene.use_audio = True` enables audio playback; set `scene.sync_mode = 'AUDIO_SYNC'`. |
| VSE strips | `scene.sequence_editor.sequences` deprecated; empty collection is falsy | `strips = se.strips if hasattr(se, "strips") else se.sequences` |
| VSE sound trim | Setting `frame_offset_start` then `frame_final_start = 1` resets offset to `0` | Slice the segment to a standalone `.wav` via `aud.Sound(path).limit(t0, t1).fadein().fadeout()` and load at `frame_start = 1`. |
| Layered Actions | Legacy `action.fcurves` fails on layered actions | Iterate `for layer in act.layers: for strip in layer.strips: for cb in strip.channelbags: for fc in cb.fcurves:` |
| Compositor | `scene.node_tree` replaced by node-group data-block | Use `scene.compositing_node_group`. When duplicating scenes, `.copy()` the group and retarget `n.scene = new_scene` on every `CompositorNodeRLayers` node. |
| View Layer AOVs | `vl.aovs.new()` raises `AttributeError` | Use `na = dst_vl.aovs.add(); na.name = aov.name; na.type = aov.type`, then `dst_vl.update_render_passes()`. |
| EEVEE transparency | Legacy `material.blend_method` | Set `material.surface_render_method = 'BLENDED'`. |
| `NORMAL_EDIT` | `'MIX'` fails | Use `mix_mode = 'COPY'`. |
| Secondary scene CLI render | Switching scene only in script can freeze on frame 1 | Pass `-S "<SceneName>"` to CLI AND set `bpy.context.window.scene = sc` before `bpy.ops.render.render(animation=True)`. |

---

## 3. Time Remapping + Audio Beat Sync Math

When aligning a motion at $B_{\text{motion}}$ BPM to a track at $B_{\text{song}}$ BPM:

```python
scene.render.frame_map_old = song_bpm
scene.render.frame_map_new = motion_bpm
# Wall-clock frame count = round(orig_frames * motion_bpm / song_bpm)
```

- **Audio keeps 100% original speed and pitch** (VSE evaluates wall-clock time).
- **3D keyframes** (camera, expressions, lights, props) intended for wall-clock
  frame $F_{\text{wall}}$ must be keyed at:
  $$F_{\text{key}} = F_{\text{wall}} \times \frac{\text{frame\_map\_old}}{\text{frame\_map\_new}}$$

---

## 4. Shading & GPU Raytracing Pipelines

### A. Stylized Cel-Shading (`QiLight_MMD` — EEVEE)
- Select character mesh in `OBJECT` mode -> `bpy.ops.qilight.apply()`.
- Provides facial SDF shadows, eye-through-bangs (`see`), crisp outlines, rim
  lighting, and fast 2K rendering.
- Keep shadow multiply tints (`t_skin`, `t_hair`, `t_cloth`, `t_metal`) as
  4-component RGBA tuples tuned to the character and scene palette, and keep
  background Emission slightly below the bloom `threshold` so details stay crisp.

### B. Universal Airy Soft-Light GPU Raytracing (`scripts/apply_airy_raytracing_preset.py`)
- Designed to produce soft, translucent anime lighting across **any** scene via
  character-anchored lighting and adaptive mood profiles:
  - **GPU Backend Auto-Selection**:
    - `engine="CYCLES_GPU"`: Probes `OPTIX` > `CUDA` > `HIP` > `METAL` > `ONEAPI`
      (CPU fallback only if no GPU exists), sets `diffuse_bounces = 5`,
      `transparent_max_bounces = 12` (prevents stacked MMD lashes/hair/blush from
      turning black), and enables `OPENIMAGEDENOISE` (`RGB_ALBEDO_NORMAL`).
    - `engine="EEVEE_RT"`: Enables `scene.eevee.use_raytracing = True` with
      raytracing denoising for fast GPU reflections and GI.
  - **Character-Relative 3-Point Soft Rig**: Scaled automatically from character
    height and anchored to head/chest orientation (`AiryRT_WindowKey` large soft
    key, `AiryRT_BounceFill` with `visible_glossy = False` to keep shadows clean
    without cluttering eye catchlights, and `AiryRT_SoftRim` separation light).
  - **Scene Moods**:
    - `bright_airy`: High-key bright interiors / sunlit environments.
    - `neutral_studio`: Balanced airy portrait for graphic / 2.5D / studio stages.
    - `night_glow`: Soft luminous character separation inside dark or neon scenes.
  - **Color, Materials & Post**: `AgX` (`Low Contrast`), subtle skin SSS
    (`Subsurface Weight ~0.22`, `RANDOM_WALK_SKIN`), elevated cloth `Sheen`
    (`~0.65`), eye-locked shallow DOF, and Blender 5.3 `compositing_node_group`
    restrained `FOG_GLOW`.

### C. Stylized Cycles Raytracing (`CyclesTooner` — Cycles GPU)
- Use when cel-shaded characters require physically accurate mirror, water, or
  emissive GI reflections.
- Always configure Cycles to use GPU (`OPTIX` / `CUDA` / `HIP` / `METAL` /
  `ONEAPI`) rather than CPU.
- **Cycles PMX Z-Fighting Fix (Critical)**: Coplanar unused blush (`alpha == 0`)
  and flipped-backface `+` duplicate slots cause black/speckled artifacts in
  Cycles. Strip those faces non-destructively with a Geometry Nodes
  `DeleteGeometry` modifier keyed on `MaterialIndex`.

---

## 5. Optical-Multiply Blush (`颜赤`)

Avoid flat `Emission` for blush (creates a pasted sticker look). Multiply skin
color optically through `ShaderNodeBsdfTransparent`:

- `TexImage(blush).Alpha` -> `Math(POWER, 1.15)` -> `Math(MULTIPLY, strength)`
- `MixRGBA(Factor = result, A = (1, 1, 1, 1), B = (1.0, 0.48, 0.54, 1.0))`
- `Transparent BSDF(Color = MixRGBA.Result)` -> `Material Output.Surface`
- Set `material.surface_render_method = 'BLENDED'`.

---

## 6. Eye Gaze (`両目`) Local-Space Rotation

1. Clear stale VMD fcurves on `pose.bones["目.R"]` and `pose.bones["目.L"]` and
   reset their local rotations to identity.
2. Convert desired world-space yaw and pitch into `両目`'s bone-local space:
   ```python
   m_local = pb_eyes.bone.matrix_local.to_3x3()
   q_world = Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), 'XYZ').to_quaternion()
   pb_eyes.rotation_euler = (m_local.transposed() @ q_world.to_matrix() @ m_local).to_euler('XYZ')
   ```

---

## 7. Zero-Stretch Aspect UV Formula

When mapping an image/render of aspect ratio $A_{\text{img}} = W_{\text{img}} / H_{\text{img}}$
onto a plane/card of aspect ratio $A_{\text{card}} = w / h$:

```python
uv_scale_y = uv_scale_x * (A_img / A_card)
uv_off_x = (1.0 - uv_scale_x) * 0.5
uv_off_y = center_v - uv_scale_y * 0.5
```
