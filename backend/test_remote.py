import sys, json, requests
sys.path.insert(0, '.')
from utils.jwt_utils import generate_jwt_token

t = generate_jwt_token('117788298679078280', expire_minutes=30)
token = str((t.get('data') or {}).get('token') or '')
BASE = 'https://api.iyouwc.cn'

SID = 'import_f1f3ae29e58d6813'

# 1. status 接口
r = requests.post(f'{BASE}/import/status',
  json={'session_id': SID},
  headers={'Authorization': 'Bearer ' + token}, timeout=15)
print('=== import/status ===')
d = r.json()
print('code:', d.get('code'), 'msg:', d.get('message'))
if d.get('data'):
    dd = d['data']
    print('status:', dd.get('status'))
    print('file_count:', dd.get('file_count'))
    files = dd.get('files') or []
    print('files returned:', len(files))
    for f in files[:3]:
        print('  object_key:', str(f.get('object_key',''))[:90])
else:
    print(json.dumps(d, ensure_ascii=False)[:1500])

# 2. 用 phone_token 再试一次 prepare_read
# 从之前的 prepare 返回拿
phone_token = 'USvW-uHKJ2Y_sf0taDLc_WGEFK1_i4t6xt4HcOXxzh0'
r2 = requests.post(f'{BASE}/import/prepare_read',
  json={'session_id': SID, 'token': phone_token}, timeout=15)
print()
print('=== prepare_read (files 字段) ===')
d2 = r2.json()
if d2.get('data'):
    dd2 = d2['data']
    # images 全空说明 file_map 重建失败
    print('planned_events count:', len(dd2.get('planned_events') or []))
    all_imgs = sum(len(ev.get('images') or []) for ev in dd2.get('planned_events') or [])
    print('total images across all events:', all_imgs)
    # 看有没有 files 字段
    print('data has "files" key:', 'files' in dd2)
    print('data keys:', list(dd2.keys()))
