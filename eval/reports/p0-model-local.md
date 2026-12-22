# StepWhere P0 模型路径结果报告

| 项目 | 内容 |
|---|---|
| 状态 | P0 第 1 项：模型路径真实单次工程集运行已完成；不是普遍能力验证 |
| 运行方 | WorkBuddy |
| 模型 | `deepseek-chat`（temperature 0、超时 20s、失败重试 1 次） |
| 日期 | 2026-12-22T19:20:52+08:00 |
| 评估集 | n=20，`eval/cases/001`–`020` 全量 |
| 运行次数 | **单次运行，无重抽** |
| 命令 | `.venv\Scripts\python.exe eval/harness/run.py --mode model` |
| 协议 | `eval/reports/p0-model-protocol.md`（先于运行写定） |
| 原始输出 | WorkBuddy 脱敏输出 `r8-model-run.txt`（全文见附录） |
| prompt sha256 | align `c42793d83b7bb92deb4deaddd49fca6d036c5070ea677f31b770d27b27461030`；localize `80c5e7d9e3ff91847c41f7c0be240bd90e57189d5cad3c5bb0b1d27522c3cd51`；hint `c56c782f4263571f9a32e9004f2df64fa5bbd5a3c46320c37af578321d6fb9ad`；verify `da483ec9f940534035cb34609698cf82bbc8a0f4f53043d0e5d6cb6c55d9f278` |

本报告按预注册协议填写真实结果；模型数字来自 WorkBuddy 的脱敏运行输出，未重跑、未改数。模型输出只用于本次工程集验证，不等于真实用户效果。

## 1. 方法、参数与预注册假设

### 1.1 本次运行口径

- 引擎模式：`model`；命令：`.venv\Scripts\python.exe eval/harness/run.py --mode model`；全量 001–020，**每例只跑一次**。
- 密钥只从进程环境 `DEEPSEEK_API_KEY` 读取，未写入任何文件、日志或报告；模型 `deepseek-chat`，temperature `0`，单次 HTTP 超时 `20s`，失败重试 `1` 次后回退本地。
- split 不参加模型：仍是本地按行规则。主指标口径沿用 `docs/contracts/data_model.md` §4：k 命中分母为 `gold.first_error` 非空的 13 例；类型一致只在 k 命中的样本中计算；误报只在 `gold.first_error=null` 的 7 例上计算。
- 主表取生产路径的最终输出（`force_local=False`；若失败则自动使用本地回退结果）；对齐/定位的模型路径另由 trace 与 gateway 统计核对。gold 只在预测完成后用于评分。

### 1.2 预注册技术假设的实际结果

| 假设 | 本次结果 | 限定 |
|---|---|---|
| T1 可调用且过严格校验 | 主实验 align/localize 各 20 次均 trace=`model`，engine 未回退；gateway 均 `calls=20, ok=20, failures={}`。四 prompt probe 均顶层键成功 | hint/verify 未进入 n=20 harness（calls=0），只有 1 条本地构造样例的可调用性 probe；不等于 hint/verify 质量已评 |
| T2 有密钥走模型、无密钥或失败回退本地 | 有密钥的主运行 align/localize 全走 model（40/40 环节路径），skipped=0；**真实运行无失败、无回退**。无密钥/失败回退未在本次真实运行触发；CODEX 的离线 mock 仅验证工程分支 | fallback 真跑未触发，不能写成已真实验证；无密钥对照不在 model 主表 |
| T3 回退结果不计为模型成功 | 本次无回退可计；gateway 统计与 engine trace 分开记录；gateway `ok` 不当作引擎接受 | 失败回退的计数行为仅由离线 mock 覆盖，本次真实 stats 中 failures 均为空 |

### 1.3 预注册“三猜想”的操作化结果（仅本工程集、单次）

