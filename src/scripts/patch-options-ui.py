#!/usr/bin/env python3
"""自用设置页：隐藏 Pro/Max 空分组、侧栏营销链、账户导航。"""
from __future__ import annotations

import sys
from pathlib import Path

MARK = "__imtPersonalUiPatch"

TG_NEEDLE = (
    'return[{id:"free",name:t("freeUser"),services:n},{id:"pro",name:t("proModel"),'
    'services:r},{id:"max",name:t("maxModel"),services:o},{id:"custom",'
    'name:t("translationServicesGroup.custom"),services:ut()?[]:i}]}'
)
TG_REPLACEMENT = TG_NEEDLE[:-1] + '.filter(a=>a.services.length>0)}'

SK_NEEDLE = 'function Sk({config:e,ctx:t,variant:n="sidebar"}){let{t:r}=ye()'
SK_REPLACEMENT = (
    f'function Sk({{config:e,ctx:t,variant:n="sidebar"}})'
    f"{{/*{MARK}*/if(globalThis.__imtPersonalHideGrowthUI)return null;let{{t:r}}=ye()"
)

CVE_NEEDLE = 't==="logged-out"?"#account":"#general"'
CVE_REPLACEMENT = 't==="logged-out"?"#general":"#general"'

ACCOUNT_NAV = (
    '{id:"account",designLabel:"\\u8D26\\u6237\\u8BBE\\u7F6E",'
    'labelKey:"settingsV2.navigation.account",iconPath:"icons/settings-v2-nav/account.svg",'
    'target:{kind:"internal",hash:"#account"}},'
)

AI_ASSISTANT_NAV = (
    '{id:"ai-assistant",designLabel:"AI \\u4E13\\u5BB6",'
    'labelKey:"field.assistant",iconPath:"icons/settings-v2-nav/ai-assistant.svg",'
    'target:{kind:"internal",hash:"#ai"},gate:"ai-assistant"},'
)

AI_ASSISTANT_CATALOG = (
    '{id:"ai-assistant.catalog",route:"ai",'
    'labelKey:"settingsV2.aiAssistant.assistant"},'
)

AI_ASSISTANT_GATE_NEEDLE = "Y=!!(e.beta||e.enableAiAssistant)"
AI_ASSISTANT_GATE_REPLACEMENT = f"Y=!1/*{MARK}*/"

IN_NEEDLE = "let u=qi[a?.type]||qi[t];if(!a||!u)return!1;"
IN_REPLACEMENT = (
    'let u=qi[a?.type]||qi[t];'
    'if(!u&&(a.type==="custom-ai"||t.startsWith("custom-ai-")))u={ai:!0};'
    "if(!a||!u)return!1;"
)

# 划词翻译：官方下拉排除 group=custom，自用需可选 openai-custom / custom-ai-*
SELECTION_SERVICE_FILTER_NEEDLE = (
    'includes("selectionTranslation")&&d.config.group!=="custom"'
)
SELECTION_SERVICE_FILTER_REPLACEMENT = 'includes("selectionTranslation")'

# 翻译服务列表：进入页面且就绪后自动跑批量测速（与「批量测速」按钮相同）
SERVICE_AUTO_VERIFY_NEEDLE = (
    'finally{v(!1)}};return c("div",{class:"settings-v2-panel settings-v2-services-page"'
)
SERVICE_AUTO_VERIFY_REPLACEMENT = (
    f'finally{{v(!1)}}}};ie(()=>{{/*{MARK}*/o&&!b&&$()}},[o]);'
    'return c("div",{class:"settings-v2-panel settings-v2-services-page"'
)


def apply(text: str) -> tuple[str, list[str]]:
    applied: list[str] = []
    if TG_NEEDLE in text:
        text = text.replace(TG_NEEDLE, TG_REPLACEMENT, 1)
        applied.append("tg empty groups")
    if SK_NEEDLE in text:
        text = text.replace(SK_NEEDLE, SK_REPLACEMENT, 1)
        applied.append("Sk sidebar links")
    if CVE_NEEDLE in text:
        text = text.replace(CVE_NEEDLE, CVE_REPLACEMENT, 1)
        applied.append("cve default hash")
    if ACCOUNT_NAV in text:
        text = text.replace(ACCOUNT_NAV, "", 1)
        applied.append("Fc account nav")
    if AI_ASSISTANT_NAV in text:
        text = text.replace(AI_ASSISTANT_NAV, "", 1)
        applied.append("Fc ai-assistant nav")
    if AI_ASSISTANT_CATALOG in text:
        text = text.replace(AI_ASSISTANT_CATALOG, "", 1)
        applied.append("Fc ai-assistant catalog")
    if AI_ASSISTANT_GATE_NEEDLE in text:
        text = text.replace(AI_ASSISTANT_GATE_NEEDLE, AI_ASSISTANT_GATE_REPLACEMENT, 1)
        applied.append("Fc ai-assistant gate")
    if IN_NEEDLE in text and 't.startsWith("custom-ai-")' not in text:
        text = text.replace(IN_NEEDLE, IN_REPLACEMENT, 1)
        applied.append("iN custom-ai instances")
    if SELECTION_SERVICE_FILTER_NEEDLE in text:
        text = text.replace(
            SELECTION_SERVICE_FILTER_NEEDLE,
            SELECTION_SERVICE_FILTER_REPLACEMENT,
            1,
        )
        applied.append("selection custom services")
    if SERVICE_AUTO_VERIFY_NEEDLE in text and MARK not in text.split(
        SERVICE_AUTO_VERIFY_NEEDLE, 1
    )[-1][:80]:
        text = text.replace(
            SERVICE_AUTO_VERIFY_NEEDLE,
            SERVICE_AUTO_VERIFY_REPLACEMENT,
            1,
        )
        applied.append("services auto batch verify")
    return text, applied


def main() -> None:
    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")
    new_text, applied = apply(text)
    if not applied:
        print(f"skip patch-options-ui (needles missing): {path}", file=sys.stderr)
        return
    path.write_text(new_text, encoding="utf-8")
    print(f"patched options ui in {path.name}: {', '.join(applied)}")


if __name__ == "__main__":
    main()