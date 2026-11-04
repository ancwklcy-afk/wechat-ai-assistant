# 客户端版本适配

微信与企业微信是独立适配器：`wechat_panel/bridge.py` / `wechat_panel/wecom_bridge.py`。
数据、进程身份与端口隔离；修改选择器时不要放宽目标名称、账号、群聊类型或发送回执核验。

升级客户端前提交当前源码，记录现有版本，关闭 AI 自动回复。运行
`python scripts/probe-desktop.py --channel wechat`（企业微信用 `wecom`）生成本地结构报告。
报告默认放在被 Git 忽略的 `.compat-local/`，不采集控件文字、账号、消息或截图。

升级后重复探测并比较版本、UIA 类名与结构，再修改对应适配器并跑测试。
个人微信控件树缺失时，可在明确授权后运行 `python scripts/wake_uia.py --cache .compat-local/wechat-gate.json`。
该 MIT 第三方辅助脚本修改当前微信进程的一个无障碍标志；重启微信会恢复，后台不会自动执行。校验依赖 `uiautomation`（包含在 `requirements-wecom.txt` 的可选依赖中）。
先在演示环境验收，再使用专门测试会话验证入站、方向、重复消息、人工接管及单次发送回执。
客户端升级不能保证零改动兼容；UIA 树缺失时不要仅把窗口类名匹配放宽。

上游更新：`./scripts/sync-upstream.ps1` 只取回并列出变更；加 `-Merge` 才合并。
`upstream-snapshot` 分支保存本次同步的上游原始源码与历史，`main` 保存本地扩展。
第三方桌面驱动升级应单独提交流程、固定版本并验证，不自动从远端下载执行补丁。
