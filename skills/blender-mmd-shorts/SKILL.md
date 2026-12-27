---
name: blender-mmd-shorts
description: >-
  End-to-end Blender 5.3 MMD short-video (8-20s) production workflow for Bilibili
  and Douyin/TikTok anime character edits (Genshin Impact, Honkai: Star Rail, etc.).
  Use whenever the user asks to import a PMX model, find/analyze mocap VMD motions
  and beat-synced BGM, bake physics with CheryStage, apply 3D-to-2D cel-shading
  (QiLight_MMD or CyclesTooner), design 2.5D editorial/spliced backgrounds, tune
  subtle shy/expressive facial acting and eye gaze, build dual 16:9 + 9:16
  character-locked beat-groove cameras, render 2K/4K outputs, or generate clean
  credit lists (借物表) and covers.
---

# Blender 5.3 MMD Short-Video Production Workflow

A proven, repeatable pipeline for creating high-craft 8–20 second anime MMD shorts
(both 16:9 Bilibili landscape and 9:16 Douyin portrait) in **Blender 5.3+** using
`mmd_tools`, `CheryStage`, `QiLight_MMD` (or `CyclesTooner`), and Python/MCP automation.

## Core Principles & Hard Rules

1. **Plan First, Preview Before Rendering**:
   - Confirm model, motion, music style, background concept, and shader choice with
     the user before heavy Blender work.
   - Always render **fast single-frame preview stills** (35%–50% scale PNGs) and
     **visually inspect every preview via `read_file`** before ever launching a
     full video render. Never render final MP4s until the user approves framing,
     expressions, lighting, and audio sync.
2. **Respect Model & Motion Rules**:
   - Read every model/motion `readme` (`禁止R18`, `禁止商用`, `禁止二配`, IK
     toggles, morph mappings, required credits).
   - Never use `bpy.ops.wm.read_factory_settings()` via Blender MCP (it disables
     the MCP addon and drops the connection). Clear scene objects manually or use
     `read_homefile` with a `VIEW_3D` `temp_override`.
3. **Verify Audio By Ear**:
   - Never rely on Blender VSE `frame_offset_start` + `frame_final_start` math
     alone (setting `frame_final_start` resets `frame_offset_start`). Always slice
     the exact chorus/drop into a standalone `.wav` via `aud.Sound(...).limit()`,
     **listen to it directly via `read_file`**, and place it at `frame_start = 1`.
4. **Concise Plain-Text Credit Lists (借物表)**:
   - Keep credits concise (author/tool names only, no verbose parenthetical URLs
     or commentary), **zero emojis or decorative symbols**, explicitly include the
     **music title & artist**, and always credit **"由 Gemini 4 Neon 辅助完成"**
     (or the user's requested assistant credit).

---

## Step-by-Step Production Pipeline

### Phase 1: Asset Discovery, Inspection & Pre-Flight
1. **Model (`.pmx`)**:
   - Extract archives with proper CJK encoding; read `readme` for licensing rules.
   - Check included textures (`颜`, `颜赤` blush, `目`, `髮`, `体`, `肌`).
2. **Motion & Expression (`.vmd`)**:
   - Run [analyze_vmd_bpm.py](./scripts/analyze_vmd_bpm.py) on the VMD(s) to check:
     - **True mocap vs. hand-keyed**: bone keyframe density `>= 0.5 kf/frame`
       confirms optical/inertial mocap.
     - **Frame range, camera presence (`cam > 0`), morph count, and exact BPM +
       accent peak frames**.
   - Check the distribution page (use `browser` subagent for Vue SPAs like
     `aplaybox.com`) for author notes (e.g., **disable all IK**, custom morph names).
3. **Music & BPM Sync**:
   - Match the user's preferred vibe (e.g., viral Douyin/K-pop punchy beats or
     royalty-free NCS electronic tracks — avoid harsh heavy metal/distortion when
     pairing with cute/stylish character edits).
   - Detect the exact chorus drop millisecond using RMS energy jump on a mono
     probe WAV via Blender `aud`.
   - Slice a clean, complete-phrase WAV (`fadein` 0.08s, `fadeout` 0.35–0.40s) so
     neither the opening word nor the closing beat is clipped, and verify by ear
     with `read_file`.
   - If song BPM differs slightly from motion BPM (e.g., 131 BPM vs. 137 BPM),
     use Blender **Time Remapping** (`frame_map_old = song_bpm`,
     `frame_map_new = motion_bpm`) so 3D animation scales seamlessly while audio
     stays 100% original pitch and speed.

