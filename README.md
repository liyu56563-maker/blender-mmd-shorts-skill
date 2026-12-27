# Blender 5.3 MMD Shorts — Agent Skill

一套面向 **Blender 5.3+** 与 **AI Coding / MCP Agent**（Antigravity、Claude Code、Cursor 等）的端到端二次元 MMD 短视频（8–20 秒，横屏 16:9 B站 + 竖屏 9:16 抖音双版）自动化制作工作流 Skill。

沉淀自真实多轮项目实战（星穹铁道知更鸟 × CyclesTooner 霓虹镜面舞台、原神甘雨海灯节「玄玉瑶芳」× QiLight_MMD 2.5D 杂志分镜拼接），涵盖从素材合规检查、VMD 动捕 BPM 分析、副歌无损裁切对拍、物理烘焙、三渲二着色、微表情与视线躲闪编排、防晕屏人物定格卡点运镜到成片与极简借物表的全链路经验与避坑指南。

## 核心亮点

- **真动捕识别 & 自动 BPM 测拍**：附带独立 Python 脚本 [`analyze_vmd_bpm.py`](./skills/blender-mmd-shorts/scripts/analyze_vmd_bpm.py)，自动检测 VMD 骨骼关键帧密度（区分真动捕与手 K）、估算 BPM、定位重拍帧并审计有效表情形态键。
- **零误差音频副歌裁切与跨 BPM 对齐**：规避 Blender VSE `frame_offset_start` 重置坑，直接用内置 `aud` 无损裁出完整副歌 `.wav` 并通过 Time Remapping 精确对齐不同 BPM（音轨保持 100% 原速原调）。
- **双渲染预设（纯三渲二 + 半写实 PBR 手办质感）**：
  - **预设 A — `QiLight_MMD 1.4.2` (EEVEE)**：原神同款面部 SDF + 刘海眼透 + 2K/4K 极速渲染 + 光学正片叠底自然水彩脸红；
  - **预设 B — `Cycles OptiX` 半写实 PBR 手办风**（详见 [`pbr_figurine_cycles.md`](./skills/blender-mmd-shorts/references/pbr_figurine_cycles.md)）：AgX Punchy + Burley 瓷肌次表面散射 + 0.6mm 法线外推腮红防穿模 + 织物微凹凸与智能金饰金属遮罩 + 蓝橙双逆光 + f/1.4 六边形 LED 散景 + Blender 5.3 Fog Glow / Star Streaks 星芒。
- **60fps 无损倍帧 & 局部重渲 VSE 无缝拼接**：支持 30fps → 60fps 跨 BPM 无损插帧，以及发现开头动作小瑕疵时仅重渲开头局部帧并通过 Blender VSE 无缝叠加拼接，节省 80% 渲染时间。
- **克制微表情 + 眼神躲避镜头 (`両目`)**：自动核对 VMD 与模型形态键差异，支持害羞微皱眉（零倒八眉）、歌词轻对口型，以及通过局部坐标矩阵驱动 `両目` 实现害羞躲开镜头的灵动视线。
- **横竖屏独立 2.5D 拼接舞台**：避免 9:16 竖屏裁切两侧拼接背景，建立独立竖屏杂志封面场景（自动复制 Blender 5.3 合成器与 View Layer AOV），附带无拉伸 UV 换算公式与黄金平衡氛围光预设。
- **人物居中定格 + 不晕屏卡点律动**：通过 `COPY_LOCATION` 锁定角色上身重心，用舒缓大段落弧线 + 主拍轻推焦距脉冲替代高频急晃，兼顾律动感与观看舒适度。
- **先静帧验货，后渲染成片**：强制先出单帧预览图核对构图/表情/光影，确认无误后再渲染并输出极简无 emoji 的合规借物表。

## 目录结构

```text
blender-mmd-shorts-skill/
├── plugin.json                                         # Antigravity 插件清单
├── README.md
├── LICENSE
└── skills/
    └── blender-mmd-shorts/
        ├── SKILL.md                                    # 主工作流手册（6 阶段 SOP）
        ├── references/
        │   ├── blender53_pitfalls.md                   # Blender 5.3 API 避坑与 QiLight 预设
        │   └── pbr_figurine_cycles.md                  # Cycles OptiX 半写实手办 PBR 完整配方
        └── scripts/
            └── analyze_vmd_bpm.py                      # VMD 动捕密度、表情与 BPM 分析脚本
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
- **CheryStage v2.0.0**（高速外部 Bullet MMD 物理烘焙）
- **QiLight_MMD 1.4.2**（EEVEE 三渲二 / 面部 SDF / 眼透）或 **CyclesTooner**（Cycles 三渲二）

## 使用示例

```bash
# 直接独立运行 VMD 动捕与节奏分析脚本
python skills/blender-mmd-shorts/scripts/analyze_vmd_bpm.py motion.vmd facial.vmd
```

在 AI Agent 对话中直接说明需求即可自动触发本 Skill：
> “帮我导入甘雨模型到 Blender，分析这个 VMD 动捕的 BPM，搭一套 2.5D 杂志拼接横竖屏场景，用 QiLight_MMD 做柔和氛围光三渲二，先出预览静帧别直接渲染成片。”

## License

MIT
