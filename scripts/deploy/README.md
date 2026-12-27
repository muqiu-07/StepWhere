# StepWhere 公网部署运行手册

本手册给出单机 `docker compose` 部署步骤。下文只使用 `<SERVER_IP>`、`<YOUR_DOMAIN>`、`<REPO_URL>` 等占位符；费用、机型和服务商规则以实际服务商页面为准。仓库当前未完成真实公网部署，也不把本手册写成上线证明。

## 1. 准备服务器

准备一台可公网访问、可安装 Docker Engine 与 Docker Compose v2 的 Linux 服务器。先在服务商控制台确认公网 IP 和网络访问方式，再登录服务器。

## 2. 配置防火墙

只放行以下入站端口，其余入站默认拒绝：

- `22/tcp`：SSH 管理；
- `80/tcp`：HTTP 与 ACME 证书签发；
- `443/tcp`：HTTPS 业务访问。

同时检查云服务商安全组/防火墙与服务器内防火墙。以下命令仅作常见 `ufw` 示例，按实际系统调整：

```bash
sudo ufw default deny incoming
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

## 3. 获取代码

在服务器安装 Git 与 Docker 后克隆仓库并进入根目录，将占位符替换为实际仓库地址：

```bash
git clone <REPO_URL> stepwhere
cd stepwhere
```

## 4. 创建运行环境文件

以 `.env.example` 为模板创建仅服务器本地可读的 `.env`：

```bash
cp .env.example .env
chmod 600 .env
```

至少设置：

- `STEPWHERE_DOMAIN=<YOUR_DOMAIN>`；
- 需要模型路径时设置 `DEEPSEEK_API_KEY`，保持 `STEPWHERE_MODEL_MODE=auto`；离线只用本地规则时设 `STEPWHERE_MODEL_MODE=off`；
- 按实际前端来源设置 `STEPWHERE_CORS_ORIGINS`；
- 按需调整 `STEPWHERE_RATE_LIMIT_PER_MIN` 与 `STEPWHERE_DAILY_DIAGNOSE_LIMIT`，`0` 表示关闭对应限制。

不要把 `.env` 提交到仓库，也不要在命令输出、聊天或截图中暴露真实密钥。

## 5. 启动并查看状态

```bash
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 api caddy
```

确认 `api` 健康且 `caddy` 正在运行。`api` 只在 Compose 内部网络暴露 8000，不应直接发布到宿主机；公网只由 Caddy 的 80/443 接收。

如果执行环境没有 `docker` 命令，应记录“Docker 构建未验证：本机无 docker 命令”，不要用 YAML 审阅代替构建成功。

## 6. 配置 DNS

在域名服务商处新增 A 记录：

```text
<YOUR_DOMAIN>  A  <SERVER_IP>
```

等待 DNS 生效，并确认服务器 80/443 可从公网访问。Caddy 在域名正确指向服务器且 80/443 可达后首次申请证书；实际签发结果以 Caddy 日志和后续 HTTPS 请求为准。

## 7. 检查 HTTPS 健康接口

```bash
curl -fsS https://<YOUR_DOMAIN>/api/health
```

健康响应应为 JSON，形状为：

```json
{"ok":true}
```

再检查首页与 API：

```bash
curl -I https://<YOUR_DOMAIN>/
curl -fsS https://<YOUR_DOMAIN>/api/cases | head
```

不要把命令示例或脚本中的占位符当成实际公网验证结果；把真实执行时间和输出记录到当轮交付报告。

## 8. 用手机蜂窝网络验收

关闭手机 Wi-Fi，仅使用 4G/蜂窝网络：

1. 打开 `https://<YOUR_DOMAIN>/`，确认 HTTPS 证书无浏览器告警、静态页面正常；
2. 核对首页或“服务器地址”显示同源，健康接口和题目列表可加载；
3. 用一题执行采集→校对→定位，确认返回诊断而不是演示模式；
4. 检查 429 文案仅在超限时出现，正常页面不出现内部状态或客户端 IP。

未实际用蜂窝网络完成前，只能记录“4G 未验收”，不能写“4G 已通过”。

## 9. 备份、恢复、回滚与证书

### SQLite 备份

先停止 API 写入，再备份绑定目录：

```bash
mkdir -p ../stepwhere-backups
docker compose stop api
tar -czf ../stepwhere-backups/stepwhere-data-<DATE>.tar.gz data
docker compose start api
```

备份文件应放在仓库和公开 Web 目录之外。

### 恢复

```bash
docker compose stop api
mv data data.before-restore
tar -xzf ../stepwhere-backups/stepwhere-data-<DATE>.tar.gz
docker compose start api
docker compose ps
```

### 应用回滚

记录当前提交后切换到上一已验证提交，再重新构建：

```bash
git rev-parse HEAD
git switch --detach <PREVIOUS_COMMIT>
docker compose up -d --build
```

数据目录和 Caddy 数据卷不要随应用回滚删除。仅需临时关闭两个限制时，可在 `.env` 中把两个限额设为 `0` 后执行 `docker compose up -d`。

### 停止与证书续期检查

```bash
docker compose stop
docker compose down
```

`docker compose down` 不使用 `-v`，以保留 `caddy_data`、`caddy_config` 证书与配置卷，同时保留宿主机 `./data`。不要删除 `caddy_data`，否则证书和账户状态需要重新初始化。

Caddy 负责自动续期，部署后应定期检查：

```bash
docker compose logs --tail=200 caddy
echo | openssl s_client -servername <YOUR_DOMAIN> -connect <YOUR_DOMAIN>:443 2>/dev/null | openssl x509 -noout -dates
```

只有实际看到未过期证书和续期日志后才能记录续期正常；本手册不预设“已自动续期成功”。

## 风险与限制

- `server/guard.py` 只在直连对端为私有/环回地址时信任 `X-Forwarded-For` 的最后一段。Compose 中 `api` 不向宿主机发布 8000，因此公网路径由 Caddy 写入可信来源；若绕过 Compose，直接用 `--host 0.0.0.0` 暴露到局域网，私网客户端可能伪造该头绕过按来源 IP 的分桶。不要把这种直连模式当作公网防滥用边界。
- 限流桶与每日诊断计数均保存在单个 Uvicorn 进程内存中。当前 Compose 明确使用单 worker；多 worker、进程重启或水平扩容后不会共享计数，重启会清空内存状态。
- 需要多实例共享限额时，应另行引入可信网关或共享存储方案；本轮不增加 Redis、监控平台或新的运行依赖。
