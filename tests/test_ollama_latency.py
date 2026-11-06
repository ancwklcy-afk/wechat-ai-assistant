import json
from wechat_panel import ai_tools


def test_native_ollama_disables_thinking_and_keeps_model_loaded(monkeypatch):
    calls=[]
    def request(url,body,**kwargs):
        calls.append((url,body))
        return {'message':{'content':'你好'},'load_duration':1000000,'total_duration':120000000}
    monkeypatch.setattr(ai_tools,'request_json',request)
    answer,usage=ai_tools.complete(dict(base_url='http://127.0.0.1:11434/v1',model='qwen3',max_tokens=256,timeout=120,thinking='disabled'),[{'role':'user','content':'你好'}],[])
    assert calls[0][0]=='http://127.0.0.1:11434/api/chat'
    assert calls[0][1]['think'] is False
    assert calls[0][1]['keep_alive']==-1
    assert calls[0][1]['options']['num_ctx']==4096
    assert answer['content']=='你好' and usage['total_ms']==120


def test_native_tools_convert_arguments_between_protocols(monkeypatch):
    def request(url,body,**kwargs):
        assert body['messages'][0]['tool_calls'][0]['function']['arguments']=={'x':1}
        return {'message':{'tool_calls':[{'function':{'name':'calculate','arguments':{'x':2}}}]}}
    monkeypatch.setattr(ai_tools,'request_json',request)
    result,_=ai_tools.complete(dict(base_url='http://localhost:11434/v1',model='qwen3',max_tokens=256,timeout=120),
        [{'role':'assistant','content':'','tool_calls':[{'function':{'name':'calculate','arguments':'{"x":1}'}}]}],[])
    assert json.loads(result['tool_calls'][0]['function']['arguments'])=={'x':2}


def test_larger_prompt_never_inherits_server_huge_context(monkeypatch):
    messages=[{'role':'system','content':'规则'*1500},{'role':'user','content':'给我一个方案'}]
    tools=[{'type':'function','function':{'name':'lookup','description':'说明'*500}}]
    def request(url,body,**kwargs):
        assert body['messages']==messages
        assert body['options']['num_ctx']==16384
        return {'message':{'content':'方案'}}
    monkeypatch.setattr(ai_tools,'request_json',request)
    ai_tools.ollama_complete(dict(base_url='http://localhost:11434/v1',model='local',max_tokens=1000,timeout=120),messages,tools)


def test_timeout_keeps_specific_cause(monkeypatch):
    import httpx
    import pytest
    class Client:
        def __init__(self,**kwargs):pass
        def __enter__(self):raise httpx.ReadTimeout('private request detail')
        def __exit__(self,*args):pass
    monkeypatch.setattr(httpx,'Client',Client)
    with pytest.raises(RuntimeError,match='请求超时（12 秒）'):
        ai_tools.request_json('http://localhost',timeout=12)
