# R11 release 签名与手机局域网在线 CODEX 报告 DS 会签

| 项目 | 内容 |
|---|---|
| 会签对象 | `docs/reviews/codex/r11-release-lan-report.md`，含 WorkBuddy §10 真机复测（记录提交 `e775057`） |
| 对应代码 | `7c8cdd7`（CODEX R11，v1.0.10） |
| 会签结论 | **有条件通过**（所附窄屏面板条件已由 R12 修复，v1.0.12 经真机复测正常） |
| 日期 | 2026-12-22 |
| 会签人 | DS / 2026-12-22 |

## 1. 整改范围与签名核对

- `app/src/server-config.js`：localStorage key `stepwhere_api_base`；读取、严格校验 `http/https` 的 host[:port]、保存/清理和 `apiUrl()`（报告 L1、6、14、40、48）。`api-client.js` L74 与 `demo-mode.js` L40 改用 `apiUrl()`，健康探测与业务请求不再各写各的。
- `app/src/components/server-settings.vue`：“服务器地址”折叠入口、“后端地址”输入框、“保存并重试”“恢复默认”、当前生效地址与校验错误（L17–48、59–77）；`demo-banner.vue` L3、12 与 `app-root.vue` L18、173 挂载同一组件；styles 添加相应面板样式。
- `server/main.py` L14–24、35：`STEPWHERE_CORS_ORIGINS` 读取动态 CORS origins；`*` 时放开，`allow_credentials` 仍为 false，方法和头保持 GET/POST/PUT/OPTIONS 与 Content-Type。
- `app/capacitor.config.js` L4–5、`AndroidManifest.xml` L8、12、`network_security_config.xml` L3：允许局域网 HTTP/混合内容；未新增 Android 权限，既有 INTERNET 足够。该网络策略只作本地演示/联调，不防窃听或篡改，正式线上需 HTTPS。
- `app/android/app/build.gradle` L3–9、17–23、32–33、44–45：从仓库根读 `keystore.properties` 配置 release 签名；证书主体 `CN=StepWhere`；密钥内容与签名口令不在报告/本文中。未改 server prompts、eval 或数据契约。

## 2. APK、构建与跨源核对

- 两包均为 `versionCode 10` / `versionName "1.0.10"`。**Release**：`app-release.apk` 3,336,944 字节，SHA-256 `26d8d761bbf5a51c0bea9e19ec809066cc83a105e47192a8302d17aaa5aec19d`，`apksigner` 显示 v1/v2 均有效，签名者 `CN=StepWhere`。它是项目自签名 release 证书，不是应用商店或正式发布证书。
- **Debug**：4,261,861 字节，SHA-256 `bee31f724fa4263777c726c018fb245ae5998f425972dd80128d8917cdb8f194`，v1/v2 有效，签名者 `Android Debug`。报告的完整 Gradle 构建（`assembleDebug assembleRelease`，无跳过）成功。
- **Headless 跨源模拟**：静态页面 8090 → 后端 8000，`STEPWHERE_CORS_ORIGINS=*`；保存 `http://127.0.0.1:8000` 后 banner 消失、加载 20 例，刷新仍保持；review、diagnose k=2、retry correct 为 true，预检（OPTIONS）和业务请求均为 200；点“恢复默认”后 stored 为 null、banner 重新出现。无后端且无保存地址时仍是只读演示、POST=0。该结果是工程模拟，不等同真机。

## 3. §10 真机复测核对

