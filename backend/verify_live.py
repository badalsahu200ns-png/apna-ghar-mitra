import json
import urllib.request

req = urllib.request.Request(
    'http://127.0.0.1:8001/api/auth/demo-session',
    data=b'{}',
    headers={'Content-Type': 'application/json'},
    method='POST'
)
with urllib.request.urlopen(req) as resp:
    token = json.loads(resp.read().decode())['access_token']

req2 = urllib.request.Request(
    'http://127.0.0.1:8001/api/integrations',
    headers={'Authorization': f'Bearer {token}'}
)
with urllib.request.urlopen(req2) as resp:
    portals = json.loads(resp.read().decode())
    print('PORTALS COUNT:', len(portals))
    for p in portals:
        print(f"  * {p['portal_name']} ({p['portal_key']}): {p['status']} | {p['connection_method']}")

req3 = urllib.request.Request(
    'http://127.0.0.1:8001/api/properties',
    headers={'Authorization': f'Bearer {token}'}
)
with urllib.request.urlopen(req3) as resp:
    props = json.loads(resp.read().decode())
    print('TOTAL PROPERTIES:', len(props))
    p0 = props[0]
    print(f"  * First property '{p0['title']}': {len(p0['images'])} images, cover: {p0['images'][0][:65]}...")

req4 = urllib.request.Request(
    'http://127.0.0.1:8001/api/assistant/message',
    data=json.dumps({"message": "What is the status of Rahul's lead?"}).encode(),
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
    method='POST'
)
with urllib.request.urlopen(req4) as resp:
    chat_res = json.loads(resp.read().decode())
    print('VOICE QUERY 1 (Rahul Lead Status):', chat_res.get('reply')[:120], '...')

req5 = urllib.request.Request(
    'http://127.0.0.1:8001/api/assistant/message',
    data=json.dumps({"message": "What is Agreement to Sale?"}).encode(),
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
    method='POST'
)
with urllib.request.urlopen(req5) as resp:
    chat_res2 = json.loads(resp.read().decode())
    print('VOICE QUERY 2 (Agreement to Sale):', chat_res2.get('reply')[:120], '...')

req6 = urllib.request.Request(
    'http://127.0.0.1:8001/api/assistant/message',
    data=json.dumps({"message": "How many follow-ups are pending?"}).encode(),
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
    method='POST'
)
with urllib.request.urlopen(req6) as resp:
    chat_res3 = json.loads(resp.read().decode())
    print('VOICE QUERY 3 (Pending Follow-ups):', chat_res3.get('reply')[:120], '...')

req7 = urllib.request.Request(
    'http://127.0.0.1:8001/api/assistant/message',
    data=json.dumps({"message": "What is my monthly conversion rate?"}).encode(),
    headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
    method='POST'
)
with urllib.request.urlopen(req7) as resp:
    chat_res4 = json.loads(resp.read().decode())
    print('VOICE QUERY 4 (Conversion Rate):', chat_res4.get('reply')[:120], '...')

