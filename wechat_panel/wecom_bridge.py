"""Opt-in desktop WeCom adapter. One foreground conversation per worker.

The optional dependency is pinned. Polling never navigates, scrolls, or patches
the client. Activation is a separate explicit command in scripts/wecom-desktop.py.
"""
import hashlib
import time

from .bridge import BridgeError, DesktopBusy, SendUncertain
from .group_bridge import group_key


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


class WeComBridge:
    def __init__(self, handler=None):
        if handler is None:
            from wecom_automation._core import WorkWxHandler

            class ReadOnlyActivationHandler(WorkWxHandler):
                def ensure_window(self, wake=True, timeout=None):
                    hwnd, pid = self._main_handle()
                    window = self._anchor(hwnd) if hwnd else None
                    if window is None or not self._main_content_ready(window):
                        raise BridgeError('企业微信控件未开放：请先登录，再按文档手动运行控件激活命令')
                    self.win_wechat, self._pid = window, pid
                    return window

            handler = ReadOnlyActivationHandler()
        self.handler = handler
        self.bound = None
        self.account_id = None
        self.context = None
        self.receipt_observer = None

    def _context(self):
        import psutil
        self.handler.ensure_window()
        hwnd, pid = self.handler._main_handle()
        return hwnd, pid, psutil.Process(pid).create_time()

    def health(self):
        try:
            context = self._context()
            if self.context is None:
                self.context = context
                self.account_id = 'wecom-session:' + digest(repr(context))[:24]
            elif context != self.context:
                raise BridgeError('企业微信进程或主窗口已变化，请重启企业微信工作台后重新绑定会话')
            return dict(state='ready', detail='企业微信桌面可访问 · 单会话实验适配',
                        account_id=self.account_id, channel='wecom', version='desktop-experimental')
        except Exception as exc:
            return dict(state='unavailable', detail=str(exc), account_id=None, channel='wecom')

    def _check(self, contact=None):
        status = self.health()
        if status['state'] != 'ready':
            raise BridgeError(status['detail'])
        if contact and contact['account_id'] != self.account_id:
            raise BridgeError('企业微信会话绑定属于其他进程会话，请重新添加')

    def inspect(self, lookup, expected_id, account_id=None):
        return self._inspect(lookup, False, expected_id, account_id)

    def _inspect(self, lookup, group, expected_id='', account_id=None):
        self._check()
        if account_id and account_id != self.account_id:
            raise BridgeError('企业微信会话身份不一致')
        if self.bound and self.bound['lookup'] != lookup:
            raise BridgeError('企业微信实验适配一次只监听一个会话，请先关闭原会话监听')
        # Always search with uniqueness checks, including the currently open chat.
        name = self.handler.find_contact(lookup, '相等', '群聊' if group else '联系人', True)
        if name != lookup or self.handler.get_session_name() != lookup or self.handler.get_session_type() != group:
            raise BridgeError('企业微信会话名称或类型核验失败')
        local_id = 'wecom:' + digest(self.account_id + '\0' + lookup)[:32]
        if not group and expected_id != local_id:
            raise BridgeError('企业微信使用本地会话标识，请在微信号栏填写：' + local_id)
        return dict(lookup=lookup, nickname=lookup, account_id=self.account_id,
                    wechat_id=group_key(self.account_id, lookup) if group else local_id,
                    chat_type='group' if group else 'direct')

    def inspect_group(self, lookup, group_members=None, group_self_name='', account_id=None):
        if group_members:
            raise BridgeError('企业微信实验适配尚不支持指定成员范围，请选择所有成员')
        profile = self._inspect(lookup, True, account_id=account_id)
        return profile | dict(group_members=[], group_identity_verified=True,
            group_members_verified=True, group_self_name=group_self_name.strip(),
            group_self_name_verified=bool(group_self_name.strip()), group_self_name_source='user_config')

    def attach(self, contact, for_send=False):
        self._check(contact)
        if self.bound and self.bound['id'] != contact['id']:
            raise BridgeError('企业微信一次只允许监听一个会话')
        if self.handler.get_session_name() != contact['lookup']:
            raise DesktopBusy('请在企业微信手动打开已绑定会话，工作台不会轮询切换聊天')
        if self.handler.get_session_type() != (contact.get('chat_type') == 'group'):
            raise BridgeError('企业微信会话类型变化，已停止操作')
        self.bound = contact
        return self.snapshot(contact)

    def snapshot(self, contact):
        self._check(contact)
        if self.handler.get_session_name() != contact['lookup']:
            raise DesktopBusy('企业微信当前显示其他会话，监听暂停；请切回绑定会话')
        if self.handler.get_session_type() != (contact.get('chat_type') == 'group'):
            raise BridgeError('会话类型不一致')
        listing = self.handler.win_wechat.ListControl(searchDepth=30, Name='消息')
        if not listing.Exists(0.2, 0.05):
            raise BridgeError('企业微信消息列表不可读')
        result = []
        for row in listing.GetChildren():
            record = self.handler._message_record(row)
            if not record or record.get('message_type') != '消息' or not record.get('message'):
                continue
            root = self.handler._message_root(row)
            sender_control = self.handler._control(root, timeout=0.05, searchDepth=12, Name='chatSender')
            sender = self.handler._normalized_name(self.handler._control_text(sender_control)) if sender_control else ''
            own = record.get('business') == '自己'
            direction = 'outgoing' if own else 'incoming' if sender else 'unknown'
            text = record['message']
            # Native runtime identity preserves duplicate equal-text messages.
            runtime_id = row.GetRuntimeId()
            key = 'wecom:' + digest(repr((self.context, contact['lookup'], runtime_id)))
            own_name = contact.get('group_self_name', '')
            from .group_chats import mention_pattern
            import re
            mention = bool(sender and own_name and re.search(mention_pattern(own_name), text))
            result.append(dict(key=key, text=text, kind='text', direction=direction,
                direction_verified=direction != 'unknown', account_id=self.account_id,
                sender=sender, sender_verified=bool(sender), mention_me=mention,
                mention_verified=mention, mention_source='visible_body_verified_sender' if mention else ''))
        return result

    def send(self, contact, text):
        self.attach(contact, for_send=True)
        edit = self.handler._chat_input()
        if self.handler._control_text(edit, include_children=False, fallback_name=False).strip():
            raise DesktopBusy('企业微信输入框已有草稿，请先处理草稿')
        baseline = {r['key'] for r in self.snapshot(contact)}
        if self.receipt_observer:
            self.receipt_observer('prepared', self.snapshot(contact), sum(r['text'] == text and r['direction'] == 'outgoing' for r in self.snapshot(contact)))
        # Prepare first, verify target again immediately before exactly one Enter.
        self.handler._send(msg=text)
        if (self.handler.get_session_name() != contact['lookup']
                or self.handler.get_session_type() != (contact.get('chat_type') == 'group')):
            raise BridgeError('发送前目标变化，未按发送键，请人工处理草稿')
        if self.handler._control_text(edit, include_children=False, fallback_name=False).replace('\r\n','\n').strip() != text.strip():
            raise BridgeError('输入内容回读不一致，未发送')
        if self.receipt_observer:
            self.receipt_observer('attempted')
        try:
            edit.SendKeys('{Enter}', waitTime=0.05)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                for row in self.snapshot(contact):
                    if row['key'] not in baseline and row['direction'] == 'outgoing' and row['text'] == text:
                        return row['key']
                time.sleep(0.2)
        except Exception as exc:
            raise SendUncertain('企业微信发送结果不确定，请人工核对；不会自动重发') from exc
        raise SendUncertain('企业微信已按发送键，未核对到新增本人消息，请人工核对，不会自动重发')

    def detach(self, contact_id):
        if self.bound and self.bound['id'] == contact_id:
            self.bound = None

    def reveal(self):
        return self.health()

    def avatars(self, contacts, locate=False):
        return []

    def close(self):
        self.bound = None

    def send_file(self, contact, path):
        raise BridgeError('企业微信实验适配暂不支持文件发送')

    def send_image(self, contact, data, before_send=None):
        raise BridgeError('企业微信实验适配暂不支持图片发送')

    def send_voice(self, contact, *args, **kwargs):
        raise BridgeError('企业微信实验适配暂不支持语音发送')
