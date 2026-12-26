# StepWhere 五拍闭环与架构（R17）

> 五拍是答辩层的叙事压缩，七步主链的编号、对象和状态机不变；“变式沉淀”是七步之后的收尾支线，不是新增的第 8 步或第 8 个对象。

## 1. 五拍闭环

文字图：

```text
贴题校对 → 定位首错 → 最小提示 → 重写验证 → 变式沉淀
   │            │           │           │           │
  Step 链     FirstError    Hint       result    MistakePattern / 日志
```

```mermaid
flowchart LR
  A[贴题校对] --> B[定位首错] --> C[最小提示] --> D[重写验证] --> E[变式沉淀]
  D -- 仍不正确 --> B
  E -. 匿名失误统计 .-> F[(日志)]
```

## 2. 五拍与七步主链的映射

| 五拍 | 七步主链 | 入口 / 调用 | 输入 → 输出 | 降级与边界 |
|---|---|---|---|---|
| 贴题校对 | 1 采集、2 切分、3 校对 | `/capture`、`/review`；`POST /api/attempts`、`PUT /api/attempts/{id}/steps` | 题目 + 手动文本/本机对照图片 → 学生 `Step[]` → 用户确认的步骤链 | 图片仅本机预览，不上传、不识别；切分失败转手动补步骤；不判断 k |
| 定位首错 | 4 对齐、5 定位首错 | `/diagnose`；`POST /api/attempts/{id}/diagnose` | 已校对 `Step[]` + 参考步骤 → `Align` → `FirstError(k, error_type, evidence, confidence)` 或“未发现错误” | 低置信给用户选步、`manual_review`；不把用户选步伪装成自动判断 |
| 最小提示 | 6 第 k 步提示 | diagnose 返回的 `Hint`，在 `/diagnose` 展示 | `FirstError` + 第 k 步原文 → `Hint(scope=step_only, target_step_id=…)` | 模型超时/越界退模板；不给完整解答、不提后续步骤；质量未评分 |
| 重写验证 | 7 重写验证 | `/retry`；`POST /api/attempts/{id}/retry` | 提示上下文 + 重写后的子 `Attempt` → `Attempt.result(correct/incorrect)` | 改 k 之前步骤由服务端 409 拒绝；仍错再次定位；超时保持 `pending`，不伪判正确 |
| 变式沉淀 | 七步之后的支线（1 道变式 + 失误统计） | `/retry`、`/log`；`POST /api/attempts/{id}/variant`、`GET /api/learners/{learner_id}/mistakes` | `MistakePattern`、变式池 → `variant_case_id / variant_status` + 匿名统计 | 无匹配变式显示“暂无变式”；数据不足显示空态；不生成假题、不排名、不计入 n=20 |

## 3. 架构图（输入 / 输出 / 降级）

```text
五页：capture / review / diagnose / retry / log（另有本地体验页 /practice）
   │ 输入：case_id、raw_input、Step 文本、匿名 learner_id；页面不直写数据库
   ▼
api-client.js → FastAPI server/main.py → routes.py
   │ 输入：Attempt / Step / FirstError / Hint 上下文；输出：接口 JSON 对象
   │ 请求层：CORS；CR-0008 的 IP 限流 + 每日诊断上限（待 R17 验收）
   ├──────── 读写 ────────► storage.py → SQLite（运行时库不提交；容器 /data）
   ▼
engine 五环节：split → align → localize → hint → verify
   │ 输出：Step[] → Align → FirstError → Hint → Attempt.result
   ▼
gateway：local 规则（默认） / model 路径（有 key 且启用）；严格校验，异常回退 local
   ▲
   └─ 降级：OCR 未接入→手动输入；低置信→用户选步 / manual_review；
      模型超时或坏 JSON→本地；后端不可用→前端只读演示模式。
```

说明：存储由 `routes.py` 调用；图中横向的分支只表示读写关系，引擎不直接访问 SQLite。接口与字段以 `docs/contracts/data_model.md` 为准。

## 4. 技术三词与仓库证据

| 词 | 在本仓库的含义 | 可核对证据（不是效果承诺） |
|---|---|---|
| 可解释 | 反馈落到学生步骤序号 k，并带错误类型、证据和置信度，不止给一个总分 | `docs/contracts/data_model.md` §2.4；`server/engine/localize.py`；`app/src/pages/diagnose-page.vue` |
| 可降级 | 本地规则为默认；模型是可选增强，校验失败/超时回退；低置信可用户选步；后端不可用只读演示 | `server/gateway.py`；`server/routes.py`；`app/src/demo-mode.js`；`docs/BLUEPRINT.md` §3.2 |
| 可评测 | 7 个对象 + 固定夹具/金标 + harness 输出 n、分母和排除项；报告区分 local 与 model | `eval/harness/run.py`；`eval/harness/metrics.py`；`docs/contracts/data_model.md` §4；`eval/reports/p2-final-local.md` |

## 5. 三档兜底

| 档位 | 何时使用 | 当前可核对的边界 |
|---|---|---|
| 公网 | 作为首选线上入口 | 目前只有 CR-0008 的预批准规格；部署件、限流、默认地址尚未由 CODEX 实现/验收，不能写成已经可用。只有 R17 报告与现场彩排都确认后才可作入口。 |
| 离线或局域网 | 公网不稳、无外网或现场网络受限 | R16 离线包可作本机交付体验：当前机器 exe 冒烟与 headless；朋友电脑、`--lan` 手机真机和 v1.2.0 APK 尚未验证。v1.0.10 的手机局域网在线是历史版本、本地规则路径，不等于当前版本模型路径通过。离线 `/practice` 是四步练习流，不能冒充五页主链的变式→日志流程。 |
| 演示模式 + 录屏 | 后端不可用、设备或现场网络故障 | 后端不可用进入只读演示模式，界面标注“演示模式 / 非真实诊断”，不发 POST、不写库、不计指标。仓库没有三分钟录屏成品，需负责人另行准备并标注“备份录屏”；不得把它说成实时诊断。 |
