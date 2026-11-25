/* Service worker 入口：同步加载官方 bundle；裁剪在后台异步执行。 */
"use strict";
importScripts("personal-storage-prune.js");
importScripts("background.bundle.js");

function __imtRunPersonalStoragePrune() {
  if (typeof pruneImmersiveTranslatePersonalStorage !== "function") return;
  pruneImmersiveTranslatePersonalStorage({ force: true }).catch((err) => {
    console.warn("[personal] storage prune failed", err);
  });
}

__imtRunPersonalStoragePrune();
chrome.runtime.onStartup.addListener(__imtRunPersonalStoragePrune);
chrome.runtime.onInstalled.addListener(__imtRunPersonalStoragePrune);