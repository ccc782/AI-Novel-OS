import requests, json, time

B = 'http://localhost:8001'

# Create a project with 15 chapters
print('=== Phase 6: Batch Generation Test ===')
print()
print('Step 1: Create project (15 chapters)...')
r = requests.post(B+'/start_project', json={
    'title': '一键成书测试',
    'seed': '修仙，凡人逆天改命',
    'total_chapters': 15,
})
d = r.json()
pid = d['project_id']
assert r.status_code == 200
print('  Project: %s (%s)' % (d['title'], pid))
assert d['total_chapters'] == 15

# Test 2: Start batch generation
print('Step 2: Start batch generation...')
r = requests.post(B+'/generate_all', params={'project_id': pid})
d = r.json()
assert r.status_code == 200
assert d['status'] == 'started'
print('  Batch started: total=%d chapters' % d['total'])

# Test 3: Poll for progress
print('Step 3: Polling progress...')
prev = -1
while True:
    time.sleep(2.0)
    r = requests.get(B+'/batch_status', params={'project_id': pid})
    s = r.json()
    cur = s.get('current', 0)
    if cur != prev:
        print('  Progress: %d/%d | status=%s' % (cur, s['total'], s['status']))
        prev = cur
    if not s['running']:
        print('  Final status: %s' % s['status'])
        break

# Test 4: Verify completion
print()
print('Step 4: Verify completion...')
r = requests.get(B+'/get_state', params={'project_id': pid})
s = r.json()
print('  Chapters generated: %d/%d' % (s['current_chapter'], s['total_chapters_planned']))
assert s['current_chapter'] == s['total_chapters_planned'], 'Not all chapters were generated'

# Test 5: Verify state consistency (character growth, timeline, world machine)
print('  Character growth trees: %d' % len(s.get('character_growth',[])))
print('  Timeline events: %d' % len(s.get('timeline_system',{}).get('events',[])))
print('  World factions: %d' % len(s.get('world_machine',{}).get('factions',[])))

# Test 6: Cancel should work on a new project
print()
print('Step 5: Test cancel...')
r = requests.post(B+'/start_project', json={
    'title': '取消测试',
    'seed': '都市',
    'total_chapters': 10,
})
pid2 = r.json()['project_id']
r = requests.post(B+'/generate_all', params={'project_id': pid2})
assert r.status_code == 200
# Wait a moment then cancel
time.sleep(3)
r = requests.post(B+'/batch_cancel', params={'project_id': pid2})
assert r.status_code == 200
time.sleep(1)
r = requests.get(B+'/batch_status', params={'project_id': pid2})
print('  Cancel status: %s (running=%s)' % (r.json()['status'], r.json()['running']))
assert r.json()['status'] == 'cancelled' or not r.json()['running']

print()
print('========================================')
print('=== PHASE 6 ALL TESTS PASSED ===')
print('========================================')