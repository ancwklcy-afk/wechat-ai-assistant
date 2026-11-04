from copy import deepcopy
import json
import sqlite3

import pytest

from wechat_panel.ai_store import AIStore
from wechat_panel.config_bundle import clean, export_bundle, restore_bundle, validate, write_bundle
from wechat_panel.store import Store


@pytest.fixture
def configured(tmp_path, monkeypatch):
    monkeypatch.setattr('wechat_panel.ai_store.protect', lambda key: 'encrypted:' + key)
    monkeypatch.setattr('wechat_panel.ai_store.unprotect', lambda key: key.removeprefix('encrypted:'))
    store = Store(tmp_path / 'source/panel.sqlite3')
    data = AIStore(store)
    provider = data.save('providers', None, {'name': 'Example', 'base_url': 'https://example.com/v1',
                                           'model': 'example', 'api_key': 'test-private-credential-12345'})
    skill = data.save('skills', None, {'name': 'reading-example', 'description': 'Read a page',
                                     'instructions': 'Read references/reading.md',
                                     'files': [{'path': 'references/reading.md', 'content': 'Read only verified text.'}]})
    tool = next(t for t in data.list('tools') if t['name'] == 'current_time')
    agent = data.save('agents', None, {'name': 'Example agent', 'provider_id': provider['id'],
                                     'tool_ids': [tool['id']], 'skill_ids': [skill['id']],
                                     'prompt': 'Keep the exact persona.'})
    with store.connect() as db:
        db.execute("INSERT INTO settings VALUES('unrelated_local_value','unchanged')")
        db.execute("INSERT INTO ai_resources VALUES('styles','legacy',?, 'now','now')",
                   (json.dumps({'name': 'Legacy', 'prompt': 'Preserve this card'}),))
    return store, data, provider, agent


def test_export_is_read_only_and_excludes_credentials_and_conversation_tables(configured):
    store, data, provider, _ = configured
    with store.connect() as db:
        before = list(db.execute('SELECT kind,id,data FROM ai_resources'))
    bundle = export_bundle(store.path)
    encoded = json.dumps(bundle)
    assert 'test-private-credential-12345' not in encoded
    assert 'encrypted:' not in encoded
    assert 'unrelated_local_value' not in encoded
    assert set(bundle['settings']) == {'ai_settings', 'paused', 'minimax_voice'}
    assert next(x for x in bundle['resources']['providers'] if x['id'] == provider['id'])['data']['api_key'] == ''
    with store.connect() as db:
        assert [tuple(x) for x in db.execute('SELECT kind,id,data FROM ai_resources')] == [tuple(x) for x in before]


def test_keys_inside_urls_and_embedded_instructions_are_redacted(configured):
    store, data, _, _ = configured
    data.save('skills', None, {'name': 'credential-example',
                             'instructions': 'Do not share test-private-credential-12345'})
    bundle = export_bundle(store.path)
    assert 'test-private-credential-12345' not in json.dumps(bundle)
    assert clean('https://name:password@example.com/read?token=private&topic=fish') == 'https://example.com/read?token=&topic=fish'
    assert clean({'api_key': 'private', 'max_tokens': 1000, 'auth_header': 'Authorization'}) == {
        'api_key': '', 'max_tokens': 1000, 'auth_header': 'Authorization'}


def test_skill_directories_round_trip_with_all_attachments(configured, tmp_path):
    from wechat_panel.skills import import_package
    bundle = export_bundle(configured[0].path)
    target = tmp_path / 'package'
    write_bundle(bundle, target)
    for row in bundle['resources']['skills']:
        root = target / 'skills' / row['id']
        files = [{'path': 'skill/' + path.relative_to(root).as_posix(), 'content': path.read_bytes().decode('utf-8')}
                 for path in root.rglob('*') if path.is_file()]
        imported = import_package(files)
        for key in ('name', 'description', 'instructions', 'files'):
            assert imported[key] == row['data'][key]


