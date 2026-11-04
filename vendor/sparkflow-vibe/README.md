# SparkFlow 金融引擎源码快照

`source/` 是当前微信金融 Agent 实际使用的源码快照：1397 个文件，约 8.9 MB。来自 SparkFlow 的 `services/vibe-trading`，以本机已验证的 SHA-256 清单逐文件复制，未修改引擎代码。

原生工具与技能目录保存在 `manifest.json`，当前 76 项工具、87 项技能。每个源码文件的校验值和原运行环境的整体指纹一并保留。来源：<https://github.com/XiaoyeCodes/SparkFlow>；该快照以文件指纹标识，不声称对应未经核实的 Git 提交。

原项目许可证和依赖声明保存在 `source/LICENSE`、`source/NOTICE` 以及相应子目录中。Git 按原字节保存源码，避免 Windows 换行转换破坏校验。

安装与校验：

```powershell
.\pywechat-main\.venv\Scripts\python.exe scripts/install-bundled-vibe.py --check
.\pywechat-main\.venv\Scripts\python.exe scripts/install-bundled-vibe.py
```

快照不包含 Python 虚拟环境、模型密钥、微信数据、用户金融研究记忆或运行记录。安装器使用随附的锁文件安装依赖，并在本机生成独立路径清单。
