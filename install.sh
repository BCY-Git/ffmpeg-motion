#!/usr/bin/env sh
set -eu

BASE_URL="${FFMPEG_MOTION_BASE_URL:-https://raw.githubusercontent.com/BCY-Git/ffmpeg-motion/main}"
HOME_DIR="${FFMPEG_MOTION_HOME:-$HOME}"

install_to() {
  TARGET="$1/ffmpeg-motion"
  mkdir -p "$TARGET/scripts"
  curl -fsSL "$BASE_URL/SKILL.md" -o "$TARGET/SKILL.md"
  curl -fsSL "$BASE_URL/scripts/render.py" -o "$TARGET/scripts/render.py"
  chmod +x "$TARGET/scripts/render.py"
  echo "  ✓ installed -> $TARGET"
}

echo "[ffmpeg-motion] Installing skill from $BASE_URL ..."
install_to "$HOME_DIR/.agents/skills"
install_to "$HOME_DIR/.claude/skills"

echo ""
echo "[ffmpeg-motion] Ready! Paste any template prompt from https://www.cyyard.top/#motion to your Agent."
echo "                Verify renderer: python3 \"$HOME_DIR/.agents/skills/ffmpeg-motion/scripts/render.py\" --help"
