#!/usr/bin/env python3
"""自用弹窗：隐藏登录/营销/广告条/奖励中心等增长 UI。"""
from __future__ import annotations

import sys
from pathlib import Path

MARK = "__imtPersonalUiPatch"

HEADER_WRAP_START = "/*" + MARK + "*/if(globalThis.__imtPersonalHideGrowthUI)return "


def _guard_return_null(needle: str) -> tuple[str, str]:
    head, tail = needle.split("{", 1)
    return (needle, head + "{" + HEADER_WRAP_START + "null;" + tail)


PATCHES: list[tuple[str, str]] = [
    _guard_return_null(
        "function x0e(e){let{isLogin:t,actionsRef:n}=e,{t:r}=Ce();"
    ),
    _guard_return_null(
        "function nge(e){let{isLogin:t,actionsRef:n}=e,{t:r}=Ce();"
    ),
    (
        "function rge(e){let{t}=Ce(),n=e.actionsRef;",
        "function rge(e){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{t}=Ce(),n=e.actionsRef;",
    ),
    (
        "function w0e(e){let{t}=Ce(),n=e.actionsRef;",
        "function w0e(e){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{t}=Ce(),n=e.actionsRef;",
    ),
    (
        "function M0e(e){let{t}=Ce(),n=e.actionsRef;",
        "function M0e(e){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{t}=Ce(),n=e.actionsRef;",
    ),
    (
        "function uj(e){let{ctx:t,user:n,isProUser:r,config:o,actionsRef:a}=e,{t:i}=Ce(),",
        "function uj(e){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return e.modeControl??null;let{ctx:t,user:n,isProUser:r,config:o,actionsRef:a}=e,{t:i}=Ce(),",
    ),
    (
        "function IF(e){let{ctx:t,user:n,isProUser:r,config:o,actionsRef:a}=e,{t:i}=Ce(),",
        "function IF(e){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{ctx:t,user:n,isProUser:r,config:o,actionsRef:a}=e,{t:i}=Ce(),",
    ),
    (
        "async function Bl(e,t={}){let n=e.adBanner;if(!n?.enable||!n.items?.length)return[];",
        "async function Bl(e,t={}){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return[];let n=e.adBanner;if(!n?.enable||!n.items?.length)return[];",
    ),
    (
        "function Pj({ctx:e,config:t,className:n,input:r,isBooting:o=!1}){let{isVisible:a",
        "function Pj({ctx:e,config:t,className:n,input:r,isBooting:o=!1}){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{isVisible:a",
    ),
    (
        "function Zj({config:e,ctx:t,actionsRef:n}){let{t:r}=Ce()",
        "function Zj({config:e,ctx:t,actionsRef:n}){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{t:r}=Ce()",
    ),
    (
        "function CF({ctx:e,actionsRef:t}){let[n,r]=Q(null)",
        "function CF({ctx:e,actionsRef:t}){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let[n,r]=Q(null)",
    ),
    (
        "function o1(e){let{t}=Ce();if(!e.showTrialPro)return null;",
        "function o1(e){/*"
        + MARK
        + "*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{t}=Ce();if(!e.showTrialPro)return null;",
    ),
]

REWARD_CENTER_WIDGET = (
    '):g.push({title:a("rewardCenter.title"),icon:f(Zk,{style:{marginRight:0}}),'
    'onClick:()=>{o.current?.openRewardCenter()}})'
)
REWARD_CENTER_WIDGET_REPLACEMENT = "):void 0/*" + MARK + ":no-reward-center*/"


def apply(text: str) -> tuple[str, list[str]]:
    applied: list[str] = []
    for needle, repl in PATCHES:
        if needle not in text:
            continue
        if MARK in text.split(needle, 1)[-1][: len(MARK) + 20]:
            continue
        text = text.replace(needle, repl, 1)
        applied.append(needle.split("(")[0].split()[-1])
    if REWARD_CENTER_WIDGET in text:
        text = text.replace(REWARD_CENTER_WIDGET, REWARD_CENTER_WIDGET_REPLACEMENT, 1)
        applied.append("rewardCenter widget")
    return text, applied


def main() -> None:
    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")
    new_text, applied = apply(text)
    if not applied:
        print(f"skip patch-popup-ui (needles missing): {path}", file=sys.stderr)
        return
    path.write_text(new_text, encoding="utf-8")
    print(f"patched popup ui in {path.name}: {', '.join(applied)}")


if __name__ == "__main__":
    main()