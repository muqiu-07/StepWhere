# CR-0005 变式 no_error 收口契约固化

| 项目 | 内容 |
|---|---|
| 状态 | 已批准（预批准，R6 直接执行） |
| 提出者 / 执行 owner | DS |
| 裁决者 | 负责人 |
| 日期 | 2026-12-22 |
| 开始前实测基线 | `main` @ `6744752`，tag `p2a`，工作区 clean，74 个跟踪文件 |
| 关联 | `1f45288`、`docs/reviews/codex/p2a-report.md`、`docs/reviews/ds/p2a-countersign.md` |

## 1. 背景

- P2-A 已收口，tag `p2a`；CODEX R5 报告已由 WorkBuddy 验收，DS 会签见 `docs/reviews/ds/p2a-countersign.md`。
- `1f45288` 已实现：变式作答在 diagnose 阶段为 `no_error` 时，Attempt 直接置 `verified/correct`，匹配的 `MistakePattern.variant_status` 置 `passed` 并写 `variant_attempt_id`；非变式 `no_error` 保持 `diagnosed/pending`。CODEX R5 报告 §7 已指出该路径尚未写入冻结契约。
- 本轮把该工程约定补入 `docs/contracts/data_model.md` 和 `docs/BLUEPRINT.md`，并让项目计划升 v0.3 引用 CR-0005；本轮不修改任何实现代码。

## 2. 契约内容（定稿）

1. **变式无错直接收口**：当 `Case.case_type=variant`，且该作答在 diagnose 阶段结果为 `no_error`（无 `FirstError`）时，该 `Attempt.status=verified`、`Attempt.result=correct`；匹配到 `MistakePattern` 时，`MistakePattern.variant_status=passed` 且 `variant_attempt_id` 指向该 `Attempt`。不触发 verify 引擎，不需要 retry。
2. **非变式无错不改变**：非变式题的 `no_error` 保持 `Attempt.status=diagnosed`、`Attempt.result=pending`，不产生 `MistakePattern`。
3. **变式做错仍走原路径**：变式作答有错时仍走 diagnose→retry→verify 原路径，不因本 CR 改变。
4. 本条只固化 `diagnose=no_error` 的变式收口，不新增字段、不修改枚举；`passed` 必填 `variant_attempt_id` 的原不变量继续有效。

## 3. 窄同步清单（改前行 → 改后行）

以下行号均为当前工作区的实际行号；新增项用“—”表示改前无对应行。

