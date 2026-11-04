"""Discover a local Ollama model and idempotently create provider + test Agent."""
import argparse
import json
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def configure(data_dir, model, base_url='http://127.0.0.1:11434/v1'):
    from wechat_panel.store import Store
    from wechat_panel.ai_store import AIStore
    data = AIStore(Store(Path(data_dir) / 'panel.sqlite3'))
    old = next((p for p in data.list('providers') if p['base_url'] == base_url and p['model'] == model), None)
    provider = old or data.save('providers', None, dict(name='Ollama · ' + model,
        base_url=base_url, model=model, timeout=120, max_tokens=1000))
    agent = next((a for a in data.list('agents') if a['provider_id'] == provider['id'] and a['name'] == '本地测试助手'), None)
    agent = agent or data.save('agents', None, dict(name='本地测试助手', provider_id=provider['id'],
        prompt='你是友好、简洁的中文助手。不确定时明确说明，不编造事实。', web_policy='off', knowledge_mode='off'))
    return {'provider_id': provider['id'], 'agent_id': agent['id'], 'model': model}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / '.panel-data')
    parser.add_argument('--model')
    args = parser.parse_args()
    with urlopen('http://127.0.0.1:11434/api/tags', timeout=5) as response:
        models = [m['name'] for m in json.load(response).get('models', [])]
    if not models:
        parser.error('Ollama 尚未安装模型，请先使用 ollama pull 下载模型')
    if args.model and args.model not in models:
        parser.error('指定模型未安装，可用模型：' + ', '.join(models))
    print(json.dumps(configure(args.data_dir, args.model or models[0]), ensure_ascii=False))
