# StepWhere v1.0.11 前端显示层修复记录（R12 前半，WorkBuddy 代 CODEX 执行）

| 项目 | 内容 |
|---|---|
| 版本 | v0。 |
| 写入者 | WorkBuddy（用户确认后直接修改并构建；对应 R12 提示词中的 CODEX 任务 1–3，由 WorkBuddy 执行）。 |
| 状态 | 已构建并完成 360px headless 验证；**v1.0.11 真机复测通过（2026-12-22 21:08，用户确认“正常”）**；DS 会签待 R12 收口。 |
| 基线 | `main` / `e775057` / 2026-12-22 |

## 1. 改动文件与行号

- `app/src/math-text.js`（新建）：`splitMath(text)` 纯函数，把 `x^3`、`x^{-1}`、`x^{n+1}`、`e^x` 转为 `{type:'text'|'sup', value}` 分段；不处理 `^` 后无合法内容的情况，不处理 `_` 下标（避免误伤 `case_001` 等标识）。
- `app/src/components/math-text.vue`（新建）：props `text`，模板循环渲染文本节点与 `<sup>`，不使用 `v-html`。
- `app/src/components/step-chain.vue`：步骤内容改用 `MathText`。
- `app/src/components/hint-card.vue`：`hint_text` 改用 `MathText`。
- `app/src/pages/diagnose-page.vue`：首错 `evidence` 改用 `MathText`。
- `app/src/pages/retry-page.vue`：重写失败证据、变式卡 `title` / `stem` 改用 `MathText`。
- `app/src/pages/capture-page.vue`：选中题目的 `stem` 改用 `MathText`。
- `app/src/app-root.vue`：演示模式示例卡 `title` / `stem`、首错 `evidence` 改用 `MathText`（演示步骤链/提示卡经 `StepChain` / `HintCard` 已覆盖）。
- `app/src/styles.css`：新增 `.demo-banner .server-settings.compact { position: static; }` 与 `.demo-banner .server-settings.compact[open] .server-settings-panel { position: absolute; top: calc(100% + 0.3rem); left: 0.65rem; right: 0.65rem; width: auto; max-width: none; max-height: 70vh; overflow: auto; }`（锚点从摘要按钮改为 sticky 横幅，面板限制在视口内）；新增 `.math-text sup { font-size: 0.72em; line-height: 0; vertical-align: super; }`。
- `app/android/app/build.gradle`：`versionCode 11` / `versionName "1.0.11"`。
- 未改：`server/**`（含 prompts，sha256 冻结）、`eval/**`、`docs/contracts/**`、`app/src/fixtures/**`、任何请求体/存储内容/对齐与验证逻辑；无新 npm 依赖。

## 2. 面板裁切根因与修复

- 根因：`.server-settings.compact` 设了 `position: relative`，展开后的面板 `position:absolute; right:0; width: min(420px, calc(100vw - 2rem))` 以摘要按钮右缘为锚点向左延伸；在约 360px 宽且摘要按钮位于屏幕中部时，面板左缘越过视口左边界被裁切。
- 修复：演示横幅内让 `<details>` 不再作为定位包含块（`position: static`），面板改以 `.demo-banner`（`position: sticky`，本身是定位包含块）为锚点，`left/right: 0.65rem` 撑满横幅内宽并加 `max-height: 70vh; overflow: auto`。

## 3. 上标规则（只读展示层）

- 支持：`^` + `{...}`（去花括号，如 `x^{n+1}`）、`^` + `-?\d+`（如 `x^3`、`x^-1`）、`^` + 单个字母（如 `e^x`）。
- 不支持：单独 `^` 后无合法内容时原样显示；`_` 下标不转换；分式、根号、LaTeX 公式不渲染。
- 编辑态 textarea 仍显示 `x^3` 原文；提交/保存内容与输入逐字一致，不含任何标签。

## 4. 构建与 APK

