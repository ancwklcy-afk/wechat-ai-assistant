# Relay 本地迭代版本

基于 [XiaoyeCodes/wechat-ai-reply](https://github.com/XiaoyeCodes/wechat-ai-reply)。原 README 与第三方许可证保留；上游原始提交及历史保存在 `upstream-snapshot` 分支。这里说明此仓库新增能力。

## 两个桌面客户端

| 客户端 | 启动脚本 | 本机地址 | 数据目录 |
| --- | --- | --- | --- |
| 个人微信 | `start-panel.ps1` | `http://127.0.0.1:8765` | `.panel-data` |
| 企业微信（实验适配） | `start-wecom.ps1` | `http://127.0.0.1:8767` | `.panel-wecom-data` |

企业微信是电脑客户端适配，不是群 Webhook。详见 [企业微信接入及边界](docs/wecom-desktop.md)。当前只支持单个展开会话的文字监听和回复；版本适配和真实收发需要按测试步骤验证，不承诺所有企业微信版本兼容。

## Ollama

前端「设置 → 模型与 API」已有 Ollama 专用平台入口。默认 `http://127.0.0.1:11434/v1`，Key 留空，模型 ID 使用 `ollama list` 中的名字。
安装依赖后可执行：

```powershell
./pywechat-main/.venv/Scripts/python.exe scripts/setup-ollama.py
./pywechat-main/.venv/Scripts/python.exe scripts/setup-ollama.py --data-dir .panel-wecom-data
```

脚本自动发现已下载模型，幂等创建本地连接和测试助手，不开启 AI 总开关，不绑定联系人。

## 微信版本升级和上游同步

见 [版本适配流程](compatibility/README.md)。

1. `scripts/sync-upstream.ps1` 取回上游并列出提交；使用 `-Merge` 才执行合并。
2. `scripts/probe-desktop.py --channel wechat` 记录客户端版本和无消息文字的 UIA 结构；企业微信选择 `wecom`。
3. 修改对应桌面适配器，运行回归测试，再在指定测试会话验证新版本。

仓库不保存 API Key、模型权重、运行数据库、聊天记录、虚拟环境或个人客户端账号。换电脑后按原 README 重建环境。
