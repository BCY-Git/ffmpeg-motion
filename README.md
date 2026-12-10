# ffmpeg-motion

[![CI](https://github.com/BCY-Git/ffmpeg-motion/actions/workflows/ci.yml/badge.svg)](https://github.com/BCY-Git/ffmpeg-motion/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-c8ff4d.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero-brightgreen.svg)](#architecture)

> **A 30-second video is 1,800 frames. Each one, drawn by code.**
>
> **一段 30 秒的视频，是 1,800 张用代码画出来的图。**

An open-source Agent Skill & zero-dependency deterministic renderer that teaches AI coding agents (**Claude Code, Cursor, Codex, Antigravity**) to create crisp **60 fps MP4 motion videos** from code — zero After Effects, zero per-second video AI fees, zero npm bloat.

开源的 AI Agent 动效技能与零依赖确定性渲染管线：让你的编码 Agent 用纯代码精确绘制每一帧，再经 **FFmpeg** 编码输出 **60fps 无水印 MP4**——数据与画面彻底分离（`data.json`），零按秒生成费用。

🌐 **Live Showcase & Copyable Templates / 在线成片与可复制模板**：[cyyard.top/#motion](https://www.cyyard.top/#motion)

---

## 🚀 One-Line Install / 一键安装

```bash
curl -fsSL https://raw.githubusercontent.com/BCY-Git/ffmpeg-motion/main/install.sh | sh
```

### Prerequisites / 环境要求
- `ffmpeg` in `PATH` (`brew install ffmpeg` on macOS)
- `python3` (3.10+, **zero pip dependencies**)
- Local Chrome / Edge / Chromium

---

## ⚡ Try It in 10 Seconds / 10 秒本地实测

```bash
git clone https://github.com/BCY-Git/ffmpeg-motion.git
cd ffmpeg-motion
python3 scripts/render.py examples/hello-60fps/index.html \
  --width 1280 --height 720 --fps 60 --duration 3 --output hello.mp4
```

This renders 180 deterministic frames (`examples/hello-60fps/data.json` + `index.html`) directly into a crisp `1280×720 60fps yuv420p` MP4.

---

## 🧠 Architecture / 为什么又快又稳

Most naive HTML-to-video scripts spawn a fresh headless browser per frame (slow, heavy disk I/O, and triggers macOS Chrome crash dialogs). `scripts/render.py` solves this in ~250 lines of **pure Python standard library**:

1. **Single-Instance Headless Chrome via CDP** — Launches Chrome **once** with `--remote-debugging-port` and connects via a built-in minimal RFC6455 WebSocket client (zero `pip` or `npm` dependencies).
2. **Deterministic Time Stepping (`window.__seekTo(t)`)** — Evaluates `window.__seekTo(i / fps)` + awaits `requestAnimationFrame` per frame. Zero drift, zero flaky CSS transitions.
3. **Zero-Disk PNG Streaming (`image2pipe`)** — Captures frames via `Page.captureScreenshot` and pipes PNG bytes directly into `ffmpeg` stdin (`libx264 · yuv420p · +faststart`), avoiding thousands of temp PNGs on disk.
4. **Built-in Ephemeral HTTP Server** — Serves local `index.html` over `127.0.0.1` automatically so `fetch('./data.json')`, local fonts, and media never hit `file://` CORS errors.

```text
data.json + index.html (window.__seekTo(t))
        │  local 127.0.0.1 HTTP server (auto CORS-safe)
        ▼
Single Headless Chrome (CDP WebSocket · 1 launch per video)
        │  Page.captureScreenshot -> raw PNG bytes in memory
        ▼  stdin pipe (image2pipe, zero temp PNGs)
FFmpeg (libx264 · crf 18 · yuv420p · +faststart)
        ▼
     out.mp4 (60 fps)
```

---

## 📦 Repository Layout

```text
ffmpeg-motion/
├── SKILL.md                  # Agent skill specification & deterministic motion rules
├── install.sh                # One-line installer (~/.agents/skills & ~/.claude/skills)
├── scripts/
│   └── render.py             # Zero-dependency single-instance CDP -> FFmpeg renderer
├── examples/
│   └── hello-60fps/          # 3-second runnable example (data.json + index.html)
├── .github/workflows/ci.yml  # Automated CI smoke test
└── LICENSE                   # MIT
```

## 🌟 More Templates / 更多模板

- **Free**: Install `ffmpeg-motion` and copy parameters for 26+ motion styles on [cyyard.top/#motion](https://www.cyyard.top/#motion).
- **Editable Source Packs**: Production-ready project source, `data.json`, and synthesized SFX at [cyyard.top/#pricing](https://www.cyyard.top/#pricing).

If this helps your Agent make better videos, consider giving it a ⭐!
