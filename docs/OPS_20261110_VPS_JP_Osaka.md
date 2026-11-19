# OPS：JP-Osaka VPS（66.245.221.184）

> 建立 2026-11-10 ｜ 定位：**唯一运行态** ｜ 交易系统 + 3x-ui 面板已上线；本地 WSL 已注销
> 本文是这台机器的**唯一项目内记录**。私钥与密码**不入库、不贴聊天、不写日志**。

---

## 1. 连接方式

| 项 | 值 |
|---|---|
| 公网 IP | `66.245.221.184` |
| SSH 端口 | **49222**（22 已关闭） |
| 用户 | `ubuntu`（免密 sudo）/ `root`（仅密钥） |
| 私钥（唯一） | `D:\Box\JP-Osaka-4C8G-180G-66.245.221.184_rsa4096.pem`（**RSA-4096 传统 PEM**，`BEGIN RSA PRIVATE KEY`） |
| 公钥 | 同名 `.pub`（已装进 root 与 ubuntu 的 authorized_keys） |
| 用户密钥指纹 | `SHA256:sIrPfnzA18luL8latdrNc0pZ/mcYX5cPiIAP6UGMTlU`（RSA-4096） |
| 主机指纹（服务器 ed25519 host key） | `SHA256:+LR7UjQ3mHRalQVgS67h0OIGkqZnhYwefi4WL3bCoaE` |
| 认证 | **仅公钥**；密码/键盘交互登录全局禁用；root 仅密钥 |

```bash
ssh -i "D:/Box/JP-Osaka-4C8G-180G-66.245.221.184_rsa4096.pem" -p 49222 ubuntu@66.245.221.184
```

**关于 `.pem`（实测结论，避免再问）**：
- 面板密钥已收敛为**唯一一把 RSA-4096 PEM**；ed25519 私钥与服务器授权已于 2026-11-10 删除，root/ubuntu 双用户用 PEM 复验通过。
- ed25519 **没有**传统 PEM 编码（`ssh-keygen -p -m PEM` 是空操作）；以后要重建 `.pem` 必须用 `ssh-keygen -t rsa -b 4096 -m PEM`。
- 私钥**只在 `D:\Box`**，仓库 `.gitignore` 已含 `*.pem`、`*.key`、`**/agent.env`。**任何情况下不要把私钥内容写进仓库或日志。**

---

## 2. 安全基线（2026-11-10 已完成并验证）

| 项 | 实测 |
|---|---|
| sshd 生效值 | `Port 49222`；`PermitRootLogin prohibit-password`；`PasswordAuthentication no`；`KbdInteractiveAuthentication no`；`AllowUsers root ubuntu`；`MaxAuthTries 3`；`LoginGraceTime 20`；`X11Forwarding no` |
| 配置文件 | `/etc/ssh/sshd_config.d/00-hardening.conf`（`50-cloud-init.conf` 已改为 `PasswordAuthentication no`） |
| UFW | `active`；`default deny incoming / allow outgoing / deny routed`；仅 `49222/tcp`（v4+v6） |
| 外部扫描 | 59 个端口里**只有 49222 OPEN**；22/80/443/3389/3306/6379 等 58 个全部 CLOSED |
| 重启验证 | 整机 reboot 后约 16 s 仅 49222 可回连；sshd/UFW/账户全部保持 |
| 账户 | `root`（密钥）、`ubuntu`（uid 1001，`sudo` 组，`NOPASSWD`）；`linuxuser` 密码锁定、无密钥、不在 AllowUsers |
| 预改备份 | `/root/security-backup-20261110/`（`sshd_config`、`sshd_config.d/`、`ufw/`、`SHA256SUMS`、`rollback.sh`） |

**加固阶段（2026-11-10 早些时候）**：当时未部署业务、未开 80/443；随后已部署，当前状态见 §2.1。
**已做但超出字面要求、需知悉**：新建 `ubuntu` 用户、执行过一次整机 reboot（验证持久化，机器当时为空）。

### 2.1 当前部署状态（2026-11-10 22:xx CST）

