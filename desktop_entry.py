"""PyInstaller entry point; freeze_support must precede application imports."""
import multiprocessing
import os
from pathlib import Path
import runpy
import sys

if __name__ == '__main__':
    multiprocessing.freeze_support()
    if '--repair-wechat' in sys.argv:
        data = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Relay' / 'wechat'
        data.mkdir(parents=True, exist_ok=True)
        sys.argv = ['wake_uia.py', '--cache', str(data / 'uia-gate.json')]
        runpy.run_path(str(Path(__file__).parent / 'scripts' / 'wake_uia.py'), run_name='__main__')
    else:
        from wechat_panel.__main__ import main
        main()
