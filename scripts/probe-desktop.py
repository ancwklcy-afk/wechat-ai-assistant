"""Record version and UIA structure without message text or account names."""
import argparse
import json
from pathlib import Path
import platform

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--channel', choices=['wechat','wecom'], default='wechat')
parser.add_argument('--output', type=Path, default=Path('.compat-local/probe.json'))
args = parser.parse_args()
import psutil
import win32api
import win32gui
import win32process
from pywinauto.uia_element_info import UIAElementInfo
exe = 'wxwork.exe' if args.channel == 'wecom' else 'weixin.exe'
windows = []
def visit(hwnd, _):
    try:
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        p = psutil.Process(pid)
        if p.name().lower() != exe or not win32gui.IsWindowVisible(hwnd):
            return
        info = win32api.GetFileVersionInfo(p.exe(), '\\')
        version = '.'.join(map(str, [info['FileVersionMS'] >> 16, info['FileVersionMS'] & 65535,
                                    info['FileVersionLS'] >> 16, info['FileVersionLS'] & 65535]))
        element = UIAElementInfo(hwnd)
        nodes = element.descendants()
        # Exclude names, automation IDs, runtime IDs, paths and screenshots:
        # even an automation ID can contain a contact's name.
        shapes = sorted({(n.class_name, n.control_type) for n in nodes})
        windows.append(dict(version=version, native_class=win32gui.GetClassName(hwnd),
            uia_class=element.class_name, count=len(nodes), structure=shapes))
    except (psutil.Error, OSError):
        return
win32gui.EnumWindows(visit, None)
result = dict(channel=args.channel, os=platform.platform(), windows=windows)
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(dict(channel=args.channel, windows=len(windows), report=str(args.output)), ensure_ascii=False))
