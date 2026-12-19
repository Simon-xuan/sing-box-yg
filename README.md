# sing-box-yg · Simon-xuan 维护分支

基于 [甬哥上游](https://github.com/yonggekkk/sing-box-yg)，沿用数字菜单和 GPL-3.0 许可。2026-12-19 起，本分支为 REALITY 增加独立握手目标，并在更新时保留它。

| 在 `sb` 中选择 | 行为 |
| --- | --- |
| 3 → 1 → 1 | 修改 REALITY 域名。回车保留现有域名，接着选择沿用原方式、指定本机 HTTPS 端口或恢复域名联动。 |
| 7 | 从本仓库 main 下载新版管理脚本，检查分支标志和 Bash 语法，成功后替换原程序。 |
| 8 | 从 SagerNet 获取指定内核。相同模板系列保留当前运行配置。跨 1.10 和其他版本系列时切换对应模板并带入 SNI、握手地址和端口。 |

**首次使用**　已有上游安装不会自动切换下载源。迁移前单独备份现有脚本、内核和配置，核对本机模板兼容性，再将经审查的本分支 `sb.sh` 作为管理脚本使用。已有安装不要重跑一键安装或卸载。脚本版本显示仍跟随上游 `version`，本分支改动以 Git 提交为准。

**本机 HTTPS**　仅在已有独立的本地 TLS 服务、正确的域名证书及对应监听后才选该模式。目标固定在回环地址，端口必须与入站不同。沿用模式下，原来随域名联动的目标仍联动，独立目标保持原样。恢复联动前确认域名不会解析回同一个公网入口。本分支不创建站点、证书或 DNS 记录。

**变更保护**　菜单 3 的上述入口及菜单 8 依赖 Python 3 和上游模板排版。先暂存并核对三个文件，用候选内核执行配置检查，通过后替换并重启。重启命令失败时尝试恢复本次文件并重启原服务。成功后清理临时副本。不能替代长期备份、服务健康检查或真实握手验证。下载与版本检查不等同于发行签名验证。其他上游菜单仍保留各自原有行为。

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
