# DS 自审：COLLAB、data_model 与 BLUEPRINT

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | 已冻结（随 v1.0，2026-12-21） |
| 审查者 | DS |
| 会签 | CODEX（未单独会签，随 v1.0 冻结） |
| 审查日期 | 2026-12-20 |
| 被审文件 | `docs/COLLAB.md`、`docs/contracts/data_model.md`、`docs/BLUEPRINT.md` |
| 引导依据 | `docs/CR/CR-0001-ds-bootstrap.md` |

## 1. 结论

- **S3 完成度：4/4**（COLLAB、data_model、BLUEPRINT、本审查四份均落盘）。
- **阻断：无**（就 S3 文档产出而言）；进入 P1 前仍需 CODEX 会签与可行性结论。
- **GATE-0：已过**（引导提交 `4d93a45`，分支 `main`，B6 时工作区 clean）。
- **COLLAB 与 BLUEPRINT 冲突：未发现**。归属问题已统一；无需登记冲突条目。
- 未实现、未构建、未接入真实模型、未运行评测、未验证 Android 环境；这些均不写成“已通过”。

## 2. 逐项检查

| 编号 | 检查项 | 结果 | 证据 | 未通过时唯一修复动作 |
|---|---|---|---|---|
| R1 | 每个计划文件有且只有一个 owner，无重复路径 | 通过 | `docs/BLUEPRINT.md` §6 第 157–225 行的 67 行逐行检查：重复路径 0；每个路径恰好一个 owner；owner 只取 DS/CODEX；DS 26 行、CODEX 41 行。生成物 `app/android/**` 不在手工文件表中，归 `app/**` 的 CODEX | — |
| R2 | 文件清单与 COLLAB 归属表一致 | 通过 | `docs/COLLAB.md` 第 57–75 行与 BLUEPRINT 第 157–225 行逐组比对，详见 §3；`.gitignore`、`.env.example` 的 owner 均为 CODEX，CR-0001 仅授权本轮代建 | — |
| R3 | 七步链路的每个输入/输出都能落到 data_model 字段 | 通过 | 七步表见 BLUEPRINT 第 75–81 行；字段覆盖见 §4；`Attempt.raw_input` 与 `Attempt.status=reviewed` 已纳入 `docs/contracts/data_model.md` §2.6 | — |
| R4 | 数据契约的 7 个对象、必填/可选、约束与示例完整 | 通过 | data_model §2.1–§2.7；7 个 JSON 示例均可解析；`FirstError` 的 `k`、`error_type`、`evidence`、`confidence`、`fallback` 均有定义。对象定义行：Case L24、Step L67、Align L101、FirstError L156、Hint L190、Attempt L226、MistakePattern L266 | — |
| R5 | 五个指标齐备，分子/分母/口径/数据来源完整 | 通过 | data_model §4.1–§4.5（步骤切分准确率、首错定位准确率、误报率、提示后独立重做正确率、7 日留存）；文末 §5 有字段消费映射 | — |
| R6 | 文件边界与实现分离 | 通过 | 本步实际只新增/修改 `.gitignore`、`.env.example`、`docs/**` 与 CR-0001 授权产物；BLUEPRINT §6 的 P1/P2 实现文件均为“否”且未创建；未写 `.py/.js/.vue/.html` | — |
| R7 | 无密钥、无真实身份信息 | 通过 | `.gitignore` 首行忽略 `.env`；`.env.example` 三行均为空值；四份文档未发现个人邮箱、设备账号或真实身份字段；`learner_id` 明定为匿名标识 | — |
| R8 | P0–P3 有日期、产出、可测验收，且符合 1/11、1/12、1/13 节点 | 通过 | BLUEPRINT §5：P0 2026-12-20~12-22、P1 12-23~12-29、P2 12-30~01-05、P3 01-06~01-11；提交 1/12；1/13 高数期末；P3 不晚于 1/11 | — |
| R9 | 待 CODEX 会签项已标注 | 通过 | BLUEPRINT §7 第 229–238 行列出 8 项，包括排期、环境、CODEOWNERS、Android、模型、评测门槛、SQLite 忽略规则、fixture 归属 | — |
| R10 | CR-0001 在进 Git 前落盘，例外范围未扩张 | 通过 | `docs/CR/CR-0001-ds-bootstrap.md` 第 14 行起记录失败证据，第 38–56 行限定范围；引导提交 `4d93a45` 只包含 `.gitignore`、`.env.example`、CR-0001 | — |

## 3. 与 COLLAB 归属表的一致性

| COLLAB 归属 | BLUEPRINT §6 对应 | 结果 |
|---|---|---|
| 根配置 `.gitignore`、`.env.example`、`README.md`、`CODEOWNERS`、`AGENTS.md` | 顺序 1、2、8、9、10，owner 全为 CODEX；1、2 注明由 DS 按 CR-0001 代建 | 一致 |
| `docs/**` 其他、`docs/contracts/**`、`docs/reviews/ds/**` | 3–7、67，owner 为 DS | 一致 |
| `docs/reviews/codex/**` | 11，owner 为 CODEX | 一致 |
| `server/**` 除 Prompt | 12–22，owner 为 CODEX | 一致 |
| `server/prompts/**` | 23–28，owner 为 DS | 一致 |
| `eval/harness/**` | 51–53，owner 为 CODEX | 一致 |
| `eval/cases/**` | 54–66，owner 为 DS | 一致 |
| `app/**` 除 fixtures | 29–49，owner 为 CODEX | 一致 |
| `app/src/fixtures/**` | 50，owner 为 DS | 一致 |
| `docs/CR/CR-0001-ds-bootstrap.md` | 3，owner 为 DS；COLLAB 第 74 行单列该例外 | 一致 |
| `scripts/**` | 无计划文件；COLLAB 仍指定 CODEX | 无冲突 |
| 生成物 `app/android/**` | 未逐文件列入；由 `app/**` 的 CODEX 归属覆盖 | 无冲突 |

