# StepWhere 评测用例约定（eval/cases）

| 项目 | 内容 |
|---|---|
| 版本 | v1.0 |
| 状态 | 已冻结（2026-12-21）；CR-0003、CR-0004、CR-0005 窄同步 |
| 写入者 | DS |
| 依赖 | `docs/contracts/data_model.md` v1.0、`docs/CR/CR-0002-amend-blueprint.md` |
| 归属 | `eval/cases/**` 归 DS；`eval/harness/**` 代码归 CODEX；`eval/reports/**` 归 DS |

本文件只定义评测数据的目录、包装、金标和判定口径，不含实现代码。本地基线已跑，见 `eval/reports/`；模型路径未验证。

## 1. 目录命名

- 每个用例一个目录：`eval/cases/<NNN>-<topic>-<NN>/`，用例文件固定为 `case.json`。
- `NNN` 是 3 位数字序号，从 `001` 递增；`NN` 是同一主题内 2 位数字的序号，如 `01`。
- `topic` 取 `limit`、`derivative`、`integral`、`series`、`correct`，或变式使用的 `variant-<原主题>`（如 `variant-limit`、`variant-integral`）之一，使用小写；正确类目录用 `correct`。
- 例：`eval/cases/001-limit-01/case.json`、`eval/cases/016-derivative-03/case.json`。
- 目录名只用于稳定索引，不包含姓名、学校、设备或任何个人标识。
- 目录编号变更等同于金标变更，须按本文件的金标规则处理。

## 2. 夹具 JSON 包装格式

`case.json` 的顶层只允许四个键：`case`、`reference_steps`、`student_raw_input`、`gold`；`gold` 只允许 `student_steps`、`first_error`。不得加入未经 CR 批准的键。

```json
{
  "case": {
    "case_id": "case_001",
    "title": "极限题：等价无穷小替换",
    "subject": "calculus",
    "stem": "求极限：当 x 趋于 0 时，sin x / x 的值。",
    "case_type": "main",
    "variant_of_case_id": null,
    "reference_step_ids": [
      "step_ref_001_1",
      "step_ref_001_2",
      "step_ref_001_3"
    ],
    "difficulty": "easy",
    "tags": [
      "limit",
      "equivalent-infinitesimal"
    ],
    "source": "seed",
    "created_at": "2026-12-21T10:00:00+08:00",
    "active": true
  },
  "reference_steps": [
    {
      "step_id": "step_ref_001_1",
      "case_id": "case_001",
      "attempt_id": null,
      "owner_type": "reference",
      "seq": 1,
      "content": "当 x 趋于 0 时，sin x 与 x 是等价无穷小。",
      "latex": null,
      "source": "reference",
      "ocr_confidence": null,
      "status": "active",
      "created_at": "2026-12-21T10:00:00+08:00"
    },
    {
      "step_id": "step_ref_001_2",
      "case_id": "case_001",
      "attempt_id": null,
      "owner_type": "reference",
      "seq": 2,
      "content": "将 sin x 替换为 x，原式化为 x/x。",
      "latex": null,
      "source": "reference",
      "ocr_confidence": null,
      "status": "active",
      "created_at": "2026-12-21T10:00:00+08:00"
    },
    {
      "step_id": "step_ref_001_3",
      "case_id": "case_001",
      "attempt_id": null,
      "owner_type": "reference",
      "seq": 3,
      "content": "约分得极限为 1。",
      "latex": null,
      "source": "reference",
      "ocr_confidence": null,
      "status": "active",
      "created_at": "2026-12-21T10:00:00+08:00"
    }
  ],
  "student_raw_input": "当 x 趋于 0 时，sin x 与 x 是等价无穷小。\n将 sin x 替换为 x^2，原式化为 x^2/x。\n约分得极限为 0。",
  "gold": {
    "student_steps": [
      {
        "seq": 1,
        "content": "当 x 趋于 0 时，sin x 与 x 是等价无穷小。"
      },
      {
        "seq": 2,
        "content": "将 sin x 替换为 x^2，原式化为 x^2/x。"
      },
      {
        "seq": 3,
        "content": "约分得极限为 0。"
      }
    ],
    "first_error": {
      "k": 2,
      "error_type": "计算"
    }
  }
}
```

