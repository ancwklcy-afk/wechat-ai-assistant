"""Local encrypted static sticker library and idempotent manual image delivery."""
import base64
import os
from io import BytesIO
import uuid

from fastapi import HTTPException
from pydantic import BaseModel, Field, ConfigDict
from PIL import Image, UnidentifiedImageError

from .companion_store import CompanionStore
from .store import now


class StickerUpload(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str=Field(min_length=1,max_length=80)
    data: str=Field(max_length=10_700_000)


class StickerSend(BaseModel):
    model_config=ConfigDict(extra='forbid')
    sticker_id: str=Field(min_length=1,max_length=80)
    client_key: str=Field(min_length=8,max_length=128)


class StickerStore:
    def __init__(self,store):
        self.store=store
        self.memory=CompanionStore(store)
        with store.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS stickers (id TEXT PRIMARY KEY,name TEXT NOT NULL,media_id TEXT NOT NULL,created_at TEXT NOT NULL,deleted INTEGER NOT NULL DEFAULT 0)')

    def list(self):
        with self.store.connect() as db:
            return [dict(r)|{'url':'/api/ai/media/'+r['media_id']} for r in db.execute('SELECT id,name,media_id,created_at FROM stickers WHERE deleted=0 ORDER BY created_at DESC')]

    def add(self,name,encoded):
        name=name.strip()
        if not name:raise ValueError('请填写表情包名称')
        if encoded.startswith('data:'):encoded=encoded.split(',',1)[-1]
        try:
            data=base64.b64decode(encoded,validate=True)
            if len(data)>8_000_000:raise ValueError('表情包最多 8 MB')
            with Image.open(BytesIO(data)) as image:
                if image.format not in ('PNG','JPEG','WEBP'):raise ValueError('支持 PNG、JPG 和静态 WebP')
                if getattr(image,'is_animated',False):raise ValueError('暂不支持动图，请导入静态表情包')
                if image.width*image.height>20_000_000:raise ValueError('表情包尺寸过大')
                image.verify()
        except (UnidentifiedImageError,OSError,Image.DecompressionBombError):
            raise ValueError('无法读取表情包图片') from None
        with self.store.connect() as db:
            if db.execute('SELECT count(*) FROM stickers WHERE deleted=0').fetchone()[0]>=200:
                raise ValueError('表情包库最多 200 张，请先移除部分图片')
        media=self.memory.media('manual-sticker-library',data)
        sid=str(uuid.uuid4())
        with self.store.connect() as db:
            db.execute('INSERT INTO stickers VALUES(?,?,?,?,0)',(sid,name,media['id'],now()))
        return next(x for x in self.list() if x['id']==sid)

    def remove(self,sid):
        # Keep encrypted media for already queued messages and chat history.
        with self.store.connect() as db:db.execute('UPDATE stickers SET deleted=1 WHERE id=?',(sid,))

    def enqueue(self,cid,sid,key):
        contact=self.store.contact(cid)
        if self.store.paused() or contact['mode']=='listen_only':raise ValueError('当前会话暂停或仅监听，不能发送')
        if not self.store.account_matches(contact):raise ValueError('当前账号与会话绑定不一致')
        with self.store.connect() as db:
            row=db.execute('SELECT * FROM stickers WHERE id=? AND deleted=0',(sid,)).fetchone()
            if not row:raise ValueError('表情包不存在或已移除')
            prior=db.execute('SELECT * FROM messages WHERE contact_id=? AND client_key=?',(cid,key)).fetchone()
            if prior:
                if prior['origin']!='manual' or prior['kind']!='image' or prior['media_id']!=row['media_id']:
                    raise ValueError('相同请求标识不能用于不同消息')
                return self.store.message(prior['id'])
            cursor=db.execute('''INSERT INTO messages (contact_id,direction,text,status,created_at,client_key,origin,kind,media_id)
                VALUES(?,?,?,?,?,?,?,?,?)''',(cid,'outgoing','[表情包] '+row['name'],'queued',now(),key,'manual','image',row['media_id']))
            mid=cursor.lastrowid
            self.store.event(db,'message.updated',cid,message_id=mid)
        return self.store.message(mid)


def deliver(bridge,store,message,contact):
    library=StickerStore(store)
    with store.connect() as db:
        row=db.execute('SELECT id FROM stickers WHERE media_id=?',(message['media_id'],)).fetchone()
    if not row or message['origin']!='manual' or message['contact_id']!=contact['id']:
        raise ValueError('手动图片与表情包绑定不一致')
    data=library.memory.read_media(message['media_id'],'manual-sticker-library')['data']
    def check():
        from .voice_reply import ReplySuperseded
        current=store.message(message['id']);target=store.contact(contact['id'])
        if (store.paused() or target['mode']=='listen_only' or not store.account_matches(target)
                or current['status']!='sending' or current['media_id']!=message['media_id']):
            raise ReplySuperseded('发送条件已变化，表情包发送已停止')
    check()
    return {'source_key':bridge.send_image(contact,data,before_send=check),'delivery':'image'}


def install_sticker_routes(app):
    def library():
        if not hasattr(app.state,'stickers'):app.state.stickers=StickerStore(app.state.store)
        return app.state.stickers
    @app.get('/api/stickers')
    def list_stickers():return library().list()
    @app.post('/api/stickers',status_code=201)
    def upload(body:StickerUpload):return library().add(body.name,body.data)
    @app.delete('/api/stickers/{sid}',status_code=204)
    def remove(sid:str):library().remove(sid)
    @app.post('/api/contacts/{cid}/stickers',status_code=202)
    def send(cid:str,body:StickerSend):
        if app.state.runtime.health()['state'] not in ('ready','hidden','starting'):
            raise HTTPException(503,'微信连接未就绪')
        if os.environ.get('RELAY_CHANNEL')=='wecom' and not app.state.runtime.demo:
            raise HTTPException(409,'企业微信实验适配暂不支持图片发送')
        with app.state.ai.lock:
            # Invalid or repeated requests must not cancel unrelated AI work.
            with app.state.store.connect() as db:
                prior=db.execute('SELECT id FROM messages WHERE contact_id=? AND client_key=?',(cid,body.client_key)).fetchone()
            result=library().enqueue(cid,body.sticker_id,body.client_key)
            if not prior:app.state.ai.data.cancel_contact(cid,'人工发送表情包已接管本轮对话')
        return result
