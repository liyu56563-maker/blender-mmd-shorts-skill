# Blender 5.3 MMD Technical Reference & Pitfalls

Battle-tested fixes and exact code patterns discovered across Blender 5.3.1,
`mmd_tools`, `CheryStage v2.0.0`, `QiLight_MMD 1.4.2`, and `CyclesTooner v1.29.0`.

---

## 1. Blender MCP & Context Safety

- **Never call `bpy.ops.wm.read_factory_settings()`** — it resets user
  preferences and kills the Blender MCP addon connection. Clear objects directly
  with `bpy.data.objects.remove(obj, do_unlink=True)` or use
  `bpy.ops.wm.read_homefile(use_empty=True)` followed by a `VIEW_3D` override.
- **`mmd_tools` requires a `VIEW_3D` context override** when called from MCP:
  ```python
  def get_view3d_override():
      for win in bpy.context.window_manager.windows:
          for area in win.screen.areas:
              if area.type == 'VIEW_3D':
                  for reg in area.regions:
                      if reg.type == 'WINDOW':
                          return {'window': win, 'screen': win.screen, 'area': area, 'region': reg}
  ```
- **Windows PowerShell 5.1**: Avoid complex nested quotes in inline `python -c`;
  write small `.py` scripts to disk and execute them cleanly.

---

## 2. Blender 5.3 API Changes to Remember

| Area | Pitfall | Correct Blender 5.3 Pattern |
| :--- | :--- | :--- |
| Audio playback | Confusing `use_audio` with old `use_audio_mute` | `scene.use_audio = True` means **Play audio**; set `scene.sync_mode = 'AUDIO_SYNC'`. |
| VSE strips | `scene.sequence_editor.sequences` deprecated; empty collection is falsy | `strips = se.strips if hasattr(se, "strips") else se.sequences` |
| VSE sound trim | Setting `frame_offset_start` then `frame_final_start = 1` resets offset to `0`! | Slice the exact segment to a standalone `.wav` via `aud.Sound(path).limit(t0, t1).fadein().fadeout()` and load at `frame_start = 1, offset = 0`. |
| Layered Actions | Legacy `action.fcurves` fails on layered actions | Iterate `for layer in act.layers: for strip in layer.strips: for cb in strip.channelbags: for fc in cb.fcurves:` |
| Compositor | `scene.node_tree` moved | Use `scene.compositing_node_group`. When duplicating scenes, `.copy()` the compositor node group and set `n.scene = new_scene` on every `CompositorNodeRLayers` node! |
| View Layer AOVs | `vl.aovs.new()` throws `AttributeError` | Use `na = dst_vl.aovs.add(); na.name = aov.name; na.type = aov.type`, then `dst_vl.update_render_passes()`. |
| EEVEE transparency | Legacy `material.blend_method` | Set `material.surface_render_method = 'BLENDED'`. |
| `NORMAL_EDIT` | `'MIX'` fails | Use `mix_mode = 'COPY'`. |
| `CompositorNodeGlare` | `.glare_type` attribute removed in Blender 5.3 | Use Title Case menu socket inputs: `node.inputs['Type'].default_value = 'Fog Glow'` (or `'Streaks'`), `inputs['Quality'].default_value = 'High'`. |
| Cycles SSS on PMX heads | Default `RANDOM_WALK` creates dark blotches on hollow thin heads | Always set `bsdf.subsurface_method = 'BURLEY'` (Christensen-Burley) on PMX skin & hair. |
| Secondary scene CLI render | Switching scene only in script can freeze on frame 1 | Launch CLI with `-S "<SceneName>"` AND set `bpy.context.window.scene = sc` before `bpy.ops.render.render(animation=True)`. |

---

## 3. Time Remapping + Audio Beat Sync Math

When syncing a motion at $B_{\text{motion}}$ BPM (e.g., 137 BPM) to a song at
$B_{\text{song}}$ BPM (e.g., 131 BPM):

```python
scene.render.frame_map_old = 131  # song BPM
scene.render.frame_map_new = 137  # motion BPM
# Total wall-clock frames = round(orig_frames * 137 / 131)
```

- **Audio stays at 100% original speed and pitch** (VSE evaluates wall-clock time).
- **3D keyframes** (camera, expressions, blush, gold ring, splice panels) placed
  at wall-clock target frame $F_{\text{wall}}$ must be keyed at:
  $$F_{\text{key}} = F_{\text{wall}} \times \frac{\text{frame\_map\_old}}{\text{frame\_map\_new}}$$

