# 本地 Ollama 配置

本项目来源：[XiaoyeCodes/wechat-ai-reply](https://github.com/XiaoyeCodes/wechat-ai-reply)。保留原项目说明及第三方许可证。

此副本用于 Windows 本机安装，支持使用本地 Ollama 提供 AI 回复。

1. 安装并启动 Ollama，使用 `ollama list` 查看已安装模型。
2. 在工作台「设置 → 模型与 API」新建「自定义 / 本地模型」连接。
3. 填写以下配置并保存，再点击测试连接。

| 字段 | 配置 |
| --- | --- |
| 名称 | 本地 Ollama · Qwen3 8B |
| Base URL | `http://127.0.0.1:11434/v1` |
| 模型 ID | `qwen3-local:8b`（替换为本机实际模型名） |
| API Key | 留空 |
| 最大回复 Token | 1000 |
| 超时 | 120 秒 |

本机上述模型已通过工作台连接测试。该模型可能是本机自定义标签，其他电脑应使用各自 `ollama list` 中的名字。

创建或编辑 Agent，选择该模型连接，在测试台验证后再绑定联系人。

本仓库不包含微信记录、本机数据库、API Key、虚拟环境或模型权重。克隆后按 README 安装依赖，并自行配置连接。
