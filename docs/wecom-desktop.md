# 企业微信电脑客户端

本扩展使用 Windows 企业微信桌面客户端，不是 Webhook 或企业自建应用 API。
启动命令：`python -m wechat_panel --channel wecom --no-browser`。
默认地址 `http://127.0.0.1:8767`，数据 `.panel-wecom-data/`；个人微信仍使用 8765 和 `.panel-data/`。

## 安装与首次连接

使用项目独立环境：

```powershell
./pywechat-main/.venv/Scripts/python.exe -m pip install -r requirements-wecom.txt
./pywechat-main/.venv/Scripts/python.exe scripts/wecom-desktop.py
```

先登录企业微信。如果显示控件未开放，阅读说明后显式运行：

```powershell
./pywechat-main/.venv/Scripts/python.exe scripts/wecom-desktop.py --activate-uia
./start-wecom.ps1
```

`--activate-uia` 使用 MIT 开源 `nfsqking/wecom-automation` 0.1.1 修改当前客户端进程内存中的 UIA 消息处理代码。它与个人微信一字节标志修复不同；不修改磁盘程序，重启客户端失效。后台监听不会自动执行这种激活。遇到未验证版本应先诊断，不应跳过检查。

模型设置里选择 Ollama，或运行 `scripts/setup-ollama.py --data-dir .panel-wecom-data` 创建本地连接和测试助手。

## 当前实验适配范围

- 每个工作台一次只绑定一个当前打开的会话；监听期间不搜索、切换聊天或滚动。
- 切换聊天时暂停监听，切回已绑定会话恢复。请保持客户端展开、桌面可交互。
- 联系人使用本地会话标识；第一次添加会提示应填写的 `wecom:...` 标识，它不是对方微信号。精确搜索要求结果唯一。
- 群聊支持所有成员范围和本人群显示名；指定成员范围、媒体发送尚未适配，会明确拒绝。
- 仅使用有原生发送人证据的文字来信触发 AI；方向未知的消息不触发。初次可见消息作为历史同步。
- 文字发送核验当前目标、空草稿、输入回读和新增本人回显，只按一次发送键。未确认回显显示“待核对”，不自动重发。
- 目前绑定的是**客户端进程会话**，不是持久企业账号 ID。使用期间不要切换账号或企业；切换、退出登录或重启客户端前先停止工作台，重新启动并重新添加会话。多企业、多账号自动切换尚未适配。

本次验证了本机企业微信窗口、UIA 激活和当前会话读取；没有向真实联系人发送测试消息。完整实收实发须在你指定的测试会话完成，不能把演示/模拟通过当作实机收发已验证。
