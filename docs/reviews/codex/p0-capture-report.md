# StepWhere P0 拍照/相册采集入口报告

| 项目 | 内容 |
|---|---|
| 版本 | v0（含 R10 追加 §9 与真机复测 §10） |
| 状态 | v1.0.8 在线采集图片入口、v1.0.9 演示模式图片入口均已构建；headless 验证完成；v1.0.9 真机 file chooser 复测通过（2026-12-22） |
| 写入者 | CODEX/DS |
| 会签 | DS 有条件通过（`docs/reviews/ds/p0-capture-countersign.md`，条件 1 真机复测已闭环） |
| 基线 | `main` / `858a196` / 2026-12-22 |

## 1. 改动文件与行号

- `app/src/pages/capture-page.vue`
  - 第 19 行：10MB 限制。
  - 第 31–75 行：object URL 释放、拍照/相册触发、类型/单张/大小校验、替换与移除。
  - 第 122 行：页面卸载释放预览 URL。
  - 第 148–203 行：对照图片区块、两个 file input、常驻说明、错误与预览。
- `app/src/styles.css`
  - 第 191–257 行：44px 按钮、隐藏 file input、帮助文案、自适应预览与移除按钮布局。
- `app/android/app/build.gradle`
  - 第 10–11 行：`versionCode 8`、`versionName "1.0.8"`。

未修改 `createAttempt` 参数、题目选择、rawInput、切分逻辑、server、eval、Prompt、夹具或数据契约；没有新增 npm 依赖、原生权限或 Capacitor 插件。

## 2. 交互实现

- 题干下方、textarea 上方固定显示“对照图片（可选）”区块。
- 可见按钮：
  - “拍照”触发 `<input type="file" accept="image/*" capture="environment">`。
  - “从相册选择”触发 `<input type="file" accept="image/*">`。
- 两个按钮都是原生 `button`，可 Tab 聚焦、Enter/Space 触发；实测高度均为 44px。
- 隐藏 input 仅供按钮唤起，`aria-hidden=true`、`tabIndex=-1`。
- 选择后校验：
  - 只能单张。
  - MIME 必须以 `image/` 开头。
  - 文件大小不得超过 10MB。
- 图片预览使用本机 `URL.createObjectURL(file)`：
  - 替换图片或移除图片前调用 `URL.revokeObjectURL`。
  - 页面卸载时释放当前 URL。
  - 无论成功、失败或取消，均清空 `input.value`，允许重选同一文件。
- 常驻说明：

```text
OCR/识图未接入，图片只在本机对照参考、不上传、不参与诊断；请对照图片手动录入步骤，并在“校对”页检查切分结果。
```

- 图片文件对象和 object URL 不进入 `createAttempt`，请求仍只含 `case_id`、`raw_input`、`learner_id`。

## 3. Web 与 Android 构建

Web：

```text
$ cd app
$ npm.cmd run build

plugin-legacy overrode 'build.target'. You should pass 'targets' as an option to this plugin with the list of legacy browsers to support instead.
vite v7.3.8 building client environment for production...
transforming...
✓ 39 modules transformed.
rendering chunks...
computing gzip size...
dist/assets/index-legacy-B5lTPqH3.js      151.98 kB │ gzip: 52.49 kB
dist/assets/polyfills-legacy-Dc1pNSwr.js  215.47 kB │ gzip: 82.85 kB
dist/index.html                             3.11 kB │ gzip:  1.42 kB
dist/assets/index-DD_S8dny.css              4.37 kB │ gzip:  1.56 kB
dist/assets/index-DW8mAHSC.js             123.72 kB │ gzip: 47.01 kB
✓ built in 7.07s
```

Capacitor 同步：

```text
cap.cmd sync android
Copying web assets ... 10.59ms
[info] Sync finished in 0.09s
```

完整 Gradle debug 构建（无 `-x`、无跳过）：

```text
gradle.bat assembleDebug --no-daemon --console=plain

BUILD SUCCESSFUL in 20s
85 actionable tasks: 30 executed, 55 up-to-date
GRADLE_EXIT=0
DURATION_MS=20572
```

## 4. APK 信息

仓库产物：

```text
路径：app/android/app/build/outputs/apk/debug/app-debug.apk
大小：4,257,980 字节
sha256：549c842b4a5e527d8ce5420669e1ad0f66c0e7627557a5e7dd1719d16746e6a1
```

WorkBuddy 副本已成功复制：

```text
路径：D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk
大小：4,257,980 字节
sha256：549c842b4a5e527d8ce5420669e1ad0f66c0e7627557a5e7dd1719d16746e6a1
```

`aapt2 dump badging`：

```text
package: name='com.stepwhere.app' versionCode='8' versionName='1.0.8'
minSdkVersion:'23'
targetSdkVersion:'35'
application-label:'StepWhere'
launchable-activity: name='com.stepwhere.app.MainActivity'
```

`apksigner verify`：

```text
Verifies
Verified using v1 scheme (JAR signing): true
Verified using v2 scheme (APK Signature Scheme v2): true
Number of signers: 1
```

APK 内含当前 Web 产物：

