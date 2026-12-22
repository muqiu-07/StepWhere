# StepWhere P2-B 环境与构建报告

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 已执行；Capacitor 安装被环境阻断 |
| 写入者 | CODEX |
| 会签 | DS（待） |
| 基线 | `main` / `6744752` / 2026-12-22 |

## 1. 结论

本轮在 Capacitor 依赖获取阶段受阻：当前执行环境拒绝连接 `registry.npmmirror.com:443`，本机 npm 缓存与磁盘项目中没有 `@capacitor/core`、`@capacitor/cli` 或 `@capacitor/android`。因此没有伪造依赖、配置、Android 工程或 APK，也没有修改 `package.json` / `package-lock.json`。

当前状态：**APK 未构建、未安装、未启动、未做手机截图；Web 构建与 harness 正常。**

## 2. 本机环境

```text
node v24.22.0
npm 11.19.1
java version "21.0.12.1" 2026-08-18 LTS
```

当前工具子进程实际输出：

```text
JAVA_HOME=
ANDROID_HOME=
ANDROID_SDK_ROOT=
```

构建工具位于已知绝对路径 `D:\JDK` 与 `C:\Users\hopeautumn\.cache\android-sdk`；后续可联网构建时应显式注入环境变量。

SDK 组件核对：

```text
platforms\android-35\android.jar=True
build-tools\35.0.0\aapt2.exe=True
platform-tools\adb.exe=True
cmdline-tools\latest\bin\sdkmanager.bat=True
sources\android-35=True
emulator=False
system-images=False
```

```text
Android Debug Bridge version 1.0.41
Version 37.0.3-16887417
```

## 3. Capacitor 安装尝试

先探测 npmmirror：

```text
curl: (7) Failed to connect to registry.npmmirror.com:443 after 36 ms
```

随后尝试安装 Capacitor 7.0.0（适配 Node 20+、JDK 21 与 Android 35）：

```powershell
cd app
npm.cmd install --save-exact `
  @capacitor/core@7.0.0 `
  @capacitor/cli@7.0.0 `
  @capacitor/android@7.0.0 `
  --registry=https://registry.npmmirror.com `
  --fetch-timeout=10000 --fetch-retries=0
```

真实失败输出：

```text
npm error code EACCES
npm error syscall connect
npm error errno EACCES
npm error FetchError: request to https://registry.npmmirror.com/@capacitor%2fandroid failed, reason: connect EACCES 58.218.208.7:443
npm error The operation was rejected by your operating system.
npm error Log files were not written due to an error writing to the directory: D:\C_Migration_20261211\01_npm_cache\npm-cache\_logs
```

退出码为 1，耗时约 2.09 秒。安装失败未修改依赖清单。

当前文件状态：

```text
capacitor.config.js=False
android=False
node_modules/@capacitor=False
node_modules/.bin/cap.cmd=False
node_modules/.bin/cap=False
```

因此以下步骤未执行：

- 未创建 `app/capacitor.config.js`。
- 未运行 `npx cap add android` / `npx cap sync android`。
- 未生成 Gradle wrapper 或 Android 工程。
- 未下载 Gradle/Android 依赖，也未修改任何 Gradle 镜像配置。
- 未修改 `app/package.json` 与 `app/package-lock.json`。

## 4. APK 与构建耗时

预期候选路径：

```text
app/android/app/build/outputs/apk/debug/app-debug.apk
```

实际：

```text
apk_exists=False
```

没有 APK 路径、文件大小或 Android 构建耗时；不得写成可构建或已安装。

## 5. 真机门禁与安装

使用绝对路径调用 ADB，且未输出任何设备序列号：

```text
start_server_exit=-1
devices_total=0
authorized=0
unauthorized=0
offline=0
adb_error=* failed to start daemon | error: cannot connect to daemon
```

本次无法区分“没有连接设备”与“ADB daemon 无法启动”，也没有 Android 版本可记录。因 APK 未构建，未执行 `adb install`、`am start`、`screencap`、`adb reverse` 或任何手机设置变更。

## 6. Web 与 Harness 回归

Web 构建未受影响：

```text
$ cd app
$ npm.cmd run build

transforming...
✓ 39 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.41 kB │ gzip:  0.29 kB
dist/assets/index-CZAYrecA.css    3.43 kB │ gzip:  1.32 kB
dist/assets/index-BgQkaAP8.js   119.08 kB │ gzip: 45.64 kB
✓ built in 1.48s
EXIT=0
```

Harness 未修改。运行期间 DS 的 `016–020` 已作为并发未跟踪文件出现，因此本轮看到 20 例中间工作区；以 WorkBuddy 最终统一复跑为准：

```text
引擎模式：local
生成时间：2026-12-22T00:49:03+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

并发期间，以最终工作区为准。

## 7. 治理文件

`CODEOWNERS` 仅追加两行：

```diff
 /eval/cases/** @ds
+/eval/reports/** @ds
 /docs/contracts/** @ds

 /docs/CR/CR-0004-p2-a-scope.md @ds
+/docs/CR/CR-0005-variant-noerror-closure.md @ds
```

`docs/reviews/codex/p2a-report.md` 仅把会签栏改为：

```text
DS（已会签，见 docs/reviews/ds/p2a-countersign.md）
```

该 countersign 文件在本轮检查时尚未落盘；按任务约定仍先完成栏位修改。

## 8. 遗留风险

1. 必须先在可访问 npm registry 或已预热 Capacitor 7 缓存的环境完成安装，才能生成 Android 工程和 APK。
2. 本轮实际 Node 为 24.22.0；Capacitor 对 Node 22 的锁定与兼容性因安装失败尚未验证。
3. `JAVA_HOME` / `ANDROID_HOME` / `ANDROID_SDK_ROOT` 未被子进程继承，后续必须显式注入绝对路径或写 Gradle `local.properties`。
4. 无 emulator/system-images，模拟器安装不可用；真机是唯一潜在运行环境。
5. ADB daemon 在沙箱中不能启动，真机授权状态、Android 版本、安装和截图均未验证。
6. 因未安装 Capacitor，`package-lock.json` 没有新增条目，也没有 resolved 主机归一化变化。
7. 因未进入 Gradle 阶段，没有镜像改动，也没有 Gradle 下载失败日志。
8. Capacitor WebView 的 `webDir`、Hash 路由、代理不可用时的演示模式、返回键和生命周期均未在 Android 上验证。
9. 没有生成或提交任何 APK、截图、设备序列号、账号或其他个人设备信息。
