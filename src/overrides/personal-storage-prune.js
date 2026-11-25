/* 自用构建：裁剪 storage + 合并后 runtime 配置里的 translationServices。 */
(function () {
  const STORAGE_KEY = "fullLocalUserConfig";
  const BUILTIN_CACHE_KEY = "buildinConfig";
  const REVISION_KEY = "personalProfileStorageRevision";
  const BUILD_REVISION = "14";

  const VISIBLE_SERVICE_IDS = new Set([
    "openai-custom",
    "google-free",
    "bing-free",
  ]);

  const CUSTOM_AI_TEMPLATE_ID = "custom-ai";
  const SELECTION_SUPPORT_FEATURES = ["selectionTranslation", "aiWriting"];

  function isUserCustomAiInstance(serviceId) {
    return (
      typeof serviceId === "string" &&
      /^custom-ai-[A-Za-z0-9]+$/.test(serviceId) &&
      serviceId !== "custom-ai-article-terminology-default"
    );
  }

  function ensureCustomAiShape(meta) {
    if (!meta || typeof meta !== "object") return meta;
    if (!meta.type) meta.type = "custom-ai";
    if (!meta.group) meta.group = "custom";
    if (!meta.provider) meta.provider = "custom";
    return meta;
  }

  function ensureSelectionTranslationAiService(meta) {
    if (!meta || typeof meta !== "object") return meta;
    meta.ai = true;
    const feats = Array.isArray(meta.supportFeatures)
      ? [...meta.supportFeatures]
      : [];
    for (const feat of SELECTION_SUPPORT_FEATURES) {
      if (!feats.includes(feat)) feats.push(feat);
    }
    meta.supportFeatures = feats;
    return meta;
  }

  function patchSelectionTranslationRule(cfg, fallbackService) {
    if (!cfg || typeof cfg !== "object") return false;
    const gr = cfg.generalRule;
    if (!gr || typeof gr !== "object") return false;
    const st = gr.selectionTranslation;
    if (!st || typeof st !== "object") return false;
    let changed = false;
    const drop = new Set([
      "zhipu",
      "zhipu-free",
      "siliconcloud-free",
      "openai-pro",
      "openai",
    ]);
    const common = st.commonService?.service;
    if (typeof common === "string" && drop.has(common)) {
      st.commonService = { ...st.commonService, service: fallbackService };
      changed = true;
    }
    const pro = st.proService?.service;
    if (typeof pro === "string" && drop.has(pro)) {
      st.proService = { ...st.proService, service: fallbackService };
      changed = true;
    }
    if (
      !st.service ||
      st.service === "auto" ||
      (typeof st.service === "string" && drop.has(st.service))
    ) {
      st.service = "inherit";
      changed = true;
    }
    const sa = st.screenshotArea;
    if (sa && typeof sa === "object") {
      const bad = new Set([...drop, "qwen-pro", "qwen3.5-plus"]);
      if (typeof sa.service === "string" && bad.has(sa.service)) {
        sa.service = fallbackService;
        changed = true;
      }
      if (sa.model === "qwen3.5-plus") {
        delete sa.model;
        changed = true;
      }
    }
    return changed;
  }

  const SLOT_KEYS = [
    "translationService",
    "inputTranslationService",
    "mouseHoverTranslationService",
    "subtitleTranslateService",
    "clientImageTranslationService",
  ];

  let cachedDefaults = null;

  async function loadBuiltinDefaults() {
    if (cachedDefaults) return cachedDefaults;
    const res = await fetch(chrome.runtime.getURL("default_config.json"));
    if (!res.ok) throw new Error("default_config.json fetch failed");
    cachedDefaults = await res.json();
    return cachedDefaults;
  }

  function mergeServiceEntry(base, merged, delta) {
    const layers = [base, merged, delta].filter(
      (x) => x && typeof x === "object",
    );
    return Object.assign({}, ...layers);
  }

  /** 保留用户改动：合并顺序 base → translationServices → userTranslationServices（含 model/customModels/APIKEY） */
  function rebuildTranslationServices(builtinTs, mergedTs, deltaTs) {
    const merged = mergedTs && typeof mergedTs === "object" ? mergedTs : {};
    const delta = deltaTs && typeof deltaTs === "object" ? deltaTs : {};
    const next = {};
    const templateBase =
      builtinTs?.[CUSTOM_AI_TEMPLATE_ID] ||
      merged[CUSTOM_AI_TEMPLATE_ID] ||
      {
        type: "custom-ai",
        group: "custom",
        provider: "custom",
        extends: "ai",
      };

    for (const [id, base] of Object.entries(builtinTs || {})) {
      next[id] = mergeServiceEntry(base, merged[id], delta[id]);
    }

    const extraIds = new Set([
      ...Object.keys(merged),
      ...Object.keys(delta),
    ]);
    for (const id of extraIds) {
      if (id in next || !isUserCustomAiInstance(id)) continue;
      next[id] = ensureCustomAiShape(
        mergeServiceEntry(templateBase, merged[id], delta[id]),
      );
    }

    return { next };
  }

  function expandAllowedServiceIds(allowed, services) {
    if (!services || typeof services !== "object") return allowed;
    for (const id of Object.keys(services)) {
      if (isUserCustomAiInstance(id)) allowed.add(id);
    }
    return allowed;
  }

  function pruneUserTranslationServiceObjects(uts, allowed) {
    if (!uts || typeof uts !== "object") return;
    for (const key of Object.keys(uts)) {
      if (SLOT_KEYS.includes(key)) continue;
      if (!allowed.has(key)) delete uts[key];
    }
  }

  function markHiddenExtendsParents(services) {
    if (!services || typeof services !== "object") return;
    for (const [sid, meta] of Object.entries(services)) {
      if (!meta || typeof meta !== "object") continue;
      if (VISIBLE_SERVICE_IDS.has(sid) || isUserCustomAiInstance(sid)) {
        if (meta.hidden) delete meta.hidden;
        meta.defaultVisible = true;
        ensureSelectionTranslationAiService(meta);
        if (isUserCustomAiInstance(sid)) ensureCustomAiShape(meta);
      } else if (sid === CUSTOM_AI_TEMPLATE_ID) {
        meta.hidden = true;
        meta.visible = false;
        delete meta.defaultVisible;
        ensureCustomAiShape(meta);
      } else {
        meta.hidden = true;
        meta.visible = false;
        delete meta.defaultVisible;
      }
    }
  }

  function pruneServiceReferences(cfg, allowed) {
    const fallback =
      cfg.translationService && allowed.has(cfg.translationService)
        ? cfg.translationService
        : allowed.has("openai-custom")
          ? "openai-custom"
          : [...allowed][0];
    let changed = false;
    for (const key of SLOT_KEYS) {
      const val = cfg[key];
      if (typeof val === "string" && val !== "inherit" && !allowed.has(val)) {
        cfg[key] = fallback;
        changed = true;
      }
    }
    const uts = cfg.userTranslationServices;
    if (uts && typeof uts === "object") {
      for (const key of SLOT_KEYS) {
        const val = uts[key];
        if (typeof val === "string" && val !== "inherit" && !allowed.has(val)) {
          uts[key] = fallback;
          changed = true;
        }
      }
    }
    return changed;
  }

  function patchAiAssistantDisabled(cfg, defaults) {
    if (!cfg || typeof cfg !== "object" || !defaults) return false;
    if (defaults.enableAiAssistant !== false) return false;
    let changed = false;
    if (cfg.enableAiAssistant) {
      cfg.enableAiAssistant = false;
      changed = true;
    }
    if (Array.isArray(cfg.aiAssistantIds) && cfg.aiAssistantIds.length > 0) {
      cfg.aiAssistantIds = [];
      changed = true;
    }
    if (cfg.aiAssistants && typeof cfg.aiAssistants === "object") {
      if (Object.keys(cfg.aiAssistants).length > 0) {
        cfg.aiAssistants = {};
        changed = true;
      }
    }
    const raw = cfg.rawUserConfig;
    if (raw && typeof raw === "object") {
      if (raw.enableAiAssistant) {
        raw.enableAiAssistant = false;
        changed = true;
      }
      if (Array.isArray(raw.aiAssistantIds) && raw.aiAssistantIds.length > 0) {
        raw.aiAssistantIds = [];
        changed = true;
      }
      if (raw.aiAssistants && typeof raw.aiAssistants === "object") {
        if (Object.keys(raw.aiAssistants).length > 0) {
          raw.aiAssistants = {};
          changed = true;
        }
      }
    }
    return changed;
  }

  function storageNeedsAiPrune(cfg, defaults) {
    return patchAiAssistantDisabled(cfg, defaults);
  }

  function applyRuntimeFilters(config, defaults) {
    if (!config || typeof config !== "object" || !defaults) return config;
    let allowed = new Set(Object.keys(defaults.translationServices || {}));
    if (!allowed.size) return config;
    allowed = expandAllowedServiceIds(
      allowed,
      config.translationServices,
    );
    allowed = expandAllowedServiceIds(
      allowed,
      config.userTranslationServices,
    );

    const { next } = rebuildTranslationServices(
      defaults.translationServices,
      config.translationServices,
      config.userTranslationServices,
    );
    config.translationServices = next;
    markHiddenExtendsParents(config.translationServices);
    pruneUserTranslationServiceObjects(config.userTranslationServices, allowed);
    pruneServiceReferences(config, allowed);

    const selectionFallback =
      config.translationService && allowed.has(config.translationService)
        ? config.translationService
        : allowed.has("openai-custom")
          ? "openai-custom"
          : [...allowed][0];
    patchSelectionTranslationRule(config, selectionFallback);
    if (config.rawUserConfig && typeof config.rawUserConfig === "object") {
      patchSelectionTranslationRule(config.rawUserConfig, selectionFallback);
    }

    config.mappedTranslationServices = {};
    if (defaults.defaultTranslationServicesOrder) {
      config.defaultTranslationServicesOrder =
        defaults.defaultTranslationServicesOrder.filter((id) => allowed.has(id));
    }
    const fallbackDefault =
      defaults.translationService && allowed.has(defaults.translationService)
        ? defaults.translationService
        : allowed.has("openai-custom")
          ? "openai-custom"
          : [...allowed][0];
    const userSlot = config.userTranslationServices?.translationService;
    if (
      typeof userSlot === "string" &&
      userSlot !== "inherit" &&
      allowed.has(userSlot)
    ) {
      config.translationService = userSlot;
    } else if (
      !config.translationService ||
      !allowed.has(config.translationService)
    ) {
      config.translationService = fallbackDefault;
    }
    if (config.rawUserConfig && typeof config.rawUserConfig === "object") {
      const raw = config.rawUserConfig;
      raw.translationServices = { ...next };
      pruneServiceReferences(raw, allowed);
      raw.mappedTranslationServices = {};
      if (defaults.defaultTranslationServicesOrder) {
        raw.defaultTranslationServicesOrder =
          defaults.defaultTranslationServicesOrder;
      }
    }
    patchAiAssistantDisabled(config, defaults);
    return config;
  }

  function storageNeedsPrune(cfg, allowed) {
    const ts = cfg?.translationServices;
    if (!ts || typeof ts !== "object") return false;
    return Object.keys(ts).some((k) => !allowed.has(k));
  }

  async function purgeBuiltinCache(defaults) {
    if (!chrome?.storage?.local) return;
    const payload = {
      ...defaults,
      buildinConfigUpdatedAt: defaults.buildinConfigUpdatedAt || "2099-12-31T23:59:59.999Z",
      personalProfileRevision: Number(BUILD_REVISION),
    };
    await chrome.storage.local.set({ [BUILTIN_CACHE_KEY]: payload });
  }

  async function pruneImmersiveTranslatePersonalStorage(options) {
    const force = options?.force === true;
    if (!chrome?.storage?.local) return false;

    const defaults = await loadBuiltinDefaults();
    const allowed = new Set(Object.keys(defaults.translationServices || {}));
    if (!allowed.size) return false;

    await purgeBuiltinCache(defaults);

    const store = await chrome.storage.local.get([STORAGE_KEY, REVISION_KEY]);
    const cfg = store[STORAGE_KEY];
    if (!cfg || typeof cfg !== "object") {
      await chrome.storage.local.set({ [REVISION_KEY]: BUILD_REVISION });
      return false;
    }

    const needsAiPrune = storageNeedsAiPrune(cfg, defaults);
    if (
      !force &&
      store[REVISION_KEY] === BUILD_REVISION &&
      !storageNeedsPrune(cfg, allowed) &&
      !needsAiPrune
    ) {
      return false;
    }

    applyRuntimeFilters(cfg, defaults);

    if (defaults.useOnlineOptions === false) {
      cfg.useOnlineOptions = false;
    }
    if (defaults.adBanner?.enable === false) {
      cfg.adBanner = { ...(cfg.adBanner || {}), enable: false, items: [] };
    }
    if (defaults.loginAiQuotaGift?.enabled === false) {
      cfg.loginAiQuotaGift = {
        ...(cfg.loginAiQuotaGift || {}),
        enabled: false,
        claimOnPageInit: false,
      };
    }

    await chrome.storage.local.set({
      [STORAGE_KEY]: cfg,
      [REVISION_KEY]: BUILD_REVISION,
    });
    return true;
  }

  async function applyPersonalRuntimeConfigFilter(config) {
    try {
      const defaults = await loadBuiltinDefaults();
      return applyRuntimeFilters(config, defaults);
    } catch (err) {
      console.warn("[personal] runtime config filter failed", err);
      return config;
    }
  }

  globalThis.pruneImmersiveTranslatePersonalStorage =
    pruneImmersiveTranslatePersonalStorage;
  globalThis.__imtApplyPersonalRuntimeConfigFilter =
    applyPersonalRuntimeConfigFilter;
})();