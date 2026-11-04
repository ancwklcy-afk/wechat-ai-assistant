# Windows 本地 EXE（预发布）

双击 Relay-Desktop.exe，浏览器打开个人微信工作台。电脑无需安装 Python。
Ollama、模型权重及微信/企业微信客户端需自行安装并登录；不包含云服务凭证。
关闭浏览器不停止服务，关闭 EXE 控制台窗口会停止服务。

命令行选项：

```
Relay-Desktop.exe --channel wecom
Relay-Desktop.exe --demo --port 8770
Relay-Desktop.exe --port 8768
Relay-Desktop.exe --repair-wechat
```

默认端口为个人微信 8765、企业微信 8767。重复打开同一模式复用现有服务，不启动第二个自动化进程。
EXE 新数据存储在当前用户 `%LOCALAPPDATA%\Relay\wechat` 或 `wecom`，演示数据有独立后缀；不会写入单文件程序的临时解压目录。
旧源码版仍使用项目中的 `.panel-data`。不要把两个实例指向同一个数据库。迁移请先关闭旧服务，备份数据，使用 `--data-dir` 指定原目录；DPAPI 密钥仅在原 Windows 用户下可解密。

`--repair-wechat` 仅在明确授权执行时使用：它运行随程序附带的 MIT 辅助脚本，修改当前微信进程的一个无障碍标志，不修改磁盘客户端。不能确保所有客户端版本适用。企业微信更深入的控件激活仍按 wecom-desktop.md 的源码流程执行，EXE 不会自动注入。

## 连接核验

保留原有账号、完整名称、群聊类型、多个主窗口拒选、草稿检查、发送前目标复核和发送回执逻辑。
窄会话栏现在明确提示拖宽搜索栏，避免只提示反复重连。不能通过放宽标题匹配来绕过身份检查。
只在新的、方向已核实的对方来信上触发 AI；历史消息不补发，未识别成员不猜测归属。

本包覆盖工作台、Ollama、个人微信和实验企业微信文字适配。Hermes、SparkFlow 外部引擎、Playwright 浏览器下载及外部终端技能仍需要单独部署；单文件 EXE 不等于捆绑所有第三方运行环境。
EXE 未做代码签名，发布时提供 SHA-256；不自动更改防病毒或系统安全设置。

构建：安装 requirements-build.txt 后运行 scripts/build-exe.ps1。
