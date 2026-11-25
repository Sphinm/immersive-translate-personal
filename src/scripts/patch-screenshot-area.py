#!/usr/bin/env python3
"""自用：圈选 OCR/设置默认改为 openai-custom，译文走划词同一解析（jm）。"""
from __future__ import annotations

import sys
from pathlib import Path

MARK = "__imtPersonalScreenshotPatch"
DEFAULT_SERVICE = "openai-custom"

REPLACEMENTS: list[tuple[str, str]] = [
    ('xct="qwen-pro",Sct="qwen3.5-plus"', f'xct="{DEFAULT_SERVICE}",Sct=""'),
    ('Cut="qwen-pro",wut="qwen3.5-plus"', f'Cut="{DEFAULT_SERVICE}",wut=""'),
    (f'var R0="qwen-pro"', f'var R0="{DEFAULT_SERVICE}"'),
    (
        'i=r.service||"qwen-pro",o=r.model||"qwen3.5-plus"',
        f'i=r.service||"{DEFAULT_SERVICE}",o=r.model',
    ),
    (
        "let v=xv(t.config)?.trialService||t.rule.selectionTranslation.proService?.service;",
        "let v=jm(t);",
    ),
]

E7_NEEDLE = (
    'function e7(e,t,n,r=vi,i=oc){let o=e?.generalRule?.["selectionTranslation.add"]'
    "?.screenshotArea?.service||R0,a=i(t).service||R0,s=r(t,\"translationService\",n,[R0])"
    ".find(u=>u.id===R0),l=[{id:R0,name:s?.name||R0,icon:s?.icon,group:s?.config?.group,"
    "disabled:!s||!s.ok}];return o!==R0&&l.push({id:o,name:o,disabled:!0,orphan:!0}),"
    "{configuredServiceId:o,resolvedServiceId:a,options:l}}"
)
E7_REPLACEMENT = (
    f"function e7(e,t,n,r=vi,i=oc){{/*{MARK}*/"
    "let o=e?.generalRule?.selectionTranslation?.screenshotArea?.service||"
    'e?.generalRule?.["selectionTranslation.add"]?.screenshotArea?.service||R0,'
    "a=i(t).service||R0,"
    's=r(t,"translationService",n,[],"selection").filter(u=>u.ai===!0&&u.config.hidden!==!0),'
    "l=new Set,d=[];for(let u of s)l.has(u.id)||(l.add(u.id),d.push({id:u.id,name:u.name,"
    "icon:u.icon,group:u.config?.group,disabled:!u.ok}));"
    "if(!d.length){let u=r(t,\"translationService\",n,[R0]).find(g=>g.id===R0);"
    "d=[{id:R0,name:u?.name||R0,icon:u?.icon,group:u?.config?.group,disabled:!u||!u.ok}]}"
    "return o&&!l.has(o)&&d.push({id:o,name:o,disabled:!0,orphan:!0}),"
    "{configuredServiceId:o,resolvedServiceId:a,options:d}}"
)

AREA_SERVICE_READONLY: list[tuple[str, str]] = [
    ('target:"area-translation.ocr-service",readOnlyService:!0', 'target:"area-translation.ocr-service",readOnlyService:!1'),
    ('target:"services.area-translation",readOnlyService:!0', 'target:"services.area-translation",readOnlyService:!1'),
]


def apply(text: str, *, options_ui: bool = False) -> tuple[str, list[str]]:
    applied: list[str] = []
    for old, new in REPLACEMENTS:
        if old in text:
            text = text.replace(old, new, 1)
            applied.append(old[:40])
    if options_ui:
        if E7_NEEDLE in text:
            text = text.replace(E7_NEEDLE, E7_REPLACEMENT, 1)
            applied.append("e7 area service list")
        elif f"/*{MARK}*/" in text and "function e7" in text:
            pass
        for old, new in AREA_SERVICE_READONLY:
            if old in text:
                text = text.replace(old, new, 1)
                applied.append("area service dropdown")
    return text, applied


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: patch-screenshot-area.py <js-file>...", file=sys.stderr)
        sys.exit(1)
    for arg in sys.argv[1:]:
        path = Path(arg)
        if not path.is_file():
            print(f"skip missing {path}", file=sys.stderr)
            continue
        text = path.read_text(encoding="utf-8")
        options_ui = path.name == "options_v2.js"
        new_text, applied = apply(text, options_ui=options_ui)
        if not applied:
            print(f"skip {path.name}: no needles", file=sys.stderr)
            continue
        path.write_text(new_text, encoding="utf-8")
        print(f"patched {path.name}: {len(applied)} replacement(s)")


if __name__ == "__main__":
    main()