| 工作猜想 | 本次观测 | 结果边界 |
|---|---|---|
| G1 语义定位：模型路径比本地字面规则更能定位自然错例首错 | 016–020 的 k 命中 **5/5**，本地为 0/5；001–008 仍 8/8 | 仅为这 5 个自建自然错例的单次方向性结果，不是普遍定位准确率 |
| G2 同义容忍：模型路径不因同义改写把正确链判错 | 010、015 均 `no_error`；同义改写误报 0/2，本地 2/2；逐字一致 009/011–014 均 `no_error` | 分母仅 2，不能外推真实误报率；0/7 不代表真实误报率为 0 |
| G3 可校验回退：模型输出可用、失败可回退、记账不虚报 | align/localize 40/40 环节路径为 model；gateway failures 全空；probe 四环节成功；无失败可触发回退 | 失败回退只在离线 mock 中验证，真实运行未触发；不能声称真机失败回退已实测 |

按上述操作化口径：**G1、G2 在本工程集单次运行中呈方向性支持；G3 仅“严格校验、记账”部分成立，失败回退真实运行未触发，不能算完全成立**。这里的“支持/成立”只针对本协议操作化的三条，不是新增的普遍结论。

## 2. 主对照：local 与 model（n=20）

| 口径 | local（n=20，已冻结） | model（n=20，单次，含自动回退） | 比较注意 |
|---|---:|---:|---|
| 4.1 split | 20/20 = 100.00% | 20/20 = 100.00% | split 仍由本地按行规则，模型不参与 |
| 4.2 k 命中 | 8/13 = 61.54% | **13/13 = 100.00%** | 分母同为 13；model 的 k 命中来自真实模型，无回退 |
| 4.2b 类型一致 | 8/8 = 100.00% | **11/13 = 84.62%** | **分母不同（local 8、model 13），两个百分数不能直接比较高低** |
| 4.3 误报 | 2/7 = 28.57% | **0/7 = 0.00%** | 分母为 7 个 gold 无误样本；0/7 只是本集结果，不代表真实误报率为 0 |

类型一致的细节只基于输出值：model 003 与 018 类型不符；local 只命中的旧 8 例类型全对，但因分母仅 8，不能直接称模型类型能力比 local 差。4.4、4.5 仍未测，不填 0。

## 3. 与 local 的逐例差异

以下只列有变化的 8 例；其余 12 例（001、002、004–008、009、011–014）在 gold/pred_k、类型、状态与回退字段上不变。

| case_id | 变化项（local → model） | 说明 |
|---|---|---|
| 003 | pred_type 计算→概念；type_hit 是→否 | 两种口径的 pred_k 都为 2；模型类型与 gold“计算”不符 |
| 010 | pred_k 1→null；pred_type 计算→null；状态 auto→no_error | 本地同义改写误报，模型不再判错 |
| 015 | pred_k 1→null；pred_type 计算→null；状态 auto→no_error | 本地同义改写误报，模型不再判错 |
| 016 | pred_k 1→2；k_hit 否→是；pred_type 计算→概念；type_hit 排除→是 | 016–020 自然错例 k 从本地未中到模型命中 |
| 017 | pred_k 1→3；k_hit 否→是；type_hit 排除→是 | 类型仍为 gold“计算” |
| 018 | pred_k null→2；k_hit 否→是；pred_type null→概念；type_hit 排除→否；状态 manual_review→auto | 模型命中 k，但类型与 gold“方法”不符 |
| 019 | pred_k 1→3；k_hit 否→是；pred_type 计算→概念；type_hit 排除→是 | 016–020 自然错例 k 从本地未中到模型命中 |
| 020 | pred_k null→2；k_hit 否→是；pred_type null→概念；type_hit 排除→是；状态 manual_review→auto | 016–020 自然错例 k 从本地未中到模型命中 |

## 4. 逐例结果与路径

逐例表九列：`case_id` 及 `gold_k / pred_k / k_hit / gold_type / pred_type / type_hit / 诊断状态 / 是否回退`，另附 `align_trace`、`localize_trace`。20 例的 align/localize trace 全部为 `model`，故“是否回退”均为“否”。

