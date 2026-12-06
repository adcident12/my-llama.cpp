"""Upgrade checks for the running profile: tool calls (plain + streamed), a tool loop, vision."""
import base64
import json
import sys
import urllib.request

URL = 'http://127.0.0.1:11435/v1/chat/completions'
KEY = open(r'C:\Users\Rockman\Documents\llama-stroller\secrets\llama-api-key.txt').read().strip()
H = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY}
TOOLS = [
    {'type': 'function', 'function': {'name': 'get_weather', 'description': 'Current weather for a city',
                                      'parameters': {'type': 'object', 'properties': {'city': {'type': 'string'}}, 'required': ['city']}}},
    {'type': 'function', 'function': {'name': 'read_file', 'description': 'Read a text file',
                                      'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}}, 'required': ['path']}}},
]


def post(body, stream=False):
    req = urllib.request.Request(URL, json.dumps(body).encode(), H)
    return urllib.request.urlopen(req, timeout=600)


ok = True
# 1. plain tool call, default sampling + thinking (how agent harnesses call it)
msgs = [{'role': 'user', 'content': 'What is the weather in Bangkok right now?'}]
r = json.load(post({'messages': msgs, 'tools': TOOLS, 'max_tokens': 2048}))
tc = r['choices'][0]['message'].get('tool_calls') or []
good = r['choices'][0]['finish_reason'] == 'tool_calls' and tc and tc[0]['function']['name'] == 'get_weather' and 'bangkok' in json.loads(tc[0]['function']['arguments'])['city'].lower()
print('tool call      :', 'OK' if good else 'FAIL', tc[:1])
ok &= bool(good)

# 2. streamed tool call assembles into valid JSON
args, name, finish = '', '', None
for line in post({'messages': msgs, 'tools': TOOLS, 'max_tokens': 2048, 'stream': True}):
    line = line.decode().strip()
    if not line.startswith('data: ') or line == 'data: [DONE]':
        continue
    ch = json.loads(line[6:])['choices']
    if not ch:
        continue
    for t in ch[0]['delta'].get('tool_calls') or []:
        name += t.get('function', {}).get('name') or ''
        args += t.get('function', {}).get('arguments') or ''
    finish = ch[0].get('finish_reason') or finish
try:
    good = name == 'get_weather' and 'bangkok' in json.loads(args)['city'].lower() and finish == 'tool_calls'
except Exception:
    good = False
print('streamed call  :', 'OK' if good else 'FAIL', name, args, finish)
ok &= bool(good)

# 3. two-step loop: read_file -> get_weather -> answer
msgs = [{'role': 'user', 'content': 'Read the file city.txt to find out which city I live in, then tell me its weather.'}]
steps = []
for _ in range(4):
    m = json.load(post({'messages': msgs, 'tools': TOOLS, 'max_tokens': 2048}))['choices'][0]['message']
    msgs.append({k: v for k, v in m.items() if k in ('role', 'content', 'tool_calls')})
    if not m.get('tool_calls'):
        steps.append('answer')
        break
    for t in m['tool_calls']:
        steps.append(t['function']['name'])
        result = 'Chiang Mai' if t['function']['name'] == 'read_file' else '31C, light rain'
        msgs.append({'role': 'tool', 'tool_call_id': t['id'], 'content': result})
final = msgs[-1].get('content') or ''
good = steps[:3] == ['read_file', 'get_weather', 'answer'] and ('31' in final or 'rain' in final.lower())
print('tool loop      :', 'OK' if good else 'FAIL', steps, final[:120].replace('\n', ' '))
ok &= bool(good)

# 4. vision
if len(sys.argv) > 1:
    b64 = base64.b64encode(open(sys.argv[1], 'rb').read()).decode()
    m = json.load(post({'messages': [{'role': 'user', 'content': [
        {'type': 'text', 'text': 'Describe this picture in one sentence.'},
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + b64}}]}], 'max_tokens': 3000}))['choices'][0]['message']
    print('vision         :', (m.get('content') or '').strip()[:200].replace('\n', ' '))
print('ALL OK' if ok else 'SOME FAILED')
