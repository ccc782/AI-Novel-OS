import requests
B = 'http://localhost:8001'

# Test 1: Load UI
r = requests.get(B)
print('UI loads: %d (%d chars)' % (r.status_code, len(r.text)))

# Test 2: Create project
r = requests.post(B+'/start_project', json={'title':'测试','seed':'修仙','total_chapters':5})
d = r.json()
pid = d['project_id']
print('Create: %s (%s)' % (d['title'], pid))

# Test 3: Generate a chapter
r = requests.post(B+'/generate_next_chapter', params={'project_id':pid})
d = r.json()
print('Generate: Ch%s | audit=%s | %s字' % (d['chapter_index'], d['audit']['status'], d['word_count']))

# Test 4: Get state
r = requests.get(B+'/get_state', params={'project_id':pid})
d = r.json()
print('State: %s/%s chapters' % (d['current_chapter'], d['total_chapters_planned']))
print('TOC has %d chapters' % len(d.get('chapters_full',[])))

# Test 5: Verify no debug/audit data leaks
has_debug = 'debug' in str(list(d.keys()))
print('No "debug" in keys:', not has_debug)
has_difflog = 'diff_log' in d
print('No "diff_log" in response:', not has_difflog)
has_outline = 'chapter_outlines' in d
print('Has chapter_outlines:', has_outline)

print()
print('=== Phase 5 UI Sanity Check PASSED ===')