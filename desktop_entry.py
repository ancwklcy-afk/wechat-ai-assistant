"""PyInstaller entry point; freeze_support must precede application imports."""
import multiprocessing
import os
from pathlib import Path
import runpy
import sys

def run():
    repair_and_start = '--repair-and-start' in sys.argv
    if '--repair-wechat' in sys.argv or repair_and_start:
        original_args = sys.argv[:]
        data = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'Relay' / 'wechat'
        data.mkdir(parents=True, exist_ok=True)
        sys.argv = ['wake_uia.py', '--cache', str(data / 'uia-gate.json')]
        try:
            runpy.run_path(str(Path(__file__).parent / 'scripts' / 'wake_uia.py'), run_name='__main__')
        except SystemExit as exc:
            if exc.code not in (None,0):
                raise
        finally:
            sys.argv = original_args
        if not repair_and_start:
            return
        sys.argv.remove('--repair-and-start')
    from wechat_panel.__main__ import main
    main()


if __name__ == '__main__':
    multiprocessing.freeze_support()
    run()
