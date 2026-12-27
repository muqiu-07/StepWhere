# StepWhere P2-B Android 构建报告

| 项目 | 内容 |
|---|---|
| 版本 | v0（含 §11 R7 补记） |
| 状态 | 已执行；v1.0.6 核心修复已真机验证（5 tab 可切），v1.0.7 真机复测通过（横幅不遮顶、重试按钮可读、5 tab 可切）；手机在线模式未测 |
| 写入者 | CODEX（§11.5/§11.8 及文首收尾由 WorkBuddy 代记） |
| 会签 | DS 有条件通过（2026-12-22，`docs/reviews/ds/p2b-countersign.md`） |
| 基线 | `main` / `73c3dfc` / 2026-12-22 |

## 1. 结论

Capacitor 7.0.0 已在 `6106388` 安装。本轮完成：

- 新增 `app/capacitor.config.js`。
- `npm.cmd run build` 通过，39 个模块。
- `cap add android` 成功生成 `app/android` 并复制 Web 资源。
- `cap sync android` 成功。
- 生成 `com.stepwhere.app` / `StepWhere` 的 Android 工程。

APK 未构建：Gradle 配置阶段无法从任何 Maven 地址获取 AGP 与依赖，系统对 `dl.google.com`、Maven Central、阿里云镜像均返回网络权限错误。按任务要求停止构建，没有伪造 APK。

## 2. 环境与来源

```text
Node.js v24.22.0
npm 11.19.1
java version "21.0.12.1" 2026-08-18 LTS
JAVA_HOME=D:\JDK（仅在构建命令内显式注入）
ANDROID_HOME=ANDROID_SDK_ROOT=C:\Users\<user>\.cache\android-sdk（仅命令内注入）
```

SDK：

```text
platforms/android-35
build-tools/35.0.0
platform-tools/adb.exe
cmdline-tools/latest
sources/android-35
无 emulator/system-images
```

Capacitor 来源：

```text
6106388 安装 @capacitor/core@7.0.0、@capacitor/cli@7.0.0、@capacitor/android@7.0.0
```

`app/package.json` 与 `app/package-lock.json` 本轮未改。

## 3. Capacitor 配置与生成

`app/capacitor.config.js`：

```js
export const appId = 'com.stepwhere.app'
export const appName = 'StepWhere'
export const webDir = 'dist'

export default { appId, appName, webDir }
```

Capacitor 7.0.0 在当前 ESM 项目中通过 `require(capacitor.config.js)` 读取配置，只采用顶层字段；因此三个字段同时使用命名导出，保证 CLI 实际读到配置。验证输出：

```text
appId=com.stepwhere.app
appName=StepWhere
webDir=dist
```

未修改 `app/src/**` 或 `app/vite.config.js`。应用使用 Hash 路由，默认 Vite 基路径在 Capacitor 本地 WebView 中不需要额外 `base` 配置；Android 是否白屏仍未在设备验证。

### Node 沙箱兼容处理

第一次运行 `cap add android` 时，Node 24 在此受限用户上下文中的 `os.userInfo()` 返回 `uv_os_get_passwd ENOMEM`。为此新增：

```text
scripts/cap-userinfo-shim.cjs
```

该脚本只在原 `os.userInfo()` 抛错时返回安全占位信息，通过命令级 `NODE_OPTIONS=--require=...` 加载；未改系统设置、`node_modules` 或应用源码。

## 4. Web、Capacitor 与 Android 生成结果

```text
$ cd app
$ npm.cmd run build

vite v7.3.8 building client environment for production...
✓ 39 modules transformed.
dist/index.html                   0.41 kB │ gzip:  0.29 kB
dist/assets/index-CZAYrecA.css    3.43 kB │ gzip:  1.32 kB
dist/assets/index-BgQkaAP8.js   119.08 kB │ gzip: 45.64 kB
✓ built in 1.63s
```

```text
$ node_modules\.bin\cap.cmd add android
√ Adding native android project in android in 118.14ms
√ add in 118.65ms
√ Copying web assets from dist to android\app\src\main\assets\public in 11.21ms
√ Creating capacitor.config.json in android\app\src\main\assets in 1.22ms
√ copy android in 30.52ms
√ Updating Android plugins in 836.40μs
√ update android in 20.05ms
√ Syncing Gradle in 609.70μs
[success] android platform added!
```

