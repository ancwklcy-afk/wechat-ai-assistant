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
    assert answer['content']=='你好' and usage['total_ms']==120


def test_native_tools_convert_arguments_between_protocols(monkeypatch):
    def request(url,body,**kwargs):
        assert body['messages'][0]['tool_calls'][0]['function']['arguments']=={'x':1}
        return {'message':{'tool_calls':[{'function':{'name':'calculate','arguments':{'x':2}}}]}}
    monkeypatch.setattr(ai_tools,'request_json',request)
    result,_=ai_tools.complete(dict(base_url='http://localhost:11434/v1',model='qwen3',max_tokens=256,timeout=120),
        [{'role':'assistant','content':'','tool_calls':[{'function':{'name':'calculate','arguments':'{"x":1}'}}]}],[])
    assert json.loads(result['tool_calls'][0]['function']['arguments'])=={'x':2}