| 项 | 状态 |
|---|---|
| 交易系统 | `trading-agent.service` **enabled（当前按 2026-11-18 用户指令停机 `inactive`，待 LLM 额度恢复后重启）**；`/home/ubuntu/trading`；`agent.env` 已去代理（`DATA_ROUTE_ORDER=direct`），`WORKER_MAX_PROCS=4`、`CPUQuota=400%`、`NOTIFY_VIA_BRIDGE=0` |
| 代码与 GitHub 远端 | 私有仓库 `Zoupidan/crucible-quant-agent`（仅保留清理后的 `main` 分支，已剥离旧历史与本地归档）；VPS 与 Windows 间同步仍走按目录 `scp` + SHA1 对账 |
| 运行态数据 | `evolution/trials_ledger.jsonl` 57,797 行；`state/state.json` cycle 14561；knowledge 2,347；strategies 673 |
| 数据缓存 | `data/` 199M 并在 `DATA_TOPUP_MAX_PAGES=30` 下逐轮补齐（5m 已 90k，1h 30k）；短样本告警是显式披露，不是故障 |
| 看门狗 | `health-watchdog.timer` active + armed；旧 `state/watchdog.pause` 已移走 |
| 面板 | 3x-ui v3.11.0，面板 `https://laogou.dpdns.org/lg8f2a/`（443/TCP），订阅 `https://laogou.dpdns.org:2096/...`（2096/TCP），Let's Encrypt 到 2027-02-08；**1 个客户端（laogou）** + 两个入站（48263/TCP REALITY、53147/UDP Hysteria2）；合并版 Clash 订阅 2097/TCP（分组+GEOIP 直连+fake-ip-filter，token 鉴权）；凭据不入库 |
| 本地 WSL | **已注销**（`wsl -l -v` 无发行版）；`HK-WSL-Anchor`/`HK-WSL-Boot` 已删除；释放 **30.4G**；运行态归档 `trading/_archive_wsl_20261110/`（6,186 文件，`MANIFEST.sha1`） |
| 出站 | **用户态代理直连**（`ip_forward=0`、无 NAT）；交易系统 `DATA_ROUTE_ORDER=direct`；交易与机场共享 `66.245.221.184` |

---

## 3. 流量转发与网络拓扑（部署 VPN/机场前必读）

### 3.1 当前内核网络状态（刻意保守）

| 项 | 当前值 | 含义 |
|---|---|---|
| `net.ipv4.ip_forward` | **0** | 不做内核转发 |
| `net.ipv6.conf.all.forwarding` | **0** | 同上（且本机无全局 IPv6） |
| UFW `DEFAULT_FORWARD_POLICY` | **DROP**（"routed" = deny） | 转发流量一律拒绝 |
| NAT | 无 | 没有 MASQUERADE/DNAT |

**这套默认值对「用户态代理」是正确且更安全的**——下面按三种模式分别说明**什么时候必须改、改什么**。

### 3.2 三种模式（先选模式，再谈开端口）

#### 模式 A：用户态代理（推荐；Xray / sing-box / 3x-ui 属此类）

数据路径：`客户端 → 443/TCP（或 WS/gRPC） → 代理进程 → 直接 outbound 连接目标`。

- **不需要** `ip_forward`、**不需要** NAT、**不需要**改 `deny routed`。
- 代理进程自己发起出站 socket，内核不参与转发。
- 只需放行**入站端口**：

```bash
sudo ufw allow 443/tcp comment 'airport-inbound'
# 仅当选 Hysteria2 / TUIC / QUIC 这类 UDP 协议时：
sudo ufw allow 443/udp comment 'hysteria2-quic'
```

- 优点：攻击面最小、没有内核路由/转发规则可泄漏、回滚只需删 UFW 规则。
- 代价：加密吃 CPU（4 vCPU 共享）；每条连接占 conntrack 与 fd。

#### 模式 B：内核转发（WireGuard / OpenVPN / TUN / 透明网关）

只有当你需要**三层 VPN**（设备拿到内网 IP、全流量走内核路由）时才用。必须同时改四处：

