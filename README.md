# ffmpeg-motion

> **A 30-second video is 1,800 frames. Each one, drawn by code.**
>
> **一段 30 秒的视频，是 1,800 张用代码画出来的图。**

An open-source Agent Skill & deterministic renderer that teaches AI coding agents (**Claude Code, Cursor, Codex, Antigravity**) to create crisp **60 fps MP4 motion videos** from code — zero After Effects, zero per-second video AI fees, zero flaky transitions.

开源的 AI Agent 动效技能与确定性渲染管线：让你的编码 Agent 用纯代码精确绘制每一帧，再经 **FFmpeg** 编码输出 **60fps 无水印 MP4**——数据与画面彻底分离（`data.json`），零按秒生成费用。

🌐 **Live Showcase & Copyable Templates / 在线成片与可复制模板**：[cyyard.top/#motion](https://www.cyyard.top/#motion)

---

## ✨ Why ffmpeg-motion?

- **100% Deterministic (`window.__seekTo(t)`)** — Every frame is a pure function of time `t`. No `requestAnimationFrame` drift, no random jitter, frame-accurate 60 fps output.
- **Data-Driven (`data.json`)** — Copy, metrics, colors, and duration are separated into `data.json`. Update JSON and re-render in seconds.
- **Zero Heavy Dependencies** — Ships with a single-file Python renderer (`scripts/render.py`) using local Headless Chrome/Edge + FFmpeg (`libx264`, `yuv420p`, `+faststart`).
- **Works Across Coding Agents** — Standard `SKILL.md` format installs directly into `~/.agents/skills/ffmpeg-motion` and `~/.claude/skills/ffmpeg-motion`.

---

## 🚀 One-Line Install / 一键安装

```bash
curl -fsSL https://raw.githubusercontent.com/BCY-Git/ffmpeg-motion/main/install.sh | sh
```

### Prerequisites / 环境要求
- `ffmpeg` in `PATH` (`brew install ffmpeg` on macOS)
- `python3` (3.10+)
- Local Chrome / Edge / Chromium

---

## 🎬 Quick Start / 三步出片

1. **Install the Skill** using the one-line command above.
2. **Pick a template** on [cyyard.top/#motion](https://www.cyyard.top/#motion) and click **"Copy prompt for Agent"** (or describe your own motion clip).
3. **Paste to your Agent** (Claude Code / Cursor / Codex / Antigravity) — it creates `data.json` + `index.html`, then runs:

```bash
python3 ~/.agents/skills/ffmpeg-motion/scripts/render.py index.html \
  --width 1080 --height 1920 --fps 60 --duration 10 --output out.mp4
```

### Pipeline / 渲染管线

```text
data.json + index.html (window.__seekTo(t))
        │
        ▼  Headless Chrome / Edge (multi-worker PNG capture)
00000.png … 01799.png (60 fps)
        │
        ▼  FFmpeg (libx264 · yuv420p · +faststart)
      out.mp4
```

---

## 📦 What's Included / 仓库结构

```text
ffmpeg-motion/
├── SKILL.md           # Agent skill specification & deterministic motion rules
├── install.sh         # One-line installer for ~/.agents/skills & ~/.claude/skills
├── scripts/
│   └── render.py      # Zero-npm-dependency Headless Chrome -> FFmpeg renderer
└── LICENSE            # MIT
```

## 🌟 Templates & Editable Source / 更多模板

- **Free**: Install `ffmpeg-motion` and copy parameters for 26+ motion styles on [cyyard.top/#motion](https://www.cyyard.top/#motion).
- **Editable Source Packs (Vol.1)**: Ready-to-edit project source, `data.json`, and bundled SFX available at [cyyard.top/#pricing](https://www.cyyard.top/#pricing).

If this helps your Agent make better videos, consider giving it a ⭐!