| case_id | gold_k | pred_k | k_hit | gold_type | pred_type | type_hit | 诊断状态 | 是否回退 | align_trace | localize_trace |
|---|---:|---:|---|---|---|---|---|---|---|---|
| case_001 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto | 否 | model | model |
| case_002 | 3 | 3 | 是 | 计算 | 计算 | 是 | auto | 否 | model | model |
| case_003 | 2 | 2 | 是 | 计算 | 概念 | 否 | auto | 否 | model | model |
| case_004 | 3 | 3 | 是 | 审题 | 审题 | 是 | auto | 否 | model | model |
| case_005 | 4 | 4 | 是 | 概念 | 概念 | 是 | auto | 否 | model | model |
| case_006 | 2 | 2 | 是 | 方法 | 方法 | 是 | auto | 否 | model | model |
| case_007 | 3 | 3 | 是 | 审题 | 审题 | 是 | auto | 否 | model | model |
| case_008 | 4 | 4 | 是 | 方法 | 方法 | 是 | auto | 否 | model | model |
| case_009 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_010 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_011 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_012 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_013 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_014 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_015 | null | null | 排除 | null | null | 排除 | no_error | 否 | model | model |
| case_016 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto | 否 | model | model |
| case_017 | 3 | 3 | 是 | 计算 | 计算 | 是 | auto | 否 | model | model |
| case_018 | 2 | 2 | 是 | 方法 | 概念 | 否 | auto | 否 | model | model |
| case_019 | 3 | 3 | 是 | 概念 | 概念 | 是 | auto | 否 | model | model |
| case_020 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto | 否 | model | model |

## 5. 分层

### 5.1 错例分层

| 层 | k 命中 | 类型一致 | 备注 |
|---|---:|---:|---|
| 001–008 构造错例 | 8/8 | 7/8（分母 8；003 类型不符） | 本地可判性构造；model 只改 003 类型 |
| 016–020 自然错例 | 5/5 | 4/5（分母 5） | 018 的 pred_type 概念 ≠ gold 方法；其余四例类型正确 |
| 全部错例 | 13/13 | 11/13（分母 13） | 与主表一致 |

### 5.2 误报分层（沿用 `p2-final-local.md` §3 口径）

| 层 | 误报 / 样本 | 比例 | 样本 |
|---|---:|---:|---|
| 逐字一致 | 0/5 | 0.00% | 009、011、012、013、014 |
| 同义改写 | 0/2 | 0.00% | 010、015（本地原本均为误报） |
| 非变式 | 0/5 | 0.00% | 009、010、013、014、015 |
| 变式 | 0/2 | 0.00% | 011、012 |

分母都很小（0/5、0/2、0/5、0/2），不能外推为真实用户误报率；整体 **0/7=0.00%** 只说明这 7 个 correct/变式样本次无误报，**不代表真实误报率为 0**。本地同口径 2/7 中，010、015 在本轮均变为 `no_error`。

## 6. Gateway 与 engine 统计

WorkBuddy 原始输出的“模型调用统计”原样如下：

```text
- align 路径：model=20，fallback_local=0
- localize 路径：model=20，fallback_local=0，skipped_align_failed=0
- align：calls=20，ok=20，failures={}
- localize：calls=20，ok=20，failures={}
- hint：calls=0，ok=0，failures={}
- verify：calls=0，ok=0，failures={}
```

- **gateway `ok` ≠ 引擎接受**：`ok` 只代表最终收到可解析为对象的 JSON；还要经过 engine 的严格键/类型/枚举/范围校验才被采用。本次 align/localize 的 engine trace 全为 `model`，无 `fallback_local`。
- 本次**没有模型失败，也没有回退**：`fallback_local=0`、`skipped_align_failed=0`、各 `failures={}`。因此 **fallback 真实运行未触发**；失败回退分支仅在 CODEX 的离线 mock 验证中覆盖（`docs/reviews/codex/p0-model-run-report.md` §4.1），不能写成真实模型失败回退已实测。
- hint/verify 在 20 例 harness 中 `calls=0`：harness 不调用这两个环节，因此不能据主表评价提示内容质量、不泄题或 verify 判定准确率。