```bash
# 1) 打开转发并持久化
printf 'net.ipv4.ip_forward=1\n' | sudo tee /etc/sysctl.d/99-airport.conf
sudo sysctl --system

# 2) UFW 转发策略改为 ACCEPT（否则 deny routed 会把转发全丢）
sudo sed -i 's/^DEFAULT_FORWARD_POLICY=.*/DEFAULT_FORWARD_POLICY="ACCEPT"/' /etc/default/ufw

# 3) 在 /etc/ufw/before.rules 顶部加 NAT（示例网段 10.8.0.0/24，接口 enp1s0）
#    *nat
#    :POSTROUTING ACCEPT [0:0]
#    -A POSTROUTING -s 10.8.0.0/24 -o enp1s0 -j MASQUERADE
#    COMMIT

# 4) 放行转发方向 + 入站端口
sudo ufw route allow in on wg0 out on enp1s0
sudo ufw allow 51820/udp comment 'wireguard'
sudo ufw reload
```

- 风险：这台机器从此**是路由器**。转发规则写错就是开放中继（open relay），还可能把交易系统的出站流量一起卷进 NAT。
- 若必须做，**先加源地址/网段限制**，并单独 `ufw route` 审计。

#### 模式 C：端口中转 / DNAT（把端口转给另一台机器）

- 需要 `ip_forward=1` + nftables `prerouting DNAT` + `postrouting MASQUERADE` + `ufw route allow`。
- **最大风险是开放中继**：必须用源 IP 白名单钉死，不能 `any`。
- 这台机器目前**没有任何转发规则**；不要为了「先跑通」临时 `MASQUERADE any`。

### 3.3 默认裁定

**默认走模式 A。** 在你明确选型之前，**不改** `ip_forward`、**不改** `DEFAULT_FORWARD_POLICY`、**不加** NAT。
理由：模式 A 已经覆盖「个人机场」的绝大多数用法（VLESS/Trojan/SS/Hysteria2），而 B/C 会把攻击面从「一个代理进程」扩大到「整台路由器」，且与交易系统共享内核转发路径。

### 3.4 对交易系统的影响（这是「流量转发」真正的坑）

| # | 影响 | 说明 / 处置 |
|---|---|---|
| 1 | **共享公网 IP** | 机场出站与交易系统出站在 Binance/LLM 看来是**同一个 IP**。若机场被用于大量下载/扫描/流媒体，IP 信誉会牵连交易侧。处置：Vultr 加第二个 IP + `ip rule`/`fwmark` 把交易流量钉在主 IP；规模再大就分机。 |
| 2 | **月流量额度** | 控制台显示 `Bandwidth 0 GB`（含义待确认：已用 0 或未计量）。机场流量若打满额度，Vultr 可能限速 ⇒ 取数/LLM 延迟飙升。部署前在 Vultr 面板确认额度与超限策略。 |
| 3 | **CPU 争抢** | 加密是 CPU 密集；4 vCPU 要分给主循环、回测、面板。处置：面板 `CPUQuota=200%`、`Nice=10`；交易 `Nice=5`。 |
| 4 | **conntrack / fd** | 代理连接数远高于交易系统。检查 `nf_conntrack_max`、`nf_conntrack_count`；面板 systemd 加 `LimitNOFILE=65535`（当前 shell 的 1024 不是服务上限）。 |
| 5 | **日志增长** | 面板访问日志按天涨，必须 logrotate，否则 `/` 会被吃满（169 G 也不是无限）。 |
| 6 | **出口国家** | 本机在日本。若机场链路再套上游，交易系统的出站国家会跟着变 ⇒ Binance 地域与延迟都会变。**不要把交易系统的代理解析到机场链路上**，除非明确要换出口。 |
| 7 | **端口冲突** | 443 是 3x-ui 面板；代理入站走 48263/TCP、53147/UDP；交易 web 面板继续走 127.0.0.1 + SSH 隧道。 |

### 3.5 端口规划

