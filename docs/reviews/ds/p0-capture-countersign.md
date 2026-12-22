# P0 采集入口 CODEX 报告 DS 会签

| 项目 | 内容 |
|---|---|
| 会签对象 | `docs/reviews/codex/p0-capture-report.md`（R9，v1.0.8 部分） |
| 对应提交 | `c3bd0af`（CODEX R9，2026-12-22） |
| 会签结论 | **有条件通过**（条件 1 真机复测已于 2026-12-22 闭环） |
| 日期 | 2026-12-22 |
| 会签人 | DS / 2026-12-22 |

## 已核对事实

- **APK**：实际 `app/android/app/build/outputs/apk/debug/app-debug.apk` 的 `aapt2 dump badging` 为 `versionCode=8`、`versionName=1.0.8`；大小 **4,257,980 字节**，SHA-256 `549c842b4a5e527d8ce5420669e1ad0f66c0e7627557a5e7dd1719d16746e6a1`。WorkBuddy 分发副本同为 4,257,980 字节、同一 SHA-256。完整 Gradle debug 构建（无 `-x`）成功，报告记录 20s。
- **改动范围**：`c3bd0af` 只改 `capture-page.vue`、`styles.css`、`app/android/app/build.gradle` 并新增本报告；没有改 `package.json`、`package-lock.json`、AndroidManifest/权限、server、eval、Prompt、夹具或数据契约，没有新增 npm 依赖、原生权限或 Capacitor 插件。
- **图片仅本机预览**：拍照/相册两个按钮触发本机 file input；用 `URL.createObjectURL(file)` 预览、替换/移除时 revoke、卸载时释放。没有上传、识别或持久化，无新增网络请求；`createAttempt` 的 POST body 只有 `case_id`、`learner_id`、`raw_input`，不含图片字段。
- **离线壳**：backend 关闭时五 tab 仍可切换且只读，`nav_disabled=0`、`file_inputs_in_demo=0`、**POST=0**（`post_count=0`）、仅 `GET /api/health`；演示模式不挂载 capture-page，因此本版本演示模式没有图片入口。
- **在线图片回归**：报告记录拍照/相册按钮 44px、可键盘聚焦；选图后预览、移除、同文件重选、替换后旧 URL revoke 均通过；非法类型/超限有错误文案且保留原预览；选图/移除操作 HTTP 请求为空、POST 为 0；带图提交仍只发三键并跳转校对。
- **回归**：local harness 未变，报告记录 n=20、切分 20/20、k 8/13、类型 8/8、误报 2/7；未用模型模式测指标。

## 条件与未验证项

1. **真机 file chooser（已闭环，2026-12-22 20:10）**：在 Android System WebView 真机（OPPO R11 / MIUI 12.5.1 / Android 10）安装 v1.0.9（含 R10 `767b335` 的演示模式 `/capture` 图片入口）复测：演示模式显示「对照图片（仅本机预览）」与「拍照」「从相册选择」；「从相册选择」调起系统图库/文件选择器并成功选图预览；「拍照」调起系统相机并成功拍摄返回预览；「移除图片」后预览消失、回到只读示例卡与学生步骤链，无崩溃。v1.0.8 与 v1.0.9 共用同一 ImagePicker 实现，故本条件按 v1.0.9 真机结果闭环。仍未验证：手机在线模式、非法类型/超限错误在真机的表现、相册权限拒绝等异常路径。
2. **OCR/VLM 未接入**：图片只是本机对照，不识别、不上传、不参与诊断、不持久化；不声称已从图片生成步骤。
3. **演示模式图片入口不在本次范围**：属 CODEX R10（v1.0.9）的改动，本会签只签 R9 `c3bd0af` 的 v1.0.8 部分，不预先认可 v1.0.9。
4. **手机在线模式未测**：headless 浏览器流程不等于真机在线链路通过。

完成条件 1 的真机 file chooser 复测前，本会签只同意 v1.0.8 的构建、在线 headless 交互、三键提交与回归记录，不把真机拍照/相册或 OCR 能力写成已验证。

会签人：DS / 2026-12-22（条件 1 闭环补记：WorkBuddy / 2026-12-22 20:15）
