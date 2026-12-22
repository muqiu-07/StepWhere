# StepWhere P0 模型路径加固与离线验证报告

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 离线验证完成；真实 DeepSeek 待 WorkBuddy 执行 |
| 写入者 | CODEX |
| 会签 | DS（待） |
| 基线 | `main` / `e339169` / 2026-12-22 |

## 1. 改动文件与关键行

- `server/gateway.py`
  - 第 50、59 行：`reset_stats()`、`stats_snapshot()`。
  - 第 121、127 行：``` / ```json 围栏剥离与 dict-only JSON 解析。
  - 第 138–220 行：脱敏调用、一次失败重试、终态成功/失败计数。
  - 第 223、236、249、266 行：四个 Prompt 入口保持原返回契约。
- `server/engine/align.py`
  - 第 225、246–252 行：可选 `trace`，记录 `model` / `fallback_local` / `local`，返回对象不变。
- `server/engine/localize.py`
  - 第 203、208–233 行：可选 `trace`，记录模型、本地回退及 align 失败跳过。
- `eval/harness/run.py`
  - 第 74 行：预测支持 local/model。
  - 第 160、207 行：报告模式与逐例结构。
  - 第 318 行：模型模式追加“模型调用统计”。
  - 第 351–370 行：`--mode {local,model}`；model 缺 key 退出 2。
- `eval/harness/README.md`
  - 第 9–27 行：local/model 用法与统计说明；同步当前 20 例 local 基线样例。
- `scripts/model_probe.py`
  - 第 21、29、37、61 行：本地构造样例、精确键集合、逐 Prompt 冒烟与统计输出。

未修改 DS 的 Prompt 内容、夹具、报告或契约。

## 2. Gateway 语义

### 2.1 解析

1. 先对模型 message content 做 `strip()`。
2. 若整体由 ```json 或 ``` 围栏包裹，只去掉最外层围栏。
3. 对去围栏后的文本执行 `json.loads`。
4. 仅接受顶层 `dict`；列表、标量都记为 `not_dict` 并回退。
5. 下游 `_align_from_model`、`_localize_from_model`、hint/verify 的精确键集合校验没有放宽。

### 2.2 计数

结构为：

```json
{
  "align": {"calls": 0, "ok": 0, "failures": {}},
  "localize": {"calls": 0, "ok": 0, "failures": {}},
  "hint": {"calls": 0, "ok": 0, "failures": {}},
  "verify": {"calls": 0, "ok": 0, "failures": {}}
}
```

- `calls` 按一次顶层 Prompt 调用计数；单次调用内部的首次请求和一次重试不重复增加 `calls`。
- `ok` 只在最终拿到顶层 dict 时增加。
- 最终失败按终态记录一个类别；首次失败、第二次成功后记为 `ok`，不算终态失败。
- 分类包括：
  - `timeout_or_network`
  - `http_4xx_<status>`，例如 `http_4xx_401`
  - `http_5xx`
  - `bad_response_shape`
  - `non_json_content`
  - `not_dict`
  - `prompt_missing` / `prompt_unreadable` / `prompt_empty`
  - `unexpected_error`
- `stats_snapshot()` 返回脱敏深拷贝；不包含 key、Authorization、原始响应、异常正文。
- 未设置 key 时在统计和网络请求前直接返回 `None`。

### 2.3 重试与回退

- 保留 20 秒超时和失败重试一次。
- HTTP 4xx/5xx、网络/超时、响应外壳错误、非 JSON、非 dict 都最多请求两次。
- 两次仍不成功则返回 `None`，调用引擎走原本地回退。
- 本轮不添加可选 `response_format`：未用真实 DeepSeek 验证该参数兼容性；先保持请求体稳定，避免额外 400 分支，现有围栏解析已覆盖常见 JSON 围栏输出。

## 3. Harness 模式

### local（默认）

```powershell
.venv/Scripts/python.exe eval/harness/run.py
.venv/Scripts/python.exe eval/harness/run.py --mode local
```

- 强制 `force_local=True`。
- 即使进程环境中有 key，mock 证明网络请求数仍为 0。
- 不追加模型统计；报告结构和指标口径保持原样。

### model

```powershell
.venv/Scripts/python.exe eval/harness/run.py --mode model
```

- `DEEPSEEK_API_KEY` 为空时只输出：

```text
DEEPSEEK_API_KEY is required for --mode model
```

- 退出码为 2。
- 每个夹具只预测一次；align/localize 走生产路径，gateway 内部仍保留一次重试。
- 预测阶段仍不读取 gold；打分阶段逻辑不变。
- 报告末尾只追加路径计数与脱敏 gateway 统计，不输出原始响应。
- model 结果不保证与 local 数字相同。

