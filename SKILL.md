---
name: ffmpeg-motion
description: 使用 ffmpeg-motion 规范，通过代码逐帧渲染并经 FFmpeg 编码输出 60fps MP4 动效视频。适用于数据动效、产品发布片、流程演示、标题排版动画与无缝循环动态背景。
---

# ffmpeg-motion — 代码驱动的 60fps 动效视频制作规范

当用户要求制作或复刻动效视频（如数据排行、K 线聚焦、SaaS 产品发布、流程巡游、排版动效、无缝循环背景等）时，遵循本技能的确定性管线：**全部用代码精确驱动每一帧，再交给 FFmpeg 编码为 60fps H.264 MP4**，不使用随机 AI 生视频工具。

## 1. 环境前提
- 必须可用：`ffmpeg`（编码 H.264 MP4）
- 渲染引擎（二选一）：
  1. 本技能自带的 `scripts/render.py`（零额外 npm 依赖，调用本机 Chrome/Edge Headless 逐帧捕获 + FFmpeg 编码）
  2. `npx --yes hyperframes@0.8.64 render`（若工程采用 HyperFrames 结构）

## 2. 工程目录规范（数据与画面分离）
每个动效项目必须在独立目录内生成以下清晰结构：

```text
<project-slug>/
├── data.json        # 所有可替换文案、数值、配色、时长、画幅配置
├── index.html       # 单页动效渲染入口（读取 data.json，暴露 window.__seekTo(t)）
└── out.mp4          # 最终交付的 60fps H.264 MP4 成片
```

### 确定性渲染硬性约束
1. **必须由时间函数驱动**：在 `index.html` 中暴露 `window.__seekTo(t)`（`t` 为秒数，`0 <= t <= duration`），并支持 URL 参数 `?t=1.5` 直接定位任意时刻。给定任意 `t`，画面状态必须完全确定，**禁止依赖 `requestAnimationFrame` 累计增量、`Date.now()`、`Math.random()` 或 CSS `transition`**。
2. **数据彻底外置**：标题、副标题、数据条目、主色/强调色、画幅尺寸必须从 `data.json` 读取，方便用户只改 JSON 重新出片。
3. **缓动与视觉品质**：
   - 使用自然克制的缓动函数（如 `easeOutCubic`、`easeOutExpo`、`easeInOutQuart`），严禁生硬匀速直线移动。
   - 9:16 竖屏（`1080×1920`）上下各保留 12% 安全区，16:9 横屏（`1920×1080`）四周保留 8% 安全区。
   - 若用户提供了参考封面图 URL，先观察其构图、明暗节奏与字号层级，再按幕次编排镜头。
   - 循环背景场景必须使用周期函数（如 `sin(2π * t / T)`），保证第 0 帧与最后一帧无缝衔接。

## 3. 执行工作流
1. **读取参数**：解析用户提供的模板参数（`templateId`、分辨率、帧率、时长、参考图与分镜描述）。
2. **编写 `data.json` 与 `index.html`**：
   - 实现多幕时间轴（每幕起止秒数清晰注释），通过 `window.__seekTo(t)` 渲染对应时刻。
   - 抽检开头、中段、高潮、结尾至少 3 帧确认无裁切与错位。
3. **逐帧渲染并编码 MP4**：
   ```bash
   # 测试阶段可先用 --fps 24 快速看片，确认后再出 --fps 60
   python3 ~/.agents/skills/ffmpeg-motion/scripts/render.py index.html \
     --width 1080 --height 1920 --fps 60 --duration 10 --output out.mp4
   ```
4. **验收输出**：用 `ffprobe` 检查成片分辨率、帧率、时长与 `yuv420p` 像素格式，确认无黑屏、无文字裁切后交付给用户。
