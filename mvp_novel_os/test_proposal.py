import requests, json

BASE = 'http://localhost:8001'

print("=== PHASE 2 TEST: Project Proposal System ===\n")

# Test 1: Generate proposal from seed
print("=== TEST 1: Generate Proposal (修仙) ===")
r = requests.post(f'{BASE}/generate_proposal', json={
    'seed': '一个平凡的杂役弟子逆天改命，从底层崛起成为仙界之主'
})
d = r.json()
assert r.status_code == 200, f"Status: {r.status_code}"
print(f'Status: {r.status_code}')

# Check all required fields
print(f'\n书名: {d["title"]}')
print(f'分类: {d["genre"]}')
print(f'简介: {d["blurb"][:80]}...')
print(f'卖点: {d["selling_points"]}')
print(f'世界观: {d["world_setting"][:60]}...')

prot = d['protagonist']
print(f'\n主角: {prot["name"]}')
print(f'  特质: {prot["trait"]}')
print(f'  性格: {prot["personality"]}')
print(f'  背景: {prot["background"]}')
print(f'  动机: {prot["motivation"]}')

print(f'\n金手指: {d["golden_finger"]}')
print(f'目标读者: {d["target_audience"]}')
print(f'核心爽点: {d["core_pleasures"]}')
print(f'预估章节: {d["estimated_chapters"]}')

# Verify all required keys exist
required_keys = ['title', 'blurb', 'selling_points', 'world_setting',
                 'protagonist', 'golden_finger', 'target_audience',
                 'core_pleasures', 'genre', 'estimated_chapters']
for k in required_keys:
    assert k in d, f"Missing key: {k}"
print('\n✅ All required fields present')

# Test 2: Different seed → different proposal
print("\n=== TEST 2: Generate Proposal (都市) ===")
r2 = requests.post(f'{BASE}/generate_proposal', json={
    'seed': '都市商战，职场新人白手起家，在商业竞争中一步步崛起'
})
d2 = r2.json()
assert r2.status_code == 200
print(f'书名: {d2["title"]} | 分类: {d2["genre"]}')
assert d2['genre'] == '都市', f"Expected 都市, got {d2['genre']}"
print('✅ Genre correctly detected as 都市')

# Test 3: Different seed → different proposal (科幻)
print("\n=== TEST 3: Generate Proposal (科幻) ===")
r3 = requests.post(f'{BASE}/generate_proposal', json={
    'seed': '未来世界，人类探索星际宇宙，发现外星文明的秘密'
})
d3 = r3.json()
assert r3.status_code == 200
print(f'书名: {d3["title"]} | 分类: {d3["genre"]}')
assert d3['genre'] == '科幻', f"Expected 科幻, got {d3['genre']}"
print('✅ Genre correctly detected as 科幻')

# Test 4: Use proposal → create project
print("\n=== TEST 4: Proposal → Create Book ===")
proposal = d  # Use the 修仙 proposal
r4 = requests.post(f'{BASE}/start_project', json={
    'title': proposal['title'],
    'seed': '一个平凡的杂役弟子逆天改命，从底层崛起成为仙界之主',
    'total_chapters': 10,
})
d4 = r4.json()
assert r4.status_code == 200
print(f'Project ID: {d4["project_id"]}')
print(f'Novel outline: {d4["novel_outline"]["title"]} · {d4["novel_outline"]["theme"]}')
print(f'Volume outlines: {len(d4["volume_outlines"])}卷')
print(f'Chapter outlines: {len(d4["chapter_outlines"])}章')
print('✅ Book successfully created from proposal')

# Test 5: Verify proposal fields match created project
print("\n=== TEST 5: Verify Proposal → Project Consistency ===")
assert d4['title'] == proposal['title'], \
    f"Title mismatch: {d4['title']} vs {proposal['title']}"
assert d4['genre'] == proposal['genre'], \
    f"Genre mismatch: {d4['genre']} vs {proposal['genre']}"
print(f'Title consistent: {d4["title"]}')
print(f'Genre consistent: {d4["genre"]}')

print('\n========================================')
print('=== ALL PHASE 2 TESTS PASSED ===')
print('========================================')