### Phase 2: Import, IK Handling & Physics Baking
1. **Import PMX & VMD**:
   - Set `fps = 30`, `frame_start = 1`, `frame_current = 1`.
   - Wrap `bpy.ops.mmd_tools.import_model` and `import_vmd` in a `VIEW_3D`
     `temp_override`.
   - If the motion requires IK off, mute & zero all `IK` pose constraints and set
     `mmd_ik_toggle = False` both before and after VMD import, and strip any VMD
     fcurves that re-enable IK.
2. **Bake Physics (`CheryStage v2.0.0`)**:
   - Select the armature, run `bpy.ops.chery.mmd_detect_paths()`, then
     `bpy.ops.chery.mmd_bake()` (modal async; verify the `CheryStage 物理层` NLA
     track appears before proceeding).

### Phase 3: Look-Dev Shading (三渲二 / 半写实手办 PBR) & Natural Facial Acting
1. **Choose Shader Pipeline** (pick based on target style):
   - **Preset A — Pure Anime Cel-Shading (`QiLight_MMD 1.4.2`, Blender 5.3 + EEVEE)**:
     Select character mesh -> `bpy.ops.qilight.apply()`. Best for crisp 2D anime
     PV / magazine styles: instant Genshin facial SDF shadows, eye-through-bangs
     (`see = 0.45–0.50`), crisp outlines, rim glow, and ultra-fast 2K/4K renders.
     See [blender53_pitfalls.md](./references/blender53_pitfalls.md).
   - **Preset B — Semi-Realistic PBR Figurine (`Cycles OptiX + AgX Punchy`)**:
     Best for dark-stage Bilibili/Douyin PVC-figurine aesthetics (no black
     outlines, warm Burley SSS porcelain skin, woven satin micro-bump + smart
     gold-trim metallic mask, teal-orange rim lights, f/1.4 6-blade hexagonal
     LED bokeh, Fog Glow & Star Streaks). Runs ~5s/frame @ 1080×1920 on RTX 5060.
     See [pbr_figurine_cycles.md](./references/pbr_figurine_cycles.md).
   - **Preset C — Stylized Cycles (`CyclesTooner`, Cycles CUDA/OptiX)**:
     Best for neon mirror stages blending cel-shading with realistic reflections.
2. **Fix Morph Mismatches & Direct Subtle Expressions**:
   - Always diff `表情.vmd` morph names against `mesh.data.shape_keys`! Official
     HoYoverse models frequently lack custom morphs like `もぐもぐ口` / `口上` / `倒ω`.
   - Keep anime expressions **restrained and nuanced** (avoid extreme `1.0` shock
     or fierce `怒り` V-brows unless explicitly requested):
     - **Bashful / Shy furrowed brows (害羞微皱眉，无倒八眉)**: `恥ずかしい`
       (`0.88–1.0`) + `困る` (`0.68–0.84`) + `下眼上` (`0.22–0.32`) + `怒り = 0.0`.
     - **Delicate lyric-synced mouth open/close**: soft `あ/い/う/え/お`
       (`0.15–0.42`) keyed on vocal syllables.
     - **Shy eye gaze aversion (`両目`)**: clear stale forward-stare fcurves on
       `目.R`/`目.L` and animate `両目` (`13°–17°` sideways yaw, `4°–6°` downward
       pitch) with quick nervous peeks back at camera.
3. **Natural Watercolor Blush (`颜赤`)**:
   - Never use flat `Emission` for blush (creates a fake sticker look).
   - Wire `颜赤.tga` Alpha into an **Optical Multiply `ShaderNodeBsdfTransparent`**
     (`mix((1,1,1), (1.0, 0.48, 0.54), alpha^1.15 * strength)` with `strength = 0.44–0.70`)
     so blush melts naturally into the lit & SDF-shaded skin underneath.