```text
assets/public/index.html
assets/public/assets/index-DW8mAHSC.js
assets/public/assets/index-DD_S8dny.css
assets/public/assets/index-legacy-B5lTPqH3.js
assets/public/assets/polyfills-legacy-Dc1pNSwr.js
```

## 5. Headless 离线壳回归

后端关闭，Chrome headless/CDP `390×844`：

```json
{
  "banner": "演示模式 / 非真实诊断 · 当前内容只读，不创建作答、不写入数据库\n重试连接",
  "nav_count": 5,
  "nav_disabled": 0,
  "file_inputs_in_demo": 0,
  "routes": {
    "capture": {"active":"#/capture","marker":true},
    "review": {"active":"#/review","marker":true},
    "diagnose": {"active":"#/diagnose","marker":true},
    "retry": {"active":"#/retry","marker":true},
    "log": {"active":"#/log","marker":true}
  },
  "post_count": 0,
  "api_methods": ["GET /api/health"]
}
```

演示模式不挂载 capture-page，五个 tab 仍可切换且只读。

## 6. Headless 在线图片与提交验证

临时 SQLite 后端 + Vite dev：

```json
{
  "entry": {
    "buttons": [
      {"text":"拍照","tag":"BUTTON","tabIndex":0,"height":44},
      {"text":"从相册选择","tag":"BUTTON","tabIndex":0,"height":44}
    ],
    "camera": {"accept":"image/*","capture":"environment","ariaHidden":"true","tabIndex":-1},
    "album": {"accept":"image/*","capture":null,"ariaHidden":"true","tabIndex":-1}
  },
  "valid_selection": {
    "preview": true,
    "name": "stepwhere_r9_valid.png",
    "input_value": "",
    "img_max_width": "100%",
    "alt": "已选择的对照图片预览"
  },
  "removed": true,
  "reselect_same_file": true,
  "url_replaced": true,
  "old_url_revoked": true,
  "invalid_text_error": "仅支持 image/* 图片文件。",
  "oversize_error": "图片不能超过 10MB。",
  "preview_kept_on_invalid": true,
  "file_operation_http_requests": [],
  "file_operation_post_count": 0
}
```

文件选择成功后，只有浏览器读取本机 `blob:` URL 生成预览，没有 HTTP/API/POST 请求。

带图片提交后的 `POST /api/attempts`：

```json
{
  "post_path": "/api/attempts",
  "body_keys": ["case_id", "learner_id", "raw_input"],
  "raw_input": "第一行内容\n第二行内容",
  "learner_ok": true,
  "contains_image_field": false,
  "navigated_to_review": true
}
```

确认图片不进入 Attempt，后续切分与 P1/P2-A 链路一致。

## 7. Harness local 回归

未运行模型模式：

