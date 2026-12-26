---
name: blender-mmd-shorts
description: >-
  End-to-end Blender 5.3+ MMD short-video production workflow for landscape (16:9)
  and portrait (9:16) anime character edits. Use whenever the user asks to import
  a PMX model and VMD motion, analyze mocap density and BPM, align beat-synced
  audio, bake MMD physics, set up cel-shading or universal GPU raytracing lighting
  (Cycles GPU or EEVEE RT), refine facial expressions and eye gaze, build
  dual-aspect scenes and character-locked cameras, render preview stills or final
  videos, or generate clean credit lists.
---

# Blender 5.3+ MMD Short-Video Production Workflow

A distilled, scene-agnostic pipeline for producing 8–20 second anime MMD shorts
(landscape 16:9 and/or portrait 9:16) in **Blender 5.3+** via Python / Blender MCP.

## Core Principles

1. **Align Plan & Preview Before Full Render**
   - Confirm model, motion, music mood, stage concept, and render/lighting style
     with the user before heavy scene setup.
   - Always render fast single-frame previews (35%–50% scale) and inspect them
     visually before running any full animation render.
2. **Respect Asset Licensing & Safe Scene Resets**
   - Read every model/motion `readme` for usage restrictions, IK requirements,
     and required credits.
   - Never call `bpy.ops.wm.read_factory_settings()` via Blender MCP (it disables
     the MCP addon). Clear objects directly or use `read_homefile` with a
     `VIEW_3D` `temp_override`.
3. **Deterministic Audio Slicing**
   - Avoid relying on Blender VSE `frame_offset_start` + `frame_final_start`
     offset math (updating `frame_final_start` resets the offset). Slice the
     target music segment to a standalone `.wav` with `aud`, verify it by ear,
     and place it at `frame_start = 1`.
4. **Clean Credit Lists**
   - Keep credit lists concise, plain-text, free of decorative symbols/emojis,
     and complete (model, motion, stage/assets, music title & artist, shaders/tools,
     and any assistant credit requested by the user).

---

## Production Pipeline

### 1. Asset Inspection & Beat Alignment
- **Model (`.pmx`)**: Extract with proper CJK encoding, inspect textures and
  material slots, and record readme constraints.
- **Motion & Expression (`.vmd`)**: Run
  [`analyze_vmd_bpm.py`](./scripts/analyze_vmd_bpm.py) to check:
  - Motion type (bone density `>= 0.5 kf/frame` indicates dense mocap vs. sparse
    hand-keyed animation).
  - Frame span, camera track presence, active morph list, estimated BPM, and
    accent peak frames.
- **Audio & Tempo Sync**:
  - Slice a complete musical phrase with gentle fade-in/fade-out via `aud` so
    neither the opening transient nor ending beat clips.
  - When song BPM and motion BPM differ slightly, use Blender **Time Remapping**
    (`frame_map_old = song_bpm`, `frame_map_new = motion_bpm`) so 3D motion
    scales smoothly while VSE audio stays at 100% original speed and pitch.

### 2. Import, Rig Cleanup & Physics Baking
- Set scene FPS (typically `30`), `frame_start = 1`, and wrap `mmd_tools` import
  operators in a `VIEW_3D` `temp_override`.
- If the motion readme requires IK off, disable `mmd_ik_toggle`, mute/zero IK
  constraints, and strip any imported VMD fcurves that re-enable IK.
- Bake cloth/hair physics with `CheryStage` (`mmd_detect_paths` -> `mmd_bake`)
  or the user's preferred physics pipeline, and verify the baked physics track
  before shading/camera work.

### 3. Shading, Lighting & GPU Raytracing Strategy
Choose the rendering approach that matches the desired visual style (see
[`blender53_pitfalls.md`](./references/blender53_pitfalls.md) for API details):

- **Option A — Stylized Cel-Shading (EEVEE / `QiLight_MMD`)**
  - Best for crisp 2D-like anime shading, SDF facial shadows, eye-through-bangs,
    outlines, and fast 2K rendering.
  - Keep background emissive elements slightly below the bloom threshold so
    graphic details stay sharp while rim lights and accents glow softly.
