# R21 工程硬化报告

日期：2027-01-02  
基线：`daa1899`，tag `r23`，227 个跟踪文件，工作区 clean；产品 v1.3.1 / versionCode 16，本轮未改版本号。  
范围：仅修改提示词允许的服务端防护、Dockerfile、CI、开发依赖、README 环境变量表和测试文档指定段落；未改业务对象、契约、prompt、eval 夹具、指标口径或前端。

## 1. 改动

| 文件 | 关键位置 | 内容 |
|---|---|---|
| `server/guard.py` | L27–31、L58–120、L126–308 | 新增每日写请求上限、独立计数和固定中文 429；新增 IP/CIDR 可信代理白名单；默认只信 `127.0.0.1,::1` |
| `server/storage.py` | L39–48、L86–148 | 每个请求连接保持 `busy_timeout=5000`、`foreign_keys=ON` 与独立提交/回滚；按路径引用计数的常开 keeper 确认 WAL，并用 `BEGIN IMMEDIATE`/`COMMIT` 让 WAL/SHM 落地 |
| `server/gateway.py` | L31–33、L70–124、L173–218、L262–370 | 总预算 25 秒、连续失败阈值 3、冷却 300 秒；模块级状态由 `_STATS_LOCK` 保护；提供测试用 `_reset_circuit()` |
| `server/main.py` | L19–56、L89 | 最外层安全头中间件覆盖 JSON、429、静态页面和健康检查；CSP 允许当前 Vite 内联启动脚本和启动失败提示的内联样式 |
| `Dockerfile` | L24–36 | UID/GID 10001 非 root；`/app/server/data` 可写；加入容器内 urllib `/api/health` 健康检查 |
| `.github/workflows/ci.yml` | L24–25 | 在 pytest 前执行 Ruff |
| `server/requirements-dev.txt` | L4 | 固定 `ruff==0.17.8` |
| `ruff.toml` | 全文 | `target-version="py311"`，选择 E9/F；仅对禁止修改的 `scripts/export_verify_samples.py` 放行既有未使用 `Case` 导入 |
| `tests/test_hardening.py` | L1–559 | 新增 16 个测试函数，不改既有三个测试文件与 conftest |
| `README.md` | L63–67 | 只增加任务要求的 5 个环境变量行 |
| `docs/quality/test-report.md` | §3.4、§5 第 2/3 条 | 同步 Ruff/CI 事实、XFF 默认与写日限、模型预算/熔断边界；§4 文本逐字未改 |

### 代理信任行为变化

- 旧行为：直连 peer 只要是私网或环回地址，就采用 `X-Forwarded-For` 最后一段；私网直连可伪造来源地址绕过按 IP 令牌桶。
- 新行为：只有直连 peer 命中 `STEPWHERE_TRUSTED_PROXIES` 才采用 XFF 最后一段。未设置时默认只信同机 `127.0.0.1` 与 `::1`；显式设为空串或空白时不信任任何 XFF；`10/8`、`172.16/12`、`192.168/16` 等私网地址默认不再被信任。
- 容器经 Caddy 访问时，API 看到的直连 peer 是容器网络地址，不是环回地址。部署时必须在环境变量中填实际 Docker 网络/Caddy 地址或 CIDR，否则 XFF 会被忽略，按 IP 限流会归到反代地址。该项属部署配置，本轮未改禁止清单外的 `docker-compose.yml`。

### CSP 核对

`app/index.html` L7 含启动错误捕获内联脚本，内联脚本还写入带 `style` 属性的启动失败 HTML；`app/dist/index.html` 另含 Vite 生成的内联 modern/legacy 启动脚本。因此 CSP 的 `script-src` 与 `style-src` 保留 `'unsafe-inline'`，同时用 `default-src 'self'`、`object-src 'none'`、`base-uri 'self'`、`form-action 'self'`、`frame-ancestors 'none'` 限制其他来源；`img-src` 允许当前图片预览使用的 `data:`/`blob:`，`connect-src` 允许配置的 HTTP/HTTPS API。本轮没有重新运行浏览器 E2E，结论限于源码/构建产物静态核对与响应头测试。

