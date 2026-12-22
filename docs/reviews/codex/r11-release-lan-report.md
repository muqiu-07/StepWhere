# StepWhere R11 Release 签名与局域网在线闭环报告

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 构建、签名、跨源模拟与 headless 验证完成；真机待测 |
| 写入者 | CODEX |
| 会签 | DS（待） |
| 基线 | `main` / `15a16b9` / 2026-12-22 |

## 1. 改动文件与行号

- 新增 `app/src/server-config.js`
  - 第 1、6、14、40、48 行：localStorage key、读取、严格校验保存、清理和 `apiUrl()`。
- `app/src/api-client.js`
  - 第 74 行：业务请求改用 `apiUrl(path)`。
- `app/src/demo-mode.js`
  - 第 40 行：健康探测改用 `apiUrl('/api/health')`。
- 新增 `app/src/components/server-settings.vue`
  - 第 17–48 行：当前地址、保存重试与恢复默认状态机。
  - 第 59–77 行：折叠入口、输入框、帮助和操作按钮。
- `app/src/components/demo-banner.vue`
  - 第 3、12 行：演示横幅内挂载 `ServerSettings compact`。
- `app/src/app-root.vue`
  - 第 18、173 行：在线页面 router-view 上方挂载同一组件。
- `app/src/styles.css`
  - 服务器设置折叠面板、当前地址、输入和按钮样式。
- `server/main.py`
  - 第 14–24 行：读取 `STEPWHERE_CORS_ORIGINS`。
  - 第 35 行：使用动态 CORS origins。
- `app/capacitor.config.js`
  - 第 4–5 行：`server.cleartext=true`、`android.allowMixedContent=true`。
- `app/android/app/src/main/res/xml/network_security_config.xml`
  - 第 3 行：`cleartextTrafficPermitted=true`。
- `app/android/app/src/main/AndroidManifest.xml`
  - 第 8、12 行：network security config 与 `usesCleartextTraffic=true`。
- `app/android/app/build.gradle`
  - 第 3–9 行：读取仓库根 `keystore.properties`，缺失时 warning。
  - 第 17–23 行：条件式 release signing config。
  - 第 32–33 行：`versionCode 10`、`versionName "1.0.10"`。
  - 第 44–45 行：release build type 关联 signing config。

未修改其他 server 文件、Prompt、eval、数据契约、项目计划或夹具。

## 2. 后端地址配置

Key：

```text
stepwhere_api_base
```

行为：

- 未保存或清空时返回空字符串，所有请求保持同源 `/api/*`。
- `setApiBaseUrl(raw)`：
  - trim 并去尾部 `/`。
  - 允许空值，空值会删除 localStorage key。
  - 非空值必须匹配 `http://` 或 `https://` 加 host[:port]。
  - 拒绝路径、查询、片段、用户信息、空白和越界端口。
  - 非法值在写 localStorage 前抛中文错误。
- `apiUrl(path)` 返回保存的 base 与 path 拼接结果。
- api-client 和健康 probe 都使用该函数，避免 api-client 与 demo-mode 循环依赖。

ServerSettings：

- 折叠入口摘要为“服务器地址”，在演示横幅和在线页面均可打开。
- 当前生效地址可见：空值显示“同源（当前页面）”。
- 输入框占位：`http://192.168.1.10:8000`。
- “保存并重试”保存后调用 `probeBackend()`。
- “恢复默认”清除 localStorage、恢复同源并立即探测。
- 非法地址行内报错且不覆盖原值。
- 帮助文案包含：

```text
留空=同源；手机演示：电脑用 STEPWHERE_CORS_ORIGINS=* uvicorn server.main:app --host 0.0.0.0 --port 8000 启动，手机与电脑同一 Wi-Fi，填 http://<电脑局域网IP>:8000
```

## 3. CORS

`STEPWHERE_CORS_ORIGINS`：

- 未设置：保持 `http://127.0.0.1:5173`、`http://localhost:5173`。
- 值为 `*`：`allow_origins=["*"]`。
- 其他值：按逗号拆分并去除两侧空白。
- `allow_credentials` 继续为 `False`。
- methods/headers 保持 `GET, POST, PUT, OPTIONS` 与 `Content-Type`。

实测预检：

```text
OPTIONS /api/attempts
Origin: http://127.0.0.1:8090
Access-Control-Request-Method: POST
Access-Control-Request-Headers: content-type

HTTP/1.1 200 OK
access-control-allow-origin: *
access-control-allow-methods: GET, POST, PUT, OPTIONS
access-control-allow-headers: Accept, Accept-Language, Content-Language, Content-Type
```

## 4. Android 局域网明文策略

- Capacitor 7.0.0 配置实际识别并输出：

```text
cleartext=True
allowMixedContent=True
```

- Manifest 与 network security config 允许 WebView 向局域网 HTTP 后端发起请求。
- 取舍：仅用于同一 Wi-Fi 下的演示/联调；明文 HTTP 不防窃听或篡改。正式线上部署应改为 HTTPS，并移除 cleartext、mixed-content 与 network security config 放行。
- 未新增任何 Android 权限；既有 INTERNET 权限足够。

## 5. Release 签名

- Gradle 仅检查仓库根 `keystore.properties` 是否存在，再用 Java Properties 读取。
- 文件存在时配置 release 的 `storeFile/storePassword/keyAlias/keyPassword`；本报告与构建输出不包含任何密码或 properties 内容。
- 文件缺失时打印一条 warning，不配置 release signingConfig，不中断 debug 构建。
- `minifyEnabled false` 保持。
- 本次密钥文件存在，release 已成功签名。

