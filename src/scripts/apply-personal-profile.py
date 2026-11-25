#!/usr/bin/env python3
"""在构建产物上打「自用精简」配置：仅 custom-ai、关字幕/漫画/端侧相关开关。"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROFILE_LOCAL = ROOT / "src" / "profile.local.json"

PATCHES: dict[str, Any] = {
    "translationService": "openai-custom",
    "inputTranslationService": "openai-custom",
    "clientImageTranslationService": "inherit",
    "mouseHoverTranslationService": "inherit",
    "settingsPageVariant": "modern",
    "defaultTranslationServicesOrder": [
        "openai-custom",
        "google-free",
        "bing-free",
    ],
    "showUnconfiguredTranslationServiceInPopup": True,
    "enableSubtitleAutoAdapt": False,
    "enableSubtitleAutoAdaptCheck": False,
    "supportedVideoSubtitleSites": [],
    "supportedMangaSites": [],
    "subtitleAutoAdaptPromptBlockUrls": [],
    "enableAiAssistant": False,
    "aiAssistantIds": [],
    "disableOpenUpgradePage": True,
    "useInlinePopupMembershipPrompt": False,
    "activeCampaignTags": {"enabled": False},
    "isEnableGuideTips": False,
    "enableShowFloatingBallGuide": False,
    "enableFloatShare": False,
    "enablePerformanceReport": False,
    "enableTranslateLeaveReport": False,
    "enableNewUserActivity": False,
    "enableSelectionTranslationGuideExperiment": False,
    "isEnableNotification": False,
    "mappedTranslationServices": {},
    "useOnlineOptions": False,
    "personalProfileRevision": 14,
    "buildinConfigUpdatedAt": "2099-12-31T23:59:59.999Z",
    # 安装后商店评分引导 / onboarding 介绍页
    "storeGuide": {"enable": False},
    "uninstallUrl": "about:blank",
    # 弹窗试用 Pro、活动菜单
    "popupConfig": {"enableTrialPro": False, "trialProShowLimit": 0},
    "popupMoreMenus.add_v.[1.16.1]": [],
    "activeCampaignTags.add_v.[1.30.2]": {"enabled": False},
    "discountActivity": {"enable": False},
    # 划词/输入/服务推荐/用量提示
    "isShowInputTranslationConsent": False,
    "serviceRecommendation": {"enabled": False, "enableGuide": False},
    "tokenUsageTips": {"enableMaxTips": False},
    "loginAiQuotaGift": {"enabled": False, "claimOnPageInit": False},
    "adBanner": {"enable": False, "items": []},
    "enableSelfServiceReport": False,
    "articleTerminologyPreparationNoticeCheck": False,
    "enableCfChallengeDialog": False,
    # 悬浮球气泡（与 enableShowFloatingBallGuide 互补）
    "floatBallTooltipRule": {
        "mainBtnTooltipImmediateShowCount": 0,
        "mainBtnTooltipDelayTime": 86400000,
        "h5MainBtnTooltipMaxShowCount": 0,
    },
    "pcFloatBallMainBtnTooltipShownCount": 999,
    "h5FloatBallMainBtnTooltipShownCount": 999,
    "generalRule": {
        "selectionTranslation": {
            "service": "inherit",
            "commonService": {"service": "openai-custom"},
            "proService": {"service": "openai-custom"},
            "screenshotArea": {
                "service": "openai-custom",
            },
        }
    },
    "userBlockUrls": [
        "onboarding.immersivetranslate.com",
        "*.onboarding.immersivetranslate.com",
        "onboarding.immersivetranslate.cn",
        "*.immersivetranslate.com/*/intro",
        "*.immersivetranslate.com/*/new-guide",
        "*.immersivetranslate.cn/*/intro",
        "*.immersivetranslate.cn/*/new-guide",
    ],
}

_SERVICES_VISIBLE = frozenset(
    {
        "openai-custom",
        "google-free",
        "bing-free",
    }
)

# 「添加自定义服务」克隆用；不出现在可见列表
_CUSTOM_AI_TEMPLATE_HIDDEN = "custom-ai"

_SELECTION_SUPPORT_FEATURES = ("selectionTranslation", "aiWriting")

_RULE_IDS_DROP = frozenset(
    {
        "onboarding",
        "immersiveTranslateIosOnBoarding",
        "immersiveTranslateIosOnBoardingStep1",
    }
)


def deep_merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = {**out[k], **v}
        else:
            out[k] = v
    return out


def _collect_extends_chain(ts: dict, sid: str) -> set[str]:
    keep: set[str] = set()
    cur: str | None = sid
    while cur and cur not in keep:
        keep.add(cur)
        meta = ts.get(cur)
        if not isinstance(meta, dict):
            break
        cur = meta.get("extends") if isinstance(meta.get("extends"), str) else None
    return keep


def filter_translation_services(data: dict) -> None:
    ts = data.get("translationServices")
    if not isinstance(ts, dict):
        return

    keep: set[str] = set()
    for sid in _SERVICES_VISIBLE:
        keep |= _collect_extends_chain(ts, sid)

    pruned: dict[str, Any] = {}
    for sid in sorted(keep):
        if sid not in ts:
            continue
        meta = dict(ts[sid])
        if sid in _SERVICES_VISIBLE:
            meta.pop("hidden", None)
            meta.pop("hiddenPro", None)
            meta["defaultVisible"] = True
            meta["ai"] = True
            feats = list(meta.get("supportFeatures") or [])
            for feat in _SELECTION_SUPPORT_FEATURES:
                if feat not in feats:
                    feats.append(feat)
            meta["supportFeatures"] = feats
            if meta.get("type") in (None, "") and sid.endswith("-custom"):
                pass
        else:
            meta["hidden"] = True
            meta["visible"] = False
            meta.pop("defaultVisible", None)
            meta.pop("hiddenPro", None)
        pruned[sid] = meta

    # 隐藏模版：供设置页「添加自定义 AI」克隆，不在列表展示
    if _CUSTOM_AI_TEMPLATE_HIDDEN in ts and _CUSTOM_AI_TEMPLATE_HIDDEN not in pruned:
        tpl = dict(ts[_CUSTOM_AI_TEMPLATE_HIDDEN])
        tpl["type"] = "custom-ai"
        tpl.setdefault("group", "custom")
        tpl.setdefault("provider", "custom")
        tpl["hidden"] = True
        tpl["visible"] = False
        tpl.pop("defaultVisible", None)
        pruned[_CUSTOM_AI_TEMPLATE_HIDDEN] = tpl

    data["translationServices"] = pruned


def strip_advance_merge_translation_rules(data: dict) -> None:
    """剔除会灌回全量服务或弹窗广告/登录营销的 advanceMerge 项。"""
    amc = data.get("advanceMergeConfig")
    if not isinstance(amc, list):
        return
    growth_keys = (
        "adBanner",
        "loginAiQuotaGift",
        "enableNewUserActivity",
        "discountActivity",
        "useInlinePopupMembershipPrompt",
    )
    kept: list[dict[str, Any]] = []
    for item in amc:
        if not isinstance(item, dict):
            continue
        ac = item.get("advanceConfig")
        if not isinstance(ac, dict):
            kept.append(item)
            continue
        if any("translationService" in k for k in ac):
            continue
        if any(k in ac for k in growth_keys):
            continue
        kept.append(item)
    data["advanceMergeConfig"] = kept


def strip_growth_rules(data: dict) -> None:
    rules = data.get("rules")
    if isinstance(rules, list):
        data["rules"] = [r for r in rules if r.get("id") not in _RULE_IDS_DROP]

    matches = data.get("translationParagraphLanguagePattern", {}).get("matches")
    if isinstance(matches, list):
        data.setdefault("translationParagraphLanguagePattern", {})["matches"] = [
            m
            for m in matches
            if "onboarding.immersivetranslate" not in str(m).lower()
        ]


def apply_profile(data: dict) -> dict:
    data = deep_merge(data, PATCHES)
    strip_growth_rules(data)
    filter_translation_services(data)
    strip_advance_merge_translation_rules(data)
    if PROFILE_LOCAL.is_file():
        local = json.loads(PROFILE_LOCAL.read_text(encoding="utf-8"))
        data = deep_merge(data, local.get("config", {}))
        svc_id = local.get("serviceId", "openai-custom")
        auth = local.get("auth")
        if auth:
            uts = dict(data.get("userTranslationServices") or {})
            uts[svc_id] = deep_merge(uts.get(svc_id, {}), auth)
            data["userTranslationServices"] = uts
    return data


def patch_file(path: Path) -> None:
    if not path.is_file():
        print(f"skip missing {path}", file=sys.stderr)
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    data = apply_profile(data)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"patched {path.name}")


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output" / "chrome"
    patch_file(out / "default_config.json")
    patch_file(out / "default_config.content.json")


if __name__ == "__main__":
    main()