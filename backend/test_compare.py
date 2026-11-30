import sys, json, requests
sys.path.insert(0, '.')
from utils.jwt_utils import generate_jwt_token

t = generate_jwt_token('117788298679078280', expire_minutes=30)
token = str((t.get('data') or {}).get('token') or '')
BASE = 'https://api.iyouwc.cn'
SID = 'import_f1f3ae29e58d6813'

# 1. status 返回的 object_keys
r = requests.post(f'{BASE}/import/status',
  json={'session_id': SID},
  headers={'Authorization': 'Bearer ' + token}, timeout=15)
status_oks = set(f.get('object_key','') for f in (r.json().get('data') or {}).get('files') or [])
print('=== status import_files keys ===')
print('total:', len(status_oks))
# 按时间戳前缀分组
prefixes = {}
for k in status_oks:
    ts = k.rsplit('_', 1)[-1].split('.')[0]  # 最后一段的下划线后的部分
    prefixes[ts] = prefixes.get(ts, 0) + 1
print('按时间戳分组:')
for ts, cnt in sorted(prefixes.items()):
    print(f'  {ts}: {cnt} 个')

# 2. planned_events 里的 file_keys
r2 = requests.post(f'{BASE}/import/classify_read',
  json={'session_id': SID}, timeout=15)
# classify_read 可能不存在，改用 prepare_read
phone_token = 'USvW-uHKJ2Y_sf0taDLc_WGEFK1_i4t6xt4HcOXxzh0'
r3 = requests.post(f'{BASE}/import/prepare_read',
  json={'session_id': SID, 'token': phone_token}, timeout=15)
d3 = r3.json()
if d3.get('data'):
    planned_keys = set()
    for ev in d3['data'].get('planned_events') or []:
        for k in ev.get('file_keys') or []:
            planned_keys.add(k)
    print()
    print('=== planned_events file_keys ===')
    print('total:', len(planned_keys))
    
    intersection = status_oks & planned_keys
    only_planned = planned_keys - status_oks
    only_status = status_oks - planned_keys
    print()
    print('=== 对比 ===')
    print('交集 (两边都有):', len(intersection))
    print('仅 planned_events 有 (file_keys 没在 import_files 登记!):', len(only_planned))
    print('仅 import_files 有 (残留垃圾):', len(only_status))
    
    if only_planned:
        print()
        print('⚠️  planned_events 的 file_keys 在 import_files 里找不到！')
        for k in list(only_planned)[:5]:
            print('  planned:', k)
    
    # planned_keys 的时间戳
    print()
    print('=== planned_events file_keys 时间戳 ===')
    for k in sorted(planned_keys):
        parts = k.split('/')
        fname = parts[-1] if parts else k
        print(' ', fname)