def test_restore_fresh_database_preserves_ids_bindings_and_deduplicates_defaults(configured, tmp_path):
    bundle = export_bundle(configured[0].path)
    destination = tmp_path / 'restored/panel.sqlite3'
    restore_bundle(bundle, destination)
    restored = export_bundle(destination)
    for kind, rows in bundle['resources'].items():
        assert {x['id'] for x in restored['resources'][kind]} == {x['id'] for x in rows}
        assert {x['id']: x['data'] for x in restored['resources'][kind]} == {x['id']: x['data'] for x in rows}


def test_restore_existing_database_preserves_keys_and_creates_backup(configured):
    store, data, provider, _ = configured
    bundle = export_bundle(store.path)
    original_secret = data.get('providers', provider['id'], private=True)['secret']
    backup = restore_bundle(bundle, store.path)
    assert backup.is_file()
    assert data.get('providers', provider['id'], private=True)['secret'] == original_secret
    with store.connect() as db:
        assert db.execute("SELECT value FROM settings WHERE key='unrelated_local_value'").fetchone()[0] == 'unchanged'


def test_missing_bindings_or_injected_keys_fail_before_restore(configured, tmp_path):
    bundle = export_bundle(configured[0].path)
    bad = deepcopy(bundle)
    bad['resources']['agents'][0]['data']['provider_id'] = 'missing-provider'
    with pytest.raises(ValueError, match='Missing dependency'):
        restore_bundle(bad, tmp_path / 'missing/panel.sqlite3')
    assert not (tmp_path / 'missing').exists()
    bad = deepcopy(bundle)
    bad['resources']['providers'][0]['data']['api_key'] = 'not-empty'
    with pytest.raises(ValueError, match='Credential'):
        validate(bad)


def test_committed_preset_restores_all_agents_and_skill_attachments(tmp_path):
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1] / 'presets/workspace'
    bundle = validate(json.loads((folder / 'config.json').read_text(encoding='utf-8')))
    assert len(bundle['resources']['agents']) == 4
    assert len(bundle['resources']['skills']) == 8
    assert sum(len(row['data']['files']) for row in bundle['resources']['skills']) == 37
    for row in bundle['resources']['skills']:
        for attachment in row['data']['files']:
            content = (folder / 'skills' / row['id'] / attachment['path']).read_bytes().decode('utf-8')
            assert content == attachment['content']
    target = tmp_path / 'real-preset/panel.sqlite3'
    restore_bundle(bundle, target)
    restored = export_bundle(target)
    for kind in bundle['resources']:
        assert {x['id']: x['data'] for x in restored['resources'][kind]} == {
            x['id']: x['data'] for x in bundle['resources'][kind]}


def test_merge_same_names_keeps_local_credentials_and_contact_binding(configured, tmp_path):
    source, _, provider, agent = configured
    bundle = export_bundle(source.path)
    store = Store(tmp_path / 'existing/panel.sqlite3')
    data = AIStore(store)
    local_provider = data.save('providers', None, {'name': 'Example', 'base_url': 'https://example.com/v1',
                                                 'model': 'example', 'api_key': 'local-key-to-keep'})
    local_agent = data.save('agents', None, {'name': 'Example agent', 'provider_id': local_provider['id']})
    with store.connect() as db:
        db.execute('INSERT INTO contacts(id,lookup,wechat_id,nickname,account_id,created_at,verified_at,ai_agent_id) VALUES(?,?,?,?,?,?,?,?)',
                   ('test-contact', 'Local user', 'local-user', 'Local user', 'local-account', 'now', 'now', local_agent['id']))
    restore_bundle(bundle, store.path)
    assert data.get('providers', provider['id'], private=True)['secret'] == 'encrypted:local-key-to-keep'
    with store.connect() as db:
        assert db.execute('SELECT ai_agent_id FROM contacts WHERE id=?', ('test-contact',)).fetchone()[0] == agent['id']
