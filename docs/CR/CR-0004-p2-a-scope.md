# CR-0004 P2-A 范围、变式与演示夹具

| 项目 | 内容 |
|---|---|
| 状态 | 已批准（预批准，R4 直接执行） |
| 提出者 | DS（内容） |
| 裁决者 | 负责人 |
| 执行 owner | DS |
| 关联提交 | 待协调者统一提交（本轮不执行 Git 写操作） |
| 日期 | 2026-12-22 |
| 开始前实测基线 | `main`（`62fd59b`），tag `p1`，工作区 clean，65 个跟踪文件 |

## 1. 背景与证据

- P1 已闭合，`eval/harness/run.py` 的本地基线为 n=10：切分 10/10、k 命中 8/8、类型一致 8/8、误报率 1/2。009 正确不误报，010 语义正确但同义改写被本地字面比对误报。
- CODEX 的 R4 实现已落盘但尚未验收：MistakePattern 聚合、变式分配、日志端点/页面、演示模式骨架。`app/src/demo-mode.js` 静态 import `./fixtures/demo-case.json`，该死文件缺失导致构建在解析处失败；本轮 DS 落盘该文件以解阻。
- 当前环境事实基线：**无 Android SDK、`adb`、`emulator`；无 DEEPSEEK/VLM 密钥；npm 需使用 `--registry=https://registry.npmmirror.com`。**
- 因此 P2 必须拆为 A、B 两段，先完成不依赖 Android 与真实模型密钥的 A 段；B 段未过门禁不得写成完成。
- 本轮不修改 `docs/BLUEPRINT.md`：其 §6 文件清单已列 `app/src/fixtures/demo-case.json`（顺序 50）及 011–015（顺序 65–70），无需重复改动。

## 2. 变更内容

### (a) P2 分 A/B 与门禁

- **P2-A（本轮范围）**：变式分配、日志页、失误统计、演示模式，以及夹具扩充到 015。只做不依赖 Android 工具链、不依赖真实模型密钥的闭环。
- **P2-B（门禁后）**：OCR/相机、Android、016–020。必须在 Android SDK、`adb`、模拟器与模型/OCR 所需密钥等门禁均通过并有实测证据后，才能把对应项写成完成；未通过时保持计划/未验证。
- 当前 A 段的 DS 资产包括 011–015 夹具和演示夹具；B 段本轮不开始、不宣称完成。npm 相关验证需显式使用 `--registry=https://registry.npmmirror.com`。

### (b) 变式夹具口径（定稿）

- `011-variant-limit-01`：`case_type=variant`、`variant_of_case_id=case_001`，是极限主题变式。
- `012-variant-integral-01`：`case_type=variant`、`variant_of_case_id=case_006`，是积分旋转体主题变式。
- 两例的 `tags` 均保留原题 tags，再追加 `"variant"`。
- 两例的 `gold.student_steps` 各步 `content` 与 `reference_steps` 对应步逐字一致，`gold.first_error=null`。
- 两例计入误报率分母；后续报告必须写明。除它们外，009、010、013、014、015 也计入该分母，因而全部 `gold.first_error=null` 的样本为 009–015 共 7 例。

### (c) 演示夹具结构（定稿，与 CODEX 共用）

`app/src/fixtures/demo-case.json` 顶层只允许六个键：`notice`、`case`、`reference_steps`、`student_steps`、`first_error`、`hint`。不得增加顶层键。

- `notice` 固定为：`演示模式：以下为预置演示内容，非真实诊断，不写入数据库`
- `case` 至少包含 `case_id=demo_001`、`title`、`stem`；本夹具可复用 001 的题面。
- `reference_steps`、`student_steps` 的每一项至少包含从 1 连续递增的整数 `seq` 与字符串 `content`；不得缺少 `seq`。
- `first_error` 包含 `k=2`、`error_type=概念`、`evidence`（取本地规则对 001 的实跑值）；`hint` 包含 `k=2`、`scope=step_only`、`hint_text`（同一实跑值）。`hint.k` 必须等于 `first_error.k`，`hint.scope` 必须为 `step_only`。
- 本轮采用 001 的参考步骤与学生步骤文本，按上述最小步骤结构复制；`demo_001` 只是演示标识，不冒充 001 夹具。