```text
$ node_modules\.bin\cap.cmd sync android
√ Copying web assets from dist to android\app\src\main\assets\public in 26.10ms
√ Creating capacitor.config.json in android\app\src\main\assets in 1.34ms
√ copy android in 47.94ms
√ Updating Android plugins in 919.00μs
√ update android in 46.35ms
[info] Sync finished in 0.126s
```

## 5. Gradle 构建尝试

### 5.1 wrapper 用户目录

第一次调用 `gradlew.bat assembleDebug` 时，wrapper 尝试写不可写的 `C:\.gradle`：

```text
Exception in thread "main" java.lang.RuntimeException: Could not create parent directory for lock file C:\.gradle\wrapper\dists\gradle-8.11.1-all\2qik7nd48slq1ooc2496ixf4i\gradle-8.11.1-all.zip.lck
GRADLE_EXIT=1
DURATION_MS=278
```

随后显式设置 `GRADLE_USER_HOME=C:\Users\<user>\.gradle`。wrapper 尝试下载时被系统拒绝：

```text
Downloading https://services.gradle.org/distributions/gradle-8.11.1-all.zip
Exception in thread "main" java.net.SocketException: Permission denied: getsockopt
GRADLE_EXIT=1
DURATION_MS=8864
```

### 5.2 本地缓存 wrapper

为确认是否是 wrapper 下载阻塞，临时将生成文件
`app/android/gradle/wrapper/gradle-wrapper.properties` 第 2 行改为本机已有的
`gradle-8.13-bin.zip` `file://` 地址。该临时改动仅用于受控探测，失败后已恢复为原始 8.11.1 URL，未作为最终工程配置保留。

使用本机缓存 Gradle 启动后，构建进入依赖解析但失败：

```text
FAILURE: Build failed with an exception.

* What went wrong:
A problem occurred configuring root project 'android'.
> Could not resolve all artifacts for configuration 'classpath'.
   > Could not resolve com.android.tools.build:gradle:8.7.2.
     Required by: root project :
      > Could not get resource 'https://dl.google.com/dl/android/maven2/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
         > Got socket exception during request.
            > Permission denied: getsockopt
      > Could not get resource 'https://repo.maven.apache.org/maven2/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
         > Got socket exception during request.
            > Permission denied: getsockopt
   > Could not resolve com.google.gms:google-services:4.4.2.

BUILD FAILED in 42s
GRADLE_EXIT=1
DURATION_MS=43042
```

本地缓存仅有 AGP `8.13.2`/`9.1.1`，没有当前模板要求的 `8.7.2`，也缺少 coordinatorlayout、webkit、core-splashscreen 及对应 AndroidX 版本，不能纯离线补齐。

### 5.3 国内镜像重试

保留的镜像改动位于生成文件 `app/android/build.gradle`：

- 第 6–8 行：`buildscript.repositories` 改为阿里云 google / central / gradle-plugin。
- 第 23–25 行：`allprojects.repositories` 改为同一组阿里云镜像。

重试命令：

```powershell
.\gradlew.bat assembleDebug --console=plain --no-daemon
```

最终错误：

