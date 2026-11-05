import base64
from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image

from wechat_panel.stickers import StickerStore, deliver
from wechat_panel.store import Store


def image_data(format='PNG',animated=False):
    out=BytesIO();image=Image.new('RGB',(30,30),'red')
    image.save(out,format=format,**({'save_all':True,'append_images':[Image.new('RGB',(30,30),'blue')]} if animated else {}))
    return base64.b64encode(out.getvalue()).decode()


@pytest.fixture
def setup(tmp_path):
    store=Store(tmp_path/'test.sqlite3');store.activate_account('self')
    contact=store.add_contact(dict(lookup='客户',nickname='客户',wechat_id='customer',account_id='self'))
    return store,contact,StickerStore(store)


def test_import_is_encrypted_and_roundtrips(setup):
    store,c,library=setup
    sticker=library.add('点赞',image_data())
    assert library.list()[0]['id']==sticker['id']
    media=library.memory.read_media(sticker['media_id'],'manual-sticker-library')
    assert media['data'].startswith(b'\x89PNG')
    with store.connect() as db:
        value=db.execute('SELECT data FROM companion_media').fetchone()[0]
    assert not value.startswith('iVBOR')


def test_request_key_binds_to_image_and_contact(setup):
    store,c,library=setup
    a=library.add('一',image_data());b=library.add('二',image_data())
    first=library.enqueue(c['id'],a['id'],'same-request-key')
    assert library.enqueue(c['id'],a['id'],'same-request-key')['id']==first['id']
    with pytest.raises(ValueError):library.enqueue(c['id'],b['id'],'same-request-key')
    assert len(store.messages(c['id']))==1


def test_listen_only_and_other_account_cannot_send(setup):
    store,c,library=setup;s=library.add('一',image_data())
    store.update_contact(c['id'],mode='listen_only')
    with pytest.raises(ValueError):library.enqueue(c['id'],s['id'],'request-key-1')
    store.update_contact(c['id'],mode='manual');store.activate_account('another')
    with pytest.raises(ValueError):library.enqueue(c['id'],s['id'],'request-key-2')


def test_removal_preserves_already_queued_payload(setup):
    store,c,library=setup;s=library.add('一',image_data())
    message=library.enqueue(c['id'],s['id'],'request-key-1');library.remove(s['id'])
    assert library.list()==[]
    store.set_message_state(message['id'],'sending')
    calls=[]
    def send(contact,data,before_send):before_send();calls.append(contact['id']);return 'receipt'
    assert deliver(SimpleNamespace(send_image=send),store,store.message(message['id']),c)['source_key']=='receipt'
    assert calls==[c['id']]


def test_untrusted_format_and_animation_rejected(setup):
    library=setup[2]
    with pytest.raises(ValueError):library.add('脚本',base64.b64encode(b'<svg onload="alert(1)"/>').decode())
    with pytest.raises(ValueError):library.add('动图',image_data('WEBP',animated=True))
    with pytest.raises(ValueError):library.add('GIF',image_data('GIF'))