### (d) 对外说明两处 P1 实现简化

1. **verify 输入不含 `Hint` 或父 `Attempt`**：当前 verify 模型输入只有 `reference_steps` 和重写后的 `student_steps`。重写入口由 retry 路由的 409 检查锁定 `k`（不允许越界修改），不要对外宣称模型看到了父作答或提示上下文。
2. **`review` 页没有合并/拆步**：P1 的校对只支持改文、增删和排序；合并、拆步属于 P2-B，不能在 P1 完成项或演示中宣称具备。

### (e) 回退方式

- 新增的 `eval/cases/011`–`015` 文件和 `app/src/fixtures/demo-case.json` 可按具体文件/目录删除回退，不影响既有 001–010。
- 文档窄同步按本 CR 的行号表恢复到 `62fd59b` 的对应行：`eval/cases/README.md` 与 `docs/project-plan.md`。
- 回退后必须重新核对 `git status --short`，并由协调者用 revert 提交或按路径恢复；不改写历史、不触碰其他 owner 路径。

## 3. 窄同步清单（实际行号）

| 文件 | 行号 | 改动 |
|---|---|---|
| `eval/cases/README.md` | L6 | 状态行追加“CR-0004 窄同步”（与 CR-0003 并列） |
| `eval/cases/README.md` | L17 | `topic` 补充变式目录 `variant-<原主题>`（如 `variant-limit`、`variant-integral`），匹配固定的 011/012 路径名 |
| `eval/cases/README.md` | L176 | 写明 P2-A 已落盘 011–015，其中 013–015 为正确类；保留 P2 共 20 例、正确类 5 例 |
| `eval/cases/README.md` | L177 | 写入 011/012 变式口径（case_type、variant_of_case_id、tags、gold 与误报率分母） |
| `docs/project-plan.md` | L14 | 删除“与教师课后查看”，保留“便于学生复核”；不动“不替代教师评分” |
| `docs/project-plan.md` | L30 | 校对页改为“改文、增删和排序（合并、拆步在 P2-B 补齐）” |

说明：`eval/cases/README.md` L175 的 P1 规模文字保持原样，未改；BLUEPRINT 未改。

## 4. 影响范围与验收

- n 由 10 增至 15；新增 011–015 五例，其中 011/012 为变式、013/014/015 为正确类；全部新增样本 `gold.first_error=null`，误报率分母应由 2 变为 7（须以 harness 实际输出为准）。
- 既有 001–008 和 009/010 不改；DS 本轮只读实跑结果（不落报告）：n=15，步骤切分 15/15，k 命中 8/8，类型一致 8/8，误报 2/7=28.57%（010、015 被判出 k）；引擎模式 local，模型路径未验证。P2 正式报告由 R5 产出，不在本轮写 `eval/reports/`。
- 演示夹具须让 `app/src/demo-mode.js` 的静态 import 可解析；本轮只落盘内容，不把未执行的构建写成已经通过。
- 验收：五个夹具 JSON 可解析、四键/两键、逐字/行对齐、seq 连续、引用顺序、类型与变式字段正确；演示夹具六键、每步 `{seq, content}`、hint 绑定正确；不改允许范围外文件。

## 5. 明确不做

- 不修改 `server/**`、`app/src` 下 fixtures 之外的任何文件、`eval/harness/**`、`eval/reports/**`、`CODEOWNERS`、`.env*`、`docs/COLLAB.md`、`docs/contracts/data_model.md`、`docs/reviews/**`、`docs/BLUEPRINT.md`。
- 不做 P2-B 的 OCR、相机、Android、016–020；不运行 Git 写操作；不提交密钥或任何个人、学校、地域信息。
- 不将 R4 的模型路径或 Android 完成度写成已验证；不修改原始 001–010 标签。