### 6.1 四 prompt probe（仅可调用性，非业务准确率）

`scripts/model_probe.py` 使用 1 条本地构造样例，按 WorkBuddy 记录：

| 环节 | success | keys_ok | failures | 耗时（ms） |
|---|---|---|---|---:|
| align | true | true | {} | 484 |
| localize | true | true | {} | 627 |
| hint | true | true | {} | 475 |
| verify | true | true | {} | 600 |

该 probe 只表明四个 gateway 入口可调用、返回顶层键匹配；**不得写成业务准确率、提示质量或不泄题评测**。主实验 40 次 align/localize 路径已经通过 engine 严格校验；hint/verify 只有此 1 条可调用性证据。

## 7. 重点观察

- **016–020 自然错例：5/5 vs 本地 0/5**。本地原先将 016、017、019 误判到 k=1，018、020 为 `manual_review`；模型这五例均命中 gold k，其中 016、017、019、020 类型一致，**018 类型为概念而 gold 为方法**。
- **003、018 类型不符**：仅陈述已有输出（003 gold 计算/pred 概念；018 gold 方法/pred 概念），不推断模型理由。**harness 未落盘模型 evidence 文本**，本报告不编造 evidence 或内部推理；这是分析局限。
- **010、015**：模型均输出 `no_error`，pred_k=null；本地同义改写误报在本次没有复现。009、011、012、013、014 也全部 `no_error`。
- **001–008**：k 8/8 仍命中；模型只把 003 的类型从本地正确的“计算”变为“概念”，其余 7 例类型正确。
- 模型 k 13/13、误报 0/7、类型 11/13 是真实的单次工程集结果；不能把 13/13 或 0/7 当作所有题目的准确率/零误报保证。

## 8. 边界、未验证与结论

- **单次运行**：只有一次 n=20 运行，无重抽、无重复试验稳定性、无置信区间；不能证明每次都得到相同结果。
- **非盲测/留出集**：n=20 是团队自建工程集，非盲测、非独立留出集；prompt 与夹具同团队编写，可能存在风格相近。不能外推到真实学生或未见题目。
- **无跨模型对比**：只测 `deepseek-chat`，没有与其他模型/参数比较；不能声称模型排名或广泛优越性。
- **hint/verify 质量未评**：hint 质量、不泄题只有 1 条 probe 可调用性，不是评分；verify 判定准确率未评测。4.4 提示后独立重做正确率、4.5 7 日留存未测，不写 0。
- **fallback 真跑未触发**：本次无失败无回退，失败回退仅离线 mock 验证；真实超时/限流/坏 JSON/键错误的在线行为未实测。无密钥路径也未在本次模型主实验中产生真实模型结果。
- **手机在线模式未测**；OCR/相机仍未完成；Android 仅 debug 签名、release 签名未验证。这些不因模型运行完成而改变。
- **prompt 头部仍写“未验证（尚无真实模型冒烟）”**：这是运行前的旧状态行；本次哈希已冻结、报告未修改 prompt。改头部会改 sha256，必须按协议绑定并重跑，不能静默改字。该旧状态行不影响本报告记录的实际运行。
- **结论（限定）**：模型路径真实可调用，在**本工程集单次运行**中 **k 13/13、误报 0/7、类型 11/13（n=20，单次）**。这只是当前自建工程集的结果，不能外推为普遍适用或人工判断的替代；100% 仅指本次 k 命中，不是所有题目的准确率。
- 本报告未写真实用户数据、密钥或原始 provider 响应，也不修改任何契约。