字段约定：

- `case`：使用 `docs/contracts/data_model.md` §2.1 的 `Case`；`reference_step_ids` 的顺序必须与 `reference_steps` 一致。
- `reference_steps`：数组，至少 1 项；每项使用 §2.2 的 `Step`，必须 `owner_type=reference`、`status=active`、`attempt_id=null`，`seq` 从 1 连续递增。
- `student_raw_input`：学生原始推导文本；这是切分前的输入，不与 `Attempt.image_ref` 成对出现时以本字段为准。
- `gold.student_steps`：按 seq 递增的金标学生步骤，每项只允许 `seq`（integer）与 `content`（string）；它用于切分边界比对，不是运行时 `Step` 对象，不写入业务数据库。
- `gold.first_error`：正确解答时为 `null`；存在首错时为 `{ "k": 1-based 整数, "error_type": "概念|计算|审题|方法" }`，不得加入其他键。
- 上面示例的 `k=2` 与 `gold.student_steps` 的第 2 项对应；`error_type=计算` 表示方法路线正确、第 2 步发生了局部运算错误。
- 图片/OCR 夹具若将来需要，必须先走 CR；当前包装不含图片字段，不得自行扩展。

## 3. 金标规则

- 金标由 DS 依据参考解和学生推导手工标注；**只允许负责人或 DS 手改**，其他代理（含 CODEX）与任何自动化脚本不得修改标签。
- 修改金标必须走 CR，并在 CR 中说明改的是哪个 case、哪个字段、原值、新值和依据；不得为了让模型结果更好看而改标签。
- 每个 case 必须同时具备 `gold.student_steps` 与 `gold.first_error`；正确解答的 `first_error` 必须显式写 `null`，不得省略。
- `k` 为 1-based，必须落在 `gold.student_steps` 范围内；`error_type` 必须是四类之一；首错只记一个类型。
- 金标不得存入运行时 SQLite 业务表，也不得在 Prompt、app 或 harness 中以题面字符串做特判；评测标签只供 `eval/harness` 读取。
- 不得在 `gold` 中写入姓名、学号、学校、设备或联系方式；不得用真实个人数据。

## 4. 四类 error_type 判定

判定顺序：先看是否读错题干条件/所求（审题），再看是否误解定义、定理或适用条件（概念），再看整体解法/模型是否不适用（方法），最后看路线正确时是否只是局部运算出错（计算）。同一条链的 `FirstError` 只记一个根因类型，不用后面的错误覆盖前面的首错。

### 4.1 概念

- **定义**：对定义、定理、性质本身或其适用条件的理解错误，使该步缺少合法依据。
- **正例**：由 `f` 在 `x0` 可导，直接断言 `f'` 在 `x0` 连续。
- **反例**：判断可导性的定理使用正确，但求导时漏掉乘积项（这是计算问题）。
- **边界**：误用定义、定理本身或条件归概念；规则用对但执行运算出错归计算。

### 4.2 计算

- **定义**：方法与路线正确，但在代数、算术、符号、代入或变形中出现局部运算错误。
- **正例**：正确使用乘积求导公式，却把 `(x^2 e^x)'` 写成 `2x e^x`，漏掉 `x^2 e^x` 项。
- **反例**：题目给定 `x → 0⁺`，却按 `x → 0` 的双侧极限处理（这是审题问题）。
- **边界**：路线正确且条件理解正确时才归计算；选错路线或误用定理条件不归计算。

### 4.3 审题

- **定义**：读错题干给出的条件、所求目标或约束，使后续步骤建立在错误信息上。
- **正例**：题目要求最大值，解题却按最小值组织。
- **反例**：正确理解为求最大值，但在比较驻点函数值时算错（这是计算问题）。
- **边界**：只按对题干信息的误读判定；不能因为结果错误就反推为审题。

### 4.4 方法

