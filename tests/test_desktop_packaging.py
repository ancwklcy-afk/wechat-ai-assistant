import io
import json
import sys

import pytest

from wechat_panel import __main__ as entry


def test_duplicate_launch_reuses_existing_worker(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['Relay-Desktop.exe','--no-browser'])
    monkeypatch.setattr(entry, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(
        dict(app='wechat-panel',channel='wechat',demo=False)).encode()))
    monkeypatch.setattr(entry, 'create_app', lambda *a, **k: pytest.fail('second worker started'))
    entry.main()


def test_other_channel_on_port_is_rejected(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['Relay-Desktop.exe','--no-browser'])
    monkeypatch.setattr(entry, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(
        dict(app='wechat-panel',channel='wecom',demo=False)).encode()))
    with pytest.raises(SystemExit): entry.main()


def test_frozen_data_is_outside_unpack_directory(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['Relay-Desktop.exe','--demo','--no-browser'])
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    monkeypatch.setattr(entry, 'urlopen', lambda *a, **k: (_ for _ in ()).throw(OSError()))
    captured = []
    def create(path, **kwargs):
        captured.append(path)
        raise InterruptedError('capture only')
    monkeypatch.setattr(entry, 'create_app', create)
    with pytest.raises(InterruptedError): entry.main()
    assert captured == [tmp_path / 'Relay' / 'wechat-demo']
