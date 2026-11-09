export function initDirectory({api, toast, openAdd, sync, selectContact, status}) {
  const $ = id => document.getElementById(id);
  const dialog = $('directory-dialog');
  const results = $('directory-results');
  const notice = $('directory-status');
  const scanButton = $('directory-scan');
  let directory = null;
  let busy = false;

  function render() {
    const query = $('directory-search').value.trim().toLowerCase();
    const entries = directory?.entries ?? [];
    const matches = entries.filter(entry => entry.lookup.toLowerCase().includes(query));
    results.replaceChildren();
    for (const entry of matches) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'button secondary full-width';
      button.style.justifyContent = 'space-between';
      button.textContent = entry.lookup;
      const kind = document.createElement('small');
      kind.textContent = entry.chat_type === 'group' ? '群聊' : '好友';
      button.append(kind);
      button.disabled = busy;
      button.onclick = () => openEntry(entry);
      results.append(button);
    }
    if (!busy) notice.textContent = directory
      ? `显示 ${matches.length} / ${entries.length} 条。${directory.warnings.join(' ')}`
      : '首次打开请同步通讯录。';
    scanButton.disabled = busy;
    $('directory-manual').disabled = busy;
  }

  async function openEntry(entry) {
    if (busy) return;
    busy = true;
    render();
    notice.textContent = '正在微信中核验会话…';
    let error;
    try {
      const contact = await api('/api/directory/open', {
        method: 'POST', body: {...entry, account_id: directory.account_id},
      });
      await sync();
      await selectContact(contact.id);
      dialog.close();
    } catch (failure) {
      error = failure.message;
    } finally {
      busy = false;
      render();
      if (error) notice.textContent = error;
    }
  }

  async function openDirectory() {
    if (status().channel === 'wecom') return openAdd();
    dialog.showModal();
    if (busy) return;
    busy = true;
    directory = null;
    $('directory-search').value = '';
    render();
    notice.textContent = '正在读取本地通讯录…';
    let error;
    try { directory = await api('/api/directory'); }
    catch (failure) { error = failure.message; }
    finally {
      busy = false;
      render();
      if (error) notice.textContent = error;
    }
  }

  $('add-contact').onclick = $('empty-add').onclick = openDirectory;
  $('directory-search').oninput = render;
  $('directory-manual').onclick = () => { dialog.close(); openAdd(); };
  scanButton.onclick = async () => {
    if (busy) return;
    busy = true;
    render();
    notice.textContent = '正在扫描微信好友与群聊，请保持微信窗口可操作…';
    let error;
    try { directory = await api('/api/directory/scan', {method: 'POST'}); }
    catch (failure) { error = failure.message; }
    finally {
      busy = false;
      render();
      if (error) notice.textContent = error;
    }
  };

  const switcher = $('workspace-switch');
  switcher.onclick = async () => {
    const channel = status().channel === 'wecom' ? 'wechat' : 'wecom';
    const label = switcher.textContent;
    switcher.dataset.switching = '1';
    switcher.disabled = true;
    switcher.textContent = '正在切换…';
    try {
      const {url} = await api('/api/workspace/' + channel, {method: 'POST'});
      window.location.assign(url);
    } catch (error) {
      delete switcher.dataset.switching;
      switcher.disabled = false;
      switcher.textContent = label;
      toast(error.message, true);
    }
  };
}
