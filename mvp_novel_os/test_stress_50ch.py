import requests, json
import time

BASE = 'http://localhost:8001'

print("=== PHASE 4 STRESS TEST: 50-Chapter Consistency Engine ===\n")
print("Step 1: Creating project with 53 chapters...")
r = requests.post(f'{BASE}/start_project', json={
    'title': '修仙：轮回至尊',
    'seed': '凡人修仙，逆天改命，从杂役弟子到仙界至尊的传奇',
    'total_chapters': 53,
})
assert r.status_code == 200, f"Create failed: {r.status_code}"
d = r.json()
pid = d['project_id']
print(f'Project: {d["title"]} ({pid})')
print(f'Chapters planned: {d["total_chapters"]}')
print(f'Volume outlines: {len(d["volume_outlines"])}')
print(f'Chapter outlines: {len(d["chapter_outlines"])}')

# Verify consistency engine initialized
r_state = requests.get(f'{BASE}/get_state', params={'project_id': pid})
s = r_state.json()
assert 'character_growth' in s, "Missing character_growth in state"
assert 'timeline_system' in s, "Missing timeline_system in state"
assert 'world_machine' in s, "Missing world_machine in state"
print(f'\nCharacter growth trees: {len(s["character_growth"])}')
print(f'Timeline events: {len(s["timeline_system"]["events"])}')
print(f'World factions: {len(s["world_machine"]["factions"])}')
print('✅ Consistency engine initialized at project creation')

print('\nStep 2: Generating 50 chapters...')
total_chars = 0
chapters_generated = 0
failures = []
consistency_issues_found = 0

for i in range(1, 51):
    r = requests.post(f'{BASE}/generate_next_chapter', params={'project_id': pid})
    if r.status_code != 200:
        failures.append(f"Chapter {i}: HTTP {r.status_code}")
        continue
    d = r.json()
    if 'error' in d:
        failures.append(f"Chapter {i}: {d['error']}")
        break
    if d.get('done'):
        print(f'  All chapters done at ch{i}')
        break
    chapters_generated += 1
    wc = d.get('word_count', 0)
    total_chars += wc

    # Track consistency issues
    cc = d.get('audit', {}).get('consistency_check', {})
    if cc.get('status') == 'FAIL':
        consistency_issues_found += len(cc.get('issues', []))

    # Progress every 10 chapters
    if i % 10 == 0:
        rw = d.get('audit', {}).get('rewrite_attempts', 0)
        print(f'  Ch{i}/50 done | avg words: {total_chars//i} | rewrites: {rw} | consistency issues: {consistency_issues_found}')

print(f'\n✅ Generated {chapters_generated} chapters successfully')
print(f'✅ Total word count: {total_chars}')
print(f'✅ Failures: {len(failures)}')
if failures:
    for f in failures:
        print(f'   ⚠️ {f}')

print('\nStep 3: Verifying consistency engine integrity...')
r_state = requests.get(f'{BASE}/get_state', params={'project_id': pid})
s = r_state.json()

# 1. Character Growth Tree
cg = s.get('character_growth', [])
print(f'\nCharacter Growth Trees: {len(cg)}')
for tree in cg:
    path_len = len(tree.get('growth_path', []))
    last = tree['growth_path'][-1] if path_len > 0 else {}
    print(f'  {tree["name"]}: {path_len} nodes, power trend={tree.get("power_trend","?")}, last state="{last.get("state","?")}"')
    assert path_len > 0, f"{tree['name']} has empty growth path"

# 2. Timeline System
ts = s.get('timeline_system', {})
print(f'\nTimeline System:')
print(f'  Story day: {ts.get("story_day", 0)}')
print(f'  Events recorded: {len(ts.get("events", []))}')
assert len(ts.get('events', [])) > 0, "Timeline is empty"

# 3. World State Machine
wm = s.get('world_machine', {})
print(f'\nWorld Machine:')
print(f'  Factions: {len(wm.get("factions", []))}')
print(f'  Active rules: {len(wm.get("active_rules", []))}')
print(f'  Rule history entries: {len(wm.get("rule_history", []))}')

# Save final report
print('\nStep 4: Saving consistency report...')
report = {
    'project_id': pid,
    'title': '修仙：轮回至尊',
    'chapters_generated': chapters_generated,
    'total_words': total_chars,
    'consistency_issues_found': consistency_issues_found,
    'character_growth': [
        {'name': t['name'], 'nodes': len(t['growth_path']), 'trend': t.get('power_trend','')}
        for t in cg
    ],
    'timeline_events': len(ts.get('events', [])),
    'world_factions': len(wm.get('factions', [])),
    'failures': failures,
}
with open('consistency_stress_report.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print('Report saved to consistency_stress_report.json')

print('\n===========================================================')
print(f'=== PHASE 4 STRESS TEST COMPLETE: {chapters_generated} chapters ===')
print('===========================================================')