| 端口 | 协议 | 用途 | 状态 |
|---|---|---|---|
| 49222 | TCP | SSH | **已开** |
| 443 | TCP | 3x-ui 面板 UI | **已开** |
| 2096 | TCP | 3x-ui 订阅服务器（HTTPS，LE 证书） | **已开** |
| 2097 | TCP | 合并版订阅服务（Clash 分组/GEOIP 直连/fake-ip-filter；token 鉴权；TLS，错误 token=404） | **已开** |
| 48263 | TCP | VLESS REALITY 入站（Osaka-Reality） | **已开** |
| 53147 | UDP | Hysteria2 入站（Osaka-Hy2） | **已开** |
| 80 | TCP | ACME HTTP-01 | **仅续期时临时开**（acme.sh pre/post hook 自动） |
| 8741 | TCP | 交易 web UI（代码绑 `0.0.0.0`） | **保持关闭**，用 `ssh -L 8741:127.0.0.1:8741` |
| 8751 | TCP | notify-bridge | 仅 127.0.0.1（unit 已指定） |
| 4096 | TCP | ocserver | 仅 127.0.0.1 |
| 22 | TCP | — | 已关 |

> 注：`webui.py:241` 目前硬编码 `0.0.0.0:8741`。**UFW 关闭时它不可达**；若将来要公网访问，正确做法是反代到 443 + 认证 + 随机路径，或改绑定到 127.0.0.1（需改代码，先立独立项）。

---

## 4. 部署时才会执行的网络变更（清单，现在不做）

- [ ] 确认机场选型（模式 A/B/C）
- [ ] 模式 A：只 `ufw allow 443/tcp`（+ 必要时 `443/udp`）
- [ ] 模式 B/C：先写源网段白名单，再改 `ip_forward` / `DEFAULT_FORWARD_POLICY` / NAT，并单独回归
- [ ] 面板管理面绑 127.0.0.1 或随机路径 + 强口令 + IP 白名单
- [ ] 面板 systemd 限额（CPU/内存/`LimitNOFILE`）与 logrotate
- [ ] 交易系统侧：确认 `agent.env` 无 `HTTP(S)_PROXY`、无 `DATA_ROUTE_ORDER=clash`
- [ ] Vultr 月流量额度与超限策略确认
- [ ] 部署前后各跑一次外部端口扫描，存档

---

## 5. 回滚

```bash
# SSH/UFW 一键回滚（恢复密码登录 + 22 端口）
sudo bash /root/security-backup-20261110/rollback.sh
```

- 预改文件：`/etc/ssh/sshd_config`、`/etc/ssh/sshd_config.d/`、`/etc/ufw/`、`/etc/default/ufw`
- 备份：`/root/security-backup-20261110/`（含 `SHA256SUMS`）
- 密钥：`D:\Box\JP-Osaka-4C8G-180G-66.245.221.184_rsa4096.pem`（唯一）

---

## 6. 已收敛与状态说明

| # | 项 | 状态 |
|---|---|---|
| 1 | `webui.py` 绑 `0.0.0.0:8741`（当前靠 UFW 兜住） | 事实；公网启用须改绑定或反代 |
| 2 | VPS 独立 git 基线 `/home/ubuntu/trading`（运行态/凭据 `.gitignore` 排除）；本地 `trading/` 为开发镜像 | 已完成 |
| 3 | 443/TCP 为 3x-ui 面板；48263/TCP（REALITY）与 53147/UDP（Hysteria2）为代理入站；2096/2097 为订阅端口 | 已完成 |
| 4 | 交易主服务 `trading-agent.service` 状态 | 已按 2026-11-18 用户指令停机 `inactive`（LLM 额度耗尽） |

## 附录 A：两端与 GitHub 仓库口径（2026-11-20 更新）

| 端 | git 形态 | 运行态目录处理 |
|---|---|---|
| VPS `/home/ubuntu/trading` | 独立基线 + 运行态自进化提交 | `.gitignore` **排除**：`evolution/ strategies/ state/ logs/ data/ backups/ research_archive/ _opt/ agent.env` 等 |
| Windows `D:\Box\HK-交易Agent交接` | 开发镜像，私有远端 `Zoupidan/crucible-quant-agent`（干净 `main` 分支） | 凭据（`agent.env*`、`*.pem`）、运行态目录与本地历史归档全部 `.gitignore` 排除，零密钥入库 |

- 跨端代码分发：**禁止** `sync_pull_prod.py` 或把含运行态/旧历史的分支直接并入 VPS；沿用「Windows `scp` 按目录投递 + `sha1sum` 校验」。
