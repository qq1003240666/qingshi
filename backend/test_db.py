import sys, json
sys.path.insert(0, '.')
from db.init_mongodb import init_mongodb_collections
from utils.mongodb_utils import db_operator

init_mongodb_collections()

SID = 'import_f1f3ae29e58d6813'

# 1. session 本身
sess = db_operator.find_one('import_sessions', {'session_id': SID})
print('=== session ===')
if sess.get('success'):
    s = sess['data']
    print('uid:', s.get('uid'))
    print('operator_uid:', s.get('operator_uid'))
    print('status:', s.get('status'))
    print('files:', len(s.get('files') or []), '个')
    print('planned_events:', len(s.get('planned_events') or []), '组')
    print('prefix:', s.get('prefix'))
else:
    print('session 查不到！')

# 2. import_files 里的这条 session
files = db_operator.find_many('import_files', {'session_id': SID})
print()
print('=== import_files ===')
if files.get('success'):
    data = files.get('data') or []
    print('count:', len(data))
    for f in data[:3]:
        print('  object_key:', str(f.get('object_key',''))[:80])
        print('  session_id:', f.get('session_id'))
        print('  file_size:', f.get('file_size'))
else:
    print('import_files 查失败')
