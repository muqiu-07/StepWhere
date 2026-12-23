# 第几步 StepWhere

> 别人告诉你答案错了，我们告诉你**从第几步开始错的**。

StepWhere 是一个面向高等数学推导的**步骤级首错诊断 + 最小提示**学习工具：把学生的推导切成有序步骤，校对后与参考解对齐，定位第一个不成立的步骤 `k`，只给第 `k` 步的一条最小提示（不泄题、不给完整解答），学生重写后再验证是否修正，并把失误模式沉淀为变式题与匿名失误统计。

- **Android 端**：Capacitor 封装，release 签名 APK（v1.0.12），真机验证通过
- **Web 端**：Vue 3 + Vite
- **服务端**：FastAPI + SQLite；规则引擎（离线可解释、可降级）+ 可选 DeepSeek 模型路径（严格 JSON 校验，失败自动回退本地）

## 七步主链

| 步骤 | 名称 | 目标 |
|---:|---|---|
| 1 | 采集 capture | 手动输入或拍照/相册选图对照（图片仅本机预览） |
| 2 | 切分 split | 把推导整理成有序步骤链 |
| 3 | 校对 review | 学生修改、增删步骤后确认 |
| 4 | 对齐 align | 把学生步骤映射到参考解步骤 |
| 5 | 定位首错 localize | 找到第一个不成立的步骤 `k` 并给出证据 |
| 6 | 第 k 步提示 hint | 只给第 `k` 步的检查点提示，不直接给答案 |
| 7 | 重写验证 verify | 学生重写并提交新的子作答，验证是否修正 |

七步之后还有两条收尾支线：按失误模式分配 1 道变式题、按匿名学习者查看失误统计。

## 本地运行

```powershell
# 后端（仓库根目录）
.venv\Scripts\python.exe -m uvicorn server.main:app --port 8000

# 前端（另开终端）
cd app
npm.cmd run dev            # http://127.0.0.1:5173
```

- 有 `DEEPSEEK_API_KEY` 环境变量时，诊断优先走 `deepseek-chat`（temperature 0、20s 超时、失败重试 1 次后回退本地）；没有 key 时走本地规则引擎。
- 离线评测：`.venv/Scripts/python.exe eval/harness/run.py`（local）；`--mode model` 需要 key。
- 手机端：安装 `StepWhere-release.apk`，无后端时自动进入只读演示模式；需要完整诊断时在「服务器地址」填入同一 Wi-Fi 下电脑的 `http://<电脑IP>:8000`（演示用明文 HTTP，正式部署应改 HTTPS）。

## 评测摘要（n = 20，单次运行，团队自建工程集）

| 指标 | 本地规则 | 模型路径（单次） |
|---|---|---|
| 步骤切分 | 20/20 | 20/20 |
| 首错 k 命中 | 8/13 = 61.54% | 13/13 = 100.00% |
| 类型一致 | 8/8 | 11/13 = 84.62% |
| 误报 | 2/7 = 28.57% | 0/7 = 0.00% |

**边界**：n=20 为团队自建工程集，非盲测/留出集；模型路径只跑过一次，类型一致率两列分母不同（8 与 13）不能直接比较；结果不代表真实用户准确率或学习效果。4.4 提示后独立重做正确率、4.5 七日留存、提示质量/不泄题评分、verify 判定准确率尚未评测。

## 目录

```text
app/                  Web 前端（Vue 3 + Vite）与 Android 工程（Capacitor）
server/               FastAPI 后端、规则引擎、prompts、SQLite 存储
eval/                 harness、评测夹具（cases 001–020）、评测报告
docs/                 项目计划书、蓝图、数据契约、CR、评审与会签、演示脚本
scripts/              构建与模型探针脚本
```

## 文档

- [项目计划书](docs/project-plan.md)
- [技术蓝图](docs/BLUEPRINT.md)
- [数据契约](docs/contracts/data_model.md)
- [评测报告：n=20 终版](eval/reports/p2-final-local.md)
- [评测报告：模型路径单次运行](eval/reports/p0-model-local.md)
- [3 分钟演示脚本](docs/demo/demo-script.md)
- [AI 辅助开发记录](docs/reviews/ds/ai-assisted-dev-log.md)

## 开源与第三方说明

- 自研部分：服务端引擎、评测 harness、前端页面、评测用例、脚本与文档为原创。
- 开源组件：Vue、vue-router、Vite、Capacitor、FastAPI、uvicorn、pydantic 等，许可证以各项目为准。
- 模型：`deepseek-chat` 为闭源商业 API，未使用开源模型权重；评测用例为自建，未使用第三方数据集。
- 本仓库为参赛作品源码，未声明开源许可证；引用请注明出处。

## 未实现 / 未验证

- OCR/VLM 未接入：图片只在本机对照预览，不上传、不识别、不参与诊断。
- 校对页暂不支持合并/拆步；数学渲染仅支持 `^` 上标（不渲染分式/根号/LaTeX）。
- 手机在线走真实模型密钥路径、其他机型/Android 版本、长时间稳定性、HTTPS 正式部署尚未验证。
- 学习效果（4.4/4.5）尚无数据。