### 5 个新增环境变量

| 环境变量 | 默认值 | 对应测试 |
|---|---|---|
| `STEPWHERE_DAILY_WRITE_LIMIT` | `2000`；`0` 关闭 | `test_daily_write_limit_counts_valid_post_and_put`、`test_daily_write_and_diagnose_limits_are_independent` |
| `STEPWHERE_TRUSTED_PROXIES` | `127.0.0.1,::1`；空串不信任 XFF | `test_trusted_proxy_allowlist_replaces_private_peer_heuristic` |
| `STEPWHERE_MODEL_BUDGET_S` | `25` | `test_gateway_total_budget_skips_retry`、`test_gateway_invalid_numbers_fall_back_to_defaults` |
| `STEPWHERE_MODEL_FAIL_THRESHOLD` | `3`；`0` 关闭 | `test_gateway_circuit_opens_after_consecutive_complete_failures`、`test_gateway_success_resets_failure_count` |
| `STEPWHERE_MODEL_COOLDOWN_S` | `300` | `test_gateway_circuit_opens_after_consecutive_complete_failures`、`test_gateway_circuit_allows_after_cooldown` |

### SQLite 并发修复

验收复核在 6 次单测中均复现了 Windows + SQLite 3.50.4 的竞态：最后一个连接关闭后 WAL/SHM 被删除，两个线程同时重开并写入时出现 `attempt to write a readonly database`。

返工后，`server/storage.py` L39–48 维护按数据库路径的常开 keeper，L86–108 在活跃引用从 0 变为 1 时持有 `check_same_thread=False` 的初始化连接，确认 WAL 后执行一次 `BEGIN IMMEDIATE`/`COMMIT`；L110–121 在活跃引用归零时关闭并移除 keeper，`_connect` 的异常路径通过 `finally` 释放引用。每个请求仍使用自己的连接、自己的提交/回滚和 `busy_timeout=5000`，没有把 `_connect` 整体串行化。模块锁只保护计数与 keeper 生命周期，keeper 的一次性初始化可能短暂等待 SQLite 写锁；请求处理的写并发仍由 SQLite 的 WAL 与 busy timeout 决定。

## 2. 实跑结果

### Python 与 lint

```text
ruff 0.17.8
All checks passed!
..................................                                       [100%]
34 passed in 13.29s
..................................                                       [100%]
34 passed in 13.26s
..................................                                       [100%]
34 passed in 13.62s
..................................                                       [100%]
34 passed in 14.08s
..................................                                       [100%]
34 passed in 13.09s
```

- 连续 5 次完整 pytest 全部 34 passed；既有 18 项断言未改，新增 16 项。
- 并发测试另外连续 6 次单独通过：1.12 s、1.06 s、1.01 s、1.11 s、0.88 s、0.97 s。
- `python -m ruff check server eval scripts tests`：0 error。
- 完整 F 规则首次扫描只发现 `scripts/export_verify_samples.py` 的既有未使用 `Case` 导入；该路径本轮禁止修改，因此在 `ruff.toml` 对该文件单条放行 F401，其余 E9/F 规则仍生效。
- CI YAML 由 PyYAML 读取成功，`backend-and-harness` 步骤包含 `Ruff check`；本轮未提交推送，新步骤尚未在 GitHub Actions 实际执行。

### 新增测试清单

