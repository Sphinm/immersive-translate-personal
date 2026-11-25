/* 自用设置页：默认进「基本设置」，不走账户/目录营销页 */
(function () {
  globalThis.__imtPersonalHideGrowthUI = true;

  function normalizeHash() {
    var hash = globalThis.location.hash || "";
    var base = hash.split("?")[0];
    if (
      base === "#account" ||
      base === "#settings-directory" ||
      base === "#ai" ||
      base.indexOf("#ai/") === 0
    ) {
      var next = globalThis.location.pathname + globalThis.location.search + "#general";
      if (globalThis.location.href.split("#")[0] + "#general" !== globalThis.location.href) {
        globalThis.history.replaceState(globalThis.history.state, "", next);
      }
    }
  }

  normalizeHash();
  globalThis.addEventListener("hashchange", normalizeHash);
})();