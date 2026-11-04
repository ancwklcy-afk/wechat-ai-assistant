"""Probe desktop WeCom; activation is NEVER implicit in the background worker."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--activate-uia', action='store_true', help='明确授权修改当前企业微信进程的 UIA 处理代码；重启客户端恢复')
parser.add_argument('--current-session', action='store_true', help='显示当前聊天名称（不读取消息）')
args = parser.parse_args()
if args.activate_uia:
    from wecom_automation._core import WorkWxHandler
    handler = WorkWxHandler()
    handler.ensure_window()
from wechat_panel.wecom_bridge import WeComBridge
bridge = WeComBridge()
status = bridge.health()
if args.current_session and status['state'] == 'ready':
    status['current_session'] = bridge.handler.get_session_name()
print(json.dumps(status, ensure_ascii=False))
sys.exit(0 if status['state'] == 'ready' else 1)
