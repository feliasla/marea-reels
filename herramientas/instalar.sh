#!/usr/bin/env bash
# Instala lo que necesita UNA herramienta en un runner de GitHub Actions (ubuntu-latest). Idempotente.
# uso: bash herramientas/instalar.sh <herramienta>     (motor | hyperframes | animate-recorte | animate-pixel | ffmpeg | blender)
# Todo es gratis y sin cuentas: npm (HyperFrames, Playwright), un commit fijo del FFmpeg Skill, bpy de PyPI.
set -euo pipefail
H="${1:-motor}"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"; CACHE="${HOME}/.cache/marea"; mkdir -p "$CACHE"
FFMPEG_SKILL_COMMIT=041d3f3a8ef97c76a248ea68db72eff2271f3cf9
PLAYWRIGHT=1.63.0
export DO_NOT_TRACK=1 HYPERFRAMES_NO_UPDATE_CHECK=1 HYPERFRAMES_NO_AUTO_INSTALL=1
case "$H" in
  motor) ;;
  hyperframes)
    (cd "$ROOT/herramientas/hyperframes" && npm ci --no-fund --no-audit --loglevel=error && ./node_modules/.bin/hyperframes browser ensure >/dev/null) ;;
  animate-recorte|animate-pixel)
    npm ls -g playwright >/dev/null 2>&1 || npm i -g --no-fund --no-audit --loglevel=error "playwright@$PLAYWRIGHT"
    npx -y "playwright@$PLAYWRIGHT" install --with-deps chromium >/dev/null ;;
  ffmpeg)
    if [ ! -d "$CACHE/ffmpeg-skill/.git" ]; then git clone -q https://github.com/kajisho5/ffmpeg-skill.git "$CACHE/ffmpeg-skill"; fi
    git -C "$CACHE/ffmpeg-skill" fetch -q --depth=1 origin "$FFMPEG_SKILL_COMMIT" 2>/dev/null || true
    git -C "$CACHE/ffmpeg-skill" -c advice.detachedHead=false checkout -q "$FFMPEG_SKILL_COMMIT" ;;
  blender)
    python3 -c "import bpy" 2>/dev/null || pip install -q "bpy==5.3.1" ;;
  *) echo "herramienta desconocida: $H"; exit 1 ;;
esac
echo "instalado: $H"
