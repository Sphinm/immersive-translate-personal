#!/usr/bin/env python3
"""在 options_v2.js 的 get_config 返回前套用自用 runtime 配置过滤。"""
from __future__ import annotations

import sys
from pathlib import Path

MARK = "__imtPersonalConfigFilter"
NEEDLE = "async function xt(e,t){return await Sc(\"get_config\",async()=>(i2=await Dc(e,void 0,t),ZHe(i2),i2))}"
REPLACEMENT = (
    "async function xt(e,t){return await Sc(\"get_config\",async()=>(i2=await Dc(e,void 0,t),"
    "ZHe(i2),typeof globalThis.__imtApplyPersonalRuntimeConfigFilter==\"function\"&&"
    "(i2=await globalThis.__imtApplyPersonalRuntimeConfigFilter(i2)),i2))}"
)


def main() -> None:
    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")
    if MARK in text or NEEDLE not in text:
        if NEEDLE not in text:
            print(f"skip patch (xt needle missing): {path}", file=sys.stderr)
        else:
            print(f"skip patch (already applied): {path}")
        return
    path.write_text(text.replace(NEEDLE, REPLACEMENT, 1), encoding="utf-8")
    # marker comment impossible in minified bundle; rely on replacement shape
    print(f"patched xt() in {path.name}")


if __name__ == "__main__":
    main()