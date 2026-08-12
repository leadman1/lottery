# -*- coding: utf-8 -*-
import urllib.request, json

# 发送空请求获取验证错误
body = json.dumps({}).encode()
req = urllib.request.Request(
    'http://localhost:8000/api/parlay/generate',
    data=body,
    headers={'Content-Type': 'application/json'},
    method='POST'
)

try:
    with urllib.request.urlopen(req, timeout=10) as r:
        print('Success:', r.read())
except urllib.error.HTTPError as e:
    body = e.read().decode('utf-8', errors='replace')
    print('HTTP {}: {}'.format(e.code, body[:1500]))
except Exception as e:
    print('Error: {}: {}'.format(type(e).__name__, e))
