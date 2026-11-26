# 沉浸式翻译 · 自用 Chrome 构建

在官方 **Chrome Release 包** 上打补丁，生成仅本地使用的扩展目录 `output/chrome`（扩展名：**Immersive Translate**，版本自 `1.0.0` 起独立编号）。

- 私人仓库：[github.com/Sphinm/immersive-translate-personal](https://github.com/Sphinm/immersive-translate-personal)
- 本仓含 `src/` 补丁与说明，以及可下载的 **`vendor/immersive-translate-*.zip`**；**不含**官方源码，**不含**本机构建目录 `output/`

## 和官方产品的关系

| | 官方 | 本仓库 |
|---|------|--------|
| 产品 | [沉浸式翻译](https://immersivetranslate.com/) | 同一产品的**自用衍生包** |
| 代码 | 闭源；[Release 仓](https://github.com/immersive-translate/immersive-translate) 发布 ZIP | 仅维护补丁脚本，不 fork 源码 |
| 安装 | [商店 / 官方安装说明](https://immersivetranslate.com/docs/installation/) | 下载 **`vendor/immersive-translate-*.zip`** 解压后加载，或本地构建 **`output/chrome`** |
| 问题反馈 | [官方 Issues](https://github.com/immersive-translate/immersive-translate/issues) | 自用问题自行排查；产品 bug 仍走官方渠道 |

**不是** GitHub 点 Fork 的那种仓库：没有共同 git 历史，不能给上游提 PR。流程是 **只读官方 ZIP → `build.sh` → 本地 `output/chrome`**。

## 构建在做什么（概要）

- 默认服务：`openai-custom`、谷歌/微软等精简列表；隐藏 Pro/登录/营销、AI 专家、账户侧栏等
- 设置页 / 弹窗 UI 与 storage 裁剪（`src/overrides/`、`personal-storage-prune.js`、`apply-personal-profile.py`）
- 构建时去掉 wasm / OCR / AIFW 等大目录，语言包仅保留 en + 简体中文
- 可选 **`src/profile.local.json`** 写入 API Key（已 gitignore，参考 `profile.local.json.example`）

## 目录

| 路径 | 用途 |
|------|------|
| `vendor/immersive-translate-*.zip` | **入库**的已构建扩展，供下载 |
| `vendor/chrome/` | 官方 ZIP 解压目录（不入库，可选） |
| `output/chrome/` | **加载到 Chrome 的目录**（不入库） |
| `src/scripts/build.sh` | 构建入口 |
| `src/overrides/` | manifest、HTML/CSS、background 入口等 |
| `src/scripts/*.py` | 对 options/popup 等打包产物的字符串补丁 |

## 直接下载（已构建包）

1. 在仓库中取最新 **`vendor/immersive-translate-<版本>.zip`**（或 GitHub 上点进该文件 → Download）
2. 解压到任意目录（根目录有 `manifest.json`）
3. `chrome://extensions` → 开发者模式 →「加载已解压的扩展程序」→ 选解压目录
4. 在扩展设置里配置自有翻译 API（包内**不含**你的 Key）

## 本地从官方包构建

1. 从 [Releases](https://github.com/immersive-translate/immersive-translate/releases) 下载 `chrome-immersive-translate-<版本>.zip`
2. 解压到 **`vendor/chrome`**（根目录即有 `manifest.json`）
3. 可选：复制 `src/profile.local.json.example` → `src/profile.local.json` 并填写 Key
4. 执行：`./src/scripts/build.sh`
5. `chrome://extensions` → 开发者模式 → 加载 **`output/chrome`**；改补丁后点「重新加载」并刷新设置页

## 日常维护

只改了 `src/`、不换新官方包时：

```bash
IMT_PATCH_ONLY=1 ./src/scripts/build.sh
# 或
./src/scripts/build.sh --patch-only
```

升级官方版本：用新版 ZIP 覆盖 `vendor/chrome` 后，再跑**完整** `build.sh`（不要用 patch-only）。

### Git remote（本机）

| remote | 指向 |
|--------|------|
| `origin` | [Sphinm/immersive-translate-personal](https://github.com/Sphinm/immersive-translate-personal) |
| `upstream` | `immersive-translate/immersive-translate`（对照 Release，非推送目标） |

## 延伸阅读

- 官方功能与隐私说明：[immersivetranslate.com](https://immersivetranslate.com/) · [文档](https://immersivetranslate.com/docs/)
- 商店安装与多平台：[官方安装文档](https://immersivetranslate.com/docs/installation/)（与自用解压加载无关）