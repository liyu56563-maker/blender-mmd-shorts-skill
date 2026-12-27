# Cycles Semi-Realistic PBR Figurine Rendering Preset (Blender 5.3)

A battle-tested **2.5D semi-realistic PVC figurine / high-end Bilibili PBR**
look (inspired by dark-stage teal-and-orange anime MMD renders with porcelain
SSS skin, fine woven dress fabric, sparkling metal glints, and 6-blade hexagonal
LED bokeh). Runs cleanly on **Cycles OptiX GPU (~5s/frame @ 1080×1920 on RTX 5060)**.

---

## 1. Engine, Color Management & Cycles Mesh Fixes

- **Engine**: `CYCLES` with `OPTIX` (or `CUDA`) GPU + Adaptive Sampling
  (`96–112 samples`, `adaptive_threshold = 0.012–0.015`, `OPTIX` denoiser).
- **Color Management**: `view_transform = 'AgX'`, `look = 'AgX - Punchy'`,
  `exposure = 0.08`.
- **Zero Outlines**: Remove all toon/solidify modifiers (including `QiLight`
  outline Geometry Nodes) — rim lights define the silhouette.
- **Critical PMX Cycles Mesh Fixes**:
  1. **Use `subsurface_method = 'BURLEY'` (Christensen-Burley)** on every
     `Principled BSDF` with SSS. **Never use `RANDOM_WALK`** on thin hollow PMX
     anime heads/hair — rays shoot into the interior mouth/skull and cause dark
     brown/black blotches across the face.
  2. **Coplanar Blush & Duplicate Backfaces (Geometry Nodes)**:
     - Delete `+` inverted-hull outline slots (`髮+`) and unused overlays (`星目`).
     - Keep `颜赤` (it has its own UV map!) and push ONLY its faces outward along
       face normal by **`+0.0006m` (`0.6 mm`)** using `Set Position` -> **zero
       Z-fighting while preserving exact native cheek blush placement**.
  3. **Low-Poly Shadow Terminator Fix**: On low-poly game shoulders/thighs, set
     `mesh.cycles.shadow_terminator_offset = 0.15` (and optional Subdivision
     Level 1) to remove faint faceted shadow triangles.
  4. **Exact Base Texture Lookup**: Always read the original `mmd_tools` node
     literally named `"mmd_base_tex"` on `_ql_src` (or direct PMX material) — do
     not pick the first arbitrary `TEX_IMAGE` node (Genshin atlases often map
     eyes/garters onto `髮.png` or `体.png`).

---

## 2. Five-Tier Figurine Material Recipe

| Part | Key Shader Strategy & Verified Parameters |
| :--- | :--- |
| **Face (`颜`, `颜2`)** | `Hue/Sat` (`Sat 1.18`, `Val 1.07`) + warm peach multiply (`(1.0, 0.89, 0.85)`, `Fac 0.35`) so AgX never looks gray; `Burley SSS` (`Weight 0.38`, `Scale 0.013`, `Radius (1.0, 0.36, 0.28)`); `Roughness 0.50`, `Specular 0.25`; gentle `Emission Strength 0.16` (keeps anime face clean & smooth). |
| **Body Skin (`肌`, `肌2`)** | `Sat 1.22`, warm peach multiply (`Fac 0.42`) + `Ambient Occlusion` (`Dist 0.055`, `Fac 0.20`); `Burley SSS` (`Weight 0.42`, `Scale 0.016`, `Radius (1.0, 0.32, 0.24)`); `Roughness 0.42`, `Coat Weight 0.10`, `Emission 0.06`. |
| **Blush (`颜赤`)** | Optical Multiply `Transparent BSDF`: `Alpha^1.15 * 0.62` mixing `(1,1,1)` -> `(1.0, 0.42, 0.48)`, offset `+0.6mm` along normal. |
| **Eyes (`目`, `白目`)** | `Sat 1.35`, `Emission Strength 0.55` (vibrant jewel glow in dark stage); keep **`Coat Weight <= 0.15`, `Roughness 0.18`** so large frontal softboxes do NOT reflect across one iris and turn it milky! |
| **Hair (`髮`)** | `Sat 1.18`, `Val 0.96`; fine anisotropic strand bump (`UV -> Mapping(55,6,6) -> Noise(3.2) -> Bump(0.06)`); `Anisotropic 0.65`, `Burley SSS 0.24`; keep **`Roughness 0.42`, `Coat Weight 0.05`, `Emission 0.02`** to prevent blown-out white crown highlights! |
| **Dress Fabric (`体上/体下/裙/后结/前摆`)** | `AO` (`Dist 0.07`, `Fac 0.35`) + fine woven satin micro-bump (`Noise Scale 320, Detail 6 -> Bump 0.13`) + `Sheen 0.48` + **smart gold-trim metallic mask** (`(R - B) * R` through ColorRamp `0.14..0.30` driving `Metallic 0..0.90` and `Roughness 0.48..0.15`). Wire `Alpha` on lace/tattoo slots. |
| **Metals & Horns (`饰`, `头饰`, `裙饰`, `角`)** | Metals: `Metallic 0.78–0.88`, `Roughness 0.15–0.24`, `Coat 0.25–0.55`. Horns: `Roughness 0.34`, `Coat 0.30` (sculpted glossy lacquer without blinding white reflection). |