- Web：`cd app && npm.cmd run build` → 44 modules，7.05s，exit 0（`index-DINZXwZt.js`、`index-legacy-DdDXqy63.js`、`index-DzYstDPJ.css`）。
- Capacitor：`./node_modules/.bin/cap.cmd sync android` → Sync finished 3.87s，exit 0（首次调用出现插件清理堆栈，重跑成功）。
- Gradle：`assembleDebug assembleRelease --no-daemon --console=plain` → BUILD SUCCESSFUL in 47s，exit 0（完整构建，无 `-x`）。
- **release APK**：`StepWhere-release.apk`，3,337,807 字节，sha256 `56247a34a04cd7aaffd66c577c56168d4fb82fb36fc561482f92085015e8e602`，versionCode 11 / 1.0.11，`aapt2` 确认；`apksigner` 签名者 `CN=StepWhere`（SHA-256 `9c5eb8df…5791`）。
- **debug APK**：`StepWhere-debug.apk`，4,262,852 字节，sha256 `a5e6289b6da3b0003174456ca0bcd92330d7acd1fdcc7c340f3dd5564073f1f3`。
- 包内检查：release 主 JS 与 legacy JS 均含 `math-text`、`<sup>`、`服务器地址`；CSS 含 `.math-text sup` 与 `.demo-banner .server-settings.compact`。

## 5. Headless 验证（构建后 dist，离线演示）

- 设备视口：CDP `Emulation.setDeviceMetricsOverride` 360×800 @2x。
- 面板（离线 /capture，展开「服务器地址」）：`innerWidth=360`、`documentElement.scrollWidth=360`；面板 `left=10, right=350, width=339, top=90, bottom=354`，`fullyVisible=true`；输入框 `left=25, right=335`；按钮「保存并重试」`25–108`、「恢复默认」`116–187` 均在视口内；面板 `scrollWidth=clientWidth=337`。
- 上标（离线 /retry 参考步骤）：`#/retry` 步骤链出现 5 个 `<sup>3</sup>`，渲染文本为「用泰勒展开：sin x = x³/6 + o(x³)。」「代入得原式 = (-x³/6 + o(x³)) / x³。」；页面 `scrollWidth=360`。
- 解析单测：`x^3` → `x`+sup`3`；`x^{n+1}` → sup`n+1`；`x^-1` → sup`-1`；`e^x` → sup`x`；单独 `^` 原样保留。
- 导航：离线演示 5 个 tab（采集/校对/定位/重写/日志）均在，无置灰。
- local harness 复跑不变：n=20、切分 20/20、k 8/13=61.54%、类型 8/8、误报 2/7；未运行 `--mode model`。

## 6. 未做项 / 未验证

- v1.0.11 真机复测待用户执行（需确认：窄屏展开「服务器地址」面板完整可见；步骤/证据/提示中 `x^3` 显示为上标；textarea 仍为 `x^3`；在线链路与 v1.0.10 一致）。
- 仅支持上标，不支持下标/分式/根号/LaTeX；不改变 textarea 编辑态。
- 在线页顶部 compact 面板仅按 CSS 推算在 360px 内不溢出，未单独在 headless 断言（离线横幅内已断言）。
- 本轮不涉及服务端/模型/评测；模型单次工程集等既有边界不变；R12 的 DS 会签与计划书 v0.8 尚未落盘。

## 7. 真机复测（v1.0.11，2026-12-22 21:08，用户执行，WorkBuddy 记录）

- 设备：OPPO R11 / MIUI 12.5.1 / Android 10，Android System WebView；安装包为工作区 `StepWhere-release.apk`（versionCode 11 / 1.0.11，3,337,807 字节，sha256 `56247a34…e602`，`CN=StepWhere`）。
- 用户确认：数学上标已在真机生效（如参考步骤 `sin x = x - x³/6 + o(x³)` 显示为上标）；并确认“正常”（窄屏「服务器地址」面板展开完整可见、在线链路正常，未再报告裁切或异常）；该次为口头确认，未提供新截图。
- 仍未验证：v1.0.11 在真机上重新走一遍 20 例之外的路径/异常输入、其他机型与 Android 版本、长时间稳定性；在线模型密钥路径（后端未设 key）仍只走本地规则。
