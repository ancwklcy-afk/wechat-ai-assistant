import argparse
import os
import sys
import json
import subprocess
import time
from urllib.request import urlopen
from pathlib import Path
import threading
import webbrowser

import uvicorn

from .app import create_app


def main():
    parser = argparse.ArgumentParser(description='本机微信聊天工作台')
    parser.add_argument('--port', type=int)
    parser.add_argument('--channel', choices=('wechat','wecom'), default='wechat')
    parser.add_argument('--demo', action='store_true', help='独立演示环境，不连接真实微信')
    parser.add_argument('--data-dir', type=Path)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    os.environ['RELAY_CHANNEL'] = args.channel
    args.port = args.port or (8767 if args.channel == 'wecom' else 8765)
    if getattr(sys, 'frozen', False) and args.data_dir is None:
        args.data_dir = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Relay' / (args.channel + ('-demo' if args.demo else ''))
    # A second launch must not start a second automation worker on the same port.
    try:
        with urlopen(f'http://127.0.0.1:{args.port}/api/status', timeout=1) as response:
            existing = json.load(response)
    except Exception:
        existing = None
    if existing:
        if (existing.get('app') != 'wechat-panel' or bool(existing.get('demo')) != args.demo
                or existing.get('channel','wechat') != args.channel):
            parser.error('端口已被其他服务或模式使用，请使用 --port 指定其他端口')
        if not args.no_browser:
            webbrowser.open(f'http://127.0.0.1:{args.port}')
        print('工作台已运行，无需重复启动')
        return
    if args.channel == 'wecom' and args.data_dir is None:
        args.data_dir = Path(__file__).resolve().parents[1] / ('.panel-wecom-demo-data' if args.demo else '.panel-wecom-data')
    if not args.no_browser:
        threading.Timer(1.5, lambda:webbrowser.open(f'http://127.0.0.1:{args.port}')).start()
    app = create_app(args.data_dir, demo=args.demo)
    workspace_lock = threading.Lock()

    def launch_workspace(channel):
        port = args.port if channel == args.channel else (8767 if channel == 'wecom' else 8765)
        url = f'http://127.0.0.1:{port}'

        def running():
            try:
                with urlopen(url + '/api/status', timeout=1) as response:
                    status = json.load(response)
            except (OSError, ValueError):
                return False
            if (status.get('app') != 'wechat-panel' or status.get('channel') != channel
                    or bool(status.get('demo')) != args.demo):
                raise RuntimeError('目标工作台端口已被其他服务占用')
            return True

        with workspace_lock:
            if running():
                return url
            command = [sys.executable]
            if not getattr(sys, 'frozen', False):
                command += ['-m', 'wechat_panel']
            command += ['--channel', channel, '--port', str(port), '--no-browser']
            if args.demo:
                command.append('--demo')
            project_dirs = {
                'wechat': '.panel-demo-data' if args.demo else '.panel-data',
                'wecom': '.panel-wecom-demo-data' if args.demo else '.panel-wecom-data',
            }
            if args.data_dir and args.data_dir.name == project_dirs[args.channel]:
                peer_data = args.data_dir.resolve().with_name(project_dirs[channel])
                command += ['--data-dir', str(peer_data)]
            environment = os.environ.copy()
            environment.pop('WECHAT_PANEL_DATA_DIR', None)
            environment['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, env=environment,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if running():
                    return url
                if process.poll() is not None:
                    break
                time.sleep(.25)
            raise RuntimeError('目标工作台未能启动，请检查桌面客户端和端口')

    app.state.workspace_launcher = launch_workspace
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=args.port,
                                          log_level='info', timeout_graceful_shutdown=5))
    app.state.shutdown_callback = lambda: setattr(server, 'should_exit', True)
    server.run()


if __name__ == '__main__':
    main()
