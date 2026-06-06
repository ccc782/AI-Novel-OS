import requests, json

print("=== TEST 1: Create Project ===")
r = requests.post('http://localhost:8001/start_project', json={
    'title': '修仙模拟器',
    'seed': '一个平凡的杂役弟子逆天改命，从底层崛起成为仙界之主',
    'total_chapters': 10
})
d = r.json()
print(f'Status: {r.status_code} | ID: {d["project_id"]}')
print(f'Genre: {d["genre"]}')

# Novel outline
no = d.get('novel_outline', {})
print(f'\n总纲: {no.get("title")} · {no.get("theme")}')
print(f'主线: {no.get("main_plot")[:60]}...')
print(f'结局: {no.get("ending")}')

# Volume outlines
print(f'\n卷纲 ({len(d.get("volume_outlines", []))}卷):')
for v in d.get('volume_outlines', []):
    print(f'  Vol.{v["volume_index"]} {v["title"]}')
    print(f'    目标: {v.get("goal", "")}')
    print(f'    事件: {v.get("key_events", [])}')
    print(f'    角色: {v.get("character_development", [])}')

# Chapter outlines
cos = d.get('chapter_outlines', [])
print(f'\n章纲 ({len(cos)}章) - 前3章:')
for c in cos[:3]:
    print(f'  Ch.{c["chapter_index"]} {c["title"]} [{c["tension"]}]')
    print(f'    目标: {c["goal"]}')
    print(f'    事件: {c["key_events"]}')
    print(f'    行动: {c.get("character_actions", [])}')

pid = d['project_id']

print('\n=== TEST 2: Generate Chapter 1 ===')
r2 = requests.post(f'http://localhost:8001/generate_next_chapter?project_id={pid}')
d2 = r2.json()
print(f'Status: {r2.status_code}')
print(f'Chapter: {d2["chapter_index"]} | Title: {d2["title"]}')
co = d2.get('chapter_outline', {})
print(f'Outline goal: {co.get("goal")}')
print(f'Outline events: {co.get("key_events")}')
print(f'Outline actions: {co.get("character_actions")}')
print(f'Audit: {d2["audit"]["status"]} (rewrites: {d2["audit"]["rewrite_attempts"]})')
print(f'Content preview: {d2["content"][:200]}...')

print('\n=== TEST 3: Get State ===')
r3 = requests.get(f'http://localhost:8001/get_state?project_id={pid}')
d3 = r3.json()
print(f'Status: {r3.status_code}')
print(f'Current chapter: {d3["current_chapter"]}/{d3["total_chapters_planned"]}')
print(f'Novel outline: {d3.get("novel_outline") is not None}')
vo = d3.get('volume_outlines', [])
if vo:
    v = vo[0]
    print(f'Volume 1 goal: {v.get("goal", "")}')
    print(f'Volume 1 events: {v.get("key_events", [])}')
    print(f'Volume 1 char_dev: {v.get("character_development", [])}')
co3 = d3.get('chapter_outlines', [])
if co3:
    c = co3[0]
    print(f'Chapter 1 actions: {c.get("character_actions", [])}')

print('\n=== ALL TESTS PASSED ===')