- **定义**：在条件和目标理解正确的前提下，选择的整体解法、模型或路线不适用于本题，导致后续步骤整体不成立。
- **正例**：题目要求绕 y 轴旋转体体积，却按绕 x 轴的圆盘法直接积分。
- **反例**：旋转轴和壳法都选对，但积分上下限代入错误（这是计算问题）。
- **边界**：路线或模型不适用归方法；同一路线执行中的局部错误归计算；对定理条件的理解错误归概念。

## 5. 指标 1–3 的取数口径

- **指标 1 步骤切分准确率**（`docs/contracts/data_model.md` §4.1）：取 `case.json` 的 `gold.student_steps` 边界，与 `server/engine/split` 自动输出的步骤边界比较；整链边界集合精确一致才算命中。系统未产出也计入分母；用户随后校对的结果不改写评测结果。
- **指标 2 k 命中率**（`docs/contracts/data_model.md` §4.2）：金标 `gold.first_error` 非空时，只比较系统 `FirstError.k` 与金标 `k`；系统未产出 `FirstError` 计入分母且不命中。用户手动改选的结果不计入。
- **指标 3 误报率**（`docs/contracts/data_model.md` §4.3）：只在金标 `gold.first_error=null` 的样本上计算；系统输出非空 `FirstError` 即为误报，明确不输出或返回空不算。分母为 0 时报告“不可计算”，不得写成 0。
- **类型一致率**（`docs/contracts/data_model.md` §4.2b）：不是指标 2 的并入项；只在 k 命中的样本中计算 `error_type` 也一致的比例，单独报告。k 未命中时该样本不进入类型一致率的分母。
- 每次运行报告必须给出三指标各自的 `n`、分母和排除项；源数据为相应样本的 `case.json` 与 harness 的逐例输出，不混入用户校对、演示模式或人工改选后的结果。

## 6. 计划规模

- P1：`001`–`010` 共 10 个夹具，其中正确类为 `009`、`010`；先出基线，不预写质量门槛。
- P2：`001`–`020` 共 20 例已全部落盘；其中正确类 7 例（`009`、`010`、`013`、`014`、`015` 五个正确类，加上变式 `011`、`012` 两个）；新增 `016`–`020` 五道错例。
- `011`、`012` 为 P2-A 变式夹具：`case_type=variant`，`variant_of_case_id` 分别指向 `case_001`、`case_006`，tags 保留原题 tags 并追加 `variant`，`gold.student_steps` 各步 content 与 `reference_steps` 对应步逐字一致、`gold.first_error=null`；两例计入误报率分母。
- `016`–`020` 均为 `case_type=main` 的错例，题型分布为导数 2 例（016、019）、积分 2 例（017、020）、级数 1 例（018）；错误类型分布为概念 3 例（016 链式法则漏乘内层导数、019 连续误作可导、020 反正切原函数误记）、计算 1 例（017 定积分代入漏项）、方法 1 例（018 交错级数误用莱布尼茨判别法），审题 0 例。
- 质量门槛在 P1 出基线后再定（CR-0002）；本文件不写死 80%/60%/25% 或其他未经验证的数字。
- 批量评测由 DS 使用 `eval/harness` 编排，报告写入 `eval/reports/`；harness 代码仍归 CODEX。

## 7. 禁止事项

- 不得硬编码答案、在 harness 中按题目 ID 直接返回结果，或把金标复制进运行时业务数据。
- 不得按题面字符串做分支判断来“碰巧答对”某一道题。
- 不得伪造指标、样本数、分母、运行日志、截图或“已通过”状态。
- 不得只报对模型有利的样本、跳过失败样本、偷偷改分母或把“不可计算”写成 0。
- 不得由 CODEX 或其他自动化流程修改 `gold` 标签；发现标签有误只能走 CR。
- 不得在夹具、报告、Prompt 或 app 中写入校名、学院、姓名、学号、邮箱、手机号或真实设备标识。
- 不得在未验证前声称任何准确率、误报率、重做正确率或留存已经达到目标。