---

## 4. Shader Pipelines Compared

### A. `QiLight_MMD 1.4.2` (Recommended Default — EEVEE)
- Repo: `https://github.com/FAnGb114/qilight-mmd`
- Install via `bpy.ops.extensions.package_install_files(filepath=zip_path, repo='user_default', enable_on_install=True)`.
- Apply: Select character mesh in `OBJECT` mode -> `bpy.ops.qilight.apply()`.
- Verified atmospheric cel-shading preset ("Goldilocks" balance):
  - `az = -56.0`, `el = 24.0`, `cut = 0.14`, `soft = 0.085`, `shade = 0.88`
  - `rim = 0.68`, `bloom = 0.35`, `threshold = 0.72`, `spread = 0.75`
  - `edge_gain = 0.90`, `edge_width = 2`, `see = 0.48` (eye-through-bangs)
  - `sat = 1.08`, `gain = 1.04`
  - Shadow multiply tints (RGBA 4-tuples!):
    - `t_skin = (0.94, 0.72, 0.74, 1.0)` (warm rosy-peach)
    - `t_hair = (0.56, 0.65, 0.92, 1.0)` (cool lavender-ice)
    - `t_cloth = (0.48, 0.56, 0.84, 1.0)` (deep sapphire-indigo)
    - `t_metal = (0.72, 0.66, 0.54, 1.0)` (warm antique gold)

### B. `CyclesTooner v1.29.0` (Alternative — Cycles CUDA/OptiX)
- Ideal when realistic mirror/water reflections or neon GI are central.
- **Z-Fighting Fix (Critical)**: PMX models often contain coplanar `颜赤` (alpha=0)
  and flipped-backface `+` duplicate faces (`髮+`, `服+`) that render black/speckled
  in Cycles. Add a non-destructive Geometry Nodes modifier deleting faces assigned
  to unused `alpha == 0` blush or `+` backface slots, or disable backface culling
  properly.

---

## 5. Natural Optical-Multiply Blush (`颜赤`)

When `颜赤` starts at `alpha = 0`, `QiLight_MMD` replaces it with a pure
`Transparent BSDF`. Re-enable it **without** a sticker-like emission look by
multiplying skin color optically through `ShaderNodeBsdfTransparent`:

- `TexImage(颜赤.tga).Alpha` -> `Math(POWER, 1.15)` -> `Math(MULTIPLY, Blush_Strength)`
- `MixRGBA(Factor = result, A = (1, 1, 1, 1), B = (1.0, 0.48, 0.54, 1.0))`
- `Transparent BSDF(Color = MixRGBA.Result)` -> `Material Output.Surface`
- Set `material.surface_render_method = 'BLENDED'`.
- Recommended `Blush_Strength` range: `0.44` (subtle) to `0.70` (clearly shy).

---

## 6. Shy Eye Gaze Aversion (`両目`) Local-Space Rotation

1. Clear stale VMD fcurves on `pose.bones["目.R"]` and `pose.bones["目.L"]` and
   reset their local rotations to identity.
2. Convert desired world-space yaw (left/right) and pitch (down/up) into `両目`'s
   bone-local Euler space:
   ```python
   m_local = pb_eyes.bone.matrix_local.to_3x3()
   q_world = Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), 'XYZ').to_quaternion()
   pb_eyes.rotation_euler = (m_local.transposed() @ q_world.to_matrix() @ m_local).to_euler('XYZ')
   ```
3. Sweet spot for bashful gaze avoidance: `yaw = ±13°..17°`, `pitch = +4°..6°`
   (slightly downward), punctuated by brief 4–6 frame nervous peeks near `±2°`.

---

## 7. 2.5D Spliced Collage Zero-Stretch UV Formula

When cropping a portrait render of aspect ratio $A_{\text{img}} = W_{\text{img}} / H_{\text{img}}$
(e.g., `900 / 1200 = 0.75`) onto a 2.5D card of aspect ratio $A_{\text{card}} = w / h$:

```python
uv_scale_y = uv_scale_x * (A_img / A_card)
uv_off_x = (1.0 - uv_scale_x) * 0.5
uv_off_y = center_v - uv_scale_y * 0.5
```

Keep card/backdrop Emission Strength (`~0.61`) below `QiLight_MMD`'s bloom
threshold (`0.72`) so typography and card borders stay razor-sharp while additive
atmospheric light shafts (`Strength 0.33–0.86`) and rim lights bloom softly.
