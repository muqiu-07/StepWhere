# R18 verify 小样本

> 构造样本、非真人重写、仅 12 条；期望标签由构造方式预先决定，未按 verify 输出修改。

- 样本数：12
- local 期望=实际：8/12
- model：未跑（无 key）
- model 期望=实际：未跑

| 编号 | case_id | 构造方式 | 期望 | local 实际 | local 一致? | local reason | model 实际 | model 一致? |
|---|---|---|---|---|---|---|---|---|
| 01 | case_001 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | 未跑 | — |
| 02 | case_001 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 2 步仍与参考解不一致 | 未跑 | — |
| 03 | case_001 | 参考链去掉最后一步 | incomplete | correct | 否 | 重写后的步骤链与参考解一致 | 未跑 | — |
| 04 | case_005 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | 未跑 | — |
| 05 | case_005 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 4 步仍与参考解不一致 | 未跑 | — |
| 06 | case_005 | 参考链去掉最后一步 | incomplete | correct | 否 | 重写后的步骤链与参考解一致 | 未跑 | — |
| 07 | case_016 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | 未跑 | — |
| 08 | case_016 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 1 步仍与参考解不一致 | 未跑 | — |
| 09 | case_016 | 参考链去除中间一步 | incomplete | incorrect | 否 | 重写后的第 2 步仍与参考解不一致 | 未跑 | — |
| 10 | case_017 | 参考链原文 | correct | correct | 是 | 重写后的步骤链与参考解一致 | 未跑 | — |
| 11 | case_017 | 预置学生链原样 | incorrect | incorrect | 是 | 重写后的第 1 步仍与参考解不一致 | 未跑 | — |
| 12 | case_017 | 参考链去除中间一步 | incomplete | incorrect | 否 | 重写后的第 2 步仍与参考解不一致 | 未跑 | — |
