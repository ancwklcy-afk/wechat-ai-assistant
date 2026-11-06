"""Bounded accessibility recovery for a restarted personal Weixin client."""
import importlib.util
import time
from pathlib import Path


def sessions():
    import psutil
    result=[]
    for p in psutil.process_iter(['name','create_time']):
        if (p.info['name'] or '').lower()=='weixin.exe':
            result.append((p.pid,p.info['create_time']))
    return tuple(sorted(result))


def activate(cache):
    path=Path(__file__).resolve().parents[1]/'scripts'/'wake_uia.py'
    spec=importlib.util.spec_from_file_location('relay_wake_uia',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main(['--cache',str(cache),'--timeout','1.5'])


class AccessibilityRecovery:
    def __init__(self,cache,runner=activate,fingerprint=sessions,clock=time.monotonic):
        self.cache=cache;self.runner=runner;self.fingerprint=fingerprint;self.clock=clock
        self.session=None;self.due=0

    def attempt(self):
        current=self.fingerprint()
        if not current:return None
        stamp=self.clock()
        if current==self.session and stamp<self.due:return None
        self.session=current
        # Bound repeated failures; a new process gets an immediate attempt.
        self.due=stamp+15
        result=self.runner(self.cache)
        if result==0:self.due=self.clock()+120
        return result
