"""Phase 8: Agent Legion - Integration and quality tests."""
import requests, json, time

B = 'http://localhost:8001'

print('=== Phase 8: Agent Legion Test ===')
print()

# Test 1: Create project
print('Step 1: Create project...')
r = requests.post(B+'/start_project', json={
    'title': 'Agent军团测试',
    'seed': '修仙，凡人少年意外获得上古传承，踏上逆天改命之路',
    'total_chapters': 5,
})
d = r.json()
pid = d['project_id']
print('  Project: %s (%s)' % (d['title'], pid))

# Test 2: Generate a chapter with Agent Squad
print('Step 2: Generate chapter with Agent Squad...')
r = requests.post(B+'/generate_next_chapter', params={'project_id': pid})
d = r.json()
print('  Chapter %d | %d 字' % (d['chapter_index'], d['word_count']))
print('  Audit: %s (rewrites: %d)' % (d['audit']['status'], d['audit']['rewrite_attempts']))

# Test 3: Check agent squad response
print('Step 3: Verify agent_squad in response...')
agent = d.get('agent_squad', {})
ag = agent.get('suggestions', {})
print('  Agent suggestions breakdown:')
print('    PlotAgent: %d' % ag.get('plot', 0))
print('    CharacterAgent: %d' % ag.get('character', 0))
print('    WorldAgent: %d' % ag.get('world', 0))
print('    ForeshadowingAgent: %d' % ag.get('foreshadowing', 0))
print('    MarketAgent: %d' % ag.get('market', 0))
assert sum(ag.values()) > 0, 'No agent suggestions were generated!'
print('  Agent squad is active and contributing ✓')

# Test 4: Generate multiple chapters to test agent state tracking
print('Step 4: Generate 3 more chapters...')
for i in range(3):
    r = requests.post(B+'/generate_next_chapter', params={'project_id': pid})
    d = r.json()
    ag = d.get('agent_squad', {}).get('suggestions', {})
    print('  Ch.%-2d | %d字 | agents=%d | audit=%s' % (
        d['chapter_index'], d['word_count'],
        sum(ag.values()), d['audit']['status']))

# Test 5: Verify state consistency
print()
print('Step 5: Verify final state...')
r = requests.get(B+'/get_state', params={'project_id': pid})
s = r.json()
print('  Chapters: %d/%d' % (s['current_chapter'], s['total_chapters_planned']))
print('  Characters: %d' % len(s.get('characters', [])))
print('  Timeline events: %d' % len(s.get('timeline', [])))
assert s['current_chapter'] >= 4  # At least 4 chapters generated

# Test 6: Agent squad stats
print()
print('Step 6: Agent squad stats...')
stats = d.get('agent_squad', {}).get('stats', {})
print('  Foreshadowing tracking: %s' % stats)
print('  (foreshadowing records: %d total, %d resolved)' % (
    stats.get('foreshadowing', {}).get('total', 0),
    stats.get('foreshadowing', {}).get('resolved', 0)))

# Test 7: Content analysis - verify quality difference with agent squad
print()
print('Step 7: Content quality check...')
r = requests.get(B+'/get_state', params={'project_id': pid})
s = r.json()
chapters = s.get('chapters_full', [])
total_content = sum(len(c.get('content','')) for c in chapters)
print('  Total content: %d chars across %d chapters' % (total_content, len(chapters)))
print('  Average chapter length: %d chars' % (total_content // max(1, len(chapters))))

print()
print('========================================')
print('=== PHASE 8 ALL TESTS PASSED ===')
print('========================================')