- 逐行核对结果：67 个路径，0 个重复路径，0 个一行多 owner，0 个 owner 为空；DS 26 行、CODEX 41 行。
- `docs/CR/*.md` 采用“谁提谁写”的单文件 owner 规则；本步唯一计划文件 CR-0001 的 owner 是 DS，CR-0001 由负责人提出、DS 按引导例外代写，已在 COLLAB 第 73–74 行和 CR 中记录，不构成共享写。
- 结论：**无共享写文件**。`.gitignore`、`.env.example` 的“DS 代建”是一次性引导动作，未改变长期 owner；`app/src/fixtures/**` 归 DS 是待会签的内容边界，不产生双写。

## 4. 七步链路对 data_model 的字段覆盖

| 步骤 | BLUEPRINT 使用的关键字段 | data_model 来源 | 结果 |
|---|---|---|---|
| 1 采集 | `Case.case_id`、`Attempt.learner_id`、`Attempt.raw_input`、`Attempt.image_ref`、`Attempt.status` | §2.1、§2.6 | 通过 |
| 2 切分 | `Attempt.raw_input`、`Attempt.image_ref`、`Step.step_id`、`Step.owner_type`、`Step.seq`、`Step.content`、`Step.source`、`Step.ocr_confidence`、`Attempt.step_ids` | §2.2、§2.6 | 通过 |
| 3 校对 | `Step.content`、`Step.status`、`Attempt.status=reviewed`、`Attempt.step_ids` | §2.2、§2.6 | 通过 |
| 4 对齐 | `Case.reference_step_ids`、`Align.mappings`、`Align.unmatched_student_step_ids`、`Align.unmatched_reference_step_ids`、`Align.status` | §2.1、§2.3 | 通过 |
| 5 定位首错 | `FirstError.k`、`FirstError.step_id`、`FirstError.error_type`、`FirstError.evidence`、`FirstError.confidence`、`FirstError.fallback`、`FirstError.source` | §2.4 | 通过 |
| 6 第 k 步提示 | `Hint.k`、`Hint.target_step_id`、`Hint.hint_text`、`Hint.scope`、`Hint.source` | §2.5 | 通过 |
| 7 重写验证 | `Attempt.parent_attempt_id`、`Attempt.step_ids`、`Attempt.result`、`Attempt.status`；失败时重新调用 localize 生成 `FirstError` | §2.4、§2.6 | 通过 |
| 七步之后：变式 | `MistakePattern.variant_case_id`、`variant_status`、`variant_attempt_id`、`case_ids`、`concept_tag` | §2.7 | 通过 |
| 七步之后：统计 | `MistakePattern` 全字段、`Attempt` 时间与结果字段 | §2.6、§2.7 | 通过 |

- 跨对象不变量（data_model §3）覆盖链序、对齐两侧步骤合计、`FirstError.k` 边界、`Hint` 目标绑定、父子重写、变式状态和匿名约束。
- 未发现 BLUEPRINT 使用的未定义业务字段。演示模式使用 DS-owned fixture（见 BLUEPRINT §4.1），不冒充第 8 个业务对象。

## 5. 待 CODEX 会签项

- BLUEPRINT §7 共 8 项，全部仍为**待会签**：排期可行性、Node/JDK/Android 环境、CODEOWNERS 句柄、Android 最低 API/构建路径、模型与 OCR 供应方、12 例评测及门槛、SQLite 运行库忽略规则、`app/src/fixtures/**` 归属例外。
- 上述各项均不阻断 S3 文档完成；在 CODEX 会签前，不把 P1/P2 的实现或环境结论写成已验证。
- P0 中尚缺的 CODEX 产物：`docs/reviews/codex/feasibility.md`、`CODEOWNERS`、`AGENTS.md`、`README.md`；它们在本审查中均**未验证**，不标记为已完成。

## 6. GATE-0 与边界

- **GATE-0：已过。** 引导阶段实际结果为：`git rev-parse --is-inside-work-tree` → `true`；`git branch --show-current` → `main`；首个提交为 `4d93a45`（`[ds] bootstrap: init repo skeleton (CR-0001)`）；B6 时 `git status --short` 为空。
- CR-0001 是进入 Git 操作前写下的，由负责人批准；本审查不把该例外解释为 DS 的长期 Git 权限。
- 本审查结束时，四份 S3 文档为待提交状态；最终文档提交和 W5 证据由交接记录给出。未创建任何实现文件、未新增依赖、未提交 `.env`。
- 所有“未验证”项：P1/P2 实现、Android 构建、真实模型与 OCR、全部评测指标、真实用户 7 日留存。

**最终判定：S3 完成度 4/4；阻断 无；下一动作：交 CODEX 会签。**