---

## 3. Dark Concert Stage, Teal-Orange Rims & 6-Blade Hexagonal Bokeh

1. **World**: Deep midnight navy `(0.008, 0.014, 0.036)`, `Strength = 0.22`.
2. **Balanced 5-Light Rig** (prevents hair/crown blowout while sculpting crisp teal-orange rim edges):
   - `Key_SoftFront`: Disk Area `size 2.1m`, `82W`, warm peach-white `(1.0, 0.93, 0.90)` at `(-0.22, -2.35, 1.55)`.
   - `Rim_CoolBlue_R`: Rect Area `0.65×1.9m`, `195W`, electric cyan `(0.18, 0.66, 1.0)` at `(1.65, 1.20, 1.60)`.
   - `Rim_WarmOrange_L`: Rect Area `0.75×1.8m`, `180W`, warm sunset amber `(1.0, 0.46, 0.20)` at `(-1.55, 1.15, 1.38)`.
   - `Rim_TopCrown`: Disk Area `0.95m`, **`35W`** (keep low so horns/ahoge never blow out!) at `(0.12, 0.90, 2.50)`.
   - `Fill_Low`: Disk Area `1.5m`, `32W`, warm soft `(1.0, 0.90, 0.88)` at `(0.25, -1.85, 0.50)`.
3. **Unlit Gradient Backdrop Wall** (`Y = +5.2m`, `visible_shadow = False`):
   - Use pure `Emission` (`Strength = 0.85`) with a horizontal `ColorRamp` from
     deep smoky plum-amber `(0.095, 0.025, 0.045)` on the left -> midnight
     `(0.015, 0.020, 0.055)` center -> misty sapphire-cyan `(0.012, 0.085, 0.240)`
     on the right. **Never use a Diffuse/Principled wall** or the rim lights will
     wash the background flat gray!
4. **Hexagonal LED Bokeh (`f/1.4`, `6 blades`)**:
   - Place vertical columns of tiny glowing `Emission` spheres (`radius 0.013–0.020m`,
     `Strength 13–22`) at `Y = +3.5m..+4.5m` behind the character.
   - Set Camera DOF `focus_object = CamTarget`, `aperture_fstop = 1.4`,
     `aperture_blades = 6`, `aperture_rotation = 15°`.

---

## 4. Blender 5.3 Compositor Glare (Title-Case Socket API)

In Blender 5.3, `CompositorNodeGlare` uses **socket inputs with Title Case menu
enums** (NOT `.glare_type` attributes!):

```python
g_fog = comp.nodes.new('CompositorNodeGlare')
g_fog.inputs['Type'].default_value = 'Fog Glow'
g_fog.inputs['Quality'].default_value = 'High'
g_fog.inputs['Threshold'].default_value = 1.45   # Prevents white hair halo!
g_fog.inputs['Size'].default_value = 0.65
g_fog.inputs['Strength'].default_value = 0.24

g_star = comp.nodes.new('CompositorNodeGlare')
g_star.inputs['Type'].default_value = 'Streaks'
g_star.inputs['Quality'].default_value = 'High'
g_star.inputs['Threshold'].default_value = 3.0   # Only crisp metal glints sparkle!
g_star.inputs['Streaks'].default_value = 4
g_star.inputs['Strength'].default_value = 0.30
g_star.inputs['Fade'].default_value = 0.87
g_star.inputs['Streaks Angle'].default_value = math.radians(15)
```

---

## 5. EEVEE vs. Cycles Decision Guide

- **Pure 2D Anime Cel-Shading (Magazine PV, outlines, facial SDF, eye-through-bangs)**:
  Always choose **EEVEE + `QiLight_MMD 1.4.2`**.
- **Semi-Realistic PBR Figurine (Dark stage, warm SSS skin, woven fabric, f/1.4 hexagonal bokeh, real metallic reflections)**:
  Choose **Cycles OptiX** for best quality (EEVEE screen-space DOF leaks around
  fine hair strands and loses translucent SSS depth). Use EEVEE only for fast
  viewport look-dev or when rushing long 4K 60fps sequences.