## 附录：WorkBuddy 脱敏原始输出

以下为 `r8-model-run.txt` 原样（代码围栏仅为本报告排版，内部数字和逐例表未改）：

```text
# StepWhere 离线评测报告

- 引擎模式：model
- 生成时间：2026-12-22T19:20:52+08:00
- 评估总数 n：20
- 步骤切分评测数 n：20；命中数：20
- 首错 localize 评测数 n：13；k 命中数：13
- k 命中率：13/13 = 100.00%
- 类型一致率：分母 n_k_hit=13，分子=11；11/13 = 84.62%
- 误报率：0/7 = 0.00%
- 步骤切分指标：20/20 = 100.00%

## 逐例结果

| case_id | split_ok | gold_k | pred_k | k_hit | gold_type | pred_type | type_hit | 诊断状态 |
|---|---|---:|---:|---|---|---|---|---|
| case_001 | 是 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto |
| case_002 | 是 | 3 | 3 | 是 | 计算 | 计算 | 是 | auto |
| case_003 | 是 | 2 | 2 | 是 | 计算 | 概念 | 否 | auto |
| case_004 | 是 | 3 | 3 | 是 | 审题 | 审题 | 是 | auto |
| case_005 | 是 | 4 | 4 | 是 | 概念 | 概念 | 是 | auto |
| case_006 | 是 | 2 | 2 | 是 | 方法 | 方法 | 是 | auto |
| case_007 | 是 | 3 | 3 | 是 | 审题 | 审题 | 是 | auto |
| case_008 | 是 | 4 | 4 | 是 | 方法 | 方法 | 是 | auto |
| case_009 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_010 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_011 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_012 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_013 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_014 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_015 | 是 | null | null | 排除 | null | null | 排除 | no_error |
| case_016 | 是 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto |
| case_017 | 是 | 3 | 3 | 是 | 计算 | 计算 | 是 | auto |
| case_018 | 是 | 2 | 2 | 是 | 方法 | 概念 | 否 | auto |
| case_019 | 是 | 3 | 3 | 是 | 概念 | 概念 | 是 | auto |
| case_020 | 是 | 2 | 2 | 是 | 概念 | 概念 | 是 | auto |

## 排除项列表

- 切分评测排除：无
- 首错定位排除（金标 first_error=null）：case_009, case_010, case_011, case_012, case_013, case_014, case_015
- 类型一致率排除（k 未命中或金标无首错）：case_009, case_010, case_011, case_012, case_013, case_014, case_015
- 误报率排除（金标存在首错）：case_001, case_002, case_003, case_004, case_005, case_006, case_007, case_008, case_016, case_017, case_018, case_019, case_020

## 基线口径说明

切分在 P1 为按行确定性规则，指标 1 不体现语义切分能力；本地对齐仅识别与参考文本不一致的步骤，无法识别同义改写中的错误

本报告是离线工程基线，不代表真实用户效果；全文只读，未写入任何文件。

## 模型调用统计

- align 路径：model=20，fallback_local=0
- localize 路径：model=20，fallback_local=0，skipped_align_failed=0
- align：calls=20，ok=20，failures={}
- localize：calls=20，ok=20，failures={}
- hint：calls=0，ok=0，failures={}
- verify：calls=0，ok=0，failures={}

## 逐例路径

| case_id | align | localize |
|---|---|---|
| case_001 | model | model |
| case_002 | model | model |
| case_003 | model | model |
| case_004 | model | model |
| case_005 | model | model |
| case_006 | model | model |
| case_007 | model | model |
| case_008 | model | model |
| case_009 | model | model |
| case_010 | model | model |
| case_011 | model | model |
| case_012 | model | model |
| case_013 | model | model |
| case_014 | model | model |
| case_015 | model | model |
| case_016 | model | model |
| case_017 | model | model |
| case_018 | model | model |
| case_019 | model | model |
| case_020 | model | model |
```

