# 当前工作台配置（不含密钥）

2026-11-01 从原项目正在使用的数据库导出。`config.json` 保留原资源 ID、Agent 人设提示词、参数、权限策略及资源关联；API Key 为空。

| 类型 | 数量 |
| --- | ---: |
| Agent | 4：甜心女仆、Aria、Hermes 电脑助手、Vibe-Trading 金融研究助手 |
| 模型连接 | 3 |
| 服务连接 | 3：Agent Reach / Exa、DeepSeek Search / Fetch、Codex 账号生图 |
| MCP 连接 | 2 |
| 工具定义和参数 | 39 |
| Skill | 8，包含全部 37 个附件 |
| 旧版风格卡 | 4，保留历史配置；当前版本不再绑定风格卡 |

8 个 Skill 均可直接在 `skills/<原资源ID>/SKILL.md` 阅读，附件路径与包内内容保留。模型 Base URL、模型 ID、温度、思考设置、超时、工具参数和审批方式、MCP 认证方式、长期记忆开关、语音选择与生图设置均在配置内。全局 AI 开关、回复防抖、上下文条数及暂停状态也一并保存。当前没有知识库或自动任务，因此配置中未省略已有知识库/任务。

## 在新环境恢复

先按仓库 README 安装 Python 环境。然后在仓库根目录运行：

```powershell
# 已运行面板时先停止；首次安装可跳过停止命令。
.\stop-panel.ps1

# 校验资源及所有关联，然后恢复到本机 .panel-data。
.\pywechat-main\.venv\Scripts\python.exe scripts/config-bundle.py check
.\pywechat-main\.venv\Scripts\python.exe scripts/config-bundle.py restore --offline

.\start-panel.ps1
```

恢复是离线合并，不启动 AI、微信、浏览器或外部引擎。原资源 ID 保持不变，初始化自动生成的同名资源会合并，避免出现重复工具和服务；已有目标数据库先自动备份到同目录 `config-backup-*.sqlite3`，并保留本机已有的同资源密钥。新数据库的密钥均为空，运行面板后在设置页自行填写。恢复会应用快照中的 AI 开关和暂停状态，启动前请确认配置符合预期。

联系人、微信账号、聊天记录、长期记忆中的个人事实、审批及任务执行历史、录音和登录凭证均未导出。Hermes 原来的联系人授权和本机起始目录需要在新电脑重新选择。截图中的 Agent 卡片图片已经随 `wechat_panel/static/agent-art` 提交。音色标识的既有备份见 [`../minimax-voices.json`](../minimax-voices.json)，克隆音色还需在有权限的 MiniMax 账号下同步，不含原始录音。

## Agent 背后的执行工具

- 普通工具与 Skill 执行代码在 `wechat_panel/`，新闻/金融日报原生脚本在 `skills/`，都已经随仓库提交。
- Hermes 使用已有固定版本安装器：`.\scripts\install-hermes.ps1`（v0.22.2），详见 [`../../docs/hermes.md`](../../docs/hermes.md)。工具权限策略保留在 Agent 配置中；登录凭证和 Hermes 工作历史不复制。
- SparkFlow 同源金融引擎的实际源码已冻结到 [`../../vendor/sparkflow-vibe`](../../vendor/sparkflow-vibe)，包含当前 76 项原生工具、87 项技能、许可证及依赖锁文件，不依赖另一份本机 SparkFlow 项目。安装：

```powershell
.\pywechat-main\.venv\Scripts\python.exe scripts/install-bundled-vibe.py --check
.\pywechat-main\.venv\Scripts\python.exe scripts/install-bundled-vibe.py
```

安装器需要 `uv`，按锁文件安装独立 Python 3.11.9 环境，不覆盖已存在的其他引擎版本。原本机金融研究记忆不公开；新安装创建空的记忆目录。`manifest.json` 保留原生工具/技能目录、来源指纹和网络代理设置，换机器后可在本机 `.runtime/vibe-sparkflow.json` 调整代理。

- Agent Reach 和平台读取依赖仍按 [`../../docs/agent-reach-platforms.md`](../../docs/agent-reach-platforms.md) 安装本机工具；B 站登录、浏览器登录以及本机 Codex / ChatGPT 账号登录需在新环境自行完成，不是空 API Key 可以替代的凭证。

## 重新导出

```powershell
.\pywechat-main\.venv\Scripts\python.exe scripts/config-bundle.py export --bundle output/config-review
```

先在忽略目录审阅新导出，再替换仓库中的预设。导出会去除明文密钥及 DPAPI 加密密钥，并用本机已配置的密钥检查提示词、URL、技能附件是否夹带同一凭证。导出不会更改当前运行配置。