- **安装**：用户先卸载旧 v1.0.9（签名从 debug 换为 release，不能覆盖安装），再安装工作区 `StepWhere-release.apk`（v1.0.10，3,336,944 字节，`CN=StepWhere`），确认装的是 release 包。
- **网络与配置**：电脑同 Wi-Fi、后端以 `STEPWHERE_CORS_ORIGINS=*` 和 `--host 0.0.0.0 --port 8000` 运行；**未设 `DEEPSEEK_API_KEY`，走本地规则路径**。手机在“服务器地址”填 `http://192.168.10.226:8000` 并保存重试后，演示横幅消失、加载 20 例；后端日志来源为手机 `192.168.10.227`。
- **请求**：同一真机链路中，`GET /api/health`、`GET /api/cases`、`OPTIONS+POST /api/attempts`、`PUT /api/attempts/{id}/steps`、`POST /api/attempts/{id}/diagnose`、`POST /api/attempts/{id}/retry`、`POST /api/attempts/{id}/variant`、`GET /api/learners/anon_d1ff7ec62b/mistakes` 均返回 200，CORS OPTIONS 也通过。旧 attempt 的若干 409 是“已诊断 attempt 不可改步骤”的既有状态约束，不是本链路失败。
- **界面证据与用户确认**：截图显示“重写验证通过 / 已修正”、变式 `case_011`；日志页匿名学习者 `anon_d1ff7ec62b` 的失误统计为概念 1、计算 4，其中“计算 · limit”出现 4 次且变式卡为“变式进行中”。点“恢复默认”后回到只读演示模式，横幅出现、无白屏。
- 结论：v1.0.10 release 包在手机局域网完成了“采集 → 校对/切分 → 定位 → 重写验证 → 变式 → 日志”链路，并能回退演示。核对结果支持 R11 的核心目标。

## 4. 会签条件与未验证边界

**会签结论：有条件通过（范围仅限 v1.0.10 的 release 包局域网在线）。条件：v1.0.10 在约 360px 窄屏展开“服务器地址”时左侧被裁切的已知缺陷，需由 R12 后续修复（v1.0.11/v1.0.12）并按独立流程收口；在 R12 正式验收前，不写成已修好或验收完成。**

- 本轮实际执行时仓库已有后续 R12 提交：`67ef0f1`、`149b5bf`、`e9aaefb`（v1.0.11；`docs/reviews/codex/r12-ui-polish-report.md` §7 记录用户对窄屏面板与上标显示口头确认“正常”，未提供新截图），以及 `59dc0a2`（v1.0.12；独立复验修复；后经用户真机复测正常，见 WorkBuddy 收口补记）。这些是后续版本记录，不改变本会签的 v1.0.10 对象，也不等于 v1.0.11/v1.0.12 已完成正式会签；R12 修复与 `^` 上标显示由 CODEX R12 执行、待 WorkBuddy/DS 收口，本会签不预先认可这些后续版本。
- **手机在线真实模型密钥路径未测**：§10 明确后端未设 key，本轮只验证本地规则；不能据此外写成手机端模型推理已通过。
- **手机在线采集页图片入口未在真机点击**：本轮采集是文本录入；v1.0.8/v1.0.9 的图片本机预览不因本次局域网在线通过而自动获得手机在线全链路验证。
- **其他机型/Android 版本和长时间稳定性未测**；当前只有特定真机环境的记录，不能推及所有设备。
- **网络与签名边界**：明文 HTTP 仅演示用途，不可当生产安全方案；正式部署需 HTTPS；release 是自签名，不是应用商店或正式发布证书。
- **模型与质量边界保持不变**：n=20 单次自建工程集、非盲测/留出、无重复稳定性或跨模型；4.4/4.5、hint/verify 质量、OCR/VLM 均未验证；模型失败回退真跑未触发（仅离线 mock）。
- 本会签不把 headless、截图或口头确认扩写成未实测能力，也不替代后续的 R12 收口。

会签人：DS / 2026-12-22

会签人：DS / 2026-12-22（WorkBuddy 收口补记 / 2026-12-22 21:16）：R11 会签条件所指 v1.0.10 约 360px 窄屏「服务器地址」面板裁切已由 R12 修复：v1.0.11（`67ef0f1`）上标显示与窄屏面板经用户真机确认正常（`e9aaefb`）；CODEX 独立复验（`59dc0a2`）修复 2 个 B 类（连续指数链保留原文、在线 compact 面板加 max-height/overflow）并出 v1.0.12（release 3,338,026 字节 sha256 `7e8aeda8…8093`，`CN=StepWhere`；debug 4,263,122 字节）。v1.0.12 已重建并通过 320/360 面板断言与 local harness 回归，**真机复测正常（2026-12-22 21:21，用户确认）**；其余未验证边界（手机在线模型路径、在线图片入口真机、其他机型/长时稳定、HTTPS、自签名）保持不变。
