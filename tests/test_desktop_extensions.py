import importlib.util
from pathlib import Path

import pytest

from wechat_panel.wecom_bridge import WeComBridge
from wechat_panel.bridge import BridgeError, DesktopBusy, SendUncertain


class Edit:
    def __init__(self, handler):
        self.handler = handler
        self.enters = 0

    def SendKeys(self, keys, **kw):
        assert keys == '{Enter}'
        self.enters += 1
        if self.handler.fail_after_enter:
            raise OSError('window destroyed')
        self.handler.sent = self.handler.draft
        self.handler.draft = ''


class Handler:
    def __init__(self):
        self.name = '测试群'
        self.group = True
        self.draft = ''
        self.sent = ''
        self.fail_after_enter = False
        self.edit = Edit(self)

    def get_session_name(self): return self.name
    def get_session_type(self): return self.group
    def _chat_input(self): return self.edit
    def _control_text(self, control, **kw): return self.draft
    def _send(self, msg): self.draft = msg


@pytest.fixture
def bridge():
    handler = Handler()
    b = WeComBridge(handler)
    b._context = lambda: (1, 2, 3)
    assert b.health()['state'] == 'ready'
    contact = dict(id='a', lookup='测试群', chat_type='group', account_id=b.account_id)
    b.snapshot = lambda c: ([dict(key='new', text=handler.sent, direction='outgoing')] if handler.sent else [])
    return b, handler, contact


def test_wecom_send_checks_draft_and_does_not_overwrite(bridge):
    b, h, c = bridge
    h.draft = '人工草稿'
    with pytest.raises(DesktopBusy): b.send(c, '测试')
    assert h.draft == '人工草稿' and h.edit.enters == 0


def test_wecom_success_exactly_once_with_persistent_intent(bridge):
    b, h, c = bridge
    stages = []
    b.receipt_observer = lambda stage, *args: stages.append(stage)
    assert b.send(c, '测试') == 'new'
    assert h.edit.enters == 1
    assert stages == ['prepared', 'attempted']


def test_wecom_enter_exception_is_uncertain_never_retried(bridge):
    b, h, c = bridge
    h.fail_after_enter = True
    with pytest.raises(SendUncertain): b.send(c, '测试')
    assert h.edit.enters == 1


def test_wecom_target_change_blocks_before_input(bridge):
    b, h, c = bridge
    h.name = '其他群'
    with pytest.raises(DesktopBusy): b.send(c, '测试')
    assert h.draft == '' and h.edit.enters == 0


def test_wecom_process_change_invalidates_identity(bridge):
    b, h, c = bridge
    b._context = lambda: (1, 99, 4)
    assert b.health()['state'] == 'unavailable'
    with pytest.raises(BridgeError): b.send(c, '测试')


def test_wecom_refuses_second_listening_conversation(bridge):
    b, h, c = bridge
    b.bound = dict(c, id='another')
    with pytest.raises(BridgeError): b.attach(c)


def test_ollama_setup_is_idempotent_and_never_enables_ai(tmp_path):
    path = Path(__file__).resolve().parents[1] / 'scripts/setup-ollama.py'
    spec = importlib.util.spec_from_file_location('setup_ollama', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    first = module.configure(tmp_path, 'qwen3-local:8b')
    assert module.configure(tmp_path, 'qwen3-local:8b') == first
    from wechat_panel.ai_store import AIStore
    from wechat_panel.store import Store
    store = AIStore(Store(tmp_path / 'panel.sqlite3'))
    assert len(store.list('providers')) == 1
    assert not store.settings()['enabled']
