import sys, json, requests
sys.path.insert(0, '.')
from utils.jwt_utils import generate_jwt_token

t = generate_jwt_token('117788298679078280', expire_minutes=30)
token = str((t.get('data') or {}).get('token') or '')

BASE = 'https://api.iyouwc.cn'

r = requests.post(f'{BASE}/import/prepare',
  json={'target_uid': '217837492971796857', 'paths': []},
  headers={'Authorization': 'Bearer ' + token}, timeout=15)
print('=== prepare ===')
print('HTTP', r.status_code)
d = r.json()
print(json.dumps(d, ensure_ascii=False, indent=2))
sid = (d.get('data') or {}).get('session_id')
open_url = (d.get('data') or {}).get('open_url')
phone_token = (d.get('data') or {}).get('phone_token')

if sid:
  r2 = requests.post(f'{BASE}/import/prepare_read',
    json={'session_id': sid, 'token': phone_token}, timeout=15)
  print()
  print('=== prepare_read ===')
  print('HTTP', r2.status_code)
  d2 = r2.json()
  print(json.dumps(d2, ensure_ascii=False, indent=2)[:3000])