1. `test_attempt_state_returns_contract_and_missing_is_404`
2. `test_variant_requires_verified_correct_attempt`
3. `test_mistake_counts_are_empty_then_match_recorded_diagnosis`
4. `test_daily_write_limit_counts_valid_post_and_put`
5. `test_daily_write_and_diagnose_limits_are_independent`
6. `test_trusted_proxy_allowlist_replaces_private_peer_heuristic`
7. `test_sqlite_uses_wal_busy_timeout_and_accepts_two_writers`
8. `test_gateway_timeout_returns_none_after_two_attempts`
9. `test_gateway_http_500_returns_none`
10. `test_gateway_bad_json_returns_none`
11. `test_gateway_total_budget_skips_retry`
12. `test_gateway_circuit_opens_after_consecutive_complete_failures`
13. `test_gateway_success_resets_failure_count`
14. `test_gateway_circuit_allows_after_cooldown`
15. `test_gateway_invalid_numbers_fall_back_to_defaults`
16. `test_security_headers_cover_health_static_and_429`

模型测试均用临时 SQLite、mock `urlopen`、`STEPWHERE_MODEL_MODE=on` 与测试 key `test`，没有真实网络调用。覆盖正常成功、TimeoutError、HTTP 500、坏 JSON、小预算只发一次、连续失败熔断、成功后清零、冷却到期恢复及非法数值回退。

### local harness

```text
- 评估总数 n：20
- 步骤切分指标：20/20 = 100.00%
- k 命中率：8/13 = 61.54%
- 类型一致率：分母 n_k_hit=8，分子=8；8/8 = 100.00%
- 误报率：2/7 = 28.57%
```

命令：`.venv\Scripts\python.exe -m eval.harness.run`，退出码 0。

### 基准与默认限流

命令：`.venv\Scripts\python.exe scripts\bench.py`，退出码 0。本轮关键行为：

```text
POST /api/attempts/{id}/diagnose P50 84.41 ms
pytest 34 passed；耗时 12931.58 ms
服务进程常驻 RSS 56.11 MB
默认限流对照：第 32 次 diagnose 开始 429；200=31，429=1，文案匹配=True
```

默认限流由连续补充令牌的令牌桶控制，原有算法、配额 30/min 与文案均未改；本轮本机实跑在第 32 次 diagnose 开始 429。返工验收允许首次 429 为第 31 或第 32 次，故不再把该时序结果记为偏差；没有为凑次数修改算法、bench、WAL 或 SQLite 耐久性设置。测试报告 §4 的历史性能表未改。

## 3. 未做与未测

- Docker 构建未验证：本机无 `docker` 命令；只核对 Dockerfile，不把静态核对写成镜像构建通过。
- 非 root 镜像与宿主机 `./data:/data` 的权限映射未实测。Linux 宿主机部署时需确保数据目录对 UID 10001 可写；本轮允许范围不含 `docker-compose.yml`。
- 真实模型调用未执行；预算、连续失败阈值与冷却仅用 mock 验证，未测真实提供商超时分布或熔断对线上请求量的影响。
- 新 CI 步骤未在 GitHub Actions 实际运行；仓库已有两次成功 run 不代表本工作区的新步骤已执行。
- E2E 未进 CI，本轮也未重跑浏览器 E2E；CSP 未做浏览器回归。
- 版本号未 bump：初赛提交包仍为 v1.3.1，本轮代码领先已提交包，复赛前由版本轮统一处理并重打包。

## 4. 遗留与风险

1. 限流、每日诊断、每日写请求与模型熔断状态都是单进程内存；多 worker/多实例既不共享每日计数，也不共享熔断状态。
2. Caddy 在生产 Compose 中应配置为可信代理 CIDR；未配置时限流不会按真实客户端拆分。默认不信任私网是安全收紧，不改回“私网即代理”的旧行为。
3. SQLite WAL 已处理双线程并发写回归，但没有做断电恢复、网络文件系统或多进程高并发压测。keeper 按数据库路径缓存并随最后一个活跃引用关闭，假定数据库文件在运行期不被替换或切回其他 journal mode。
4. CSP 含当前前端所需的内联脚本/样式例外，不等同于严格无内联策略；若后续移除 `app/index.html` 与 Vite legacy 内联启动代码，可再收紧。
5. 默认限流基准的本机观测为第 32 次 429；连续补充令牌的精确触发序号会受请求耗时影响，后续引用应带本次 bench 的耗时和并发条件。
