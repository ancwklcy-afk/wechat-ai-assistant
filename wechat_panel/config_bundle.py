"""Portable configuration snapshots. Chat history and credentials stay local."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .ai_models import AISettings, CONFIGS

KINDS = (*CONFIGS, 'styles')  # Retain legacy style cards as well.
PRIVATE_FIELDS = {'secret', 'api_key', 'public_key', 'password', 'access_token', 'refresh_token',
                  'client_secret', 'authorization', 'cookie', 'cookies'}
QUERY_SECRETS = PRIVATE_FIELDS | {'key', 'token', 'apikey', 'api-key', 'signature'}


def clean(value, secrets=()):
    if isinstance(value, dict):
        return {k: '' if k.lower() in PRIVATE_FIELDS else clean(v, secrets)
                for k, v in value.items() if k not in {'key_configured', 'clear_secret'}}
    if isinstance(value, list):
        return [clean(v, secrets) for v in value]
    if not isinstance(value, str):
        return value
    for secret in sorted((s for s in secrets if len(s) >= 8), key=len, reverse=True):
        value = value.replace(secret, '')
    value = re.sub(r'\bsk-[A-Za-z0-9_-]{16,}', '', value)
    if value.startswith(('https://', 'http://')) and not any(c.isspace() for c in value):
        url = urlsplit(value)
        host = (url.hostname or '')
        if ':' in host:
            host = '[' + host + ']'
        if url.port:
            host += ':' + str(url.port)
        query = [(k, '' if k.lower() in QUERY_SECRETS else v) for k, v in parse_qsl(url.query, keep_blank_values=True)]
        value = urlunsplit((url.scheme, host, url.path, urlencode(query), ''))
    return value


def validate(bundle):
    if bundle.get('version') != 1 or set(bundle['resources']) != set(KINDS):
        raise ValueError('Unsupported configuration bundle')
    resources = bundle['resources']
    indexes = {}
    for kind, rows in resources.items():
        indexes[kind] = {row['id'] for row in rows}
        if len(indexes[kind]) != len(rows):
            raise ValueError('Duplicate resource IDs: ' + kind)
        for row in rows:
            if not isinstance(row['id'], str) or not row['id']:
                raise ValueError('Invalid resource ID')
            data = row['data']
            if kind in CONFIGS:
                CONFIGS[kind].model_validate(data)
            if clean(data) != data:
                raise ValueError('Credential fields must be empty: ' + kind)
    def link(kind, rid):
        if rid and rid not in indexes[kind]:
            raise ValueError('Missing dependency: ' + kind + '/' + rid)
    for row in resources['agents']:
        a = row['data']
        link('providers', a.get('provider_id', ''))
        for kind, field in [('tools', 'tool_ids'), ('skills', 'skill_ids'), ('knowledge', 'knowledge_ids')]:
            for rid in a.get(field, []):
                link(kind, rid)
        for step in a.get('steps', []):
            link('tools', step.get('tool_id', ''))
        c = a.get('companion', {})
        link('services', c.get('search_service_id', ''))
        for section, field in [('memory', 'service_id'), ('media', 'tts_service_id'),
                               ('media', 'image_service_id'), ('safety', 'observability_service_id')]:
            link('services', c.get(section, {}).get(field, ''))
        link('providers', c.get('media', {}).get('vision_provider_id', ''))
    for row in resources['tools']:
        link('mcp', row['data'].get('connection_id', ''))
    for row in resources['services']:
        link('providers', row['data'].get('embedding_provider_id', ''))
    AISettings.model_validate(bundle['settings']['ai_settings'])
    if clean(bundle) != bundle:
        raise ValueError('Credential fields in bundle must be empty')
    if not isinstance(bundle['settings']['paused'], bool):
        raise ValueError('Invalid pause setting')
    return bundle


def export_bundle(database):
    path = Path(database).resolve()
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
        db.execute('BEGIN')
        rows = db.execute('SELECT kind,id,data FROM ai_resources ORDER BY kind,created_at,id').fetchall()
        settings = dict(db.execute('SELECT key,value FROM settings'))
    # Never serialize DPAPI ciphertext. Decrypt only in memory to detect values
    # that might also have been pasted into a URL, prompt or skill attachment.
    secrets = []
    from .ai_store import unprotect
    for _, _, text in rows:
        encrypted = json.loads(text).get('secret')
        if encrypted:
            secrets.extend([encrypted, unprotect(encrypted)])
    voice = json.loads(settings.get('minimax_voice', '{}'))
    if voice.get('secret'):
        secrets.extend([voice['secret'], unprotect(voice['secret'])])
    resources = {kind: [] for kind in KINDS}
    detached = []
    for kind, rid, text in rows:
        if kind not in resources:
            raise ValueError('Unrecognized resource type: ' + kind)
        data = clean(json.loads(text), secrets)
        if 'secret' in data:
            del data['secret']
            data['api_key'] = ''
        if kind == 'agents':
            if data.get('hermes_contact_id') or data.get('hermes_workspace'):
                detached.append({'agent_id': rid, 'fields': ['hermes_contact_id', 'hermes_workspace']})
            data['hermes_contact_id'] = ''
            data['hermes_workspace'] = ''
        resources[kind].append({'id': rid, 'data': data})
    bundle = {'version': 1, 'exported_at': datetime.now(timezone.utc).isoformat(),
              'resources': resources,
              'settings': {'ai_settings': json.loads(settings.get('ai_settings', '{}')),
                           'paused': json.loads(settings.get('paused', 'false')),
                           'minimax_voice': {'api_key': ''}},
              'local_bindings_to_reconfigure': detached}
    encoded = json.dumps(bundle, ensure_ascii=False)
    if any(s and len(s) >= 8 and s in encoded for s in secrets):
        raise ValueError('Credential remains in bundle')
    return validate(bundle)


def write_bundle(bundle, folder):
    validate(bundle)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'config.json').write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='')
    for row in bundle['resources']['skills']:
        s = row['data']
        # IDs are generated locally, but enforce a safe directory even on import.
        if not re.fullmatch(r'[A-Za-z0-9_-]+', row['id']):
            raise ValueError('Invalid skill directory ID')
        root = folder / 'skills' / row['id']
        root.mkdir(parents=True, exist_ok=True)
        import yaml
        header = yaml.safe_dump({'name': s['name'], 'description': s['description']},
                                allow_unicode=True, sort_keys=False)
        (root / 'SKILL.md').write_text('---\n' + header + '---\n\n' + s['instructions'], encoding='utf-8', newline='')
        for file in s['files']:
            target = root / file['path']
            if not target.resolve().is_relative_to(root.resolve()):
                raise ValueError('Skill attachment escapes directory')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(file['content'], encoding='utf-8', newline='')
    return {kind: len(rows) for kind, rows in bundle['resources'].items()}


def restore_bundle(bundle, database):
    """Offline merge with original IDs; preserve existing secrets and other data."""
    validate(bundle)
    from .store import Store, now
    from .ai_store import AIStore, tokens
    database = Path(database)
    backup = None
    if database.exists():
        backup = database.with_name('config-backup-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.sqlite3')
        with sqlite3.connect(database) as source, sqlite3.connect(backup) as target:
            source.backup(target)
    store = Store(database)
    AIStore(store)
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        # Fresh installs seed builtin resources with random IDs. Reuse the
        # snapshot IDs, remapping references in other existing Agents too.
        remap = {}
        matched = {}
        for kind in KINDS:
            for row in bundle['resources'][kind]:
                for rid, text in db.execute('SELECT id,data FROM ai_resources WHERE kind=?', (kind,)).fetchall():
                    if rid != row['id'] and json.loads(text).get('name') == row['data']['name']:
                        remap[rid] = row['id']
                        matched[(kind, row['id'])] = json.loads(text)
                        db.execute('DELETE FROM ai_resources WHERE kind=? AND id=?', (kind, rid))
        def remap_ids(value):
            if isinstance(value, dict):
                return {k: remap_ids(v) for k, v in value.items()}
            if isinstance(value, list):
                return [remap_ids(v) for v in value]
            return remap.get(value, value) if isinstance(value, str) else value
        for kind, rid, text in db.execute('SELECT kind,id,data FROM ai_resources').fetchall():
            data = remap_ids(json.loads(text))
            db.execute('UPDATE ai_resources SET data=? WHERE kind=? AND id=?',
                       (json.dumps(data, ensure_ascii=False), kind, rid))
        for previous, current in remap.items():
            db.execute('UPDATE contacts SET ai_agent_id=? WHERE ai_agent_id=?', (current, previous))
        for kind, rows in bundle['resources'].items():
            for row in rows:
                data = deepcopy(row['data'])
                data.pop('api_key', None)
                old = db.execute('SELECT data FROM ai_resources WHERE kind=? AND id=?', (kind, row['id'])).fetchone()
                if kind in ('providers', 'tools', 'agents', 'services', 'mcp'):
                    previous = json.loads(old[0]) if old else matched.get((kind, row['id']), {})
                    data['secret'] = previous.get('secret', '')
                stamp = now()
                db.execute('INSERT INTO ai_resources VALUES(?,?,?,?,?) ON CONFLICT(kind,id) DO UPDATE SET data=excluded.data,updated_at=excluded.updated_at',
                           (kind, row['id'], json.dumps(data, ensure_ascii=False), stamp, stamp))
                if kind == 'knowledge':
                    db.execute('DELETE FROM ai_chunks WHERE knowledge_id=?', (row['id'],))
                    for doc in data['documents']:
                        for start in range(0, len(doc['content']), 450):
                            text = doc['content'][start:start + 550]
                            db.execute('INSERT INTO ai_chunks VALUES(?,?,?,?)', (row['id'], doc['title'], text, ' '.join(tokens(text))))
        for key in ('ai_settings', 'paused'):
            db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)', (key, json.dumps(bundle['settings'][key])))
    return backup