## 4. 本地 Mock 验证

以下全部使用 `127.0.0.1` 本地 mock 服务与假 key，仅验证工程语义，不代表真实模型质量或延迟。

### 4.1 Gateway 解析、重试与回退矩阵

```json
[
  {"scenario":"normal","trace":"model","requests":1,"calls":1,"ok":1,"failures":{}},
  {"scenario":"fence_json","trace":"model","requests":1,"calls":1,"ok":1,"failures":{}},
  {"scenario":"fence_bare","trace":"model","requests":1,"calls":1,"ok":1,"failures":{}},
  {"scenario":"extra_key","trace":"fallback_local","requests":1,"calls":1,"ok":1,"failures":{}},
  {"scenario":"non_json","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"non_json_content":1}},
  {"scenario":"not_dict","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"not_dict":1}},
  {"scenario":"empty_choices","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"bad_response_shape":1}},
  {"scenario":"envelope_nonjson","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"bad_response_shape":1}},
  {"scenario":"http500","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"http_5xx":1}},
  {"scenario":"http401","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"http_4xx_401":1}},
  {"scenario":"timeout","trace":"fallback_local","requests":2,"calls":1,"ok":0,"failures":{"timeout_or_network":1}}
]
```

额外断言：

```text
no_key_requests=0
local_with_key_requests=0
secret_or_raw_leak=false
```

`extra_key` 场景中 gateway 成功返回 dict，但下游精确键集合校验拒绝，因此 trace 为 `fallback_local`；这验证了“不放宽下游 schema”。

### 4.2 Mock model harness

```json
{
  "exit": 0,
  "requests": 40,
  "engine_line": "- 引擎模式：model",
  "align_path": "- align 路径：model=20，fallback_local=0",
  "localize_path": "- localize 路径：model=20，fallback_local=0，skipped_align_failed=0",
  "align_stats": "- align：calls=20，ok=20，failures={}",
  "localize_stats": "- localize：calls=20，ok=20，failures={}"
}
```

20 例恰好产生 20 次 align + 20 次 localize，无额外 harness 重试或缓存。

### 4.3 Mock probe

```json
[
  {"prompt":"align","success":true,"keys_ok":true,"elapsed_ms":26,"failure_counts":{}},
  {"prompt":"localize","success":true,"keys_ok":true,"elapsed_ms":23,"failure_counts":{}},
  {"prompt":"hint","success":true,"keys_ok":true,"elapsed_ms":16,"failure_counts":{}},
  {"prompt":"verify","success":true,"keys_ok":true,"elapsed_ms":16,"failure_counts":{}}
]
```

耗时仅是本机 mock 的工程冒烟值，不是 DeepSeek 延迟。probe 总请求数为 4，输出不含 key 或原始响应。

## 5. Local 与 HTTP 回归

默认 local：

```text
引擎模式：local
生成时间：2026-12-22T13:46:58+08:00
评估总数 n：20
步骤切分评测数 n：20；命中数：20
首错 localize 评测数 n：13；k 命中数：8
k 命中率：8/13 = 61.54%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：20/20 = 100.00%
```

模型模式无 key：

```text
DEEPSEEK_API_KEY is required for --mode model
EXIT=2
```

`scripts/model_probe.py` 无 key：

```text
DEEPSEEK_API_KEY is required
EXIT=2
```

临时 SQLite HTTP 回归（引擎 trace 参数默认行为）：

```json
{"group":"A","k":2,"type":"概念","variant":"case_011","variant_diag":"no_error","status":"verified","result":"correct","pattern":"passed"}
{"group":"B","k":2,"type":"方法","variant":"case_012","variant_diag":"no_error","status":"verified","result":"correct","pattern":"passed"}
{"group":"C","variant_diag":"auto","result":"correct","pattern":"passed"}
{"group":"D","diagnosis":"no_error","status":"diagnosed","result":"pending"}
```

## 6. 交给 WorkBuddy 的真实运行命令

先由 WorkBuddy 在自己的进程环境中注入非空 `DEEPSEEK_API_KEY`，不要写入文件、不要打印、不要提交。仓库根执行：

```powershell
.venv/Scripts/python.exe scripts/model_probe.py
.venv/Scripts/python.exe eval/harness/run.py --mode model
```

可选回归：

```powershell
$env:DEEPSEEK_API_KEY=$null
.venv/Scripts/python.exe eval/harness/run.py --mode local
```

## 7. 未做项

- 未调用真实 DeepSeek API。
- 未验证真实模型延迟、HTTP 限流、供应方 400/5xx 行为与真实失败率。
- 未把 mock 指标写成真实模型效果。
- 未验证真实模型输出对四类 error_type、Hint 不泄题和 Verify 质量的业务准确性。
