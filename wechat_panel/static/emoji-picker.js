const groups={
  '常用':'😀 😄 😁 😊 🙂 😂 🤣 😅 😉 😍 🥰 😎 🤔 🙏 👍 👏 ❤️ 🎉 ✨ ✅',
  '心情':'🥹 🥲 😭 😢 😔 😤 😡 🤯 😱 😳 🫣 🤭 🤗 🥳 😴 🤒 😷 🤩 😋 😇',
  '手势':'👍 👎 👌 ✌️ 🤞 🤝 🙌 👏 🙏 💪 👋 🫶 🤟 🫡 🤙 ☝️ 👈 👉 👆 👇',
  '日常':'☀️ 🌙 ⭐ 🌸 🌹 🍀 ☕ 🍵 🍰 🍎 🎁 🎈 🐱 🐶 🐼 💐 📦 📞 💬 🏠',
};
const labels={'👍':'赞 点赞 好','🙏':'谢谢 感谢 拜托','❤️':'爱 心 喜欢','😂':'笑 开心','🎉':'庆祝 恭喜','✅':'收到 完成 确认','☕':'咖啡','🌹':'花 玫瑰','🤝':'合作 握手'};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function initEmoji({api,toast,current,sync}){
  const input=document.getElementById('message-input'),composer=document.getElementById('composer');
  const toolbar=document.createElement('div');toolbar.className='emoji-tools';
  toolbar.innerHTML='<button type="button" id="emoji-toggle" aria-expanded="false" aria-controls="emoji-panel">☺ 表情</button><button type="button" id="sticker-toggle" aria-expanded="false" aria-controls="emoji-panel">▧ 表情包</button>';
  composer.prepend(toolbar);
  const panel=document.createElement('section');panel.id='emoji-panel';panel.className='emoji-panel';panel.hidden=true;panel.setAttribute('aria-label','表情与表情包');
  panel.innerHTML='<div class="emoji-panel-head"><strong id="emoji-title">表情</strong><button type="button" id="emoji-close" aria-label="关闭表情面板">×</button></div><div class="emoji-tabs" role="tablist"><button type="button" role="tab" id="emoji-tab" aria-selected="true">表情</button><button type="button" role="tab" id="sticker-tab" aria-selected="false">我的表情包</button></div><label class="sr-only" for="emoji-search">搜索表情或表情包</label><input id="emoji-search" type="search" placeholder="搜索表情或名称…"><div id="emoji-categories" class="emoji-categories"></div><div id="emoji-grid" class="emoji-grid"></div><div id="sticker-content" hidden><div class="sticker-actions"><label class="button secondary">＋ 导入表情包<input type="file" id="sticker-upload" accept="image/png,image/jpeg,image/webp" multiple hidden></label><button type="button" id="sticker-manage" class="text-button">管理</button></div><p class="field-hint">PNG / JPG / 静态 WebP，单张最多 8 MB；只保存在本机。</p><div id="sticker-grid" class="sticker-grid"></div><div id="sticker-preview" class="sticker-preview" hidden></div></div><p id="emoji-status" class="field-hint" role="status" aria-live="polite"></p>';
  composer.append(panel);
  const $=id=>document.getElementById(id);let tab='emoji',category='常用',stickers=[],selected=null,manage=false,sending=false,uploading=false,selection=[0,0],sendKey=null;
  let recent=[];try{recent=JSON.parse(localStorage.getItem('relay-recent-emoji')||'[]').filter(x=>typeof x==='string').slice(0,20);}catch{}
  const status=text=>{$('emoji-status').textContent=text;};
  function close(){panel.hidden=true;$('emoji-toggle').setAttribute('aria-expanded','false');$('sticker-toggle').setAttribute('aria-expanded','false');}
  async function open(next){
    selection=[input.selectionStart,input.selectionEnd];tab=next;panel.hidden=false;
    $('emoji-toggle').setAttribute('aria-expanded',String(tab==='emoji'));$('sticker-toggle').setAttribute('aria-expanded',String(tab==='stickers'));
    $('emoji-title').textContent=tab==='emoji'?'选择表情':'我的表情包';
    $('emoji-tab').setAttribute('aria-selected',String(tab==='emoji'));$('sticker-tab').setAttribute('aria-selected',String(tab==='stickers'));
    $('emoji-categories').hidden=tab!=='emoji';$('emoji-grid').hidden=tab!=='emoji';$('sticker-content').hidden=tab!=='stickers';
    status('');render();
    if(tab==='stickers'){try{stickers=await api('/api/stickers');render();}catch(e){status(e.message);}}
  }
  function render(){
    const query=$('emoji-search').value.trim().toLowerCase();
    $('emoji-categories').innerHTML=['最近',...Object.keys(groups)].map(c=>`<button type="button" data-emoji-category="${c}" aria-pressed="${category===c}">${c}</button>`).join('');
    const values=query?[...new Set(Object.values(groups).flatMap(s=>s.split(' ')))]:category==='最近'?recent:groups[category].split(' ');
    $('emoji-grid').innerHTML=values.filter(e=>!query||(e+' '+(labels[e]||'')+' '+Object.entries(groups).filter(([,s])=>s.includes(e)).map(([k])=>k).join(' ')).includes(query)).map(e=>`<button type="button" class="emoji-cell" data-emoji="${e}" aria-label="插入 ${e}${labels[e]?' '+esc(labels[e]):''}">${e}</button>`).join('')||'<p class="emoji-empty">没有找到表情</p>';
    $('sticker-manage').textContent=manage?'完成':'管理';
    $('sticker-grid').innerHTML=stickers.filter(s=>!query||s.name.toLowerCase().includes(query)).map(s=>`<div class="sticker-item"><button type="button" data-sticker="${esc(s.id)}" aria-label="选择表情包 ${esc(s.name)}"><img src="${esc(s.url)}" alt="${esc(s.name)}"><span>${esc(s.name)}</span></button>${manage?`<button type="button" class="sticker-remove" data-remove-sticker="${esc(s.id)}" aria-label="移除 ${esc(s.name)}">×</button>`:''}</div>`).join('')||'<p class="emoji-empty">还没有表情包，导入喜欢的图片吧</p>';
    preview();
  }
  function preview(){
    const box=$('sticker-preview');box.hidden=!selected;if(!selected)return;
    box.innerHTML=`<img src="${esc(selected.url)}" alt="待发送 ${esc(selected.name)}"><div><strong>${esc(selected.name)}</strong><p>${current()?'发送给：'+esc(current().lookup):'请先选择会话'}</p><button type="button" class="button primary" id="sticker-send" ${sending||input.disabled?'disabled':''}>${sending?'正在提交…':'发送表情包'}</button></div>`;
  }
  $('emoji-toggle').onclick=()=>panel.hidden||tab!=='emoji'?open('emoji'):close();
  $('sticker-toggle').onclick=()=>panel.hidden||tab!=='stickers'?open('stickers'):close();
  $('emoji-tab').onclick=()=>open('emoji');$('sticker-tab').onclick=()=>open('stickers');$('emoji-close').onclick=close;
  $('emoji-search').oninput=render;
  $('emoji-categories').onclick=e=>{const b=e.target.closest('[data-emoji-category]');if(b){category=b.dataset.emojiCategory;render();}};
  $('emoji-grid').onmousedown=e=>{if(e.target.closest('[data-emoji]'))e.preventDefault();};
  $('emoji-grid').onclick=e=>{
    const emoji=e.target.closest('[data-emoji]')?.dataset.emoji;if(!emoji)return;
    if(input.disabled){status('请先选择可发送的会话');return;}
    const [start,end]=selection;if(input.value.length-(end-start)+emoji.length>1999){status('消息最多 1999 字');return;}
    input.setRangeText(emoji,start,end,'end');selection=[input.selectionStart,input.selectionEnd];input.dispatchEvent(new Event('input',{bubbles:true}));input.focus();
    recent=[emoji,...recent.filter(x=>x!==emoji)].slice(0,20);try{localStorage.setItem('relay-recent-emoji',JSON.stringify(recent));}catch{}
  };
  $('sticker-manage').onclick=()=>{manage=!manage;render();};
  $('sticker-grid').onclick=async e=>{
    const remove=e.target.closest('[data-remove-sticker]');
    if(remove){const s=stickers.find(x=>x.id===remove.dataset.removeSticker);if(!s||!confirm(`从表情包库移除“${s.name}”？聊天记录中的图片会保留。`))return;try{await api('/api/stickers/'+s.id,{method:'DELETE'});stickers=stickers.filter(x=>x.id!==s.id);if(selected?.id===s.id)selected=null;render();}catch(error){status(error.message);}return;}
    const b=e.target.closest('[data-sticker]');if(b){selected=stickers.find(s=>s.id===b.dataset.sticker);sendKey=null;preview();}
  };
  $('sticker-preview').onclick=async e=>{
    if(!e.target.closest('#sticker-send')||sending||!selected)return;
    const contact=current(),sticker=selected;
    if(!contact||input.disabled){status('当前会话不能发送');return;}
    sending=true;preview();sendKey=sendKey||{cid:contact.id,sid:sticker.id,key:crypto.randomUUID()};
    if(sendKey.cid!==contact.id||sendKey.sid!==sticker.id)sendKey={cid:contact.id,sid:sticker.id,key:crypto.randomUUID()};
    try{await api(`/api/contacts/${contact.id}/stickers`,{method:'POST',body:{sticker_id:sticker.id,client_key:sendKey.key}});status('已加入发送队列，请留意聊天中的发送状态');sendKey=null;selected=null;await sync();}
    catch(error){status(error.message);}finally{sending=false;preview();}
  };
  $('sticker-upload').onchange=async e=>{
    if(uploading)return;uploading=true;const files=[...e.target.files].slice(0,20);let added=0;
    try{for(const file of files){
      if(file.size>8_000_000)throw new Error(file.name+' 超过 8 MB');
      status(`正在导入 ${added+1}/${files.length}…`);
      const encoded=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(new Error('文件读取失败'));r.readAsDataURL(file);});
      const s=await api('/api/stickers',{method:'POST',body:{name:file.name.replace(/\.[^.]+$/,'').slice(0,80),data:encoded}});stickers.unshift(s);added++;
    }status(`已导入 ${added} 张表情包`);}catch(error){status(`已导入 ${added} 张；${error.message}`);}finally{uploading=false;e.target.value='';render();}
  };
  document.addEventListener('pointerdown',e=>{if(!panel.hidden&&!composer.contains(e.target))close();});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!panel.hidden){close();input.focus();}});
  // Re-selecting a chat closes the panel and clears its preview/target.
  document.getElementById('conversation-list')?.addEventListener('click',()=>{close();selected=null;sendKey=null;});
  new MutationObserver(()=>{if(!panel.hidden)preview();}).observe(input,{attributes:true,attributeFilter:['disabled']});
}
