# sing-box-yg · Simon-xuan 维护分支

基于 [甬哥 sing-box-yg](https://github.com/yonggekkk/sing-box-yg)，沿用中文数字菜单和 GPL-3.0 许可。[查看分支提交记录](https://github.com/Simon-xuan/sing-box-yg/commits/main/)

## 一键部署 · 新服务器

**已有 Simon-xuan 分支的服务器**，请运行 `cd /root && sb`，选择 **7** 更新管理脚本。更新后主菜单顶部会显示 **Simon-xuan分支特殊开发**。无需重装或更新内核。

**新装前请注意**，脚本启动时可能安装系统依赖。遇到“是否开放端口，关闭防火墙？”时，建议输入 **2** 保留已有防火墙，按需自行放行端口。直接回车会执行关闭防火墙、清理规则等操作，还可能停止 Apache。

在新 VPS 的 root 终端复制以下命令。需要 Bash 和 curl。下载和语法检查通过后会打开交互菜单，确认顶部标识后选择 **1** 安装。

```bash
(cd /root && f=$(mktemp) && trap 'rm -f -- "$f"' EXIT && curl -fsSL --retry 2 -o "$f" https://raw.githubusercontent.com/Simon-xuan/sing-box-yg/main/sb.sh && bash -n "$f" && bash "$f")
```

命令使用本仓库 `main` 的最新脚本，以 root 权限运行。[查看脚本](sb.sh) · [查看更新记录](https://github.com/Simon-xuan/sing-box-yg/commits/main/sb.sh)

## 最新变更 · 2026-12-19

- **新增节点开关。** 首次安装仍按上游流程生成节点。之后运行 `sb`，选 **3 → 10**，可以逐个关闭或恢复协议。首页显示保存的开关状态，分享链接、聚合订阅、Mihomo 和 sing-box 客户端配置按启用状态生成。
- **保留自定义设置。** [上一版](https://github.com/Simon-xuan/sing-box-yg/commit/a851b8d9099725a6e99613806c19c0c33e6ad70b) 已支持将 REALITY 的 SNI 与本机 HTTPS 握手目标分开设置。本版在修改域名、更新内核和切换模板时同时保留节点开关。
- **区分三种更新。** GitHub Actions 每天检查并尝试合并上游。服务器上的管理脚本用菜单 7 更新，sing-box 内核用菜单 8 更新。仓库同步不会自动部署到 VPS。

### 只保留 VLESS 怎么操作

1. 运行 `sb`，选 **3 变更配置 → 10 节点开关**。查看每个节点的状态和端口。
2. 如果五项都已启用，依次输入 `2`、`3`、`4`、`5`，每次按回车。输入同一编号会切回原状态。确认预览中只有 `1 VLESS REALITY` 显示启用。
3. 输入 `S` 保存，再输入 `y` 确认。按 `0` 可以取消。确认后会校验配置并重启 sing-box，**现有代理连接会短暂中断**。请保留独立的管理连接。
4. 若要恢复某个节点，回到同一菜单切换并保存。客户端需要刷新订阅。已导入的链接、远端 GitLab 和 Telegram 不会自动更新，按需从菜单 9 手动刷新或推送。

| 编号 | 管理的入站 | 说明 |
| --- | --- | --- |
| 1 | VLESS REALITY + Vision | 关闭后仍保留域名和握手目标 |
| 2 | VMess WS | 同时影响基于它的 Argo 节点 |
| 3 | Hysteria2 | UDP |
| 4 | TUIC v5 | UDP |
| 5 | AnyTLS | 1.10 模板没有此项 |

每次至少保留一个当前内核支持的入站。关闭会从运行配置移除对应入站，保留端口、证书路径及认证设置。该操作不改防火墙、端口转发或独立的 Argo 服务，也不保证其他程序没有占用同一端口。旧版临时 Argo 自启任务可能按数组位置查找 VMess，检测到冲突时会中止保存，请先在菜单 3 → 3 核对临时隧道。

### 配置与更新速查

| 在 `sb` 中选择 | 行为 |
| --- | --- |
| 3 → 1 → 1 | 修改 REALITY 域名。回车保留现有域名，接着选择沿用原方式、指定本机 HTTPS 端口或恢复域名联动。 |
| 3 → 10 | 预览、保存或取消节点开关，可一次修改多项。 |
| 7 | 从本仓库 main 下载新版管理脚本，检查分支标志和 Bash 语法，成功后替换原程序。 |
| 8 | 从 SagerNet 获取指定内核。相同模板系列保留当前运行配置。跨 1.10 和其他版本系列时切换对应模板并带入 SNI、握手地址和端口。 |

**首次使用**　已有上游安装不会自动切换下载源。迁移前单独备份现有脚本、内核和配置，核对本机模板兼容性，再将经审查的本分支 `sb.sh` 作为管理脚本使用。已有安装不要重跑一键安装或卸载。脚本版本显示仍跟随上游 `version`，本分支改动以 Git 提交为准。

**本机 HTTPS**　仅在已有独立的本地 TLS 服务、正确的域名证书及对应监听后才选该模式。目标固定在回环地址，端口必须与入站不同。沿用模式下，原来随域名联动的目标仍联动，独立目标保持原样。恢复联动前确认域名不会解析回同一个公网入口。本分支不创建站点、证书或 DNS 记录。

**配置文件**　首次保存节点开关后，`/etc/s-box/sb-full.json` 保存全部节点，`yg-nodes` 记录五项开关，服务继续读取 `sb.json`。旧菜单按原行号编辑完整配置，再生成运行配置。请勿只编辑运行文件，也不要用上游旧脚本覆盖。备份和恢复时一并处理这三个文件、`sb10.json`、`sb11.json`、证书及匹配的脚本和内核。完整配置含敏感信息，请勿上传。跨模板更新前检查模板内的其他自定义字段。

**变更保护**　菜单 3 的上述入口及菜单 8 需要 Python 3、jq 和兼容的上游模板。暂存后用目标内核检查运行配置，通过后替换并重启。重启命令失败时尝试恢复本次文件并重启原服务。成功后清理临时副本。不能替代长期备份、服务健康检查或真实握手验证。下载与版本检查不等同于发行签名验证。其他上游菜单仍保留各自原有行为。

## 与上游同步

[同步工作流](https://github.com/Simon-xuan/sing-box-yg/actions/workflows/sync-upstream.yml) 每天 UTC 02:23（北京时间 10:23）检查一次，也可以在 Actions 页面手动运行。仅 main 上的定时和手动运行允许写入。先在只读作业尝试合并、检查脚本并跑隔离测试，写入作业重新核对上游提交和合并结果，正常快进推送，不强推。

冲突、上游更改 `.github` 或 `tests`、校验失败或远端出现并发变更时，查看 Actions 失败记录并人工处理。同步不会登录服务器、更新已安装脚本或调用菜单 8。通用测试不能替代对上游 root 脚本的安全审查。

本地测试见 [AGENTS.md](AGENTS.md)。

---

## 以下保留上游使用说明

### 一、Sing-box-yg精装桶一键五协议共存脚本（VPS专用）

### 注：本项目分享订阅节点都为本地化生成，不使用节点转换、订阅器等第三方外链引用，无需担心节点订阅被外链作者查看

----------------------------------------------------------------
#### 推荐推广：极简 + 轻量 + 快速的多协议的ArgoSBX脚本，请移步到[ArgoSBX脚本项目](https://github.com/yonggekkk/argosbx)

--------------------------------------------------------------

### 一、Sing-box-yg精装桶小白专享一键五协议共存脚本（VPS专用）

* 支持人气最高的五大协议：Vless-reality-vision、Vmess-ws(tls)/Argo、Hysteria-2、Tuic-v5、Anytls

* 支持纯IPV6、纯IPV4、双栈VPS，支持amd与arm架构，支持alpine系统，推荐使用最新的Ubuntu系统

* 小白简单模式：无需域名证书，回车三次就安装完成，复制、扫描你要的节点配置

#### 相关说明及注意点请查看[甬哥博客说明与Sing-box视频教程](https://ygkkk.blogspot.com/2023/10/sing-box-yg.html)

#### 视频教程：
[SSH连不上？使用VPS内置SSH，配合一键功能化脚本命令，小白也能快速搭节点！（Racknerd等所有VPS通用）](https://youtu.be/vhqPG9h8PB4)

[Racknerd VPS：小白自建最强翻墙代理协议组合方案；高速、稳定、无视IP被封；解决Google gemini无法使用问题](https://youtu.be/aGEmCu503V8)

[🥇搭建代理9大问题排行榜：第4名全网99%的人被误导！第1名每个人都被折腾到爆！](https://youtu.be/pJwJBqBkcfw)

[🥇2025年度代理协议"拉到夯"综合排名](https://youtu.be/IoFtykGXDao)

[Sing-box精装桶小白一键脚本（一）：配置文件通吃SFA/SFI/SFW三平台客户端，Argo隧道、双证书切换、域名分流](https://youtu.be/QwTapeVPeB0)

[Sing-box精装桶小白一键脚本（二）：纯IPV6 VPS搭建，CDN优选IP设置汇总，全平台多种客户端一个脚本全套带走](https://youtu.be/kmTgj1DundU)

[Sing-box精装桶小白一键脚本（三）：自建gitlab私有订阅链接一键同步推送全平台，WARP分流ChatGPT，SFW电脑客户端支持订阅链接](https://youtu.be/by7C2HU6-fU)

[Sing-box精装桶小白一键脚本（四）：vmess协议CDN优选IP多形态设置(详见说明图)](https://youtu.be/Qfm8DbLeb6w)

[Sing-box精装桶小白一键脚本（五）：集成oblivion warp免费vpn功能，本地WARP+赛风VPN切换分流(30个国家IP)](https://youtu.be/5Y6NPsYPws0)

[Sing-box精装桶五合一脚本重磅更新（六）：新增AnyTLS协议；本地IP订阅自动同步更新，通吃Clash/Mihomo、Sing-box与聚合节点](https://youtu.be/LF0-n6-Z6kI)

### VPS专用一键脚本如下：快捷方式：```sb```

```
bash <(wget -qO- https://raw.githubusercontent.com/Simon-xuan/sing-box-yg/main/sb.sh)
```
或者
```
bash <(curl -Ls https://raw.githubusercontent.com/Simon-xuan/sing-box-yg/main/sb.sh)
```

一键快捷命令现实本地IP订阅：```printf '3\n8\n1\n订阅密码' | sb```

一键快捷命令现实Argo临时隧道：```printf '3\n3\n1\n1' | sb```

一键快捷命令现实Argo固定隧道：```printf '3\n3\n2\n1\n固定密钥\n固定域名' | sb```

一键快捷命令现实域名分流：```printf '5\n2\n1\n后缀域名1 后缀域名2' | sb```


### Sing-box-yg脚本界面预览图（注：相关参数随意填写，仅供围观）

![1d5425c093618313888fe41a55f493f](https://github.com/user-attachments/assets/2b4b04a6-2de4-499a-afa1-ed78bccc50a8)

### 交流平台：[甬哥博客地址](https://ygkkk.blogspot.com)、[甬哥YouTube频道](https://www.youtube.com/@ygkkk)、[甬哥TG电报群组](https://t.me/+jZHc6-A-1QQ5ZGVl)、[甬哥TG电报频道](https://t.me/+DkC9ZZUgEFQzMTZl)

-----------------------------------------------------

### 二、Serv00/Hostuno一键三协议共存脚本（Serv00/Hostuno专用）：

```
bash <(curl -Ls https://raw.githubusercontent.com/yonggekkk/sing-box-yg/main/serv00.sh)
```

-----------------------------------------------------
### 感谢支持！微信打赏甬哥侃侃侃ygkkk
![41440820a366deeb8109db5610313a1](https://github.com/user-attachments/assets/5cd2d891-ae54-4397-8211-ac4c6d1099c9)

---------------------------------------
#### 声明：所有代码来源于Github社区与ChatGPT的整合