## 6. 构建与 APK

Web：

```text
$ cd app
$ npm.cmd run build
✓ 42 modules transformed.
✓ built in 11.41s
```

Capacitor：

```text
cap.cmd sync android
[info] Sync finished in 0.099s
```

完整构建：

```text
gradle.bat assembleDebug assembleRelease --no-daemon --console=plain

BUILD SUCCESSFUL in 1m 21s
199 actionable tasks: 151 executed, 48 up-to-date
GRADLE_EXIT=0
DURATION_MS=81673
```

### Debug APK

```text
仓库路径：app/android/app/build/outputs/apk/debug/app-debug.apk
WorkBuddy：D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk
大小：4,261,861 字节
sha256：bee31f724fa4263777c726c018fb245ae5998f425972dd80128d8917cdb8f194
```

### Release APK

```text
仓库路径：app/android/app/build/outputs/apk/release/app-release.apk
WorkBuddy：D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-release.apk
大小：3,336,944 字节
sha256：26d8d761bbf5a51c0bea9e19ec809066cc83a105e47192a8302d17aaa5aec19d
```

两包 `aapt2`：

```text
package: name='com.stepwhere.app' versionCode='10' versionName='1.0.10'
minSdkVersion:'23'
targetSdkVersion:'35'
application-label:'StepWhere'
launchable-activity: name='com.stepwhere.app.MainActivity'
```

签名者与方案：

```text
Debug:
Verifies
Verified using v1 scheme: true
Verified using v2 scheme: true
Signer #1 certificate DN: C=US, O=Android, CN=Android Debug

Release:
Verifies
Verified using v1 scheme: true
Verified using v2 scheme: true
Signer #1 certificate DN: CN=StepWhere, OU=StepWhere, O=StepWhere, L=Nanjing, ST=Jiangsu, C=CN
```

## 7. Headless 验证

### 7.1 无后端、无保存地址

静态 dist 运行于 `http://127.0.0.1:8090`，后端关闭：

```json
{
  "banner_has_server_entry": true,
  "nav_count": 5,
  "nav_disabled": 0,
  "routes": {
    "capture": "#/capture",
    "review": "#/review",
    "diagnose": "#/diagnose",
    "retry": "#/retry",
    "log": "#/log"
  },
  "invalid_abc": "服务器地址格式不正确，请输入 http:// 或 https:// 开头的 host[:port]，不要包含路径或查询。",
  "invalid_path": "服务器地址格式不正确，请输入 http:// 或 https:// 开头的 host[:port]，不要包含路径或查询。",
  "stored_after_invalid_1": null,
  "stored_after_invalid_2": null,
  "stored_cleared": true,
  "post_count": 0,
  "api_methods": ["GET http://127.0.0.1:8090/api/health"]
}
```

### 7.2 跨源局域网路径

后端：

```text
STEPWHERE_CORS_ORIGINS=*
uvicorn server.main:app --host 0.0.0.0 --port 8000
```

页面在 `http://127.0.0.1:8090`，保存地址 `http://127.0.0.1:8000`：

```json
{
  "after_save": {
    "stored": "http://127.0.0.1:8000",
    "banner": false,
    "cases": 20
  },
  "after_reload": {
    "stored": "http://127.0.0.1:8000",
    "banner": false,
    "cases": 20
  },
  "chain": {
    "review": true,
    "diagnose_k2": true,
    "retry_correct": true
  },
  "browser_preflights": [
    {"path":"/api/attempts","status":200,"allowOrigin":"*"},
    {"path":"/api/attempts/attempt_16596734a59e/steps","status":200,"allowOrigin":"*"},
    {"path":"/api/attempts/attempt_16596734a59e/retry","status":200,"allowOrigin":"*"}
  ],
  "after_restore_default": {
    "stored": null,
    "banner": true
  }
}
```

浏览器真实 POST 目标：

```text
/api/attempts
/api/attempts/{id}/diagnose
/api/attempts/{id}/retry
```

清空地址后恢复默认并立即探测同源；静态站点没有 `/api` 后端，因此回到演示模式。

### 7.3 无保存地址的同源在线路径

Vite 5173 + 临时后端：

```json
{
  "banner_present": false,
  "cases": 20,
  "stored_base": null,
  "capture_heading": true,
  "image_inputs": 2
}
```

未保存地址时行为与 v1.0.9 一致。

## 8. Harness local 回归

未运行 model：

```text
引擎模式：local
生成时间：2026-12-22T20:34:01+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

## 9. 真机待测步骤

1. 电脑与手机连接同一 Wi-Fi。
2. 电脑仓库根启动后端：

```powershell
$env:STEPWHERE_CORS_ORIGINS='*'
.venv\Scripts\python.exe -m uvicorn server.main:app --host 0.0.0.0 --port 8000
```

3. Windows 防火墙需允许 Python/8000 端口入站；用 `ipconfig` 查看电脑局域网 IPv4。
4. 手机安装 `StepWhere-release.apk`。
5. 打开应用，在“服务器地址”填 `http://<电脑局域网IP>:8000`，点击“保存并重试”。
6. 检查演示横幅消失、题目数量为 20、capture 页可输入并完成校对/定位/重写。
7. 可再点“恢复默认”检查同源不可用时返回演示模式。

本轮未做真机局域网安装/连接实测，未验证手机系统 WebView 对明文跨源和混合内容的实际策略；如果被拦截，优先检查网络、防火墙、IPv4、CORS 与 WebView 版本。
