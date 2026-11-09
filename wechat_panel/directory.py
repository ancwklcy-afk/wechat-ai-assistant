"""Account-scoped discovery results, separate from verified chat bindings."""
import json


def _key(account):
    return 'contact-directory:' + account


def read(store, account):
    if not account:
        return None
    with store.connect() as db:
        row = db.execute('SELECT value FROM settings WHERE key=?', (_key(account),)).fetchone()
    return json.loads(row['value']) if row else None


def save(store, account, result):
    with store.connect() as db:
        current = db.execute("SELECT value FROM settings WHERE key='active_wechat_account'").fetchone()
        if not current or current['value'] != account:
            raise ValueError('扫描期间微信账号已变化，请重新同步')
        db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)',
                   (_key(account), json.dumps(result, ensure_ascii=False)))


def scan(bridge):
    account = bridge._ensure_account()
    entries = set()
    warnings = []

    def collect(kind, label, getter):
        try:
            for name in getter():
                name = name.strip()
                if name and len(name) <= 200:
                    entries.add((kind, name))
        except Exception as exc:
            bridge._record('directory.read_failed', section=label, error=str(exc))
            warnings.append(f'{label}暂未读取完整，可重试同步。')

    collect('direct', '好友通讯录', lambda: bridge.Contacts.get_friends_info(close_weixin=False))
    collect('group', '已保存群聊',
            lambda: bridge.Contacts.get_friends_info(close_weixin=False, saved_groups=True))
    collect('group', '最近群聊',
            lambda: [name for name, _ in bridge.Contacts.get_recent_groups(close_weixin=False)])

    def groups():
        main = bridge._open_main()
        bridge._click(main.child_window(**bridge.SideBar.Weixin), None, 'directory.chats')
        bridge._search_edit(main)
        return bridge.Contacts.get_groups_info(close_weixin=False)

    collect('group', '群聊搜索', groups)
    bridge._ensure_account(account)
    if not entries and warnings:
        raise ValueError('未能读取微信通讯录，请保持微信已登录、窗口可操作后重试')
    return {'account_id': account, 'entries': [
        {'chat_type': kind, 'lookup': name} for kind, name in sorted(entries)
    ], 'warnings': warnings}
