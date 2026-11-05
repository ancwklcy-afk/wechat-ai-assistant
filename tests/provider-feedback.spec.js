const {test,expect}=require('@playwright/test');
const headers={'X-Panel-Request':'1'};
test('生图能力测试保留进度、结果及失败说明',async({page,request})=>{
  const data=await (await request.get('/api/ai/bootstrap')).json();
  const service=data.services.find(s=>s.driver==='codex_image');expect(service).toBeTruthy();
  let release;const gate=new Promise(resolve=>release=resolve);
  await page.route(`**/api/ai/services/${service.id}/test`,async route=>{await gate;await route.fulfill({json:{detail:'图片生成成功'}});});
  await page.goto('/');await page.getByRole('button',{name:'设置',exact:true}).click();
  await page.getByRole('tab',{name:'服务配置',exact:true}).click();
  const button=page.locator(`[data-service-test="${service.id}"]`),result=page.locator(`[data-service-test-result="${service.id}"]`);
  await expect(result).toContainText('可能消耗账号额度');
  await button.click();await expect(button).toBeDisabled();await expect(result).toContainText('正在生成测试图片');
  await page.getByRole('tab',{name:'模型与 API',exact:true}).click();
  await page.getByRole('tab',{name:'服务配置',exact:true}).click();await expect(button).toBeDisabled();
  release();await expect(result).toContainText('图片生成成功');await expect(button).toBeEnabled();
  await page.unroute(`**/api/ai/services/${service.id}/test`);
  await page.route(`**/api/ai/services/${service.id}/test`,route=>route.fulfill({status:503,json:{detail:'结果待核对；不会自动重试'}}));
  await button.click();await expect(result).toContainText('能力测试失败');await expect(result).toContainText('结果待核对');
});
test('模型连接测试立即反馈，重绘后仍显示进度，结果持久可见',async({page,request})=>{
  const created=await request.post('/api/ai/config/providers',{headers,data:{name:'反馈回归测试',base_url:'http://127.0.0.1:1/v1',model:'fixture'}});
  const provider=await created.json();let release;
  const gate=new Promise(resolve=>release=resolve);
  try{
    await page.route(`**/api/ai/providers/${provider.id}/test`,async route=>{await gate;await route.fulfill({json:{reply:'反馈测试成功'}});});
    await page.goto('/');await page.getByRole('button',{name:'设置',exact:true}).click();
    const button=page.locator(`[data-provider-test="${provider.id}"]`);
    const result=page.locator(`[data-provider-test-result="${provider.id}"]`);
    await button.click();await expect(button).toBeDisabled();await expect(result).toContainText('正在测试连接');
    await page.getByRole('tab',{name:'服务配置',exact:true}).click();
    await page.getByRole('tab',{name:'模型与 API',exact:true}).click();
    await expect(button).toBeDisabled();release();
    await expect(result).toContainText('反馈测试成功');await expect(button).toBeEnabled();
    await page.getByRole('tab',{name:'服务配置',exact:true}).click();
    await page.getByRole('tab',{name:'模型与 API',exact:true}).click();
    await expect(result).toContainText('连接成功');
    await page.unroute(`**/api/ai/providers/${provider.id}/test`);
    await page.route(`**/api/ai/providers/${provider.id}/test`,route=>route.fulfill({status:503,json:{detail:'模型服务不可用'}}));
    await button.click();await expect(result).toContainText('连接失败');await expect(result).toContainText('模型服务不可用');
  }finally{release?.();await request.delete('/api/ai/config/providers/'+provider.id,{headers});}
});
