# StepWhere P2-A 收口报告

| 项目 | 内容 |
|---|---|
| 版本 | v0 |
| 状态 | R5 实测记录，待会签 |
| 写入者 | CODEX |
| 会签 | DS（已会签，见 docs/reviews/ds/p2a-countersign.md） |
| 基线 | `main` / `56d929f` / 2026-12-22 |

## 1. 范围与结论

R4 已提交的 `MistakePattern` 聚合、变式分配与作答状态回写、日志端点、日志页、变式卡和只读演示模式均进入本轮回归。`1f45288` 对变式答对后 `no_error` 的收口已保留，本轮没有修改该代码，也没有发现需要追加修复的真实 bug。

本轮只新增本报告。所有服务测试使用系统临时 SQLite，不污染仓库运行数据；未执行 Git 写操作。

## 2. 构建与环境

```text
$ cd app
$ npm.cmd run build

transforming...
✓ 39 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.41 kB │ gzip:  0.29 kB
dist/assets/index-CZAYrecA.css   3.43 kB │ gzip:  1.32 kB
dist/assets/index-BgQkaAP8.js  119.08 kB │ gzip: 45.64 kB
✓ built in 1.63s
EXIT=0
```

后端、Vite 与代理：

```text
GET /health              -> 200 {"ok":true}
GET /api/health          -> 200 {"ok":true}
GET 5173/api/health      -> 200
GET 5173/api/cases       -> 15
```

## 3. 四组后端 HTTP 回归

测试使用空临时 SQLite 启动 uvicorn。真实输出如下：

```json
{"group":"A","main_diagnose":{"k":2,"error_type":"概念","status":"auto"},"retry":{"status":"verified","result":"correct"},"assign":{"http":200,"variant":"case_011"},"variant_diagnose":"no_error","variant_attempt":{"status":"verified","result":"correct"},"pattern":{"variant_case_id":"case_011","variant_status":"passed","variant_attempt_id_matches":true}}
{"group":"B","main_diagnose":{"k":2,"error_type":"方法","status":"auto"},"retry":{"status":"verified","result":"correct"},"assign":{"http":200,"variant":"case_012"},"variant_diagnose":"no_error","variant_attempt":{"status":"verified","result":"correct"},"pattern":{"variant_case_id":"case_012","variant_status":"passed","variant_attempt_id_matches":true}}
{"group":"C","assign":"case_011","variant_diagnose":{"status":"auto","k":2},"retry":{"result":"correct","attempt_no":2},"pattern":{"variant_status":"passed","variant_attempt_id_matches":true}}
{"group":"D","diagnosis_status":"no_error","attempt_status":"diagnosed","result":"pending","mistake_patterns":0}
```

结论：

- A：001 的变式 011 直接答对时，attempt 为 `verified/correct`，pattern 为 `passed`。
- B：006 的变式 012 直接答对时同样为 `verified/correct` 和 `passed`。
- C：011 先做错会进入 auto 诊断，再经参考链 retry 后仍能收口为 `passed`。
- D：非变式的 009 无错作答保持 `diagnosed/pending`，未产生错误模式。

测试脚本最初使用了不符合 `^anon_[a-z0-9]+$` 的 learner ID，接口按契约返回 422；改为合法匿名 ID 后以上四组通过。该次失败属于测试输入错误，不是实现缺陷。

## 4. 浏览器：变式卡与日志页

使用本机 Chrome headless 经 CDP 真实输入、点击和路由跳转，走完：

```text
case_001 capture -> review -> diagnose(k=2, 概念)
-> retry 参考链 correct -> 点击“分配变式”
-> 显示 case_011 卡片 -> 点击“进入变式采集”
-> capture 预选 case_011 -> 提交参考链 -> diagnose no_error
-> 点击“日志” -> 显示“变式已通过”
```

真实浏览器输出：

