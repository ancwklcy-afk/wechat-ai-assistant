from wechat_panel.connection_recovery import AccessibilityRecovery


def test_new_process_recovers_immediately_and_success_is_throttled():
    stamp=[0];session=[(1,100)];calls=[]
    recovery=AccessibilityRecovery('cache',lambda cache:calls.append(cache) or 0,
        lambda:tuple(session),lambda:stamp[0])
    assert recovery.attempt()==0
    assert recovery.attempt() is None
    stamp[0]=2;session[:]=[(2,101)]
    assert recovery.attempt()==0
    assert calls==['cache','cache']


def test_no_process_and_failed_recovery_do_not_busy_loop():
    stamp=[0];session=[];calls=[]
    recovery=AccessibilityRecovery('cache',lambda cache:calls.append(cache) or 1,
        lambda:tuple(session),lambda:stamp[0])
    assert recovery.attempt() is None
    session[:]=[(1,100)]
    assert recovery.attempt()==1
    stamp[0]=14;assert recovery.attempt() is None
    stamp[0]=15;assert recovery.attempt()==1
    assert len(calls)==2


def test_worker_recovers_hidden_accessibility_before_identity(monkeypatch):
    from queue import Queue
    from threading import Thread
    from wechat_panel import runtime
    actions=[]
    class Bridge:
        ready=False
        def health(self):
            return dict(state='ready' if self.ready else 'unavailable',
                detail='' if self.ready else '暂未发现微信主窗口，正在自动重试',account_id=None)
        def recover_accessibility(self):self.ready=True;actions.append('recover');return 0
        def identify(self):actions.append('identify');return dict(state='ready',account_id='verified')
    monkeypatch.setattr(runtime,'WeixinBridge',Bridge)
    commands,output=Queue(),Queue()
    thread=Thread(target=runtime.worker_main,args=(commands,output,False),daemon=True)
    thread.start()
    try:
        for _ in range(4):
            event=output.get(timeout=3)
            if event.get('account_id')=='verified':break
        else:raise AssertionError('No verified connection')
        assert actions==['recover','identify']
    finally:
        commands.put(dict(op='stop'));thread.join(timeout=2)
        assert not thread.is_alive()