- **Option B — Universal Airy Soft-Light GPU Raytracing (Cycles GPU or EEVEE RT)**
  - Best for soft, translucent, high-dynamic-range anime lighting across **any**
    3D or studio scene (sunlit rooms, neutral stages, or dark/night scenes).
  - Run [`apply_airy_raytracing_preset.py`](./scripts/apply_airy_raytracing_preset.py)
    with `engine="CYCLES_GPU"` (auto-selects `OPTIX`/`CUDA`/`HIP`/`METAL`/`ONEAPI`
    + OIDN `RGB_ALBEDO_NORMAL`) or `engine="EEVEE_RT"` (real-time GPU raytracing)
    and select a scene-adaptive `mood` (`bright_airy` | `neutral_studio` | `night_glow`):
    - Anchors a character-scaled 3-point soft light rig (large soft key,
      glossy-hidden bounce fill to keep shadows clean in any environment, and
      soft separation rim).
    - Applies `AgX` low-contrast highlight roll-off, subtle skin SSS & cloth
      sheen, Cycles PMX Z-fighting cleanup, eye-locked shallow DOF, and a
      Blender 5.3 `compositing_node_group` `FOG_GLOW` pass.
- **Option C — Stylized Cycles Raytracing (`CyclesTooner` + Cycles GPU)**
  - Best when cel-shaded characters must sit inside physically reflective
    mirror, water, or neon GI stages.
  - Always switch Cycles to GPU and strip coplanar `alpha == 0` blush and
    flipped-backface `+` meshes via non-destructive Geometry Nodes to prevent
    Cycles Z-fighting.

### 4. Facial Acting & Natural Material Details
- **Morph Audit**: Always diff imported VMD morph names against
  `mesh.data.shape_keys` and remap or replace missing morphs.
- **Restrained Acting**: Favor nuanced, music-appropriate morph weights over
  extreme `1.0` spikes; sync subtle mouth shapes to vocals if applicable.
- **Eye Gaze Control (`両目`)**: Clear stale forward-stare curves on `目.R`/`目.L`
  and drive `両目` in bone-local space for natural camera contact or intentional
  gaze direction.
- **Optical Blush (`颜赤`)**: Avoid flat `Emission` blush (looks pasted on). Use
  optical multiplication via `ShaderNodeBsdfTransparent` (`surface_render_method = 'BLENDED'`)
  so blush blends with underlying skin lighting.

### 5. Dual-Aspect Staging & Character-Locked Camera
- **Independent Portrait Scene**: Never blindly center-crop a wide 16:9 stage
  into 9:16 if background elements get clipped. Build a dedicated
  `Scene_Portrait_9x16` with portrait-balanced framing, cloned Blender 5.3
  `compositing_node_group` (repointing `CompositorNodeRLayers.scene`), and copied
  View Layer AOVs.
- **Zero-Stretch Plane/Card Mapping**: When placing rendered character cutouts
  or graphics on planes with different aspect ratios, compensate UV scale by
  `uv_scale_y = uv_scale_x * (A_img / A_card)`.
- **Comfortable Rhythmic Camera**:
  - Track the character's upper torso (`上半身2`) with soft `COPY_LOCATION`
    damping so the subject stays centered without jerky motion.
  - Prefer smooth multi-beat camera arcs, minimal roll, and subtle focal-length
    pulses on downbeats over high-frequency shaking.
  - Check closest beat frames to ensure clean headroom for hair and accessories.

### 6. Preview Verification, Final Render & Delivery
- Inspect preview stills across key poses/lighting beats before full rendering.
- Render secondary scenes via CLI using `-S "<SceneName>"` together with
  `bpy.context.window.scene = sc` before `bpy.ops.render.render(animation=True)`.
- Verify `scene.use_audio = True`, video/audio codec settings, output duration,
  and deliver any requested covers plus a clean plain-text credit list.

---

## Bundled References & Scripts
- Blender 5.3 API pitfalls, math formulas, and shader/lighting reference:
  [`references/blender53_pitfalls.md`](./references/blender53_pitfalls.md)
- VMD mocap density, morph audit, and BPM/peak analyzer:
  [`scripts/analyze_vmd_bpm.py`](./scripts/analyze_vmd_bpm.py)
- Universal scene-adaptive Airy Soft-Light GPU Raytracing preset:
  [`scripts/apply_airy_raytracing_preset.py`](./scripts/apply_airy_raytracing_preset.py)