```json
{
  "browser": "Chrome headless via CDP",
  "main_attempt_id": "attempt_a4d9ee3e5725",
  "main_diagnose_k2_concept": true,
  "variant_card_visible": true,
  "capture_preselected": "case_011",
  "variant_root_id": "attempt_63a04d918852",
  "variant_diagnosis": "no_error",
  "variant_attempt_status": "verified",
  "variant_attempt_result": "correct",
  "pattern_status": "passed",
  "log_page_shows_passed": true,
  "log_page_shows_case_011": true,
  "final_url": "http://127.0.0.1:5173/#/log"
}
```

以上结果仅验证功能管线，不作学习效果证据。

## 5. 浏览器：只读演示模式

停掉后端后重新加载 Vite 页面，CDP 观察结果：

```json
{
  "browser": "Chrome headless via CDP while backend stopped",
  "observed": {
    "banner_text": "演示模式 / 非真实诊断\n当前内容只读，不创建作答、不写入数据库。\n重试连接",
    "banner_position": "fixed",
    "fixture_notice": true,
    "demo_readonly": true,
    "title": true,
    "student_chain": true,
    "first_error": true,
    "hint": true,
    "reference": true,
    "reference_section": true
  },
  "api_requests": [
    {
      "method": "GET",
      "url": "http://127.0.0.1:5173/api/health"
    }
  ],
  "post_count": 0
}
```

同时核对：

- `demoCase.notice` 与固定横幅均显示；固定横幅为“演示模式 / 非真实诊断”，夹具中的补充 notice 同时可见。
- 题目、学生步骤链、第 2 步首错、step-only 提示和参考步骤均已只读展示。
- 断连观察期间仅出现 `/api/health` GET，POST 数为 0。
- 临时 SQLite 的 attempts 数在断连前、后均为 14，没有新增 Attempt。
- 恢复后端后，8 秒周期轮询自动清除横幅并回到可操作的 capture 页面；未人工点击“重试连接”。

## 6. Harness 回归

```text
引擎模式：local
生成时间：2026-12-22T00:35:19+08:00
评估总数 n：15
步骤切分评测数 n：15；命中数：15
首错 localize 评测数 n：8；k 命中数：8
k 命中率：8/8 = 100.00%
类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
误报率：2/7 = 28.57%
步骤切分指标：15/15 = 100.00%
```

R5 未改 harness 或评测引擎，15 例基线与 `56d929f` 的记录一致。

## 7. 遗留风险

1. 本地误报率为 `2/7 = 28.57%`，仍是 P1 文本一致性基线的已知局限，不代表真实用户能力。
2. 演示模式轮询间隔为 8 秒，实际恢复延迟取决于轮询相位；本轮观察到恢复后立即退出，最长上界为约 8 秒加单次探测时间。
3. 同一原题存在多个变式时，当前按 `case_id` 升序选择第一个匹配项，尚未实现题目难度、历史完成情况等调度策略。
4. 同一 learner、error_type、concept_tag 的多个变式分配会复用同一个聚合模式；未来若允许多个并行变式，需要另行定义分配与并发口径。
5. 本轮没有新增模型路径实测；模型调用仍沿用 P1 的环境变量开关、超时、重试和本地回退实现。
6. `concept_tag` 固定取 `Case.tags` 中第一个非空标签，属于较粗的主题词粒度，不是细粒度知识点分类。
7. `1f45288` 的“变式作答 `no_error` → `passed`”属于当前工程约定；冻结契约没有记录这一路径，后续应由负责人/DS 通过 CR 固化。
8. 提示内容质量与“不泄题”约束尚未进行独立评测；本轮只验证了模板/模型字段契约和本地回退路径。
9. 指标 4.4（提示后独立重做正确率）与 4.5（7 日留存）当前无真实用户数据，未计算结果。
10. 本地对齐对“错步与参考字面相似、但数学上错误”的漏报方向未测；当前低误报不能外推为数学正确性判断能力。