### Phase 4: 2.5D Layered Stage & Atmospheric Lighting
1. **2.5D Editorial / Spliced Collage Background**:
   - Generate bespoke clean 16:9 and 9:16 graphic posters with `image-generator`
     (keep center open with zero people; use simple crisp English typography or
     add Chinese vector text in Blender).
   - Render 3 transparent close-ups of the character's own expressions and splice
     them into staggered duotone 2.5D cards behind her using the **zero-stretch UV
     formula** (`uv_scale_y = uv_scale_x * A_img / A_card`).
   - **Never share a horizontal left/right splice with 9:16 portrait**: build a
     dedicated `Scene_Portrait_9x16` with vertical magazine-cover layout (top &
     bottom horizontal eye-strips + tight shoulder cards) so 100% of graphics stay
     visible in vertical viewports.
2. **Balanced Atmospheric Lighting (氛围光)**:
   - Set poster/card Emission slightly below the bloom threshold (`Strength ~0.61`,
     `q.threshold = 0.72`) so graphic lines stay sharp while highlights glow.
   - Layer soft additive (`Transparent + Emission`) diagonal light shafts, a
     radial backlight aura behind the character, warm/cool corner lens washes,
     subtle drifting bokeh motes, and shallow camera DOF (`f/2.4–2.8`).
   - Tune `QiLight_MMD` shadow tints (`t_skin` warm rose-peach, `t_hair` cool
     lavender-blue, `t_cloth` deep sapphire-indigo) + balanced rim (`0.68`) &
     bloom (`0.35`).

### Phase 5: Character-Locked Beat-Groove Camera
1. **Lock Character Center (`人物定格`)**:
   - Constrain `CamTarget` to `上半身2` via `COPY_LOCATION` (`use_x=True,
     use_y=True, use_z=False`, `influence=0.85`).
   - Attach camera to a `TRACK_TO` parent rig (`GrooveRig`).
2. **Zero-Dizziness Rhythmic Groove (`律动不晕`)**:
   - Avoid rapid left-right zigzag or heavy roll on every beat!
   - Use slow graceful positional arcs over 4-beat phrases, ultra-gentle roll
     (`<= ±0.55°`), and crisp subtle **axial focal-length pulses** (`+1.1–1.8mm`
     on main downbeats, returning smoothly in 6 frames).
   - Always check headroom on max close-up beat frames so hair ornaments/horns
     never touch the top border.

### Phase 6: Final Render, Partial Fix Splice, Covers & Credit List
1. **Dual-Scene & 60fps Rendering**:
   - Verify `Scene_Portrait_9x16` has its own duplicated `compositing_node_group`
     pointing `CompositorNodeRLayers.scene` to `Scene_Portrait_9x16`, plus copied
     View Layer AOVs (`dst_vl.aovs.add()`).
   - For **60fps** conversion from a 30fps time-remapped scene, double
     `frame_map_new` (`131 -> 274`) and `frame_end` (`285 -> 570`) and re-add the
     `.wav` strip so duration and BPM lock stay 100% identical.
   - Render headless via CLI with `-S "<SceneName>"` + `bpy.context.window.scene`
     + `bpy.ops.render.render(animation=True)` to avoid frame-1 freeze.
   - **Partial Opening Fix + VSE Splice**: If a localized glitch (e.g., inverted
     VMD knee twist `ひざ.L`/`ひざ.R` in opening frames `1..46`) is spotted after
     rendering, fix only those keyframes (SLERP-blending smoothly into the
     untouched frame), re-render **only** frames `1..100` to lossless PNGs, and
     overlay them on Channel 2 over the original MP4 (Channel 1) + clean WAV
     (Channel 3) in a clean VSE scene (`view_transform = 'Standard'`).
2. **Covers & Credits**:
   - Export **clean title-free half-body close-up covers** (16:9 `2560×1440`,
     4:3 `2048×1536`, 9:16 `1440×2560`) as both `.jpg` (quality 96) and `.png`
     — or add crisp Noto Sans SC magazine titles if the user explicitly asks.
   - Generate plain-text `借物表.txt` (concise author names only, song title
     included, zero emojis, noting assistant credit).

---

## References & Scripts
- Technical gotchas, Blender 5.3 API quirks, and `QiLight_MMD` presets:
  [blender53_pitfalls.md](./references/blender53_pitfalls.md)
- Semi-realistic PBR figurine look (`Cycles OptiX`, Burley SSS, teal-orange rims,
  6-blade hexagonal bokeh, Blender 5.3 Glare):
  [pbr_figurine_cycles.md](./references/pbr_figurine_cycles.md)
- VMD mocap density, morph audit, and BPM/beat detector:
  [analyze_vmd_bpm.py](./scripts/analyze_vmd_bpm.py)