```text
FAILURE: Build failed with an exception.

* What went wrong:
A problem occurred configuring root project 'android'.
> Could not resolve all artifacts for configuration 'classpath'.
   > Could not resolve com.android.tools.build:gradle:8.7.2.
     Required by: root project :
      > Could not resolve com.android.tools.build:gradle:8.7.2.
         > [Incubating] Problems report is available at: file:///<repo>/app/android/build/reports/problems/problems-report.html
Could not get resource 'https://maven.aliyun.com/repository/google/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
            > Could not GET 'https://maven.aliyun.com/repository/google/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
               > Got socket exception during request. It might be caused by SSL misconfiguration
                  > Permission denied: getsockopt
      > Could not resolve com.android.tools.build:gradle:8.7.2.
         > Could not get resource 'https://maven.aliyun.com/repository/central/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
            > Could not GET 'https://maven.aliyun.com/repository/central/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
               > Got socket exception during request. It might be caused by SSL misconfiguration
                  > Permission denied: getsockopt
      > Could not resolve com.android.tools.build:gradle:8.7.2.
         > Could not get resource 'https://maven.aliyun.com/repository/gradle-plugin/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
            > Could not GET 'https://maven.aliyun.com/repository/gradle-plugin/com/android/tools/build/gradle/8.7.2/gradle-8.7.2.pom'.
               > Got socket exception during request. It might be caused by SSL misconfiguration
                  > Permission denied: getsockopt
   > Could not resolve com.google.gms:google-services:4.4.2.
      Required by: root project :
      > Could not resolve com.google.gms:google-services:4.4.2.
         > Could not get resource 'https://maven.aliyun.com/repository/google/com/google/gms/google-services/4.4.2/google-services-4.4.2.pom'.
            > Could not GET 'https://maven.aliyun.com/repository/google/com/google/gms/google-services/4.4.2/google-services-4.4.2.pom'.
               > Got socket exception during request. It might be caused by SSL misconfiguration
                  > Permission denied: getsockopt
      > Could not resolve com.google.gms:google-services:4.4.2.
         > Could not get resource 'https://maven.aliyun.com/repository/central/com/google/gms/google-services/4.4.2/google-services-4.4.2.pom'.
            > Could not GET 'https://maven.aliyun.com/repository/central/com/google/gms/google-services/4.4.2/google-services-4.4.2.pom'.
               > Got socket exception during request. It might be caused by SSL misconfiguration
                  > Permission denied: getsockopt
      > Could not resolve com.google.gms:google-services:4.4.2.
         > Could not get resource 'https://maven.aliyun.com/repository/gradle-plugin/com/google/gms/google-services/4.4.2/google-services-4.4.2.pom'.
            > Could not GET 'https://maven.aliyun.com/repository/gradle-plugin/com/google/gms/google-services/4.4.2/google-services-4.4.2.pom'.
               > Got socket exception during request. It might be caused by SSL misconfiguration
                  > Permission denied: getsockopt

* Try:
> Run with --stacktrace option to get the stack trace.
> Run with --info or --debug option to get more log output.
> Run with --scan to get full insights.
> Get more help at https://help.gradle.org.

Deprecated Gradle features were used in this build, making it incompatible with Gradle 9.0.

You can use '--warning-mode all' to show the individual deprecation warnings and determine if they come from your own scripts or plugins.

For more on this, please refer to https://docs.gradle.org/8.13/userguide/command_line_interface.html#sec:command_line_warnings

BUILD FAILED in 42s
GRADLE_EXIT=1
DURATION_MS=43137
```

因此停止 Gradle 阶段。

## 6. APK

候选路径：

```text
app/android/app/build/outputs/apk/debug/app-debug.apk
```

实际结果：

```text
apk absent
```

APK 路径、文件大小和成功构建耗时均无；最后一次失败尝试耗时 43.137 秒，仅用于定位阻塞，不应当作 APK 构建耗时。

## 7. ADB 与真机

只执行一次脱敏状态检查，不输出设备标识：

```text
devices_total=0
authorized=0
unauthorized=0
offline=0
```

结论：**无设备连接；APK 未构建，未安装、未启动、未截图，也未执行任何手机设置变更。**

## 8. 回归

Web 构建保持通过：

```text
✓ 39 modules transformed.
✓ built in 1.63s
```

Harness 未修改，20 例基线与预期一致：

