// Keep test feedback through background library refreshes and tab changes.
const tests = new Map();
const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function providerTestButton(id) {
  const pending = tests.get(id)?.state === 'pending';
  return `<button class="text-button" data-provider-test="${escape(id)}" ${pending?'disabled aria-busy="true"':''}>${pending?'测试中…':'测试连接'}</button>`;
}
export function providerTestResult(id) {
  const test = tests.get(id);
  return `<p class="provider-test-result" data-provider-test-result="${escape(id)}" data-state="${test?.state||''}" role="status" aria-live="polite" ${test?'':'hidden'}>${escape(test?.text||'')}</p>`;
}
function update(id) {
  const test = tests.get(id);
  document.querySelectorAll('[data-provider-test]').forEach(button => {
    if (button.dataset.providerTest !== id) return;
    button.disabled = test.state === 'pending';
    button.setAttribute('aria-busy', String(button.disabled));
    button.textContent = button.disabled ? '测试中…' : '测试连接';
  });
  document.querySelectorAll('[data-provider-test-result]').forEach(node => {
    if (node.dataset.providerTestResult !== id) return;
    node.hidden = false; node.dataset.state = test.state; node.textContent = test.text;
  });
}
export async function testProvider(id, provider, api) {
  if (tests.get(id)?.state === 'pending') return;
  const start = performance.now(), controller = new AbortController();
  const timeoutSeconds = Math.min(120, Math.max(5, Number(provider?.timeout)||45));
  let timedOut = false;
  tests.set(id, {state:'pending',text:'正在测试连接，等待模型回复… 0 秒'});
  update(id);
  const tick = setInterval(() => {
    const seconds = Math.floor((performance.now()-start)/1000);
    tests.set(id, {state:'pending',text:`正在测试连接… ${seconds} 秒${seconds>=5?'；模型可能正在加载或排队，请稍候':''}`});
    update(id);
  }, 500);
  const timeout = setTimeout(() => { timedOut=true;controller.abort(); }, (timeoutSeconds+5)*1000);
  try {
    const result = await api(`/api/ai/providers/${id}/test`, {method:'POST',signal:controller.signal});
    tests.set(id, {state:'success',text:`连接成功 · 耗时 ${((performance.now()-start)/1000).toFixed(1)} 秒 · ${result.reply||'模型已返回有效响应'}`});
  } catch (error) {
    tests.set(id, {state:'error',text:timedOut?`测试超时：等待超过 ${timeoutSeconds+5} 秒。请检查 Ollama 服务、模型加载状态或请求超时设置。`:`连接失败：${error.message||'请求未完成，请检查模型服务'}`});
  } finally {
    clearInterval(tick);clearTimeout(timeout);update(id);
  }
  return tests.get(id);
}

export function serviceTestButton(id) {
  const pending=tests.get('service:'+id)?.state==='pending';
  return `<button class="text-button" data-service-test="${escape(id)}" ${pending?'disabled aria-busy="true"':''}>${pending?'测试中…':'测试能力'}</button>`;
}
export function serviceTestResult(id, service) {
  const test=tests.get('service:'+id);
  const hint=service.category==='image'?'测试将真实生成一张图片，可能消耗账号额度，通常需要数分钟。':'';
  return `<p class="provider-test-result" data-service-test-result="${escape(id)}" data-state="${test?.state||''}" role="status" aria-live="polite" ${test||hint?'':'hidden'}>${escape(test?.text||hint)}</p>`;
}
function updateService(id) {
  const test=tests.get('service:'+id);
  document.querySelectorAll('[data-service-test]').forEach(button=>{
    if(button.dataset.serviceTest!==id)return;
    button.disabled=test.state==='pending';button.setAttribute('aria-busy',String(button.disabled));
    button.textContent=button.disabled?'测试中…':'测试能力';
  });
  document.querySelectorAll('[data-service-test-result]').forEach(node=>{
    if(node.dataset.serviceTestResult!==id)return;
    node.hidden=false;node.dataset.state=test.state;node.textContent=test.text;
  });
}
export async function testService(id, service, api) {
  const key='service:'+id;
  if(tests.get(key)?.state==='pending')return;
  const start=performance.now(),controller=new AbortController();
  const seconds=Math.min(900,Math.max(5,Number(service?.timeout)||45));
  const image=service?.category==='image';let timedOut=false;
  const pending=()=>{
    tests.set(key,{state:'pending',text:`${image?'正在生成测试图片':'正在测试服务能力'}… 已等待 ${Math.floor((performance.now()-start)/1000)} 秒${image?'；通常需要数分钟，请勿重复点击':''}`});
    updateService(id);
  };
  pending();const tick=setInterval(pending,500);
  const timeout=setTimeout(()=>{timedOut=true;controller.abort();},(seconds+20)*1000);
  try{
    const response=await api(`/api/ai/services/${id}/test`,{method:'POST',signal:controller.signal});
    tests.set(key,{state:'success',text:`${response.detail||'能力测试成功'} · 耗时 ${((performance.now()-start)/1000).toFixed(1)} 秒`,response});
  }catch(error){
    tests.set(key,{state:'error',text:timedOut?`等待超过 ${seconds+20} 秒，已停止等待。${image?'生成结果尚未确认，请先核对输出，避免重复生成。':'请检查服务或超时设置。'}`:`能力测试失败：${error.message||'请求未完成'}`});
  }finally{clearInterval(tick);clearTimeout(timeout);updateService(id);}
  return tests.get(key);
}