| 文件 | 行号（改前 → 改后） | 改动 |
|---|---|---|
| `docs/contracts/data_model.md` | L6 → L6 | 状态行追加“CR-0005 窄同步” |
| `docs/contracts/data_model.md` | — → L10 | 在依赖后新增 `最后更新 \| 2026-12-22` |
| `docs/contracts/data_model.md` | L313 之后 → L315–316 | §3 不变量新增变式 `no_error` 收口与非变式对照两条；原 L314“任何对象”顺延为 L317 |
| `docs/BLUEPRINT.md` | L6 → L6 | 状态行追加“CR-0005 窄同步” |
| `docs/BLUEPRINT.md` | L10 → L10 | 最后更新 2026-12-21 → 2026-12-22 |
| `docs/BLUEPRINT.md` | L90 之后 → L92 | §3.1 新增“变式 no_error 收口（CR-0005）”段 |
| `docs/BLUEPRINT.md` | L102 → L104 | §3.3 作答状态流补变式直接收口、非变式保持 diagnosed/pending |
| `docs/BLUEPRINT.md` | L236 之后 → L239–240 | §6 文件清单新顺序 78 `eval/reports/hint-rubric.md`、79 `docs/reviews/ds/p2a-countersign.md`，owner DS，本步已创建 |
| `docs/BLUEPRINT.md` | L243 → L247 | §7 第 2 条改为已核实 SDK/JDK 存在、无模拟器，构建与真机安装以 CODEX R6 报告为准 |
| `docs/project-plan.md` | L1、L6 → L1、L6 | 标题/版本 v0.2 → v0.3 |
| `docs/project-plan.md` | L14、L36 → L14、L36 | CODEX R5 回执状态改为已会签 `docs/reviews/ds/p2a-countersign.md`，计划书 v0.3 |
| `docs/project-plan.md` | L40 → L40 | 变式闭环改为“已入契约 CR-0005”，写入 no_error 收口、非变式对照与变式做错原路径 |
| `docs/project-plan.md` | L75 → L75 | R6 已落盘 016–020、总数 20；终版 n=20 报告待下一轮，n=15 报告冻结 |
| `docs/project-plan.md` | L83–84 → L83–84 | P2-A 已会签；P2-B 记录 R6 夹具已落盘、Android 构建受网络阻断待门禁 |
| `docs/project-plan.md` | L87 → L87 | 阶段门禁句同步 P2-A 已会签、P2-B 入口与 016–020 状态 |
| `docs/project-plan.md` | L91 → L91 | §8 Android 风险事实改为 SDK/JDK 存在、无模拟器；记录 Capacitor 安装被阻断、APK 未构建未安装，未写已验证 |
| `docs/project-plan.md` | L93、L97 → L93、L97 | 本地规则风险补 R6 自然错例；未验证清单改为当前事实（R5 已会签、016–020 已落盘、终版报告待下一轮） |
| `eval/cases/README.md` | L6 → L6 | 状态行追加 CR-0005 窄同步（R6 夹具规模同步） |
| `eval/cases/README.md` | L176–177 → L176–178 | 20 例已落盘、正确类 7 例；011/012 变式口径与 016–020 题型/错误类型分布 |
| `eval/reports/README.md` | L15 后 → L17 | 补 `hint-rubric.md` 设计稿指针；不改变 p2-baseline-local 说明 |

## 4. 同轮新增（不改变契约语义）

- `eval/reports/hint-rubric.md`：提示质量小评测口径设计稿（H1/H2/H3，单列辅助，不出正式分数）。
- `docs/reviews/ds/p2a-countersign.md`：≤30 行，确认 R5 回执与 3a7d06f 事实，会签人 `DS / 2026-12-22`。
- `eval/cases/016`–`020`：五道新增自然错例，夹具总数 20；不改 001–015，不把本地规则结果回写为 gold，终版 P2 报告待下一轮。
- CODEX 并发写入的 `CODEOWNERS`、`docs/reviews/codex/p2a-report.md`、`docs/reviews/codex/p2b-env-report.md` 归 CODEX，DS 未修改；其中 p2a 会签栏由 CODEX 更新，p2b 报告当前待会签。

## 5. 环境事实与未验证边界

- 本机 Android SDK（platforms/android-35、build-tools/35.0.0、platform-tools adb 37.0.3）与 JDK 21 已存在，无 emulator/system-images；没有 DEEPSEEK/VLM 密钥。
- CODEX R6 报告（工作区 `docs/reviews/codex/p2b-env-report.md`，待会签）记录 Capacitor 依赖安装被 registry 连接阻断，APK 未构建、未安装。该状态写入计划与 BLUEPRINT 的窄同步，仍标未验证，不写“已验证”。
- 模型路径、OCR/相机、Android、4.4/4.5、提示内容质量/不泄题、verify 判定准确率仍不在本轮完成范围。

## 6. 回退与影响

- 回退按本表行号：`data_model` 删除 L10 与 L315–316，恢复 L6 原文；`BLUEPRINT` 删除 L92、L239–240 并恢复 L6/L10/L104/L247；计划书按本表恢复 v0.2 原行；README 恢复对应行。
- 新增文件 `eval/reports/hint-rubric.md`、`docs/reviews/ds/p2a-countersign.md` 与 016–020 夹具可按文件/目录删除；恢复后重跑 harness，保留既有 001–015 不变。
- 影响：只影响契约/蓝图/计划说明、夹具与报告指针；不改变 server/app/harness 代码，不修改冻结的 `eval/reports/p2-baseline-local.md`，也不修改 CODEX 路径。回退或恢复由协调者执行，DS 本轮不执行 Git 写操作。