```text
引擎模式：local
生成时间：2026-12-22T19:25:23+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

## 8. 未做项与风险

- 未在真机验证 Android System WebView 下拍照/相册能否弹出系统文件选择器；需用户安装 v1.0.8 复测。
- 若真机 WebView file chooser 不弹，下一轮再评估 Capacitor Camera 插件，本轮不新增依赖或权限。
- OCR/VLM 未接入，图片不识别、不上传、不参与诊断、不持久化。
- 不支持多图、裁剪、旋转、压缩或图片入库。
- 图片预览仅保存在当前页面内存，刷新/离开页面后消失。

## 9. R10：演示模式图片入口 + v1.0.9

### 9.1 改动文件与行号

- 新增 `app/src/components/image-picker.vue`
  - 第 4 行：`demo` props。
  - 第 16–24 行：10MB 限制与在线/演示文案。
  - 第 27–77 行：单张、image MIME、大小校验、object URL 生命周期、清空 input 与移除。
  - 第 83–135 行：拍照/相册按钮、file input、说明、错误与预览。
  - 组件不定义 emit，不读取图片内容、不调用 API、不持久化文件。
- `app/src/pages/capture-page.vue`
  - 第 5 行：引入 `ImagePicker`。
  - 第 90 行：用 `<ImagePicker />` 替换 R9 内联实现；在线行为保持不变。
- `app/src/app-root.vue`
  - 第 17 行：引入 `ImagePicker`。
  - 第 121 行：演示 `/capture` 在“只读示例”卡后挂载 `<ImagePicker demo />`。
- `app/android/app/build.gradle`
  - 第 10–11 行：`versionCode 9`、`versionName "1.0.9"`。

`/review`、`/diagnose`、`/retry`、`/log` 演示区块未改；没有新增依赖、权限或插件。

### 9.2 构建

```text
$ npm.cmd run build
✓ 40 modules transformed.
✓ built in 6.68s
```

```text
cap.cmd sync android
[info] Sync finished in 0.078s
```

完整 Gradle 构建，无 `-x`：

```text
gradle.bat assembleDebug --no-daemon --console=plain
BUILD SUCCESSFUL in 20s
85 actionable tasks: 30 executed, 55 up-to-date
GRADLE_EXIT=0
DURATION_MS=20496
```

### 9.3 v1.0.9 APK

```text
仓库路径：app/android/app/build/outputs/apk/debug/app-debug.apk
WorkBuddy：D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk
大小：4,258,277 字节
sha256：f8ae1f0add8e8ce912cb56100db51c8e448ef20605b717c875ccd9e778ee7026
```

`aapt2`：

```text
package: name='com.stepwhere.app' versionCode='9' versionName='1.0.9'
minSdkVersion:'23'
targetSdkVersion:'35'
application-label:'StepWhere'
launchable-activity: name='com.stepwhere.app.MainActivity'
```

签名：

```text
Verifies
Verified using v1 scheme (JAR signing): true
Verified using v2 scheme (APK Signature Scheme v2): true
```

APK 内含当前资源：

```text
assets/public/assets/index-CrQcq_9c.js
assets/public/assets/index-DD_S8dny.css
assets/public/assets/index-legacy-Ds8-GNjQ.js
assets/public/assets/polyfills-legacy-Dc1pNSwr.js
assets/public/index.html
```

### 9.4 离线演示模式 CDP 验证

后端关闭时：

```json
{
  "banner": "演示模式 / 非真实诊断 · 当前内容只读，不创建作答、不写入数据库\n重试连接",
  "entry": {
    "buttons": [
      {"text":"拍照","tag":"BUTTON","height":44,"tabIndex":0},
      {"text":"从相册选择","tag":"BUTTON","height":44,"tabIndex":0}
    ],
    "camera": {"accept":"image/*","capture":"environment"},
    "album": {"accept":"image/*","capture":null},
    "demo_info": true
  },
  "valid": {"preview":true,"input_value":"","name":"stepwhere_r10_valid.png"},
  "removed": true,
  "reselect_same_file": true,
  "type_error": "仅支持 image/* 图片文件。",
  "size_error": "图片不能超过 10MB。",
  "routes": {
    "capture": {"active":"#/capture","text":true,"file_inputs":2},
    "review": {"active":"#/review","text":true,"file_inputs":0},
    "diagnose": {"active":"#/diagnose","text":true,"file_inputs":0},
    "retry": {"active":"#/retry","text":true,"file_inputs":0},
    "log": {"active":"#/log","text":true,"file_inputs":0}
  },
  "post_count": 0,
  "api_methods": ["GET /api/health"]
}
```

演示文案为“演示模式：图片只在本机预览，不上传、不写入数据库，也不参与诊断”，图片操作不触发 POST 或业务 API。

### 9.5 在线 capture-page 回归

临时 SQLite 后端启动后：

```json
{
  "banner_present": false,
  "online_info": true,
  "preview": true,
  "removed": true,
  "reselect_same_file": true,
  "navigated_to_review": true,
  "post_path": "/api/attempts",
  "body_keys": ["case_id", "learner_id", "raw_input"],
  "raw_input": "第一行\n第二行",
  "contains_image_field": false,
  "learner_ok": true
}
```

抽取组件后，在线图片行为与 R9 一致，图片仍不进入 createAttempt。

### 9.6 Harness local 回归

未运行 model：

```text
引擎模式：local
生成时间：2026-12-22T19:54:42+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

### 9.7 未做项

- 真机 Android System WebView 下拍照/相册 file chooser 仍未测，待用户安装 v1.0.9 复测。
- OCR/VLM 未接入；图片不识别、不上传、不参与诊断、不持久化。
- 不支持多图、裁剪、旋转、压缩或图片入库。

## 10. 真机复测（v1.0.9，2026-12-22 20:10，用户执行，WorkBuddy 记录）

- **设备**：OPPO R11 / MIUI 12.5.1 / Android 10；WebView 实现已切到 Android System WebView。
- **安装包**：v1.0.9（versionCode 9，4,258,277 字节，sha256 `f8ae1f0add8e8ce912cb56100db51c8e448ef20605b717c875ccd9e778ee7026`），离线无后端进入演示模式。
- **观察结果**：
  1. 演示模式 `/capture` 显示「只读示例 · 演示模式 / 对照图片（仅本机预览）」卡片，两个按钮「拍照」「从相册选择」与演示说明文案完整可见；
  2. 点「从相册选择」调起系统图库/文件选择器，选图后返回并显示文件名（`Screenshot_2026-12-22-13-20-42-459_com.stepwhere.app.jpg`）与图片预览；
  3. 点「拍照」调起系统相机，拍摄后返回并显示文件名（`JPEG_20261222_201056_5702404185639146779.jpg`）与手写推导图片预览；
  4. 点「移除图片」后预览与文件名消失，页面回到只读示例卡与学生步骤链，无白屏、无崩溃；
  5. 选择与移除图片过程均为本机预览，无 POST（与 §9.4 headless 结果一致）。
- **仍未验证**：手机在线模式（v1.0.9 未连后端）；OCR/VLM 未接入（图片不识别、不上传、不参与诊断）；真机上非法类型/超 10MB 错误分支仅 headless 覆盖；真机多选/相册权限拒绝等异常路径未测。
- 截图留档：用户提供 3 张（拍照预览、相册选图预览、移除后），不随仓库提交。
