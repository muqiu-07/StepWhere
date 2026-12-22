# P2-B CODEX 构建报告 DS 会签

| 项目 | 内容 |
|---|---|
| 会签对象 | `docs/reviews/codex/p2b-build-report.md`（含 §11 R7 补记） |
| 会签结论 | **有条件通过**（仅针对 v1.0.6 构建与离线浏览器实测） |
| 日期 | 2026-12-22 |
| 会签人 | DS / 2026-12-22 |

## 已核对事实

- **APK 版本 1.0.6**：实际产物 `app/android/app/build/outputs/apk/debug/app-debug.apk` 的 `aapt2 dump badging` 为 `versionCode=6`、`versionName=1.0.6`；大小 4,236,424 字节，SHA-256 `51e8b92f5ba0154a7b5d72cac683d83ed9f9485924dce439b7d2adf6cc6c31a3`，与报告 §11.5 一致。`gradle` 配置的 `versionName` 同为 1.0.6。
- **构建**：报告 §11.2 的 Web 构建为 `npm.cmd run build`（39 modules），随后 `cap.cmd sync android` 成功；§11.5 APK 命令为 `gradle.bat assembleDebug --offline --no-daemon --console=plain -x :app:compileDebugJavaWithJavac -x :app:validateSigningDebug`，报告记录 `BUILD SUCCESSFUL in 32s`。这是受沙箱限制的增量打包路径；§11.8 要求普通可写环境再跑标准完整构建，未作为本会签的通过依据。
- **构建签名**：报告记录 `apksigner verify` 通过 v1/v2，签名证书为 `CN=Android Debug`；**仅 debug 签名，不是发布签名包**。
- **浏览器回归**：报告 §11.3 离线演示在 390×844 下五个 tab 均可切换、禁用 0 个、POST 数 0、仅 `GET /api/health`；§11.4 在线模式浏览器实测退出演示、case 数 20。§11.7 harness n=20：切分 20/20、k 8/13=61.54%、类型 8/8、误报 2/7=28.57%。
- **真机观察**：报告 §11.6 记录设备为 OPPO R11 / MIUI 12.5.1 / Android 10；Chrome 133 作为 WebView provider 无法启动，切换到 Android System WebView 后 **v1.0.5** 正常渲染演示模式。**v1.0.6 尚未真机复测**，本轮无 ADB 安装或截图。

## 条件与未验证项

1. **v1.0.6 尚待同设备真机复测**：必须验证演示模式的五个 tab 只读切换、探针清理后的启动与渲染，再更新报告；当前真机事实只到 v1.0.5，不写成 v1.0.6 已真机通过。
2. **手机端在线模式未测**：浏览器在线模式记录不等于真机在线模式通过，后端连通与登录外流程留待实测。
3. **仅 debug 签名**：不能把当前 APK 当作 release 包或生产分发物。
4. **文档收尾（已由 WorkBuddy 于 12-22 12:38–12:40 代记闭环）**：`p2b-build-report.md` 文首状态/会签/基线已更新；`D:\WorkBuddy\2026-12-20-17-22-35\StepWhere-debug.apk` 已替换为 v1.0.6（4,236,424 字节，SHA-256 `51e8b92f…cc6c31a3`），不再是被旧 v1.0.5 占据；WorkBuddy 已完整重跑 `gradle.bat assembleDebug --no-daemon`（无 -x，BUILD SUCCESSFUL in 18s，APK 哈希不变），标准完整构建已复核。此条关闭。

在第 1–3 项完成前，本会签只同意 v1.0.6 的 APK 构建、离线浏览器功能记录和 n=20 本地回归，不把真机在线模式、v1.0.6 真机或发布签名写成已验证。

会签人：DS / 2026-12-22（条件 4 闭环补记：WorkBuddy / 2026-12-22 12:40）
