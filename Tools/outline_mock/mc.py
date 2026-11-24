import sys, json, re, urllib.request
URL = 'http://127.0.0.1:8081/mcp'
sid = None
def rpc(method, params=None, id=1, notify=False):
    global sid
    body = {'jsonrpc': '2.0', 'method': method}
    if params is not None: body['params'] = params
    if not notify: body['id'] = id
    h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    if sid: h['Mcp-Session-Id'] = sid
    r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=900)
    sid = r.headers.get('Mcp-Session-Id') or sid
    t = r.read().decode('utf-8', 'replace')
    if notify: return None
    if t.lstrip().startswith('{'): return json.loads(t)
    for line in t.splitlines():
        if line.startswith('data:'):
            d = json.loads(line[5:])
            if 'id' in d: return d
    return t
def call(name, args):
    r = rpc('tools/call', {'name': name, 'arguments': args}, id=2)
    try: return '\n'.join(c.get('text', '') for c in r['result']['content'])
    except Exception: return json.dumps(r)[:4000]
def init():
    rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'ow', 'version': '1'}})
    rpc('notifications/initialized', notify=True)
    r = rpc('resources/read', {'uri': 'mcpforunity://instances'}, id=4)
    txt = json.dumps(r)
    m = re.findall(r'PropHunting@[0-9a-f]+', txt)
    if not m:
        print('NO PropHunting instance:', txt[:1500]); sys.exit(2)
    print('pin', m[0], call('set_active_instance', {'instance': m[0]})[:200], file=sys.stderr)
a = sys.argv[1:]
if __name__ == '__main__':
    init()
    if a[0] == 'inst': pass
    elif a[0] == 'file': print(call('execute_code', {'action': 'execute', 'code': open(a[1], encoding='utf-8').read()}))
    else: print(call('execute_code', {'action': 'execute', 'code': a[0]}))