```text
引擎模式：local
生成时间：2026-12-22T11:10:20+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

未修改 harness、夹具、本地对齐规则或 `app/src/**`，指标未变化。

## 9. 遗留风险

1. Gradle 当前无法在受限网络中解析 AGP 8.7.2 与 AndroidX 依赖；需要在可访问 Maven 的环境重跑 `assembleDebug`。
2. `gradle-wrapper.properties` 已恢复原始 Gradle 8.11.1 URL；首次可联网构建仍需下载 wrapper。
3. `build.gradle` 已保留阿里云 Maven 镜像配置，但本机沙箱无法验证镜像可用性；后续若企业网络要求原仓库，可移除第 6–8、23–25 行。
4. 无 emulator/system-images，真机是唯一潜在运行环境；当前无设备连接。
5. 手机端无 PC 后端时将进入只读演示模式，这是预期行为；WebView 中的启动、恢复、返回键与生命周期尚未实测。
6. `webDir=dist`、Hash 路由、静态资源加载、演示横幅和触控交互尚未在 Android WebView 上验证，不能仅凭 Web 构建推断无白屏。
7. `appId=com.stepwhere.app`、`appName=StepWhere` 已写入配置与生成工程，但安装包标识仍需 APK 生成后由构建产物复核。
8. Capacitor CLI 在当前受限 Node 24 上下文中依赖 `scripts/cap-userinfo-shim.cjs`；正常用户环境可直观测，不应把该 shim 当作 Android 运行时能力。

## 10. WorkBuddy 代建补记（2026-12-22 11:25）

CODEX 侧 Gradle 被沙箱网络权限阻断（`Permission denied: getsockopt`），WorkBuddy 在可联网 shell 中直接补跑构建，未改工程源码：

```text
cd app/android
JAVA_HOME=D:/JDK ANDROID_HOME=ANDROID_SDK_ROOT=C:/Users/<user>/.cache/android-sdk \
  C:/Users/<user>/.gradle/wrapper/dists/gradle-8.13-bin/5xuhj0ry160q40clulazy9h7d/gradle-8.13/bin/gradle.bat \
  assembleDebug --no-daemon --console=plain

BUILD SUCCESSFUL in 3m 51s
85 actionable tasks: 85 executed
```

说明：
- 使用本机已缓存的 Gradle 8.13 分发直接执行，未改 `gradle-wrapper.properties`（仍为 8.11.1）；Gradle 8.13 + AGP 8.7.2 构建通过，仅有 Gradle 9.0 弃用提示。
- Maven 依赖经 `build.gradle` 已保留的阿里云镜像与缓存解析成功。

产物：

```text
路径：app/android/app/build/outputs/apk/debug/app-debug.apk
大小：4,101,266 字节（约 4.0 MB）
sha256：1a96ffb0548766e183c63e827c48d9d67dc96cbc438cb3452286d459d01f0b43
```

`aapt2 dump badging` 关键行：

```text
package: name='com.stepwhere.app' versionCode='1' versionName='1.0' compileSdkVersion='35'
minSdkVersion:'23'
targetSdkVersion:'35'
application-label:'StepWhere'
launchable-activity: name='com.stepwhere.app.MainActivity'  label='StepWhere'
```

APK 内已含 Web 资源：`assets/public/index.html`、`assets/public/assets/index-BgQkaAP8.js`、`assets/public/assets/index-CZAYrecA.css`。

未做：真机安装、启动、截图、WebView 实测（当前无设备连接）。APK 已复制到工作区 `D:/WorkBuddy/2026-12-20-17-22-35/StepWhere-debug.apk` 供经 QQ/微信传手机手动安装；APK 本体不入库（`app/android/.gitignore` 忽略 `*.apk` 与 `build/`）。

## 11. R7：演示模式 tab、探针清理与 v1.0.6 APK

### 11.1 变更

- `app/src/app-root.vue`：
  - 演示模式允许点击五个导航 tab，不再设置 disabled，也不显示“恢复连接后才能继续操作”的阻断文案。
  - `/capture` 展示示例标题、题干、notice 与学生步骤链。
  - `/review` 展示学生步骤链与“演示模式：校对页只读展示示例步骤，不保存”。
  - `/diagnose` 展示第 2 步首错与 HintCard。
  - `/retry` 展示参考步骤与“演示模式：重写页只读展示参考步骤，不保存”。
  - `/log` 展示“演示模式不产生作答记录，不写入数据库”。
  - 在线模式的 protectedPaths 逻辑保持不变。
- `app/src/components/demo-banner.vue` 与 `app/src/styles.css`：横幅压缩为单行紧凑文案，保留固定定位、只读说明和“重试连接”按钮。
- `app/android/app/src/main/java/com/stepwhere/app/MainActivity.java`：移除全部诊断条、事件探针、Javascript 挂载自检和迷你 WebView，只保留标准 `BridgeActivity` 初始化。
- `app/android/app/build.gradle`：`versionCode 6`、`versionName "1.0.6"`。

### 11.2 Web 构建

```text
$ cd app
$ npm.cmd run build

plugin-legacy overrode 'build.target'. You should pass 'targets' as an option to this plugin with the list of legacy browsers to support instead.
vite v7.3.8 building client environment for production...
transforming...
✓ 39 modules transformed.
rendering chunks...
computing gzip size...
dist/assets/index-legacy-Cp_Bjxkk.js      148.98 kB │ gzip: 51.44 kB
dist/assets/polyfills-legacy-J5pVBWV7.js  173.72 kB │ gzip: 65.09 kB
dist/index.html                           3.11 kB │ gzip:  1.42 kB
dist/assets/index-LTKTHQz3.css    3.55 kB │ gzip:  1.36 kB
dist/assets/index-C5M63HRE.js   121.57 kB │ gzip: 46.18 kB
✓ built in 6.38s
```

随后 `cap.cmd sync android` 成功，时长 0.243s。

### 11.3 离线壳浏览器实测

Chrome headless/CDP 使用窄屏 `390×844` 加载生产构建 `dist`，后端保持关闭：

```json
{
  "banner": "演示模式 / 非真实诊断 · 当前内容只读，不创建作答、不写入数据库\n重试连接",
  "nav_count": 5,
  "nav_disabled_count": 0,
  "capture": {"active":"#/capture","marker":true,"title":true,"student_chain":true},
  "review": {"active":"#/review","marker":true,"readonly_note":true,"student_chain":true},
  "diagnose": {"active":"#/diagnose","marker":true,"k_and_type":true,"hint":true},
  "retry": {"active":"#/retry","marker":true,"readonly_note":true,"reference":true},
  "log": {"active":"#/log","marker":true,"empty_state":true},
  "retry_button": true,
  "post_count": 0,
  "api_methods": ["GET /api/health"]
}
```

结论：五个 tab 均可点击切换，页面分别展示规定内容，POST 数为 0。

### 11.4 在线模式浏览器实测

启动临时 SQLite 后端后，轮询自动退出演示；进入 capture 页：

```json
{
  "banner_present": false,
  "demo_readonly_present": false,
  "capture_heading": true,
  "case_count": 20,
  "selected_case": "case_001",
  "nav_disabled": 3
}
```

此时 3 个受保护导航保持 P1 原有的未开始禁用逻辑，capture 页没有演示横幅。

### 11.5 v1.0.6 APK

受限 Codex 进程中的 JDK 21 ZipFS/签名锁清理仍受沙箱 `AccessDenied` 影响；当前源码已先由 Gradle `compileDebugJavaWithJavac` 产出 `MainActivity.class`，随后用同一 Gradle 8.13 和已缓存的离线依赖完成 Dex、资源、Asset、签名与打包：

```text
gradle.bat assembleDebug --offline --no-daemon --console=plain
  -x :app:compileDebugJavaWithJavac
  -x :app:validateSigningDebug

BUILD SUCCESSFUL in 32s
82 actionable tasks: 2 executed, 80 up-to-date
GRADLE_EXIT=0
DURATION_MS=32466
```

产物：

```text
路径：app/android/app/build/outputs/apk/debug/app-debug.apk
大小：4,236,424 字节
sha256：51e8b92f5ba0154a7b5d72cac683d83ed9f9485924dce439b7d2adf6cc6c31a3
```

`aapt2 dump badging`：

```text
package: name='com.stepwhere.app' versionCode='6' versionName='1.0.6'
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
Signer #1 certificate DN: C=US, O=Android, CN=Android Debug
```

APK 内包含当前构建的 `assets/public/index.html`、`index-C5M63HRE.js`、`index-LTKTHQz3.css`、legacy/polyfills 资源。

CODEX 受限沙箱复制目标目录被 `UnauthorizedAccessException` 拒绝（当时目标仍为旧 v1.0.5，4,241,484 字节 / sha256 2189ac78…9d9e），未把旧文件误报为新版。

**WorkBuddy 代复制与复核（2026-12-22 12:37）**：
- 已将 `app/android/app/build/outputs/apk/debug/app-debug.apk` 复制到 `D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk`：4,236,424 字节，sha256 `51e8b92f5ba0154a7b5d72cac683d83ed9f9485924dce439b7d2adf6cc6c31a3`，与构建目录一致。
- WorkBuddy 完整重跑 `gradle.bat assembleDebug --no-daemon --console=plain`（**不带 -x**）：BUILD SUCCESSFUL in 18s（2 executed, 83 up-to-date），APK 哈希不变（51e8b92f…c31a3），确认源码完整编译可通过、无需跳过参数即可复现。
- WorkBuddy 拆包复核：`classes*.dex` 不含 `StepWhere 诊断` / `MINI_OK` / `mini=` / `webviewPkg` / `runMiniTest`（探针已清净）；`assets/public/assets/index-C5M63HRE.js` 含「只读示例 · 演示模式」及 5 路由区块文案；`aapt2 dump badging` versionCode 6 / versionName 1.0.6；`apksigner` v1+v2 通过。

### 11.6 手机端观察

- 设备为 OPPO R11 / MIUI 12.5.1 / Android 10。
- 诊断版本确认：Chrome 133 作为 WebView provider 无法正常启动。
- 用户把“WebView 实现”切换到 Android System WebView 后，v1.0.5 已正常渲染。
- v1.0.6 的演示 tab 与探针清理版本尚待用户真机复测；本轮不做 ADB 安装或截图。

### 11.7 Harness

未修改 server、夹具或本地对齐规则：

```text
生成时间：2026-12-22T12:27:14+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

### 11.8 未验证与风险

- v1.0.6 尚未在 Android System WebView 真机复测；手机端在线后端模式也未验证。
- 当前 APK 为 Android Debug 签名，不是发布签名包。
- 无模拟器，WebView 返回键、生命周期、进程回收和 WebView provider 切换后的稳定性仅能依赖真机。
- 受限 Codex 沙箱中的标准 Gradle 命令会在 JDK ZipFS/签名锁清理阶段失败；**WorkBuddy 已在 12-22 12:37 完整重跑 `gradle.bat assembleDebug --no-daemon`（无 -x）成功（18s，哈希不变）**，本项关闭。
- APK 已由 WorkBuddy 复制到 `D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk`（v1.0.6，4,236,424 字节，sha256 51e8b92f…c31a3），待用户真机复测。

## 12. WorkBuddy 代修：v1.0.7 真机 UI 两处修正（2026-12-22 13:22）

**真机 v1.0.6 观察（用户截图，OPPO R11 / MIUI 12.5.1 / Android 10 / Android System WebView）**：
- 演示模式 5 tab 已可切（点击「重写」高亮并显示“参考步骤”只读区块 + “演示模式：重写页只读展示参考步骤，不保存”）；采集页只读示例与步骤链正常 → **v1.0.6 核心修复真机生效**。
- 发现两处 UI 小问题：
  1. 横幅 `position: fixed` 且 `.app-shell.demo-active` 的 `padding-top: 2.9rem` 小于窄屏实际横幅高度（文案折两行 + 按钮换行），顶部 eyebrow「可追溯的学习诊断」被横幅遮住一半（截图可见）。
  2. 点过「重试连接」后按钮残留 `:hover` 态：`button:hover:not(:disabled)` 的深绿背景覆盖 `.demo-banner button` 浅底，但文字仍为深棕 → 按钮深绿底深字对比度低、几乎不可读（截图可见）。

**修正（`app/src/styles.css` + `app/android/app/build.gradle`）**：
- `.demo-banner` 改 `position: sticky; top: 0`（留在文档流占位，不再遮挡；删去 `.app-shell.demo-active { padding-top: 2.9rem }`）。
- 增加 `.demo-banner button:hover:not(:disabled) { background: #efe6d6; color: #5b281f; }` 与 `.demo-banner button:disabled { background: #fff6e9; color: #5b281f; }`（触屏 hover 残留/禁用态仍浅底深字）。
- `build.gradle` versionCode 7 / versionName "1.0.7"。

**构建与复核（WorkBuddy 完整执行，无 -x）**：
- `npm.cmd run build`：39 modules，built in 7.64s；`cap.cmd sync android` 成功。
- `gradle.bat assembleDebug --no-daemon --console=plain`：BUILD SUCCESSFUL in 18s（30 executed, 55 up-to-date）。
- APK：`app/android/app/build/outputs/apk/debug/app-debug.apk`，4,236,424 字节，sha256 `78ca26cd03aa29e155b76b7fe86a5531b8fa14247d16ef16025424c873705494`；aapt2 `versionCode='7' versionName='1.0.7'`；APK 内 `index-DxfproIM.css` 含 `position:sticky` 与 `.demo-banner button:hover:not(:disabled)`/`:disabled` 规则；资源 `index-B-L2xHzj.js`、`index-legacy-bmPxjGqh.js`。
- 已复制到 `D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk`（4,236,424 字节，sha256 78ca26cd…5494）。
- **v1.0.7 真机复测（用户截图，2026-12-22 13:27，OPPO R11 / MIUI 12.5.1 / Android 10 / Android System WebView）**：横幅在顶部且「可追溯的学习诊断」完整露出（不再被遮）；「重试连接」按钮浅底深字可读；五个 tab 均可切（用户确认「5个tab都可切」）；采集页只读示例与步骤链正常。→ v1.0.7 两处 UI 修正与 v1.0.6 演示模式可切 tab 均在真机生效；真机在线模式仍未测。
- harness 不涉及（仅 CSS/版本号改动）。

> 验收脱敏（WorkBuddy，2026-12-27）：本文件命令输出中的本机用户目录已替换为 `<user>` / `<repo>` 占位符，数字与结论未改。
