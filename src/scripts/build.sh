#!/usr/bin/env bash
# 从 vendor/chrome（官方 Release 解压）生成 output/chrome，再叠加 src/ 补丁。
# 仅改 patch/override 时：IMT_PATCH_ONLY=1 ./src/scripts/build.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
UPSTREAM="${IMT_UPSTREAM:-$ROOT/vendor/chrome}"
OUT="$ROOT/output/chrome"
OVR="$ROOT/src/overrides"
PATCH_ONLY="${IMT_PATCH_ONLY:-0}"
[[ "${1:-}" == "--patch-only" ]] && PATCH_ONLY=1

if [[ "$PATCH_ONLY" == "1" ]]; then
  if [[ ! -d "$OUT" ]]; then
    echo "patch-only 需要已有 output/chrome；先解压官方 ZIP 到 vendor/chrome 并完整构建一次。" >&2
    exit 1
  fi
elif [[ -d "$UPSTREAM" ]]; then
  mkdir -p "$OUT"
  rsync -a --delete "$UPSTREAM/" "$OUT/"
elif [[ -d "$OUT" ]]; then
  echo "未找到 $UPSTREAM，在现有 output/chrome 上重新打补丁（升级时请解压新版到 vendor/chrome）。" >&2
else
  echo "缺少上游目录：将 chrome-immersive-translate-*.zip 解压为 $UPSTREAM" >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$SCRIPT_DIR/apply-personal-profile.py" "$OUT"

if [[ -d "$OVR" ]] && [[ -n "$(ls -A "$OVR" 2>/dev/null)" ]]; then
  rsync -a "$OVR/" "$OUT/"
fi

ENTRY="$SCRIPT_DIR/personal-background-entry.js"
PATCH_OPTS="$SCRIPT_DIR/patch-options-config-filter.py"
PATCH_UI="$SCRIPT_DIR/patch-options-ui.py"
PATCH_POPUP="$SCRIPT_DIR/patch-popup-ui.py"
PATCH_SCREENSHOT="$SCRIPT_DIR/patch-screenshot-area.py"
if [[ -f "$PATCH_OPTS" && -f "$OUT/options_v2.js" ]]; then
  python3 "$PATCH_OPTS" "$OUT/options_v2.js"
fi
if [[ -f "$PATCH_UI" && -f "$OUT/options_v2.js" ]]; then
  python3 "$PATCH_UI" "$OUT/options_v2.js"
fi
if [[ -f "$PATCH_POPUP" && -f "$OUT/popup.js" ]]; then
  python3 "$PATCH_POPUP" "$OUT/popup.js"
fi
if [[ -f "$PATCH_SCREENSHOT" ]]; then
  for js in "$OUT/content_main.js" "$OUT/options_v2.js"; do
    if [[ -f "$js" ]]; then
      python3 "$PATCH_SCREENSHOT" "$js"
    fi
  done
fi

if [[ -f "$ENTRY" && -f "$OUT/background.js" ]]; then
  if [[ ! -f "$OUT/background.bundle.js" ]]; then
    mv "$OUT/background.js" "$OUT/background.bundle.js"
  fi
  cp "$ENTRY" "$OUT/background.js"
fi

# 自用精简：去掉端侧推理 / OCR / 视频字幕 / 图片注入 / 浏览器内 AIFW
for dir in wasm tesseract video-subtitle image aifw; do
  rm -rf "$OUT/$dir"
done

# 界面文案：仅保留英文 + 简体中文（locales 与 Chrome _locales）
if [[ -d "$OUT/locales" ]]; then
  for f in "$OUT/locales"/*.json; do
    base="$(basename "$f")"
    if [[ "$base" != "en.json" && "$base" != "zh-CN.json" ]]; then
      rm -f "$f"
    fi
  done
fi
if [[ -d "$OUT/_locales" ]]; then
  for d in "$OUT/_locales"/*; do
    name="$(basename "$d")"
    if [[ "$name" != "en" && "$name" != "zh_CN" ]]; then
      rm -rf "$d"
    fi
  done
fi

echo "OK: load unpacked extension from:"
echo "  $OUT"
du -sh "$OUT" 2>/dev/null || true
echo ""
echo "构建已注入本地存储裁剪；若列表仍异常：确认加载的是 output/chrome，并在 chrome://extensions 点「重新加载」后刷新设置页。"