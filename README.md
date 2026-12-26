# Blender 5.3+ MMD Shorts — Agent Skill

一套面向 **Blender 5.3+** 与 **AI Coding / MCP Agent**（Antigravity、Claude Code、Cursor 等）的端到端二次元 MMD 短视频（8–20 秒，横屏 16:9 + 竖屏 9:16）通用制作工作流 Skill。

聚焦**可复用的方法论、Blender 5.3 API 避坑指南与自动化脚本**，不绑定特定角色、特定舞台或单一画风，可根据目标风格自由选择三渲二或通用 GPU 光追柔光方案。

## 核心能力

- **动作与节奏分析**：附带 [`analyze_vmd_bpm.py`](./skills/blender-mmd-shorts/scripts/analyze_vmd_bpm.py)，自动判断真动捕与手 K 密度、估算 BPM、定位重拍帧并审计有效表情形态键。
- **确定性音频裁切与 BPM 对齐**：用 Blender 内置 `aud` 无损裁切目标乐段 `.wav` 规避 VSE 偏移坑，结合 Time Remapping 对齐歌曲与动作 BPM（音轨保持原速原调）。
- **多风格着色与通用 GPU 光追预设**：
  - 风格化三渲二（`QiLight_MMD` EEVEE / `CyclesTooner` Cycles GPU）与光学正片叠底自然腮红；
  - 附带全场景通用柔光 GPU 光追脚本 [`apply_airy_raytracing_preset.py`](./skills/blender-mmd-shorts/scripts/apply_airy_raytracing_preset.py)，支持自动开启 Cycles GPU（`OPTIX`/`CUDA`/`HIP`/`METAL`/`ONEAPI`）或 EEVEE 实时光追、角色锚定三点柔光、`AgX` 低反差过渡、轻量皮肤 SSS、PMX 重面清理与 Blender 5.3 合成器雾光，提供 `bright_airy` / `neutral_studio` / `night_glow` 三档场景自适应模式。
- **表情与眼神控制**：核对 VMD 与模型形态键差异，克制微调表情，并通过局部坐标矩阵驱动 `両目` 控制自然视线。
- **横竖屏独立场景与防晕屏运镜**：独立构建竖屏场景（含 Blender 5.3 合成器与 View Layer AOV 克隆）、无拉伸平面 UV 换算、角色重心锁定与柔和卡点运镜。
- **先静帧验货，后渲染成片**：强制先出单帧预览图核对构图、表情与光影，确认后再渲染成片并输出简洁规范的纯文本借物表。

## 目录结构

```text
blender-mmd-shorts-skill/
├── plugin.json                                         # Antigravity 插件清单
├── README.md
├── LICENSE
└── skills/
    └── blender-mmd-shorts/
        ├── SKILL.md                                    # 主工作流手册（通用 6 阶段 SOP）
        ├── references/
        │   └── blender53_pitfalls.md                   # Blender 5.3 API 避坑、公式与参数参考
        └── scripts/
            ├── analyze_vmd_bpm.py                      # VMD 动捕密度、表情与 BPM 分析脚本
            └── apply_airy_raytracing_preset.py         # 全场景通用柔光 GPU 光追预设脚本
```

## 快速安装

### 方式 1：作为 Antigravity 全局 Skill 安装
将 `skills/blender-mmd-shorts` 文件夹复制到全局配置目录即可自动发现：
- **Windows**：`%USERPROFILE%\.gemini\config\skills\blender-mmd-shorts\`
- **macOS / Linux**：`~/.gemini/config/skills/blender-mmd-shorts/`

### 方式 2：作为项目级 Skill（适用于 Antigravity / Claude Code / Cursor 等）
将 `skills/blender-mmd-shorts` 复制到项目根目录下的 `.agents/skills/blender-mmd-shorts/`。

### 方式 3：作为 Antigravity Plugin 安装
下载 Release 中的压缩包并解压到 `~/.gemini/config/plugins/blender-mmd-shorts/`。

## 推荐搭配环境
- **Blender 5.3+**（配合 Blender MCP 插件）
- **mmd_tools**（PMX / VMD 导入）
- **CheryStage**（高速 MMD 物理烘焙）
- **QiLight_MMD**（EEVEE 三渲二）或 **CyclesTooner** / 原生 **Cycles GPU & EEVEE RT**

## 使用示例

```bash
# 独立运行 VMD 动捕与节奏分析脚本
python skills/blender-mmd-shorts/scripts/analyze_vmd_bpm.py motion.vmd facial.vmd
```

在 AI Agent 对话中直接说明需求即可触发本 Skill：
> “帮我把模型和动捕 VMD 导进 Blender 5.3，分析 BPM 并对齐音频，应用通用 GPU 光追柔光预设（或三渲二），先出预览静帧给我确认，不要直接渲染成片。”

## License

MIT
